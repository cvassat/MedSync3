from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class ExistingMedication:
    name: str
    daily_dose: int
    remaining: int


@dataclass(frozen=True)
class NewMedication:
    name: str
    daily_dose: int


@dataclass(frozen=True)
class SyncLine:
    name: str
    days_left: int
    units_needed: int
    is_new: bool = False


def days_until(sync_date: date, today: date | None = None) -> int:
    days = (sync_date - (today or date.today())).days
    if days <= 0:
        raise ValueError("Sync date must be in the future")
    return days


def calculate_sync_quantities(
    existing: list[ExistingMedication],
    new: NewMedication,
    sync_date: date,
    today: date | None = None,
) -> list[SyncLine]:
    days = days_until(sync_date, today)
    for med in [*existing, new]:
        if med.daily_dose <= 0:
            raise ValueError(f"{med.name}: daily dose must be positive")

    lines = []
    for med in existing:
        days_left = med.remaining // med.daily_dose
        units_needed = max(days - days_left, 0) * med.daily_dose
        lines.append(SyncLine(med.name, days_left, units_needed))
    lines.append(SyncLine(f"{new.name} (new)", 0, new.daily_dose * days, is_new=True))
    return lines
