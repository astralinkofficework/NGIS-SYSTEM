"""
Probe: Teacher Portal silent refresh & request lifecycle (stabilization §9).

Locks:
  * no fabricated "Updated just now" before a successful refresh
  * concurrent identical GETs are deduplicated and cached per user/scope
  * stale responses are discarded after navigation/invalidation
  * background refresh never clears content, filters, tabs, pagination or scroll
  * failed background refresh preserves the last valid data, no fake zeroes
  * visibility / online / manual triggers, no aggressive polling or retry loops
"""
import sys
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000/pages/teacher/"
ROSTER = BASE + "teacher-roster.html"
DASHBOARD = BASE + "teacher.html"
PROFILE = BASE + "teacher-student-profile.html?id=SID-demo-15"

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + ("  — " + str(detail) if detail else ""))


def run():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(ROSTER, wait_until="networkidle")
        pg.wait_for_timeout(800)

        # ── 1. Truthful freshness ──────────────────────────────────────────
        label = pg.locator("#ngisPtrFreshness .ngis-ptr-freshness-text")
        check("freshness: initial label is honest", label.count() == 0 or label.inner_text() == "Not refreshed yet",
              label.inner_text() if label.count() else "no label")
        check("freshness: NGIS_DATA reports no synthetic timestamp",
              pg.evaluate("window.NGIS_REFRESH.getState().lastUpdatedAt") == 0)

        # ── 2. Request deduplication + cache + force ───────────────────────
        calls = {"n": 0}

        def slow(route):
            calls["n"] += 1
            route.fulfill(status=200, content_type="application/json",
                          body='{"success":true,"data":[]}')

        pg.route("**/api/probe-dedupe", slow)
        out = pg.evaluate("""async () => {
          const a = window.NGIS_DATA.fetch('/api/probe-dedupe');
          const b = window.NGIS_DATA.fetch('/api/probe-dedupe');
          const [ra, rb] = await Promise.all([a, b]);
          return { same: ra === rb, body: await ra.json() };
        }""")
        pg.wait_for_timeout(150)
        check("lifecycle: concurrent identical GETs deduplicated", calls["n"] == 1, calls["n"])
        check("lifecycle: response is a real Response", out["same"] and out["body"]["success"] is True)

        pg.evaluate("window.NGIS_DATA.fetch('/api/probe-dedupe').then(r=>r.json())")
        pg.wait_for_timeout(150)
        check("lifecycle: cached GET served without another request", calls["n"] == 1, calls["n"])

        pg.evaluate("window.NGIS_DATA.fetch('/api/probe-dedupe', {force:true}).then(r=>r.json())")
        pg.wait_for_timeout(150)
        check("lifecycle: forced refresh bypasses cache", calls["n"] == 2, calls["n"])

        # ── 3. Stale response / cancellation ──────────────────────────────
        stale = pg.evaluate("""async () => {
          const promise = window.NGIS_DATA.fetch('/api/probe-stale', {cache:'no-store'});
          const before = window.NGIS_DATA.state().pageToken;
          window.NGIS_DATA.invalidateInFlight();
          try { await promise; return { rejected:false, before }; }
          catch (e) { return { rejected:true, stale:!!(e && e.ngisStale), before }; }
        }""")
        check("lifecycle: in-flight request discarded on invalidation",
              stale["rejected"] and stale["stale"], stale)

        # ── 4. Silent refresh preserves view state ────────────────────────
        pg.locator("#rosterSearchInput").fill("a")
        pg.wait_for_timeout(220)
        pg.locator("#rosterSortBy").select_option("gpa_desc")
        pg.wait_for_timeout(280)
        pg.evaluate("window.changePage(2)")
        pg.wait_for_timeout(320)
        pg.evaluate("window.scrollTo(0, 320)")
        pg.wait_for_timeout(120)
        before = pg.evaluate("""() => ({
          search: document.getElementById('rosterSearchInput').value,
          sort: document.getElementById('rosterSortBy').value,
          first: document.querySelector('#rosterTableBody tr[data-student-id]').dataset.studentId,
          scroll: Math.round(window.scrollY),
          total: document.getElementById('feedbackCount').textContent
        })""")
        pg.evaluate("window.NGIS_DATA.runLoader('teacher-roster','background','manual')")
        pg.wait_for_timeout(420)
        after = pg.evaluate("""() => ({
          search: document.getElementById('rosterSearchInput').value,
          sort: document.getElementById('rosterSortBy').value,
          first: document.querySelector('#rosterTableBody tr[data-student-id]').dataset.studentId,
          scroll: Math.round(window.scrollY),
          total: document.getElementById('feedbackCount').textContent
        })""")
        check("background: search/sort/page/scroll preserved", before == after, {"before": before, "after": after})
        check("background: no skeleton flash or zero count",
              pg.locator("#rosterTableState").is_hidden() and after["total"] == "19 students")

        # Manual refresh now updates truthfully only after success.
        pg.evaluate("window.NGIS_REFRESH.refresh('manual')")
        pg.wait_for_timeout(900)
        check("freshness: updated only after successful manual refresh",
              label.inner_text() == "Updated just now", label.inner_text())

        # ── 5. Failure preserves last valid data, no retry loop ───────────
        failures = {"n": 0}
        calls2 = {"n": 0}

        def failing(route):
            calls2["n"] += 1
            route.fulfill(status=503, content_type="application/json", body='{"error":"offline"}')

        pg.route("**/api/probe-failing", failing)
        pg.evaluate("""() => {
          window.NGIS_DATA.registerLoader({
            scope: 'probe-failing',
            load: async () => { const r = await window.NGIS_DATA.fetch('/api/probe-failing', {cache:'no-store'}); if (!r.ok) throw new Error('down'); return {}; },
            onError: () => { window.__probeFailures = (window.__probeFailures || 0) + 1; }
          });
        }""")
        pg.evaluate("window.NGIS_DATA.runLoader('probe-failing','background','manual')")
        pg.wait_for_timeout(300)
        pg.evaluate("window.NGIS_DATA.runLoader('probe-failing','background','manual')")
        pg.wait_for_timeout(300)
        check("failure: last valid roster survives", pg.locator("#feedbackCount").inner_text() == "19 students")
        check("failure: no incorrect zero counts", pg.locator("#kpiTotalStudents").inner_text() == "19")
        check("failure: no infinite retry loop", pg.evaluate("window.__probeFailures || 0") == 2
              and calls2["n"] == 2, {"notices": pg.evaluate("window.__probeFailures || 0"), "calls": calls2["n"]})

        # ── 6. Triggers are bounded ───────────────────────────────────────
        pg.evaluate("""() => {
          window.__probeCalls = 0;
          window.NGIS_DATA.registerLoader({
            scope: 'probe-trigger',
            load: async () => { window.__probeCalls++; return {}; }
          });
        }""")
        pg.evaluate("window.dispatchEvent(new Event('online'))")
        pg.wait_for_timeout(250)
        check("trigger: connection recovery refreshes once", pg.evaluate("window.__probeCalls") == 1)
        pg.evaluate("window.dispatchEvent(new Event('online'))")
        pg.wait_for_timeout(250)
        check("trigger: no rapid-repeat refresh storm", pg.evaluate("window.__probeCalls") <= 3,
              pg.evaluate("window.__probeCalls"))
        check("roster: no JavaScript errors", not errs, errs[:2])
        ctx.close()

        # ── 7. Dashboard renders without fabricated freshness ─────────────
        from pathlib import Path
        dash_js = Path("pages/teacher/js/teacher-dashboard.js").read_text(encoding="utf-8")
        check("dashboard: no unconditional 'Updated just now' assignment",
              "updEl.textContent = 'Updated just now';" not in dash_js)
        dctx = browser.new_context(viewport={"width": 1440, "height": 900})
        dp = dctx.new_page()
        derr = []
        dp.on("pageerror", lambda e: derr.append(str(e)))
        dp.goto(DASHBOARD, wait_until="networkidle")
        dp.wait_for_timeout(700)
        check("dashboard: shell renders", dp.locator("#twDashboardRoot").is_visible())
        check("dashboard: data module loaded", dp.evaluate("!!window.NGIS_DATA"))
        check("dashboard: no JavaScript errors", not derr, derr[:2])
        dctx.close()

        # ── 8. Profile background refresh never re-shows skeleton ─────────
        pctx = browser.new_context(viewport={"width": 1440, "height": 900})
        pp = pctx.new_page()
        perr = []
        pp.on("pageerror", lambda e: perr.append(str(e)))
        pp.goto(PROFILE, wait_until="networkidle")
        pp.wait_for_timeout(700)
        pp.evaluate("window.NGIS_DATA.runLoader('teacher-profile','background','manual')")
        pp.wait_for_timeout(320)
        check("profile: silent refresh keeps content visible", pp.locator("#profileContent").is_visible())
        check("profile: silent refresh does not replay skeleton", pp.locator("#profileLoading").is_hidden())
        check("profile: identity unchanged after refresh",
              pp.locator("#studentFullName").inner_text() == "Nrinphouneta Hok")
        check("profile: no JavaScript errors", not perr, perr[:2])
        pctx.close()
        browser.close()

    fails = [name for name, ok in results if not ok]
    print(f"\n{len(results) - len(fails)}/{len(results)} passed")
    if fails:
        print("Failures: " + "; ".join(fails))
        sys.exit(1)


run()
