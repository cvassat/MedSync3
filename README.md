# MedSync3

A Streamlit calculator that tells you how many units of each medication to
request so that every prescription — including a new one — lines up on the same
refill date.

## Run

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
streamlit run med_sync_app_updated.py
```

Two entrypoints share the same calculator (`medsync/ui.py`) and math
(`medsync/core.py`):

| Entrypoint | What it adds |
|---|---|
| `med_sync_app_updated.py` | The calculator, no login. |
| `med_sync_app_with_login_and_supabase.py` | Supabase email/password gate in front of it. |

### Configuring the login entrypoint

Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and fill in
your Supabase project URL and anon key, or export `SUPABASE_URL` and
`SUPABASE_KEY`. The app shows a clear error if neither is set.

## Develop

```bash
pip install -r requirements-dev.txt
ruff check . && ruff format --check .
pytest -q
```

`medsync/core.py` is pure Python with no Streamlit dependency; the math is
covered by `tests/test_core.py`.

## Automated review

Every push and pull request runs `.github/workflows/ci.yml`:

1. **test** — `ruff check`, `ruff format --check`, `pytest`.
2. **smoke** — boots the Streamlit app, drives it with headless Chromium via
   `.claude/skills/run-medsync3/driver.mjs` (fills an existing medication and a
   new one, submits, checks the computed plan), and uploads the screenshots as a
   build artifact.

Agents working in this repo can run the same smoke locally with the
`/run-medsync3` skill.
