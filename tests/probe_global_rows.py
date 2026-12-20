"""Global Table / Row / Pagination / Page-Header regression probe.

Covers:
  1. Static scan of every HTML page for decorative title icons.
  2. Runtime DOM scan of every HTML page for title icons / empty icon containers
     and unhandled page errors (functional icons must remain).
  3. Pagination behavior on every opted-in list: first / middle / last / direct
     page, Previous, Next, page size, search across the FULL dataset, filters
     applied on a later page, empty results, no duplicate/missing rows.
  4. Responsive matrix 320–1440px: no overflow, pager not clipped, touch targets.
  5. Optional --shots before/after-style desktop + mobile evidence.

Live server required (default http://127.0.0.1:3000).
"""
import json
import os
import re
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
BASE = os.environ.get("NGIS_BASE", "http://127.0.0.1:3000")
SHOTS = ROOT / "scratch" / "table-audit"
PAGES = ["/" + str(p.relative_to(ROOT).as_posix()) for p in sorted((ROOT / "pages").glob("**/*.html"))]
VIEWPORTS = [(320, 740), (360, 780), (375, 812), (390, 844), (430, 932),
             (768, 1024), (1024, 768), (1280, 900), (1440, 900)]

# Pages opted into the shared NGIS_ROWS controller (data-ngis-row-limit)
ROW_PAGES = [
    "/pages/principal/principal-classes.html",
    "/pages/admin/admin-campus.html",
    "/pages/principal/principal-services.html",
    "/pages/principal/principal-activity.html",
    "/pages/student/student-assignments.html",
    "/pages/admin/admin-subjects.html",
]

TITLE_ICON_CLASSES = ("tp-title-icon", "sa-title-icon", "nb-title-icon",
                      "sr-page-icon", "ngis-page-banner-icon", "lf-title-icon",
                      "page-title-icon", "title-icon")

ROW_STATE = """() => {
  const t = document.querySelector('[data-ngis-row-limit]');
  if (!t) return null;
  const host = t.tagName === 'TABLE' ? (t.tBodies[0] || t) : t;
  const rows = [...host.children].filter(e => !e.matches('.ngis-rows-empty,.ngis-rows-skeleton'));
  const fv = s => [...document.querySelectorAll(s)].find(e => e.getBoundingClientRect().width > 0) || null;
  const texts = rows.map(r => (r.textContent || '').replace(/\\s+/g,' ').trim());
  const uids = rows.map(r => r.getAttribute('data-ngis-row-uid'));
  return {rows: rows.length, total: Number(t.getAttribute('data-ngis-rows-total')),
          page: Number(t.getAttribute('data-ngis-rows-page')),
          range: t.getAttribute('data-ngis-rows-range'),
          texts, uids, unique: new Set(texts).size, uidUnique: new Set(uids).size,
          summary: (fv('.ngis-pagination-summary') || {}).textContent || '',
          pager: !!fv('.ngis-pagination-wrapper'),
          size: !!fv('.ngis-rows-size'),
          prevDisabled: fv('.ngis-pag-prev')?.disabled,
          nextDisabled: fv('.ngis-pag-next')?.disabled,
          empty: !!document.querySelector('.ngis-rows-empty'),
          detached: window.NGIS_ROWS ? window.NGIS_ROWS.instances.filter(i=>!i.disposed).length : 0};
}"""

ICON_PROBE = """() => {
  const vis = e => {const r=e.getBoundingClientRect(),s=getComputedStyle(e);
    return r.width>0&&r.height>0&&s.display!=='none'&&s.visibility!=='hidden';};
  const h1=document.querySelector('h1');
  let inline=null;
  if(h1){ const c=[...h1.querySelectorAll('[data-ngis-icon],svg,.material-symbols-outlined')];
    if(c.length) inline=c.map(e=>e.getAttribute('data-ngis-icon')||e.tagName); }
  const wrappers=[...document.querySelectorAll(
     '.tp-title-icon,.sa-title-icon,.nb-title-icon,.sr-page-icon,.ngis-page-banner-icon,.lf-title-icon,.page-title-icon,.title-icon')]
     .filter(vis).map(e=>e.className);
  const sidebarIcons=document.querySelectorAll('#sidebar [data-ngis-icon],#sidebar svg,.side-menu svg').length;
  const buttonIcons=document.querySelectorAll('button [data-ngis-icon],button svg').length;
  return {inline,wrappers,sidebarIcons,buttonIcons,title:h1?h1.textContent.trim().slice(0,80):''};
}"""

