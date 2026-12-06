"""Probe: LIVE shared Upload Feedback dialog responsiveness (AGENTS.md upload rules).

Root cause fixed 2026-12: the global `[aria-busy="true"]` submission guard in
ui-states.css (position: relative / pointer-events: none !important) also matched
the dialog root while it reported aria-busy during uploads, collapsing the fixed
full-screen overlay back into document flow (dialog drifted off-viewport).
upload-feedback.css now re-asserts overlay semantics via
`.ngis-upload-feedback[role="dialog"]` — this probe must stay green.

Run: python tests/probe_upload_feedback_live.py  (dev server on 127.0.0.1:3000)
"""
import asyncio
import sys

from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:3000"
PAGE = BASE + "/pages/teacher/teacher-reports.html"

failures = []
passed = 0


def check(name, ok, detail=""):
    global passed
    if ok:
        passed += 1
        print(f"  PASS  {name}")
    else:
        failures.append(f"{name} {detail}")
        print(f"  FAIL  {name} {detail}")


FREEZE = """() => {
  const origST = window.setTimeout;
  window.setTimeout = function (fn, ms, ...a) {
    if (ms === 800 || ms === 350) return origST(function(){}, 600000); // freeze auto-close
    return origST(fn, ms, ...a);
  };
}"""

GEOM = """() => {
  const root = document.querySelector('.ngis-upload-feedback');
  if (!root) return {missing: true};
  const card = root.querySelector('.ngis-upload-card');
  const r = card.getBoundingClientRect(), rr = root.getBoundingClientRect();
  const title = card.querySelector('h2'), detail = card.querySelector('.ngis-upload-detail');
  const icon = card.querySelector('.ngis-upload-icon').getBoundingClientRect();
  return {state: root.dataset.state, pos: getComputedStyle(root).position,
          covers: rr.top <= 0 && rr.height >= innerHeight - 1,
          centered: Math.abs((r.x + r.width/2) - innerWidth/2) < 2 &&
                    Math.abs((r.y + r.height/2) - innerHeight/2) < 8,
          inViewport: r.top >= 0 && r.bottom <= innerHeight + 1,
          textCentered: [title, detail, card.querySelector('.ngis-upload-error')].every(el => getComputedStyle(el).textAlign === 'center'),
          iconCentered: Math.abs((icon.left + icon.width / 2) - (r.left + r.width / 2)) < 2,
          filenameFits: detail.scrollWidth <= detail.clientWidth + 1 && getComputedStyle(detail).whiteSpace === 'normal',
          overflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth};
}"""


async def run_width(browser, w, h, label):
    page = await browser.new_page(viewport={"width": w, "height": h})
    await page.goto(PAGE, wait_until="load")
    await page.wait_for_timeout(800)
    await page.evaluate(FREEZE)
    await page.evaluate("""() => {
      window.__t = window.NGIS_UPLOAD.begin({
        files: [{name: 'Academic_Report_' + 'Long_Filename_'.repeat(12) + '.pdf', size: 209715}],
        cancel: function(){window.__t.close();}, retry: function(){}, onReturn: function(){}
      });
    }""")
    await page.wait_for_timeout(300)
    up = await page.evaluate(GEOM)
    check(f"{label}: uploading state — overlay fixed", up.get("pos") == "fixed", str(up))
    check(f"{label}: uploading — backdrop covers viewport", up.get("covers") is True)
    check(f"{label}: uploading — card centered", up.get("centered") is True)
    check(f"{label}: uploading — no horizontal overflow", up.get("overflowX", 1) <= 0)
    check(f"{label}: uploading - text and icon centered", up.get("textCentered") is True and up.get("iconCentered") is True)
    check(f"{label}: long filename wraps inside the card", up.get("filenameFits") is True)

    cancel_clicked = True
    try:
        await page.click(".ngis-upload-actions button", timeout=2000)  # Cancel Upload
    except Exception:
        cancel_clicked = False
    check(f"{label}: Cancel Upload clickable during busy state", cancel_clicked)

    await page.evaluate("""() => {
      window.__t2 = window.NGIS_UPLOAD.begin({
        files: [{name: 'report.pdf', size: 4096}],
        cancel: function(){}, retry: function(){}, onReturn: function(){}
      });
      window.__t2.success();
    }""")
    await page.wait_for_timeout(450)
    ok = await page.evaluate(GEOM)
    check(f"{label}: success state — overlay fixed & centered", ok.get("pos") == "fixed" and ok.get("centered") is True, str(ok))
    check(f"{label}: success state — card in viewport", ok.get("inViewport") is True)
    check(f"{label}: success state - text and icon centered", ok.get("textCentered") is True and ok.get("iconCentered") is True)

    await page.evaluate("""() => {
      window.__t3 = window.NGIS_UPLOAD.begin({
        files: [{name: 'report.pdf', size: 4096}],
        cancel: function(){}, retry: function(){}, onReturn: function(){}
      });
      window.__t3.error('file too large');
    }""")
    await page.wait_for_timeout(450)
    err = await page.evaluate(GEOM)
    check(f"{label}: error state — overlay fixed & centered", err.get("pos") == "fixed" and err.get("centered") is True, str(err))
    check(f"{label}: error state - text and icon centered", err.get("textCentered") is True and err.get("iconCentered") is True)
    err_clicked = True
    try:
        await page.click(".ngis-upload-actions button", timeout=2000)  # Try Again / Return
    except Exception:
        err_clicked = False
    check(f"{label}: error state — action button clickable", err_clicked)
    await page.close()


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        for w, h, label in [(320, 700, "w320"), (375, 812, "w375"), (768, 1024, "w768"),
                            (1080, 780, "w1080"), (844, 390, "landscape 844x390")]:
            print(f"\n[{label}]")
            await run_width(browser, w, h, label)
        await browser.close()
    print(f"\n===== RESULT: {passed} passed, {len(failures)} failed =====")
    for f in failures:
        print("  FAIL:", f)
    sys.exit(1 if failures else 0)


asyncio.run(main())
