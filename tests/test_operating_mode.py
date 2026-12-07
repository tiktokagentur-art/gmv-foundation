"""Local unit tests for the offline operating mode contract."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from app.domain.errors import DomainContractError, ErrorCode
from app.domain.operating_mode import (
    ModeTransitionRequest,
    OperatingMode,
    OperatingModeState,
    transition,
)

NOW = datetime(2030, 1, 1, 12, tzinfo=UTC)
HOLIDAY_REQUEST = ModeTransitionRequest(
    target_mode=OperatingMode.HOLIDAY_MODE,
    expected_epoch=1,
    role="mode_authority",
    actor_id="example-actor",
    decision_id="example-decision-holiday",
    valid_until=NOW + timedelta(hours=1),
)


def test_default_readback() -> None:
    assert OperatingModeState().readback() == {
        "contract_version": 1,
        "mode": "NORMAL_MODE",
        "mode_epoch": 1,
        "actor_id": None,
        "decision_id": None,
        "valid_until": None,
        "previous_mode": None,
        "new_mode": "NORMAL_MODE",
    }


def test_authorized_round_trip_advances_epoch_and_records_decisions() -> None:
    initial = OperatingModeState()
    holiday = transition(initial, HOLIDAY_REQUEST, now=NOW)
    assert holiday.readback() == {
        "contract_version": 1,
        "mode": "HOLIDAY_MODE",
        "mode_epoch": 2,
        "actor_id": "example-actor",
        "decision_id": "example-decision-holiday",
        "valid_until": "2030-01-01T13:00:00+00:00",
        "previous_mode": "NORMAL_MODE",
        "new_mode": "HOLIDAY_MODE",
    }

    request = replace(
        HOLIDAY_REQUEST,
        target_mode=OperatingMode.NORMAL_MODE,
        expected_epoch=2,
        actor_id="example-return-actor",
        decision_id="example-decision-normal",
        valid_until=NOW + timedelta(hours=2),
    )
    normal = transition(holiday, request, now=NOW)
    assert normal.readback() == {
        "contract_version": 1,
        "mode": "NORMAL_MODE",
        "mode_epoch": 3,
        "actor_id": "example-return-actor",
        "decision_id": "example-decision-normal",
        "valid_until": "2030-01-01T14:00:00+00:00",
        "previous_mode": "HOLIDAY_MODE",
        "new_mode": "NORMAL_MODE",
    }
    assert initial.mode == OperatingMode.NORMAL_MODE
    assert initial.mode_epoch == 1


def test_current_target_preserves_epoch_and_last_decision() -> None:
    holiday = transition(OperatingModeState(), HOLIDAY_REQUEST, now=NOW)
    request = replace(HOLIDAY_REQUEST, expected_epoch=2, decision_id="example-decision-repeat")

    assert transition(holiday, request, now=NOW) is holiday


@pytest.mark.parametrize("target_mode", list(OperatingMode))
def test_competing_request_with_stale_epoch_is_rejected(target_mode: OperatingMode) -> None:
    holiday = transition(OperatingModeState(), HOLIDAY_REQUEST, now=NOW)
    competing = replace(
        HOLIDAY_REQUEST, target_mode=target_mode, decision_id="example-decision-competing"
    )
    before = holiday.readback()

    with pytest.raises(DomainContractError) as exc:
        transition(holiday, competing, now=NOW)

    assert exc.value.code == ErrorCode.VERSION_CONFLICT
    assert holiday.readback() == before


@pytest.mark.parametrize("target_mode", list(OperatingMode))
def test_admin_role_cannot_request_either_mode(target_mode: OperatingMode) -> None:
    initial = OperatingModeState()
    request = replace(HOLIDAY_REQUEST, role="admin", target_mode=target_mode)

    with pytest.raises(DomainContractError) as exc:
        transition(initial, request, now=NOW)

    assert exc.value.code == ErrorCode.FORBIDDEN
    assert initial == OperatingModeState()


@pytest.mark.parametrize("seconds_from_now", [-1, 0])
def test_mandate_is_rejected_at_or_after_expiry(seconds_from_now: int) -> None:
    initial = OperatingModeState()
    request = replace(HOLIDAY_REQUEST, valid_until=NOW + timedelta(seconds=seconds_from_now))

    with pytest.raises(DomainContractError) as exc:
        transition(initial, request, now=NOW)

    assert exc.value.code == ErrorCode.FORBIDDEN
    assert initial == OperatingModeState()


def test_mandate_without_timezone_is_rejected() -> None:
    request = replace(HOLIDAY_REQUEST, valid_until=datetime(2030, 1, 1, 13))

    with pytest.raises(DomainContractError) as exc:
        transition(OperatingModeState(), request, now=NOW)

    assert exc.value.code == ErrorCode.VALIDATION_ERROR
