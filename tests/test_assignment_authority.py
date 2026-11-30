"""Exercise the offline Control Plane authority with fictional data."""

from __future__ import annotations

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from threading import Barrier

import pytest

from app.domain.assignment_authority import (
    Assignment,
    AssignmentAuthority,
    AssignmentStatus,
    WorkerPrincipal,
)
from app.domain.errors import DomainContractError, ErrorCode
from app.lifecycle import WorkItemStatus

_LEASE = timedelta(seconds=30)


class Clock:
    now = datetime(2030, 1, 1, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.now


@pytest.fixture
def setup() -> tuple[AssignmentAuthority, Clock, WorkerPrincipal, WorkerPrincipal]:
    clock = Clock()
    worker = WorkerPrincipal("fictional-worker-a")
    other = WorkerPrincipal("fictional-worker-b")
    authority = AssignmentAuthority(
        {
            "item-1": WorkItemStatus.READY,
            "item-2": WorkItemStatus.READY,
            "item-3": WorkItemStatus.READY,
            "item-4": WorkItemStatus.READY,
            "item-created": WorkItemStatus.CREATED,
        },
        [worker, other],
        lease_duration=_LEASE,
        clock=clock,
    )
    return authority, clock, worker, other


def assert_rejected(
    authority: AssignmentAuthority, code: ErrorCode, request: Callable[[], object]
) -> None:
    before = authority.snapshot()
    with pytest.raises(DomainContractError) as exc:
        request()
    assert exc.value.code == code
    assert authority.snapshot() == before


def worker_request(
    authority: AssignmentAuthority, operation: str, worker: WorkerPrincipal, token: int
) -> None:
    if operation == "submit_result":
        authority.submit_result("item-1", worker, token, "fictional-result")
    else:
        getattr(authority, operation)("item-1", worker, token)


def test_claim_release_and_reclaim(setup) -> None:
    authority, clock, worker, other = setup
    assert_rejected(
        authority, ErrorCode.INVALID_STATE, lambda: authority.claim("item-created", worker)
    )
    first = authority.claim("item-1", worker)
    claimed = authority.snapshot()
    assert claimed.work_items["item-1"].status == WorkItemStatus.CLAIMED
    assert claimed.work_items["item-1"].assignment == first
    assert first == Assignment("item-1", worker.worker_id, clock.now + _LEASE, 1)
    assert claimed.wip == 1
    assert_rejected(authority, ErrorCode.INVALID_STATE, lambda: authority.claim("item-1", other))

    authority.release("item-1", worker, first.fencing_token)
    released = authority.snapshot()
    assert released.work_items["item-1"].status == WorkItemStatus.READY
    assert released.work_items["item-1"].assignment.status == AssignmentStatus.RELEASED
    assert released.work_items["item-1"].last_fencing_token == 1
    assert released.wip == 0
    second = authority.claim("item-1", other)
    assert second.worker_id == other.worker_id
    assert second.fencing_token == first.fencing_token + 1
    assert [event.operation for event in authority.snapshot().audit_events] == [
        "claim",
        "release",
        "claim",
    ]


def test_only_registered_principal_can_claim(setup) -> None:
    authority, _, worker, _ = setup
    for caller in (
        {"role": "worker", "worker_id": worker.worker_id},
        worker.worker_id,
        WorkerPrincipal("fictional-outsider"),
        WorkerPrincipal(worker.worker_id),
    ):
        assert_rejected(
            authority,
            ErrorCode.UNAUTHORIZED,
            lambda caller=caller: authority.claim("item-1", caller),
        )
    assert authority.claim("item-1", worker).worker_id == worker.worker_id


def test_caller_cannot_supply_assignment_status_or_lease(setup) -> None:
    authority, clock, worker, other = setup
    proposed = Assignment("item-1", other.worker_id, clock.now + 2 * _LEASE, 99)
    before = authority.snapshot()
    for fields in (
        {"assignment": proposed},
        {"worker_id": other.worker_id},
        {"status": WorkItemStatus.CLAIMED},
        {"expires_at": proposed.expires_at},
        {"fencing_token": proposed.fencing_token},
        {"role": "worker"},
    ):
        with pytest.raises(TypeError):
            authority.claim("item-1", worker, **fields)
        assert authority.snapshot() == before

    assignment = authority.claim("item-1", worker)
    snapshot = authority.snapshot()
    with pytest.raises(TypeError):
        snapshot.work_items["item-1"] = before.work_items["item-1"]
    with pytest.raises(AttributeError):
        snapshot.work_items["item-1"].status = WorkItemStatus.READY
    with pytest.raises(AttributeError):
        assignment.expires_at = proposed.expires_at
    assert authority.snapshot() == snapshot


def test_renew_extends_current_lease_without_changing_token_or_status(setup) -> None:
    authority, clock, worker, _ = setup
    first = authority.claim("item-1", worker)
    clock.now += timedelta(seconds=10)
    before = authority.snapshot()
    renewed = authority.renew("item-1", worker, first.fencing_token)
    after = authority.snapshot()
    assert renewed.expires_at == first.expires_at + _LEASE
    assert renewed.fencing_token == first.fencing_token
    assert before.work_items["item-1"].assignment == first
    assert after.work_items["item-1"].assignment == renewed
    assert after.work_items["item-1"].status == before.work_items["item-1"].status
    assert after.wip == before.wip == 1


@pytest.mark.parametrize(
    ("failed", "target"), [(False, WorkItemStatus.SUBMITTED), (True, WorkItemStatus.FAILED)]
)
def test_result_requires_start_and_retires_assignment(setup, failed, target) -> None:
    authority, _, worker, _ = setup
    token = authority.claim("item-1", worker).fencing_token
    assert_rejected(
        authority,
        ErrorCode.VALIDATION_ERROR,
        lambda: authority.submit_result("item-1", worker, token, "fictional-result", failed=failed),
    )
    assert_rejected(
        authority, ErrorCode.FENCING_REJECTED, lambda: authority.start("item-1", worker, token + 1)
    )
    authority.start("item-1", worker, token)
    assert authority.snapshot().work_items["item-1"].status == WorkItemStatus.IN_PROGRESS
    assert_rejected(
        authority, ErrorCode.FORBIDDEN, lambda: authority.release("item-1", worker, token)
    )
    authority.submit_result("item-1", worker, token, "fictional-result", failed=failed)
    snapshot = authority.snapshot()
    item = snapshot.work_items["item-1"]
    assert item.status == target
    assert item.assignment.status == AssignmentStatus.RELEASED
    assert item.last_fencing_token == token
    assert item.result == "fictional-result"
    assert snapshot.wip == 0
    assert_rejected(authority, ErrorCode.INVALID_STATE, lambda: authority.claim("item-1", worker))


@pytest.mark.parametrize("operation", ["renew", "release", "submit_result"])
@pytest.mark.parametrize(
    ("scenario", "code"),
    [
        ("expired_at_boundary", ErrorCode.LEASE_EXPIRED),
        ("expired_after_boundary", ErrorCode.LEASE_EXPIRED),
        ("stale", ErrorCode.FENCING_REJECTED),
        ("released", ErrorCode.FENCING_REJECTED),
        ("submitted", ErrorCode.FENCING_REJECTED),
        ("bool", ErrorCode.FENCING_REJECTED),
        ("float", ErrorCode.FENCING_REJECTED),
        ("other_worker", ErrorCode.FORBIDDEN),
    ],
)
def test_rejected_worker_request_preserves_entire_state(setup, operation, scenario, code) -> None:
    authority, clock, worker, other = setup
    assignment = authority.claim("item-1", worker)
    token = assignment.fencing_token
    assert token == 1
    if scenario == "stale":
        authority.release("item-1", worker, token)
        current = authority.claim("item-1", worker)
        assert current.fencing_token == 2
    if scenario == "released":
        authority.release("item-1", worker, token)
    elif scenario == "submitted":
        authority.start("item-1", worker, token)
        authority.submit_result("item-1", worker, token, "previous-fictional-result")
    elif operation == "submit_result":
        current = authority.snapshot().work_items["item-1"].last_fencing_token
        authority.start("item-1", worker, current)

    caller = other if scenario == "other_worker" else worker
    if scenario == "bool":
        token = True
    elif scenario == "float":
        token = 1.0
    elif scenario == "expired_at_boundary":
        clock.now = assignment.expires_at
    elif scenario == "expired_after_boundary":
        clock.now = assignment.expires_at + timedelta(microseconds=1)

    assert_rejected(authority, code, lambda: worker_request(authority, operation, caller, token))


@pytest.mark.parametrize("operation", ["renew", "release", "submit_result"])
def test_expired_request_cannot_override_server_time(setup, operation) -> None:
    authority, clock, worker, _ = setup
    assignment = authority.claim("item-1", worker)
    if operation == "submit_result":
        authority.start("item-1", worker, assignment.fencing_token)
    stale_snapshot = authority.snapshot()
    client_now = clock.now
    clock.now = assignment.expires_at
    method = getattr(authority, operation)
    args = ("fictional-result",) if operation == "submit_result" else ()
    before = authority.snapshot()
    for fields in ({"now": client_now}, {"snapshot": stale_snapshot}):
        with pytest.raises(TypeError):
            method("item-1", worker, assignment.fencing_token, *args, **fields)
        assert authority.snapshot() == before
    assert_rejected(
        authority,
        ErrorCode.LEASE_EXPIRED,
        lambda: method("item-1", worker, assignment.fencing_token, *args),
    )


@pytest.mark.parametrize("started", [False, True])
def test_control_plane_expiry_retires_lease_and_allows_reclaim(setup, started) -> None:
    authority, clock, worker, other = setup
    first = authority.claim("item-1", worker)
    if started:
        authority.start("item-1", worker, first.fencing_token)
    before = authority.snapshot()
    authority.expire_leases()
    assert authority.snapshot() == before
    clock.now = first.expires_at
    authority.expire_leases()
    expired = authority.snapshot()
    item = expired.work_items["item-1"]
    assert item.status == WorkItemStatus.READY
    assert item.assignment == first._replace(status=AssignmentStatus.EXPIRED)
    assert expired.wip == 0
    assert expired.audit_events[-1].operation == "lease_expiry"
    authority.expire_leases()
    assert authority.snapshot() == expired
    assert authority.claim("item-1", other).fencing_token == first.fencing_token + 1


def test_fourth_claim_rejected_until_release(setup) -> None:
    authority, _, worker, other = setup
    for item_id in ("item-1", "item-2", "item-3"):
        authority.claim(item_id, worker)
    assert authority.snapshot().wip == 3
    assert_rejected(authority, ErrorCode.INVALID_STATE, lambda: authority.claim("item-4", other))
    authority.release("item-1", worker, 1)
    assert authority.claim("item-4", other).fencing_token == 1
    assert authority.snapshot().wip == 3


@pytest.mark.parametrize("same_item", [True, False])
def test_concurrent_claims_admit_only_one(setup, same_item) -> None:
    authority, _, worker, other = setup
    if not same_item:
        authority.claim("item-1", worker)
        authority.claim("item-2", other)
    before = authority.snapshot()
    barrier = Barrier(2)

    def claim(item_id: str, principal: WorkerPrincipal) -> Assignment | ErrorCode:
        barrier.wait(timeout=5)
        try:
            return authority.claim(item_id, principal)
        except DomainContractError as exc:
            return exc.value.code

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(claim, "item-3", worker)
        second = pool.submit(claim, "item-3" if same_item else "item-4", other)
        outcomes = [first.result(timeout=5), second.result(timeout=5)]

    winners = [outcome for outcome in outcomes if isinstance(outcome, Assignment)]
    assert len(winners) == 1
    assert outcomes.count(ErrorCode.INVALID_STATE) == 1
    winner = winners[0]
    assert winner.fencing_token == 1
    after = authority.snapshot()
    assert after.wip == before.wip + 1
    assert after.work_items[winner.work_item_id].assignment == winner
    assert after.work_items[winner.work_item_id].status == WorkItemStatus.CLAIMED
    assert len(after.audit_events) == len(before.audit_events) + 1
    assert all(
        after.work_items[item_id] == item
        for item_id, item in before.work_items.items()
        if item_id != winner.work_item_id
    )
