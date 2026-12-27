import os
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000/pages/student/student-grades.html"
PASSED = 0
FAILED = []


def check(name, cond, detail=""):
    global PASSED
    if cond:
        PASSED += 1
    else:
        FAILED.append(f"{name}: {detail}")
        print(f"  FAIL [{name}] {detail}")


with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-proxy-server"])
    ctx = b.new_context(viewport={"width": 1440, "height": 900})
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    # Intercept downloads so no disk writes / blob navigation
    pg.route("**/api/academic/transcripts/download/**", lambda r: r.fulfill(
        status=200, content_type="application/pdf", body=b"%PDF-1.4\nmock\n"))
    pg.goto(BASE, wait_until="domcontentloaded")
    pg.evaluate("() => document.fonts ? document.fonts.ready : Promise.resolve()")
    pg.wait_for_timeout(1100)

    check("initial.cards", pg.locator(".gr-report-card").count() == 3, pg.locator(".gr-report-card").count())
    check("initial.counts", pg.locator('#srTabsDesktop [data-category="all"] .gr-tab-count').inner_text() == "5")
    check("initial.monthly", pg.locator('#srTabsDesktop [data-category="monthly"] .gr-tab-count').inner_text() == "3")
    check("initial.semester", pg.locator('#srTabsDesktop [data-category="semester"] .gr-tab-count').inner_text() == "1")
    check("initial.annual", pg.locator('#srTabsDesktop [data-category="annual"] .gr-tab-count').inner_text() == "1")
    check("initial.pager", pg.locator("#srPageInfo").inner_text() == "Page 1 of 2")

    # Pagination
    pg.locator("#srNextPage").click()
    pg.wait_for_timeout(150)
    check("pager.next_cards", pg.locator(".gr-report-card").count() == 2, pg.locator(".gr-report-card").count())
    check("pager.prev_enabled", not pg.locator("#srPrevPage").is_disabled())
    check("pager.next_disabled", pg.locator("#srNextPage").is_disabled())
    pg.locator("#srPrevPage").click()
    pg.wait_for_timeout(150)
    check("pager.back_cards", pg.locator(".gr-report-card").count() == 3)

    # Category filter (desktop)
    pg.locator('#srTabsDesktop [data-category="monthly"]').click()
    pg.wait_for_timeout(150)
    check("filter.monthly_count", pg.locator("#srCountLabel").inner_text() == "Showing 3 of 5 records")
    check("filter.monthly_cards", pg.locator(".gr-report-card").count() == 3)
    check("filter.mobile_tab_sync", pg.locator('#srTabsMobile [data-category="monthly"]').get_attribute("aria-selected") == "true")
    pg.locator('#srTabsDesktop [data-category="all"]').click()
    pg.wait_for_timeout(150)

    # Search
    pg.locator("#srSearchInput").fill("February")
    pg.wait_for_timeout(300)
    check("search.card", pg.locator(".gr-report-card").count() == 1, pg.locator(".gr-report-card").count())
    check("search.mobile_sync", pg.locator("#srSearchInputM").input_value() == "February")
    pg.locator("#srSearchClear").click()
    pg.wait_for_timeout(250)
    check("search.cleared", pg.locator(".gr-report-card").count() == 3)

    # Year select
    opts = pg.locator("#srYearSelect option").all_text_contents()
    check("year.options", len(opts) >= 2, opts)
    year_val = pg.locator("#srYearSelect option").nth(1).get_attribute("value")
    pg.locator("#srYearSelect").select_option(year_val)
    pg.wait_for_timeout(200)
    check("year.mobile_sync", pg.locator("#srYearSelectM").input_value() == year_val)
    pg.locator("#srYearSelect").select_option("all")
    pg.wait_for_timeout(200)

    # Refresh
    pg.locator("#srSyncBtn").click()
    pg.wait_for_timeout(500)
    check("refresh.cards", pg.locator(".gr-report-card").count() == 3)

    # Open details on PDF card
    pg.locator(".gr-view-btn").first.click()
    pg.wait_for_timeout(900)
    check("viewer.open", not pg.locator("#srViewer").is_hidden())
    check("viewer.title", "Annual Academic Evaluation" in pg.locator("#srViewerTitle").inner_text())
    check("viewer.note", "Annual promotion" in pg.locator("#srDetNoteQuote").inner_text())
    check("viewer.avatar", pg.locator("#srDetNoteAvatar").inner_text() == "SJ")
    check("viewer.docmeta", "PDF" in pg.locator("#srDocMeta").inner_text())
    check("viewer.canvas", pg.locator("#srCanvasStage canvas, #srCanvasStage iframe").count() >= 1)
    check("viewer.dock_hidden", pg.evaluate("() => getComputedStyle(document.getElementById('ngisChipDock')).display") == "none")

    # Fullscreen modal
    pg.locator("#srFsTriggerDesktop").click()
    pg.wait_for_timeout(400)
    check("fs.open", not pg.locator("#srFullscreenModal").is_hidden())
    check("fs.reparented", pg.evaluate("() => document.getElementById('srCanvasStage').parentElement.id") == "srFullscreenStage")
    check("fs.toolbar", not pg.locator("#srViewerToolbar").is_hidden())
    pg.locator("#srZoomInBtn").click()
    pg.wait_for_timeout(150)
    check("fs.zoom", pg.locator("#srZoomReadout").inner_text() != "100%")
    pg.locator("#srFitWidthBtn").click()
    pg.wait_for_timeout(150)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    check("fs.closed", pg.locator("#srFullscreenModal").is_hidden())
    check("fs.restored", pg.evaluate("() => document.getElementById('srCanvasStage').parentElement.id") == "srPreviewFrame")

    # Download + print buttons exist and enabled
    check("viewer.download_enabled", not pg.locator("#srViewerDownload").is_disabled())
    check("viewer.print_enabled", not pg.locator("#srViewerPrint").is_disabled())

    pg.keyboard.press("Escape")
    pg.wait_for_timeout(400)
    check("viewer.closed", pg.locator("#srViewer").is_hidden())
    check("viewer.scroll_unlocked", "sr-viewer-active" not in pg.evaluate("() => document.body.className"))
    check("viewer.page_visible", pg.evaluate("() => getComputedStyle(document.getElementById('srPage')).visibility") == "visible")

    # Reopen after close (layout.js hidden-class conflict guard)
    pg.locator(".gr-view-btn").first.click()
    pg.wait_for_timeout(700)
    check("viewer.reopen", not pg.locator("#srViewer").is_hidden()
          and pg.evaluate("() => getComputedStyle(document.getElementById('srViewer')).display") != "none")
    pg.locator("#srViewerBack").click() if False else None
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(400)
    ctx.close()

    # Mobile flow
    mctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    mp = mctx.new_page()
    mp.on("pageerror", lambda e: errs.append(str(e)))
    mp.goto(BASE, wait_until="domcontentloaded")
    mp.wait_for_timeout(1100)
    check("mobile.cards", mp.locator(".gr-report-card").count() == 5)
    check("mobile.pager_hidden", mp.evaluate("() => getComputedStyle(document.getElementById('srPager')).display") == "none")
    mp.locator('#srTabsMobile [data-category="annual"]').click()
    mp.wait_for_timeout(150)
    check("mobile.filter", mp.locator(".gr-report-card").count() == 1)
    check("mobile.desktop_tab_sync", mp.locator('#srTabsDesktop [data-category="annual"]').get_attribute("aria-selected") == "true")
    mp.locator("#srSearchInputM").fill("March")
    mp.wait_for_timeout(250)
    mp.locator('#srTabsMobile [data-category="all"]').click()
    mp.wait_for_timeout(150)
    check("mobile.search", mp.locator(".gr-report-card").count() == 2)
    mp.locator("#srSearchInputM").fill("")
    mp.wait_for_timeout(250)
    mp.locator(".gr-view-btn").first.click()
    mp.wait_for_timeout(900)
    check("mobile.viewer.open", not mp.locator("#srViewer").is_hidden())
    check("mobile.appbar", mp.evaluate("() => getComputedStyle(document.querySelector('.gr-det-appbar')).display") == "flex")
    mp.locator("#srFsTriggerMobile").click()
    mp.wait_for_timeout(350)
    check("mobile.fs.open", not mp.locator("#srFullscreenModal").is_hidden())
    mp.locator("#srFsClose").click()
    mp.wait_for_timeout(250)
    check("mobile.fs.closed", mp.locator("#srFullscreenModal").is_hidden())
    mp.locator("#srViewerBack").click()
    mp.wait_for_timeout(400)
    check("mobile.viewer.back", mp.locator("#srViewer").is_hidden())
    check("mobile.no_errors", not errs, str(errs))
    mctx.close()
    b.close()

print(f"\nGrades ZIP interactions: {PASSED} passed, {len(FAILED)} failed")
if FAILED:
    raise SystemExit(1)