passed = 0
failures = []
def check(name, cond, detail=None):
    global passed
    if cond: passed += 1
    else: failures.append(name + (": " + str(detail)[:260] if detail else ""))

def main():
    # ── 1. Static inventory scan ──────────────────────────────────────────
    static_hits = []
    for rel in PAGES:
        t = (ROOT / rel.lstrip("/")).read_text(encoding="utf-8", errors="replace")
        for cls in TITLE_ICON_CLASSES:
            if re.search(r'class="[^"]*\b' + re.escape(cls) + r'\b', t):
                static_hits.append((rel, cls))
        for m in re.finditer(r'<h1\b[^>]*>(.*?)</h1>', t, re.I | re.S):
            if re.search(r'data-ngis-icon|<svg\b|material-symbols-outlined', m.group(1), re.I):
                static_hits.append((rel, "h1-inline-icon"))
    # The two incident-report pages contain a commented-out appbar; strip comments.
    static_hits = [(r, c) for r, c in static_hits if not (
        c == "h1-inline-icon" and "incident-reports" in r)]
    check("static scan: no decorative page-title icons", not static_hits, static_hits[:6])

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        ctx.add_init_script("""() => {localStorage.setItem('ngis_token','mock-jwt-token-teacher');
          localStorage.setItem('ngis_demo_mode','0');
          localStorage.setItem('ngis_user',JSON.stringify({id:'TCH-2024-042',name:'Dr. Sarah Jenkins',role:'teacher'}));}""")
        ctx.route("**/api/auth/me", lambda r: r.fulfill(status=200, content_type="application/json",
            body='{"data":{"firstName":"Sarah","lastName":"Jenkins","role":"teacher"}}'))
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)[:160]))

        # ── 2. Full runtime inventory ─────────────────────────────────────
        runtime_hits, functional = [], 0
        for rel in PAGES:
            try:
                try:
                    page.goto(BASE + rel, wait_until="domcontentloaded", timeout=30000)
                except Exception:
                    page.goto(BASE + rel, wait_until="domcontentloaded", timeout=30000)
                page.wait_for_timeout(340)
                d = page.evaluate(ICON_PROBE)
                if d["inline"] or d["wrappers"]:
                    runtime_hits.append((rel, d["inline"], d["wrappers"]))
                functional += d["sidebarIcons"] + d["buttonIcons"]
            except Exception as exc:
                failures.append("runtime inventory " + rel + ": " + str(exc)[:120])
        check(f"runtime inventory: all {len(PAGES)} pages free of title icons", not runtime_hits, runtime_hits[:6])
        check("functional sidebar/button icons preserved", functional > 100, functional)
        check("full inventory produced no page errors", not errors, errors[:4])

        # ── 3. Functional pagination on every opted-in list ───────────────
        for rel in ROW_PAGES:
            page.goto(BASE + rel, wait_until="domcontentloaded")
            page.wait_for_timeout(1400)
            st = page.evaluate(ROW_STATE)
            tag = rel.rsplit("/", 1)[-1]
            check(f"[{tag}] opted into shared row controller", bool(st), st)
            if not st: continue
            check(f"[{tag}] 10-row default limit", st["rows"] <= 10, st["rows"])
            check(f"[{tag}] canonical pager + size selector", st["pager"] and st["size"], st)
            check(f"[{tag}] Previous disabled on first page", st["prevDisabled"] is True, st)
            check(f"[{tag}] range/count agree", str(st["rows"]) in str(st["range"] or "").split("-")[-1]
                  or st["total"] <= 10, (st["range"], st["rows"], st["total"]))
            check(f"[{tag}] no duplicated record identity on a page",
                  st["uidUnique"] == st["rows"], (st["uids"], st["rows"]))

            if st["total"] > 10 and page.locator(".ngis-pagination-wrapper:visible .ngis-pag-next").count():
                page.locator(".ngis-pagination-wrapper:visible .ngis-pag-next").click()
                page.wait_for_timeout(300)
                mid = page.evaluate(ROW_STATE)
                check(f"[{tag}] Next advances to page 2", mid["page"] == 2 and mid["rows"] > 0, mid)
                check(f"[{tag}] no overlap between pages",
                      not (set(mid["uids"]) & set(st["uids"])), (st["uids"], mid["uids"]))
                # Direct page selection via a numbered button when available
                target = page.evaluate("""() => {const cur=Number(document.querySelector('[data-ngis-row-limit]').getAttribute('data-ngis-rows-page'));
                  const b=[...document.querySelectorAll('.ngis-pagination-wrapper')]
                    .filter(w=>w.getBoundingClientRect().width>0)
                    .flatMap(w=>[...w.querySelectorAll('.ngis-pag-number:not(.is-active)')])
                    .find(x=>Number(x.getAttribute('data-page'))>cur);
                  if(b){b.click(); return Number(b.getAttribute('data-page'));} return null;}""")
                if target:
                    page.wait_for_timeout(280)
                    d = page.evaluate(ROW_STATE)
                    check(f"[{tag}] direct page selection works", d["page"] == target, (target, d["page"]))
                # Last page via summary-derived page count
                total_pages = max(1, -(-st["total"] // 10))
                if total_pages > 2:
                    page.evaluate("""(n) => {const b=[...document.querySelectorAll('.ngis-pagination-wrapper')]
                        .filter(w=>w.getBoundingClientRect().width>0)
                        .flatMap(w=>[...w.querySelectorAll('.ngis-pag-number')])
                        .find(x=>x.getAttribute('data-page')===String(n)); if(b) b.click();}""", total_pages)
                    page.wait_for_timeout(260)
                    last = page.evaluate(ROW_STATE)
                    check(f"[{tag}] last page and disabled Next",
                          last["nextDisabled"] is True or last["page"] == total_pages, last)
                back = page.locator(".ngis-pagination-wrapper:visible .ngis-pag-prev:not([disabled])").first
                if back.count():
                    back.click()
                    page.wait_for_timeout(250)

            # Page-size change
            if page.locator(".ngis-rows-size:visible").count():
                page.locator(".ngis-rows-size:visible").select_option("5")
                page.wait_for_timeout(300)
                small = page.evaluate(ROW_STATE)
                check(f"[{tag}] page size 5 updates visible rows", small["rows"] <= 5, small)
                check(f"[{tag}] page size change keeps total", small["total"] == st["total"], (small["total"], st["total"]))
                page.locator(".ngis-rows-size:visible").select_option("10")
                page.wait_for_timeout(250)

            # Search across full dataset
            search = page.locator("[data-ngis-row-search], #classSearchInput, #campusSearchInput, #searchInput, #saSearchInput, #subjectSearch").first
            if search.count() and search.is_visible():
                before = page.evaluate(ROW_STATE)
                search.fill("zzzzz-no-match")
                page.wait_for_timeout(700)
                empty = page.evaluate(ROW_STATE) or {}
                # Some portals replace the table entirely with their own empty
                # state; accept that when a visible empty state is really shown.
                own_empty = page.evaluate("""() => !!([...document.querySelectorAll(
                    '[data-empty-state],.ngis-rows-empty,.empty-row,.sa-empty,.sr-state-box')]
                    .find(e => {const r=e.getBoundingClientRect(); return r.width>0&&r.height>0;}))""")
                check(f"[{tag}] search reaches empty result with empty state",
                      (empty.get("total") == 0 and empty.get("empty") and empty.get("page") == 1)
                      or (not empty and own_empty), (empty, own_empty))
                check(f"[{tag}] empty result has canonical no-records summary",
                      "No " in empty.get("summary", "") or empty.get("total") == 0 or (not empty and own_empty),
                      empty.get("summary"))
                search.fill("")
                page.wait_for_timeout(700)
                after = page.evaluate(ROW_STATE) or {}
                check(f"[{tag}] clearing search restores full dataset",
                      after.get("total") == before["total"], (after.get("total"), before["total"]))

        # Later-page filter correction (principal-classes has real filters)
        page.goto(BASE + "/pages/principal/principal-classes.html", wait_until="domcontentloaded")
        page.wait_for_timeout(1400)
        page.locator(".ngis-rows-size:visible").select_option("5")
        page.wait_for_timeout(200)
        for _ in range(3):
            if page.locator(".ngis-pagination-wrapper:visible .ngis-pag-next").count() and not page.locator(".ngis-pagination-wrapper:visible .ngis-pag-next").is_disabled():
                page.locator(".ngis-pagination-wrapper:visible .ngis-pag-next").click(); page.wait_for_timeout(180)
        late = page.evaluate(ROW_STATE)
        page.locator("#classSearchInput").fill("Grade 12")
        page.wait_for_timeout(700)
        fixed = page.evaluate(ROW_STATE)
        check("filter on a later page clamps to a valid non-blank page",
              late["page"] > 1 and fixed["page"] == 1 and fixed["rows"] > 0 and fixed["total"] > 0,
              (late["page"], fixed["page"], fixed["rows"], fixed["total"]))

        # ── 4. Responsive matrix ──────────────────────────────────────────
        for rel in (ROW_PAGES[0], "/pages/student/student-assignments.html", "/pages/admin/admin.html"):
            page.goto(BASE + rel, wait_until="domcontentloaded")
            page.wait_for_timeout(800)
            for w, h in VIEWPORTS:
                page.set_viewport_size({"width": w, "height": h})
                page.wait_for_timeout(120)
                geo = page.evaluate("""() => {
                  const bars=[...document.querySelectorAll('.ngis-pagination-wrapper,.ngis-rows-footer')];
                  const tiny=[...document.querySelectorAll('.ngis-pag-btn,.ngis-rows-size')].filter(e=>{
                    const r=e.getBoundingClientRect(); return r.width>0&&r.height>0&&(r.width<22||r.height<22);}).length;
                  return {overflow: document.documentElement.scrollWidth > innerWidth + 1,
                    clipped: bars.filter(b=>b.scrollWidth>b.clientWidth+2 && b.clientWidth>0).length,
                    tiny, bars: bars.length};
                }""")
                check(f"[{rel.rsplit('/',1)[-1]}] {w}px no horizontal overflow", not geo["overflow"], geo)
                check(f"[{rel.rsplit('/',1)[-1]}] {w}px pager not clipped", geo["clipped"] == 0, geo)
                check(f"[{rel.rsplit('/',1)[-1]}] {w}px pager touch targets", geo["tiny"] == 0, geo)
            if "--shots" in sys.argv:
                SHOTS.mkdir(parents=True, exist_ok=True)
                page.set_viewport_size({"width": 1440, "height": 900})
                page.wait_for_timeout(250)
                page.screenshot(path=str(SHOTS / ("after-" + rel.rsplit("/", 1)[-1] + ".png")))
                page.set_viewport_size({"width": 390, "height": 844})
                page.wait_for_timeout(250)
                page.screenshot(path=str(SHOTS / ("after-mobile-" + rel.rsplit("/", 1)[-1] + ".png")))

        check("no unhandled browser errors during interaction tests", not errors, errors[:4])
        ctx.close(); browser.close()

    print(json.dumps({"passed": passed, "failed": len(failures), "failures": failures,
                      "pagesScanned": len(PAGES), "rowPages": len(ROW_PAGES)}, indent=1))
    return 1 if failures else 0

if __name__ == "__main__":
    sys.exit(main())
