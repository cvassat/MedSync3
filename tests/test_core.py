from datetime import date

import pytest

from medsync.core import (
    ExistingMedication,
    NewMedication,
    SyncLine,
    calculate_sync_quantities,
    days_until,
)

TODAY = date(2026, 9, 11)
IN_30_DAYS = date(2026, 10, 11)
NEW = NewMedication("Metformin", 2)


def test_days_until_is_exact_calendar_days():
    assert days_until(IN_30_DAYS, TODAY) == 30
    assert days_until(date(2026, 9, 12), TODAY) == 1


def test_new_medication_alone():
    assert calculate_sync_quantities([], NEW, IN_30_DAYS, today=TODAY) == [
        SyncLine("Metformin (new)", 0, 60, is_new=True)
    ]


def test_existing_medication_needs_top_up():
    lines = calculate_sync_quantities(
        [ExistingMedication("Lisinopril", 1, 10)], NEW, IN_30_DAYS, today=TODAY
    )
    assert lines[0] == SyncLine("Lisinopril", 10, 20)


def test_existing_medication_with_surplus_needs_nothing():
    lines = calculate_sync_quantities(
        [ExistingMedication("Atorvastatin", 1, 100)], NEW, IN_30_DAYS, today=TODAY
    )
    assert lines[0] == SyncLine("Atorvastatin", 100, 0)


def test_partial_days_on_hand_floor_toward_more_units():
    lines = calculate_sync_quantities(
        [ExistingMedication("Twice daily", 2, 7)], NEW, IN_30_DAYS, today=TODAY
    )
    assert lines[0] == SyncLine("Twice daily", 3, 54)


def test_order_is_existing_then_new():
    lines = calculate_sync_quantities(
        [ExistingMedication("A", 1, 0), ExistingMedication("B", 1, 0)],
        NEW,
        IN_30_DAYS,
        today=TODAY,
    )
    assert [line.name for line in lines] == ["A", "B", "Metformin (new)"]


@pytest.mark.parametrize("sync_date", [TODAY, date(2026, 9, 10)])
def test_sync_date_must_be_in_the_future(sync_date):
    with pytest.raises(ValueError, match="future"):
        calculate_sync_quantities([], NEW, sync_date, today=TODAY)


def test_zero_daily_dose_rejected():
    with pytest.raises(ValueError, match="daily dose"):
        calculate_sync_quantities([ExistingMedication("Bad", 0, 10)], NEW, IN_30_DAYS, today=TODAY)
    with pytest.raises(ValueError, match="daily dose"):
        calculate_sync_quantities([], NewMedication("Bad", 0), IN_30_DAYS, today=TODAY)
