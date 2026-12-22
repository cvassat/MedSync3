// MedSync3 smoke driver: launches headless Chromium against a running
// Streamlit app, drives one real calculation, and screenshots each step.
//
//   PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers node driver.mjs
//
// Env:
//   APP_URL    target Streamlit URL        (default http://127.0.0.1:8501)
//   SHOT_DIR   where screenshots are saved (default ./screenshots)
//   PLAYWRIGHT_NODE_MODULES  directory holding playwright, if it is neither
//                            resolvable from this file nor installed globally
import { createRequire } from 'module';
import { fileURLToPath } from 'url';
import { mkdirSync } from 'fs';

function loadPlaywright() {
  const bases = [
    process.env.PLAYWRIGHT_NODE_MODULES,
    import.meta.url,
    '/opt/node22/lib/node_modules/',
  ].filter(Boolean);
  for (const base of bases) {
    try {
      return createRequire(base)('playwright');
    } catch (err) {
      if (err.code !== 'MODULE_NOT_FOUND') throw err;
    }
  }
  throw new Error('playwright not found; set PLAYWRIGHT_NODE_MODULES');
}
const { chromium } = loadPlaywright();

const APP_URL = process.env.APP_URL || 'http://127.0.0.1:8501';
const OUT = process.env.SHOT_DIR ||
  fileURLToPath(new URL('./screenshots', import.meta.url));
mkdirSync(OUT, { recursive: true });

// 30 days out, formatted from *local* time so it matches the server's
// date.today() on the same machine (toISOString would give the UTC date).
const future = new Date();
future.setDate(future.getDate() + 30);
const pad = n => String(n).padStart(2, '0');
const syncDate = `${future.getFullYear()}-${pad(future.getMonth() + 1)}-${pad(future.getDate())}`;

const browser = await chromium.launch({ args: ['--no-sandbox'] });
const page = await (await browser.newContext()).newPage();
const errors = [];
page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });

async function setNumber(label, value) {
  const input = page.getByLabel(label);
  await input.click();
  await input.fill(String(value));
  await input.press('Enter');
}

try {
  await page.goto(APP_URL, { waitUntil: 'networkidle' });
  await page.getByText('Medication Sync Calculator').waitFor({ timeout: 20000 });
  await page.screenshot({ path: `${OUT}/01_initial.png`, fullPage: true });

  // This control lives outside st.form, so committing it (Enter) reruns the
  // script and renders one row per existing medication.
  await setNumber('Number of existing medications', 1);
  await page.getByLabel('Medication 1 Name').waitFor({ timeout: 10000 });
  await page.getByLabel('Medication 1 Name').fill('Lisinopril');
  await setNumber('Daily Dose for Medication 1', 1);
  await setNumber('Units Remaining for Medication 1', 10);

  await page.getByLabel('New Medication Name').fill('Metformin');
  await setNumber('New Medication Daily Dose', 2);

  // Streamlit renders the date field as a native <input type="date"> (no
  // aria-label, no placeholder) — target by CSS and fill an ISO date.
  await page.locator('input[type="date"]').fill(syncDate);
  await page.screenshot({ path: `${OUT}/02_filled.png`, fullPage: true });

  await page.getByRole('button', { name: 'Calculate' }).click();
  const syncPlan = page.getByText('Sync Plan');
  await syncPlan.waitFor({ timeout: 15000 });
  // Streamlit renders the plan inside a scrollable inner container — the
  // outer document stays at viewport height, so `fullPage` alone captures a
  // screenshot that doesn't include the result. Scroll the plan into view
  // first so it actually appears in the PNG.
  await syncPlan.scrollIntoViewIfNeeded();
  await page.screenshot({ path: `${OUT}/03_result.png`, fullPage: true });

  const plan = await page.getByText(/units needed to sync/).allInnerTexts();
  console.log('PLAN_LINES:', JSON.stringify(plan));
  console.log('CONSOLE_ERRORS:', JSON.stringify(errors));

  // 30 days out: Lisinopril has 10 days on hand → 20 more; Metformin 2/day → 60.
  const expected = [
    /^Lisinopril: 10 days on hand, 20 units needed to sync by /,
    /^Metformin \(new\): 60 units needed to sync by /,
  ];
  const bad = expected.filter((re, i) => !re.test(plan[i] ?? ''));
  if (plan.length !== expected.length || bad.length) {
    console.error('FAIL: unexpected sync plan', JSON.stringify(plan));
    process.exit(1);
  }
  console.log('OK: smoke flow passed, screenshots in', OUT);
} finally {
  await browser.close();
}
