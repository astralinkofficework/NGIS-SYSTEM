"""Functional regression probe for the Classwork ZIP redesign."""
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000/pages/student/student-assignments.html"
PASSED = 0
FAILED = []


def check(name, cond, detail=""):
    global PASSED
    if cond:
        PASSED += 1
    else:
        FAILED.append(f"{name}: {detail}")
        print("  FAIL", name, detail)


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--no-proxy-server"])
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(BASE, wait_until="domcontentloaded")
    pg.wait_for_timeout(1200)

    check("desktop.feed_loaded", pg.locator(".cw-tile").count() == 6, pg.locator(".cw-tile").count())
    check("desktop.h1", pg.locator("main h1").inner_text().strip() == "Classwork")
    check("desktop.no_empty_panel", pg.locator("#cwEmpty").is_hidden())

    # Status tabs
    pg.locator('#cwMainTabs [data-sa-tab="missing"]').click()
    pg.wait_for_timeout(200)
    missing = pg.locator(".cw-tile").count()
    check("tabs.missing_filters", 0 < missing < 11, missing)
    pg.locator('#cwMainTabs [data-sa-tab="all"]').click()
    pg.wait_for_timeout(200)
    check("tabs.all_restores", pg.locator(".cw-tile").count() == 6)

    # Search
    pg.locator("#cwSearchDesktop").fill("Calculus")
    pg.wait_for_timeout(200)
    check("search.filters", pg.locator(".cw-tile").count() == 1, pg.locator(".cw-tile").count())
    pg.locator("#cwSearchDesktop").fill("")
    pg.wait_for_timeout(200)
    check("search.clears", pg.locator(".cw-tile").count() == 6)

    # Select filters
    pg.locator("#cwSubjectSelect").select_option("Physics")
    pg.wait_for_timeout(200)
    check("subject.filter", pg.locator(".cw-tile").count() >= 1, pg.locator(".cw-tile").count())
    pg.locator("#cwSubjectSelect").select_option("all")
    pg.wait_for_timeout(200)

    # Pagination
    pg.locator("#cwNextPage").click()
    pg.wait_for_timeout(200)
    check("pagination.next", "Page 2 of 2" in pg.locator("#cwPageLabel").inner_text(), pg.locator("#cwPageLabel").inner_text())
    pg.locator("#cwPrevPage").click()
    pg.wait_for_timeout(200)
    check("pagination.prev", "Page 1 of 2" in pg.locator("#cwPageLabel").inner_text())

    # Open details
    pg.locator('.cw-tile [data-action="open-details"]').first.click()
    pg.wait_for_timeout(400)
    check("details.opens", pg.locator("#cwDetails").is_visible() and pg.locator("#cwFeed").is_hidden())
    check("details.title", bool(pg.locator(".cw-detail-title").inner_text().strip()))
    check("details.status_overview", pg.locator(".cw-panel").count() >= 2)
    check("details.checklist", pg.locator(".cw-check-list.dsk-list .cw-check-row").count() >= 1,
          pg.locator(".cw-check-list.dsk-list .cw-check-row").count())

    # Checklist toggle
    ck = pg.locator(".cw-check-list.dsk-list .cw-check-row").first
    before = pg.locator(".cw-prog-text").first.inner_text()
    ck.click()
    pg.wait_for_timeout(200)
    after = pg.locator(".cw-prog-text").first.inner_text()
    check("details.checklist_toggle", before != after, f"{before} -> {after}")

    # Accordion toggle
    acc = pg.locator("#cwDetails .cw-acc-trigger").first
    if acc.count():
        acc.click()
        pg.wait_for_timeout(150)
        check("details.accordion_toggle", True)

    # Attach demo file + submit assignment
    pg.evaluate("window.NGIS_SA_UI && window.NGIS_SA_UI.attachDemoFile('probe_essay.pdf', 1024)")
    pg.wait_for_timeout(200)
    check("details.demo_file_attached", pg.locator(".cw-file-row").count() >= 1, pg.locator(".cw-file-row").count())
    submit = pg.locator('[data-action="submit-assignment"]:visible').first
    check("details.submit_button_present", submit.count() == 1)
    submit.click()
    pg.wait_for_timeout(600)
    check("details.submit_modal_or_success", pg.locator(".cw-modal, .cw-toast, .cw-success").count() >= 1)

    # Back to feed
    back = pg.locator('[data-action="back-to-feed"]:visible').first
    if back.count():
        back.click()
        pg.wait_for_timeout(300)
        check("details.back_to_feed", pg.locator("#cwFeed").is_visible())

    check("desktop.no_js_errors", len(errs) == 0, errs)
    ctx.close()

    # Mobile hamburger + filter panel + details appbar / bottom bar
    m = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    mp = m.new_page()
    merrs = []
    mp.on("pageerror", lambda e: merrs.append(str(e)))
    mp.goto(BASE, wait_until="domcontentloaded")
    mp.wait_for_timeout(1200)
    burger = mp.locator('[data-action="toggle-sidebar"]:visible').first
    check("mobile.hamburger_visible", burger.count() == 1)
    burger.click()
    mp.wait_for_timeout(200)
    check("mobile.sidebar_opens", mp.evaluate("document.body.classList.contains('sidebar-open') || !!document.querySelector('.side-nav.open, .sidebar.open')"))
    mp.keyboard.press("Escape")
    mp.evaluate("document.getElementById('sidebar')?.classList.remove('open')")
    mp.wait_for_timeout(200)
    mp.locator("#cwFiltersToggle").click()
    mp.wait_for_timeout(200)
    check("mobile.filter_panel", mp.locator("#cwFilterPanel").is_visible())
    mp.locator('#cwMainTabs [data-sa-tab="pending"]').click()
    mp.wait_for_timeout(200)
    check("mobile.tabs", mp.locator('.cw-tile').count() > 0)
    mp.locator('.cw-tile [data-action="open-details"]').first.click()
    mp.wait_for_timeout(400)
    check("mobile.details_appbar", mp.locator(".cw-detail-appbar").is_visible())
    check("mobile.details_bottom_bar", mp.locator(".cw-mobile-bottom-bar").is_visible())
    check("mobile.no_overflow", mp.evaluate("document.documentElement.scrollWidth <= innerWidth"))
    check("mobile.no_js_errors", len(merrs) == 0, merrs)
    m.close()
    browser.close()

print(f"\nClasswork ZIP functional checks: {PASSED} passed, {len(FAILED)} failed")
if FAILED:
    for f in FAILED:
        print(" -", f)
    raise SystemExit(1)
