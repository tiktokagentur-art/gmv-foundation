"""Offline operating mode contract over an authoritative snapshot."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum

from app.domain.errors import DomainContractError, ErrorCode


class OperatingMode(StrEnum):
    NORMAL_MODE = "NORMAL_MODE"
    HOLIDAY_MODE = "HOLIDAY_MODE"


@dataclass(frozen=True)
class ModeTransitionRequest:
    target_mode: OperatingMode
    expected_epoch: int
    role: str
    actor_id: str
    decision_id: str
    valid_until: datetime


@dataclass(frozen=True)
class OperatingModeState:
    mode: OperatingMode = OperatingMode.NORMAL_MODE
    mode_epoch: int = 1
    actor_id: str | None = None
    decision_id: str | None = None
    valid_until: datetime | None = None
    previous_mode: OperatingMode | None = None

    def readback(self) -> dict[str, str | int | None]:
        return {
            "contract_version": 1,
            "mode": self.mode.value,
            "mode_epoch": self.mode_epoch,
            "actor_id": self.actor_id,
            "decision_id": self.decision_id,
            "valid_until": self.valid_until.isoformat() if self.valid_until is not None else None,
            "previous_mode": self.previous_mode.value if self.previous_mode is not None else None,
            "new_mode": self.mode.value,
        }


def transition(
    current: OperatingModeState, request: ModeTransitionRequest, *, now: datetime
) -> OperatingModeState:
    """Calculate the next snapshot. The owner serializes comparison and adoption."""
    if request.role != "mode_authority":
        raise DomainContractError(ErrorCode.FORBIDDEN, "Die Rolle darf den Modus nicht ändern.")

    valid_until = _as_utc(request.valid_until)
    if valid_until <= _as_utc(now):
        raise DomainContractError(ErrorCode.FORBIDDEN, "Das Mandat ist abgelaufen.")

    if type(request.expected_epoch) is not int or request.expected_epoch != current.mode_epoch:
        raise DomainContractError(ErrorCode.VERSION_CONFLICT, "Die erwartete Epoch stimmt nicht.")

    if not isinstance(request.target_mode, OperatingMode):
        raise DomainContractError(ErrorCode.VALIDATION_ERROR, "Unbekannter Betriebsmodus.")
    if not all(
        isinstance(value, str) and value.strip()
        for value in (request.actor_id, request.decision_id)
    ):
        raise DomainContractError(
            ErrorCode.VALIDATION_ERROR, "Akteur und Entscheidung sind Pflicht."
        )

    if request.target_mode == current.mode:
        return current

    return OperatingModeState(
        mode=request.target_mode,
        mode_epoch=current.mode_epoch + 1,
        actor_id=request.actor_id,
        decision_id=request.decision_id,
        valid_until=valid_until,
        previous_mode=current.mode,
    )


def _as_utc(value: datetime) -> datetime:
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise DomainContractError(ErrorCode.VALIDATION_ERROR, "Zeitangaben brauchen eine Zeitzone.")
    return value.astimezone(UTC)
