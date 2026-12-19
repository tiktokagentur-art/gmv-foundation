"""Offline assignment state owned by the Control Plane."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from threading import Lock
from types import MappingProxyType
from typing import NamedTuple

from app.domain.contracts import validate_transition
from app.domain.errors import DomainContractError, ErrorCode
from app.lifecycle import WorkItemStatus

_WIP_LIMIT = 3


class WorkerPrincipal(NamedTuple):
    """In-process identity supplied by trusted Control Plane setup."""

    worker_id: str


class AssignmentStatus(StrEnum):
    ACTIVE = "active"
    EXPIRED = "expired"
    RELEASED = "released"


class Assignment(NamedTuple):
    work_item_id: str
    worker_id: str
    expires_at: datetime
    fencing_token: int
    status: AssignmentStatus = AssignmentStatus.ACTIVE


class WorkItemState(NamedTuple):
    status: WorkItemStatus
    assignment: Assignment | None = None
    result: str | None = None

    @property
    def last_fencing_token(self) -> int:
        return self.assignment.fencing_token if self.assignment is not None else 0


class AuditEvent(NamedTuple):
    operation: str
    work_item_id: str
    worker_id: str | None
    occurred_at: datetime
    from_status: WorkItemStatus
    to_status: WorkItemStatus
    fencing_token: int


class AuthoritySnapshot(NamedTuple):
    work_items: Mapping[str, WorkItemState]
    wip: int
    audit_events: tuple[AuditEvent, ...]


def _utc_now() -> datetime:
    return datetime.now(UTC)


class AssignmentAuthority:
    """Serialize offline requests against one set of WorkItems.

    Trusted setup supplies the initial WorkItems and registered principals.
    Worker requests must carry the very object registered for their identity.
    The Control Plane calls expire_leases to retire elapsed assignments.
    Until retirement they still reserve a WIP slot.
    """

    def __init__(
        self,
        work_items: Mapping[str, WorkItemStatus],
        workers: Iterable[WorkerPrincipal],
        *,
        lease_duration: timedelta,
        clock: Callable[[], datetime] = _utc_now,
        wip_limit: int = _WIP_LIMIT,
    ) -> None:
        if lease_duration <= timedelta(0):
            raise ValueError("Lease duration must be positive.")
        if wip_limit < 1:
            raise ValueError("WIP limit must be positive.")
        self._wip_limit = wip_limit
        self._workers: dict[str, WorkerPrincipal] = {}
        for worker in workers:
            if type(worker) is not WorkerPrincipal or type(worker.worker_id) is not str:
                raise ValueError("Expected a worker principal with a string ID.")
            if worker.worker_id in self._workers:
                raise ValueError("Duplicate worker ID.")
            self._workers[worker.worker_id] = worker
        self._work_items: dict[str, WorkItemState] = {}
        for work_item_id, status in work_items.items():
            if type(work_item_id) is not str:
                raise ValueError("WorkItem IDs must be strings.")
            status = WorkItemStatus(status)
            if status in (WorkItemStatus.CLAIMED, WorkItemStatus.IN_PROGRESS):
                raise ValueError("Initial WorkItems cannot have an active assignment.")
            self._work_items[work_item_id] = WorkItemState(status)
        self._lease_duration = lease_duration
        self._clock = clock
        self._audit_events: list[AuditEvent] = []
        self._lock = Lock()

    @classmethod
    def from_persisted_state(
        cls,
        work_items: Mapping[str, WorkItemState],
        workers: Iterable[WorkerPrincipal],
        *,
        lease_duration: timedelta,
        clock: Callable[[], datetime],
        wip_limit: int,
    ) -> AssignmentAuthority:
        """Restore trusted state while the caller holds the persistence lock."""
        authority = cls(
            {}, workers, lease_duration=lease_duration, clock=clock, wip_limit=wip_limit
        )
        authority._work_items.update(work_items)
        return authority

    def snapshot(self) -> AuthoritySnapshot:
        with self._lock:
            return AuthoritySnapshot(
                MappingProxyType(self._work_items.copy()),
                self._wip(),
                tuple(self._audit_events),
            )

    def claim(self, work_item_id: str, worker: WorkerPrincipal) -> Assignment:
        with self._lock:
            self._require_worker(worker)
            item = self._get_work_item(work_item_id)
            if item.status != WorkItemStatus.READY:
                raise DomainContractError(ErrorCode.INVALID_STATE, "WorkItem ist nicht ready.")
            validate_transition(item.status, WorkItemStatus.CLAIMED, "worker")
            if self._wip() >= self._wip_limit:
                raise DomainContractError(ErrorCode.INVALID_STATE, "WIP-Grenze erreicht.")
            now = self._clock()
            assignment = Assignment(
                work_item_id,
                worker.worker_id,
                now + self._lease_duration,
                item.last_fencing_token + 1,
            )
            self._record(
                work_item_id,
                WorkItemState(WorkItemStatus.CLAIMED, assignment),
                "claim",
                worker.worker_id,
                now,
            )
            return assignment

    def renew(self, work_item_id: str, worker: WorkerPrincipal, fencing_token: int) -> Assignment:
        with self._lock:
            item, assignment, now = self._require_active(work_item_id, worker, fencing_token)
            renewed = assignment._replace(expires_at=assignment.expires_at + self._lease_duration)
            self._record(
                work_item_id, item._replace(assignment=renewed), "renew", worker.worker_id, now
            )
            return renewed

    def start(self, work_item_id: str, worker: WorkerPrincipal, fencing_token: int) -> None:
        with self._lock:
            item, _, now = self._require_active(work_item_id, worker, fencing_token)
            validate_transition(item.status, WorkItemStatus.IN_PROGRESS, "worker")
            self._record(
                work_item_id,
                item._replace(status=WorkItemStatus.IN_PROGRESS),
                "start",
                worker.worker_id,
                now,
            )

    def release(self, work_item_id: str, worker: WorkerPrincipal, fencing_token: int) -> None:
        with self._lock:
            item, assignment, now = self._require_active(work_item_id, worker, fencing_token)
            validate_transition(item.status, WorkItemStatus.READY, "worker")
            released = assignment._replace(status=AssignmentStatus.RELEASED)
            self._record(
                work_item_id,
                WorkItemState(WorkItemStatus.READY, released),
                "release",
                worker.worker_id,
                now,
            )

    def submit_result(
        self,
        work_item_id: str,
        worker: WorkerPrincipal,
        fencing_token: int,
        result: str,
        *,
        failed: bool = False,
    ) -> None:
        with self._lock:
            item, assignment, now = self._require_active(work_item_id, worker, fencing_token)
            if type(result) is not str or type(failed) is not bool:
                raise DomainContractError(ErrorCode.VALIDATION_ERROR, "Ungültiges Ergebnis.")
            target = WorkItemStatus.FAILED if failed else WorkItemStatus.SUBMITTED
            validate_transition(item.status, target, "worker")
            released = assignment._replace(status=AssignmentStatus.RELEASED)
            self._record(
                work_item_id,
                WorkItemState(target, released, result),
                "result",
                worker.worker_id,
                now,
            )

    def expire_leases(self) -> None:
        """Apply the internal lifecycle transition for elapsed leases."""
        with self._lock:
            now = self._clock()
            for work_item_id, item in self._work_items.items():
                assignment = item.assignment
                if (
                    assignment is not None
                    and assignment.status == AssignmentStatus.ACTIVE
                    and assignment.expires_at <= now
                ):
                    validate_transition(item.status, WorkItemStatus.READY, "assignment_authority")
                    expired = assignment._replace(status=AssignmentStatus.EXPIRED)
                    self._record(
                        work_item_id,
                        WorkItemState(WorkItemStatus.READY, expired),
                        "lease_expiry",
                        None,
                        now,
                    )

    def _require_worker(self, worker: WorkerPrincipal) -> None:
        if (
            type(worker) is not WorkerPrincipal
            or type(worker.worker_id) is not str
            or self._workers.get(worker.worker_id) is not worker
        ):
            raise DomainContractError(ErrorCode.UNAUTHORIZED, "Worker ist nicht registriert.")

    def _get_work_item(self, work_item_id: str) -> WorkItemState:
        if type(work_item_id) is not str:
            raise DomainContractError(ErrorCode.VALIDATION_ERROR, "Ungültige WorkItem-ID.")
        try:
            return self._work_items[work_item_id]
        except KeyError:
            raise DomainContractError(ErrorCode.NOT_FOUND, "WorkItem nicht gefunden.") from None

    def _require_active(
        self, work_item_id: str, worker: WorkerPrincipal, fencing_token: int
    ) -> tuple[WorkItemState, Assignment, datetime]:
        self._require_worker(worker)
        item = self._get_work_item(work_item_id)
        assignment = item.assignment
        if (
            type(fencing_token) is not int
            or assignment is None
            or assignment.status != AssignmentStatus.ACTIVE
            or assignment.fencing_token != fencing_token
        ):
            raise DomainContractError(ErrorCode.FENCING_REJECTED, "Ungültiger Fencing-Token.")
        if assignment.worker_id != worker.worker_id:
            raise DomainContractError(ErrorCode.FORBIDDEN, "Zuweisung gehört einem anderen Worker.")
        now = self._clock()
        if now >= assignment.expires_at:
            raise DomainContractError(ErrorCode.LEASE_EXPIRED, "Lease ist abgelaufen.")
        return item, assignment, now

    def _wip(self) -> int:
        return sum(
            item.assignment is not None and item.assignment.status == AssignmentStatus.ACTIVE
            for item in self._work_items.values()
        )

    def _record(
        self,
        work_item_id: str,
        item: WorkItemState,
        operation: str,
        worker_id: str | None,
        now: datetime,
    ) -> None:
        self._audit_events.append(
            AuditEvent(
                operation,
                work_item_id,
                worker_id,
                now,
                self._work_items[work_item_id].status,
                item.status,
                item.last_fencing_token,
            )
        )
        self._work_items[work_item_id] = item
