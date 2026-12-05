/**
 * Capture genuine screenshots of the running dashboard into screenshots/.
 *
 * Usage:
 *   node scripts/screenshot_dashboard.mjs [baseUrl]
 *   (default baseUrl: http://localhost:5173, falls back to http://127.0.0.1:8000)
 *
 * Environment:
 *   SCREENSHOT_DIR=screenshots/portfolio   write to a separate folder
 *   SCREENSHOT_FORMAT=webp                 export WebP when cwebp is installed
 *
 * Browser resolution order:
 *   1. Playwright's bundled Chromium (npx playwright install chromium)
 *   2. System Brave via executablePath (Chromium-based, no download)
 */
import { createRequire } from 'node:module';
import { execFile } from 'node:child_process';
import { mkdir, rm } from 'node:fs/promises';
import path from 'node:path';
import { promisify } from 'node:util';
import { fileURLToPath } from 'node:url';

const execFileAsync = promisify(execFile);

// playwright is installed inside frontend/node_modules -> resolve from there
const require = createRequire(
  new URL('../frontend/package.json', import.meta.url));
const { chromium } = require('playwright');

const ROUTES = [
  ['/', '01_overview', false],           // overview: stat cards only, no charts
  ['/hive', '02_activity1_hive_sales', true],
  ['/kafka', '03_activity2_kafka_traffic', true],
  ['/flink', '04_activity3_flink_patients', true],
  ['/mongo', '05_activity4_mongodb_records', true],
  ['/analytics', '06_activity5_cloud_analytics', true],
];

const BRAVE =
  '/Applications/Brave Browser.app/Contents/MacOS/Brave Browser';
const OUT_DIR = process.env.SCREENSHOT_DIR
  ? path.resolve(process.env.SCREENSHOT_DIR)
  : path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'screenshots');

async function launch() {
  try {
    const browser = await chromium.launch({ headless: true });
    console.log('[screenshot] using Playwright bundled Chromium');
    return browser;
  } catch (err) {
    console.log('[screenshot] bundled Chromium unavailable -> Brave fallback');
    console.log('[screenshot]   ' + String(err).split('\n')[0]);
    return chromium.launch({
      headless: true,
      executablePath: BRAVE,
      args: ['--no-sandbox', '--disable-gpu', '--no-zygote'],
    });
  }
}

const baseUrl =
  process.argv[2] ||
  process.env.BASE_URL ||
  'http://localhost:5173';

await mkdir(OUT_DIR, { recursive: true });
const browser = await launch();
const context = await browser.newContext({
  viewport: { width: 1600, height: 1000 },
  deviceScaleFactor: 1,
});

let failed = 0;
for (const [route, name, hasCharts] of ROUTES) {
  const page = await context.newPage();
  try {
    await page.goto(baseUrl + route, { waitUntil: 'networkidle', timeout: 30000 });
    await page.waitForSelector('.page-title, .hero-title', { timeout: 15000 });
    // wait until data loaded and (for chart pages) at least one chart rendered
    await page.waitForFunction(
      (needCharts) =>
        !document.querySelector('.loading') &&
        !document.querySelector('.error-box') &&
        document.querySelectorAll('.stat').length >= 1 &&
        (!needCharts || document.querySelectorAll('.recharts-surface').length >= 1),
      hasCharts,
      { timeout: 25000 },
    );
    await page.waitForTimeout(700); // let chart animations settle
    const pngFile = path.join(OUT_DIR, `${name}.png`);
    await page.screenshot({ path: pngFile, fullPage: true });
    let file = pngFile;

    // Optional WebP export for README assets. Requires cwebp on PATH.
    if (process.env.SCREENSHOT_FORMAT === 'webp') {
      const webpFile = path.join(OUT_DIR, `${name}.webp`);
      try {
        await execFileAsync('cwebp', ['-quiet', '-q', '84', pngFile, '-o', webpFile]);
        await rm(pngFile);
        file = webpFile;
      } catch {
        console.warn('[screenshot] cwebp unavailable; keeping PNG');
      }
    }

    console.log(`[screenshot] saved ${path.relative(process.cwd(), file)}`);
  } catch (err) {
    failed += 1;
    console.error(`[screenshot] FAILED ${route}: ${String(err).split('\n')[0]}`);
    // best effort: capture whatever is on screen for debugging
    try {
      await page.screenshot({
        path: path.join(OUT_DIR, `${name}_FAILED.png`), fullPage: true,
      });
    } catch { /* ignore */ }
  } finally {
    await page.close();
  }
}

await browser.close();
console.log(failed === 0 ? '[screenshot] all pages captured'
                         : `[screenshot] ${failed} page(s) failed`);
process.exit(failed === 0 ? 0 : 1);
