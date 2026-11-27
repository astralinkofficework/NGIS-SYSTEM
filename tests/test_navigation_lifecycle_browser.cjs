const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.NGIS_PLAYWRIGHT_MODULE || 'playwright');

const router = fs.readFileSync(path.join(__dirname, '../assets/js/ngis-router.js'), 'utf8');
const base = 'http://ngis.test/pages/student/';

function documentBody(second) {
  const title = second ? 'Second' : 'First';
  const styles = second
    ? '<link rel="stylesheet" href="/assets/css/design-system.css"><style>h1{color:green}@media(max-width:500px){h1{font-size:22px}}</style>'
    : '<style>h1{color:red}</style>';
  const init = second ? `<script>
    function escapeQuotes(value) { return value.replace(/"/g, "&quot;"); }
    var widgetSetup = { name: "ready" };
  </script><script>
    document.addEventListener("DOMContentLoaded", function () {
      const button = document.querySelector("#count");
      button.dataset.widget = widgetSetup.name;
      document.addEventListener("click", function (event) {
        if (event.target === button) window.clicks = (window.clicks || 0) + 1;
      });
    });
  </script>` : '';
  return `<!doctype html><html><head><title>${title}</title>${styles}</head>
    <body data-role="student"><div class="shell"><main class="main" aria-label="${title}">
    <h1>${title}</h1><button id="count">Count</button>
    <a href="second.html">Second</a><a href="failure.html">Failure</a></main></div>
    <aside id="sidebar"></aside><script src="/assets/js/layout.js"></script>${init}
    <script src="/assets/js/ngis-router.js"></script></body></html>`;
}

async function check() {
  const browser = await chromium.launch({ timeout: 10000 });
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
    page.setDefaultTimeout(6000);
    let completeSlowRequest;
    const slowRequest = new Promise(resolve => { completeSlowRequest = resolve; });
    await page.route('http://ngis.test/**', async route => {
      const pathname = new URL(route.request().url()).pathname;
      if (pathname.endsWith('/ngis-router.js')) return route.fulfill({ contentType: 'text/javascript', body: router });
      if (pathname.endsWith('/layout.js')) return route.fulfill({ contentType: 'text/javascript', body: '' });
      if (pathname.endsWith('.css')) return route.fulfill({ contentType: 'text/css', body: 'h1{font-size:27px}' });
      if (pathname.endsWith('/failure.html')) return route.fulfill({ status: 503 });
      if (pathname.endsWith('/slow.html')) {
        await slowRequest;
        await route.fulfill({ contentType: 'text/html', body: documentBody(false) }).catch(() => {});
        return;
      }
      return route.fulfill({ contentType: 'text/html', body: documentBody(pathname.endsWith('/second.html')) });
    });
    const heading = page.locator('h1');
    const readStyle = () => heading.evaluate(element => {
      const style = getComputedStyle(element);
      return [style.color, style.fontSize];
    });
    await page.goto(base + 'second.html');
    const direct = await readStyle();
    assert.deepEqual(direct, ['rgb(0, 128, 0)', '27px']);
    await page.goto(base + 'first.html');
    await page.evaluate(() => { window.savedSidebar = document.querySelector('#sidebar'); });
    await page.getByRole('link', { name: 'Second' }).click();
    await page.waitForFunction(() => document.title === 'Second');
    assert.deepEqual(await readStyle(), direct);
    assert.equal(await page.locator("#count").getAttribute("data-widget"), "ready");
    assert.equal(await page.locator('main').getAttribute('aria-label'), 'Second');
    assert.equal(await page.evaluate(() => window.savedSidebar === document.querySelector('#sidebar')), true);
    await page.getByRole('button', { name: 'Count' }).click();
    assert.equal(await page.evaluate(() => window.clicks), 1);
    for (const width of [320, 375, 390, 430, 768, 1024, 1280, 1440, 1920]) {
      await page.setViewportSize({ width, height: 900 });
      assert.equal((await readStyle())[1], width <= 500 ? '22px' : '27px');
    }
    await page.goBack();
    await page.waitForFunction(() => document.title === 'First');
    assert.equal((await readStyle())[0], 'rgb(255, 0, 0)');
    await page.goForward();
    await page.waitForFunction(() => document.title === 'Second');
    await page.getByRole('button', { name: 'Count' }).click();
    assert.equal(await page.evaluate(() => window.clicks), 2);

    const pending = page.waitForRequest('**/slow.html');
    await page.evaluate(() => { window.oldNavigation = window.NGISRouter.navigate('slow.html'); });
    await pending;
    assert.equal(await page.evaluate(() => window.NGISRouter.navigate('first.html')), true);
    completeSlowRequest();
    assert.equal(await page.evaluate(() => window.oldNavigation), false);
    assert.equal(await page.title(), 'First');

    await page.getByRole('link', { name: 'Failure' }).click();
    await page.getByRole('alert').waitFor();
    assert.equal(page.url(), base + 'first.html');
    assert.equal(await page.getByRole('link', { name: 'Retry' }).getAttribute('href'), base + 'failure.html');
    console.log('Navigation lifecycle passed: resource parity, shell identity, nine widths, Back/Forward, cancellation and recovery.');
  } finally {
    await browser.close();
  }
}

check().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
