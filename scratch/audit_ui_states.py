"""Live audit: loading (skeleton) and error UI states on every teacher page.

For each page, two scenarios against the real server:
  SLOW  — all /api/** responses delayed 2.5s: is a loading indicator (skeleton,
          spinner or aria-busy region) visible shortly after first paint?
  FAIL  — all /api/** responses fail with HTTP 500: is an error state visible
          (inline error/empty-state text or a toast), rather than a blank page?
"""
import json
import sys
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000"
INIT = ("localStorage.setItem('ngis_token','mock-jwt-token-teacher');"
        "localStorage.setItem('ngis_demo_mode','0');")
PAGES = ["teacher", "teacher-roster", "teacher-gradebook", "teacher-submissions", "teacher-exams",
         "teacher-reports", "teacher-lessons", "teacher-calendar", "teacher-timetable",
         "teacher-announcements", "teacher-notifications", "teacher-lost-found",
         "teacher-incident-reports", "teacher-departments", "teacher-documents",
         "teacher-profile", "teacher-student-profile"]

PROBE = """() => {
  const vis = el => { if (!el) return false; const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    return r.width > 20 && r.height > 8 && cs.display !== 'none' && cs.visibility !== 'hidden' && cs.opacity !== '0'; };
  const skel = [...document.querySelectorAll('[class*="skeleton"],[class*="shimmer"],[class*="spinner"],[class*="loading"],[aria-busy="true"],[role="progressbar"]')]
    .filter(vis).map(e => (e.className || '').toString().slice(0, 40));
  const text = (document.querySelector('main') || document.body).innerText;
  const err = /error|failed|couldn't load|could not load|try again|unavailable|something went wrong|offline/i.test(text);
  const toasts = [...document.querySelectorAll('[role="status"],[role="alert"],[class*="toast"]')].filter(vis).map(e => e.innerText.trim().slice(0, 60));
  return {skel: [...new Set(skel)].slice(0, 4), err, toasts, mainLen: text.trim().length};
}"""


def main():
    out = {}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for name in PAGES:
            rec = {}
            for mode in ("slow", "fail"):
                ctx = browser.new_context(viewport={"width": 1440, "height": 900})
                pg = ctx.new_page()
                pg.add_init_script(INIT)
                seen = []

                def handle(route, mode=mode):
                    seen.append(route.request.url)
                    if mode == "fail":
                        route.fulfill(status=500, content_type="application/json", body='{"error":"probe"}')
                    else:
                        route.continue_()

                pg.route("**/api/**", handle)
                if mode == "slow":
                    # delay at the browser level: continue after 2.5s
                    def slow(route):
                        pg.wait_for_timeout(2500) if False else None
                        import time  # noqa
                        route.continue_()
                    pg.unroute("**/api/**")
                    pg.route("**/api/**", lambda r: r.continue_())
                    # emulate slow network instead of per-route delay
                    cdp = ctx.new_cdp_session(pg)
                    cdp.send("Network.enable")
                    cdp.send("Network.emulateNetworkConditions", {
                        "offline": False, "latency": 2200, "downloadThroughput": -1,
                        "uploadThroughput": -1})
                pg.goto(BASE + "/pages/teacher/%s.html" % name, wait_until="domcontentloaded")
                pg.wait_for_timeout(350 if mode == "slow" else 1500)
                st = pg.evaluate(PROBE)
                if mode == "slow":
                    cdp.send("Network.emulateNetworkConditions", {
                        "offline": False, "latency": 0, "downloadThroughput": -1,
                        "uploadThroughput": -1})
                    pg.wait_for_timeout(2500)
                    loaded = pg.evaluate(PROBE)
                    rec["slow"] = {"indicator": st["skel"], "mainLen": st["mainLen"],
                                  "resolved": loaded["mainLen"], "staleSkeleton": loaded["skel"]}
                else:
                    rec["fail"] = {"err": st["err"], "toasts": st["toasts"], "mainLen": st["mainLen"]}
                    rec["apiCalls"] = len(seen)
                ctx.close()
            out[name] = rec
            s, f = rec["slow"], rec["fail"]
            print("%-28s SLOW indicator=%-3s resolved=%-5s stale=%-3s | FAIL calls=%-2s errText=%-5s toasts=%s" % (
                name, bool(s["indicator"]), s["resolved"] > 200, bool(s["staleSkeleton"]),
                rec["apiCalls"], f["err"], f["toasts"][:1]))
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
