from __future__ import annotations

from datetime import date, timedelta

import streamlit as st

from medsync.core import ExistingMedication, NewMedication, calculate_sync_quantities


def render_calculator() -> None:
    st.title("Medication Sync Calculator")
    st.write(
        "Calculate how many units are needed to align all medications, "
        "including a new one, to the same refill date."
    )

    # Kept outside the form: a form widget only reports its value on submit,
    # so a count inside the form could never grow the rows below it.
    num_meds = st.number_input("Number of existing medications", min_value=0, max_value=10, step=1)

    today = date.today()
    with st.form("med_form"):
        existing = []
        for i in range(int(num_meds)):
            name = st.text_input(f"Medication {i + 1} Name", key=f"name_{i}")
            daily_dose = st.number_input(
                f"Daily Dose for Medication {i + 1}", min_value=1, step=1, key=f"dose_{i}"
            )
            remaining = st.number_input(
                f"Units Remaining for Medication {i + 1}",
                min_value=0,
                step=1,
                key=f"remaining_{i}",
            )
            existing.append(ExistingMedication(name.strip(), int(daily_dose), int(remaining)))

        st.markdown("### New Medication Details")
        new_name = st.text_input("New Medication Name", key="new_name")
        new_dose = st.number_input("New Medication Daily Dose", min_value=1, step=1, key="new_dose")
        sync_date = st.date_input(
            "Desired Sync Date",
            value=today + timedelta(days=30),
            min_value=today + timedelta(days=1),
        )
        submitted = st.form_submit_button("Calculate")

    if not submitted:
        return
    if not new_name.strip() or any(not med.name for med in existing):
        st.error("Every medication needs a name.")
        return

    try:
        lines = calculate_sync_quantities(
            existing, NewMedication(new_name.strip(), int(new_dose)), sync_date
        )
    except ValueError as exc:
        st.error(str(exc))
        return

    st.subheader("Sync Plan")
    for line in lines:
        on_hand = "" if line.is_new else f"{line.days_left} days on hand, "
        st.write(
            f"**{line.name}**: {on_hand}{line.units_needed} units needed to sync by {sync_date}"
        )
