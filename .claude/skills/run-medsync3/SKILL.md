---
name: run-medsync3
description: Build, run, test, and drive MedSync3 — the Streamlit Medication Sync Calculator. Use when asked to start MedSync3, run it, run its tests, screenshot its UI, drive the calculator, or interact with the running app.
---

MedSync3 is a Streamlit web app (a medication refill-sync calculator). You
run it by launching the Streamlit server, then driving headless Chromium
against it with `.claude/skills/run-medsync3/driver.mjs`, which fills the
form (one existing medication plus a new one), clicks Calculate, checks the
computed plan, and saves screenshots. The same driver runs in CI on every
push (`.github/workflows/ci.yml`).

All paths below are relative to the repo root (`MedSync3/`).

Layout:
- **`medsync/core.py`** — pure calculator, no Streamlit. Unit-tested.
- **`medsync/ui.py`** — the shared form + results (`render_calculator()`).
- **`medsync/auth.py`** — Supabase login gate for the second entrypoint.
- **`med_sync_app_updated.py`** — main entrypoint: just the calculator. The
  driver targets this.
- **`med_sync_app_with_login_and_supabase.py`** — same calculator behind a
  Supabase login. Secondary; see [Run: login app](#run-login-app).

## Prerequisites

No `apt-get` packages are needed. Python 3.11 and Node 22 are already
present. A Chromium build for Playwright is pre-installed at
`/opt/pw-browsers` (revision 1194), and the global `playwright@1.56.1`
(`/opt/node22/lib/node_modules`) targets exactly that revision — so the
driver works by pointing `PLAYWRIGHT_BROWSERS_PATH` at it. **Do not run
`playwright install`**: the download CDN is blocked by the network policy.

## Setup

`requirements-dev.txt` pulls in the pinned runtime deps plus pytest/ruff.
Streamlit is pinned (`1.62.0`) because the driver's selectors depend on its
DOM, which has changed between releases:

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -q --upgrade pip
pip install -q -r requirements-dev.txt
```

## Test

Lint and unit tests (what CI's `test` job runs):

```bash
. .venv/bin/activate
ruff check . && ruff format --check . && pytest -q
```

## Run (agent path)

Launch the app in the background and wait for it to actually serve (poll
the health endpoint — don't `sleep`):

```bash
. .venv/bin/activate
nohup streamlit run med_sync_app_updated.py \
  --server.port 8501 --server.headless true --server.address 127.0.0.1 \
  > /tmp/streamlit.log 2>&1 &
echo $! > /tmp/streamlit.pid
timeout 40 bash -c 'until curl -sf http://127.0.0.1:8501/_stcore/health >/dev/null; do sleep 1; done' && echo HEALTHY
```

Drive it. The driver sets one existing medication (Lisinopril, 1/day, 10
left), a new one (Metformin, 2/day), a sync date 30 days out, clicks
Calculate, asserts the two plan lines, and writes `01_initial.png` /
`02_filled.png` / `03_result.png`:

```bash
cd .claude/skills/run-medsync3
PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers node driver.mjs
```

Expected tail of output (the date is whatever 30 days from today is):

```
PLAN_LINES: ["Lisinopril: 10 days on hand, 20 units needed to sync by <YYYY-MM-DD>","Metformin (new): 60 units needed to sync by <YYYY-MM-DD>"]
OK: smoke flow passed, screenshots in /home/user/MedSync3/.claude/skills/run-medsync3/screenshots
```

Screenshots land in `.claude/skills/run-medsync3/screenshots/`. Override
the target with `APP_URL` and `SHOT_DIR` env vars.

Stop the server:

```bash
kill $(cat /tmp/streamlit.pid)
```

## Run: login app

Launch on a separate port. It needs Supabase credentials — copy
`.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and fill it
in, or export `SUPABASE_URL` / `SUPABASE_KEY`; without them the page shows
a configuration error instead of the login form:

```bash
. .venv/bin/activate
nohup streamlit run med_sync_app_with_login_and_supabase.py \
  --server.port 8502 --server.headless true --server.address 127.0.0.1 \
  > /tmp/streamlit2.log 2>&1 &
echo $! > /tmp/streamlit2.pid
timeout 40 bash -c 'until curl -sf http://127.0.0.1:8502/_stcore/health >/dev/null; do sleep 1; done' && echo HEALTHY
```

The calculator only appears **after** a successful login, which round-trips
to Supabase and requires a confirmed account — that cannot complete headless
in this container. This entrypoint is only verifiable up to the login screen
here; use the main app for driving the calculator.

## Run (human path)

`streamlit run med_sync_app_updated.py` opens the app at
`http://localhost:8501` and (on a desktop) launches a browser tab. Useless
headless — there's no display — which is why the agent path drives it with
Playwright instead.

## Direct invocation

The math is a pure function with no Streamlit dependency:

```bash
. .venv/bin/activate
python -c "
from datetime import date
from medsync.core import ExistingMedication, NewMedication, calculate_sync_quantities
for line in calculate_sync_quantities(
    [ExistingMedication('Lisinopril', 1, 10)], NewMedication('Metformin', 2),
    date(2026, 10, 11), today=date(2026, 9, 11)):
    print(line)
"
```

Prints `SyncLine(name='Lisinopril', days_left=10, units_needed=20, is_new=False)`
then `SyncLine(name='Metformin (new)', days_left=0, units_needed=60, is_new=True)`.

## Gotchas

- **`PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers` is mandatory here.** Without
  it Playwright looks in `~/.cache/ms-playwright` (empty) and tries to
  download — which fails, the CDN host is blocked. The pre-installed build
  1194 only matches the **node** `playwright@1.56.1`; the venv's Python
  `playwright` wants a newer revision and will not work. Drive with node.
  (CI installs its own browser with `npx playwright install`, so it does not
  set this.)
- **"Number of existing medications" must stay outside `st.form`.** A form
  widget only reports its value on submit, so if that count moves inside the
  form the per-medication rows never render — the original app had exactly
  this bug and the feature was dead. The driver commits the count with Enter
  and waits for `Medication 1 Name` to appear.
- **The date field is a native `<input type="date">` with no aria-label,
  no placeholder, and no `name`** — `getByLabel('Desired Sync Date')` will
  not match it. The driver targets it as `input[type="date"]` and fills an
  ISO `YYYY-MM-DD` string.
- **The driver builds its date from local time, not `toISOString()`.** The
  server's `date.today()` is local; the UTC date can differ near midnight
  and would shift the expected unit counts by a day's dose.
- **Console errors are expected and benign.** Streamlit's usage-metrics
  fetch fails (`ERR_CERT_AUTHORITY_INVALID` / "Failed to fetch metrics
  config") because outbound telemetry is blocked. This does not affect the
  app — the driver still passes. Don't treat these as failures.
- **`fullPage: true` does not capture the Sync Plan on its own.** Streamlit
  renders the plan inside a scrollable inner container; the outer document
  stays at viewport height, so `fullPage` still yields a 720-tall PNG that
  ends at the Calculate button. The driver calls `scrollIntoViewIfNeeded()`
  on the "Sync Plan" header before the final screenshot so `03_result.png`
  actually shows the computed result.
- **Streamlit's DOM is not stable across versions.** 1.57 rendered the
  date field as a text input over a calendar popup; 1.62 replaced it with a
  native date input. That's why `requirements.txt` pins `streamlit==1.62.0`.
  If you bump it and the driver breaks on the date field, that's the reason.

## Troubleshooting

- **`playwright not found; set PLAYWRIGHT_NODE_MODULES`** — the driver
  looks for playwright next to itself, up the tree (`node_modules/`), then
  in `/opt/node22/lib/node_modules/`. Point the env var at whichever
  directory has it.
- **Driver hangs on `getByLabel('Medication 1 Name')`** — the count was
  not committed. It needs Enter (or blur) after `fill`; `setNumber` does
  that.
- **`FAIL: unexpected sync plan`** — the numbers are off by one dose. Check
  that the server and driver agree on today's date (timezone), and that the
  math in `medsync/core.py` still uses calendar dates, not `datetime.now()`.
- **`EADDRINUSE` / port 8501 busy** — a previous server is still up.
  `kill $(cat /tmp/streamlit.pid)` or `pkill -f 'streamlit run'` first.
