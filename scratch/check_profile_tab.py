from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000"
PROBE = r"""() => {
  const out = [];
  for (const c of document.querySelectorAll('[data-ngis-sliding-tabs]')) {
    const ind = c.querySelector(':scope > .ngis-seg-indicator');
    if (!ind) continue;
    const bg = getComputedStyle(ind).backgroundColor;
    if (bg !== 'rgb(23, 107, 69)') continue;
    const act = c.querySelector(':scope > :is(button,a,[role=tab]).active, '
      + ':scope > :is(button,a,[role=tab]).is-active, '
      + ':scope > :is(button,a,[role=tab])[aria-selected="true"]');
    if (!act) continue;
    const colors = [getComputedStyle(act).color,
      ...[...act.querySelectorAll('*')].map(s => getComputedStyle(s).color)];
    out.push({ label: act.textContent.trim().slice(0, 30), colors, html: act.outerHTML.slice(0, 500) });
  }
  return out;
}"""

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-proxy-server"])
    ctx = b.new_context(viewport={"width": 1440, "height": 900})
    pg = ctx.new_page()
    pg.goto(BASE + "/pages/student/student-profile.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(1500)
    print("ready", pg.evaluate("document.readyState"))
    print("tabs", pg.evaluate(PROBE))
    ctx.close()
    b.close()