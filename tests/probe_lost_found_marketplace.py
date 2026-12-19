"""Regression probe for the Lost & Found compact marketplace redesign.

Covers both Student and Teacher portals at the ten required widths, source
guards for retired hero/duplicate-button markup, filtering, stable record IDs,
image fallbacks, desktop report/detail modals, and mobile native sheets.
"""
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
BASE = "http://127.0.0.1:3000"
WIDTHS = [320, 360, 375, 390, 430, 768, 1024, 1280, 1440, 1920]
PAGES = [
    ("teacher", "/pages/teacher/teacher-lost-found.html"),
    ("student", "/pages/student/student-lost-found.html"),
]

failures = []
count = 0


def check(name, condition, detail=""):
    global count
    count += 1
    if not condition:
        failures.append(f"{name}: {detail}")


def source_guards():
    view = (ROOT / "assets/js/lost-found-view.js").read_text(encoding="utf-8")
    css = (ROOT / "pages/student/css/student-lost-found.css").read_text(encoding="utf-8")
    js = (ROOT / "pages/student/js/student-lost-found.js").read_text(encoding="utf-8")
    for token in ("lf-hero-banner", "lf-hero-collage", "Lost something? Found something?",
                  "id=\"lfReportLostBtn\"", "id=\"lfOpenUploadBtn\"", "data-lf-report=\"lost\"",
                  "data-lf-report=\"found\""):
        check(f"source guard: view excludes {token}", token not in view)
    check("source guard: no hero CSS", ".lf-hero-" not in css)
    check("source guard: no eye placeholder", "iconHtml('view'" not in js)
    check("source guard: local photo cache resolver", "photo-" in js and "assets/images/lostfound" in js)
    check("source guard: shared data lifecycle", "registerLoader" in js and "NGIS_DATA" in js)
    check("source guard: native report sheet", "NGIS_SHEET" in js and "NGIS_MENU" in js)


def page_metrics(page):
    return page.evaluate("""() => {
      const cards = [...document.querySelectorAll('.lf-card:not(.is-skeleton)')];
      const ids = cards.map(c => c.getAttribute('data-item-id'));
      const imgs = [...document.querySelectorAll('.lf-card-media img')];
      const placeholders = [...document.querySelectorAll('.lf-photo-placeholder')];
      const strip = document.querySelector('#lfCategoryStrip');
      const filterBtn = document.querySelector('#lfFilterBtn');
      const fresh = document.querySelector('.ngis-ptr-freshness');
      const grid = document.querySelector('#lfGridContainer');
      return {
        h1: document.querySelectorAll('h1').length,
        title: document.querySelector('h1')?.textContent.trim() || '',
        hero: document.querySelectorAll('.lf-hero-banner').length,
        reportButtons: document.querySelectorAll('#lfReportBtn, [data-lf-report]').length,
        cards: cards.length,
        uniqueIds: new Set(ids).size,
        statusTags: document.querySelectorAll('.lf-card-media .lf-status-tag').length,
        imgs: imgs.length,
        imgsLoaded: imgs.filter(i => i.complete && i.naturalWidth > 0).length,
        placeholders: placeholders.length,
        eyeIcons: placeholders.filter(p => p.querySelector('[data-ngis-icon="view"]')).length,
        pageOverflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
        stripOverflow: strip ? strip.scrollWidth - strip.clientWidth : 0,
        filterDisplay: filterBtn ? getComputedStyle(filterBtn).display : 'missing',
        freshnessDisplay: fresh ? getComputedStyle(fresh).display : 'missing',
        gridCols: grid ? getComputedStyle(grid).gridTemplateColumns.split(' ').length : 0,
        countText: document.querySelector('#lfResultCount')?.textContent.trim() || ''
      };
    }""")


def api_items(page):
    return page.evaluate("""async () => {
      const token = localStorage.getItem('ngis_token') || '';
      const res = await fetch('/api/lost-found', { headers: { Authorization: 'Bearer ' + token } });
      const json = await res.json();
      return json.data || [];
    }""")


def desktop_interactions(page, role):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(BASE + PAGES[0][1] if role == "teacher" else BASE + PAGES[1][1], wait_until="networkidle")
    page.wait_for_selector(".lf-card")

    page.click("#lfReportBtn")
    page.wait_for_selector(".ngis-menu")
    menu_text = page.locator(".ngis-menu-item").all_text_contents()
    check(f"{role} desktop report menu options", len(menu_text) == 2 and
          "Report Lost Item" in " ".join(menu_text) and "Report Found Item" in " ".join(menu_text), menu_text)
    page.locator(".ngis-menu-item", has_text="Report Lost Item").click()
    page.wait_for_selector("#lfUploadModal.is-open")
    check(f"{role} desktop report form status", page.input_value("#lfUpType") == "lost")
    check(f"{role} desktop report form single close", page.locator("#lfUploadModal .lf-dialog-close-x").count() == 1)
    page.click("#lfUploadModal [data-lf-action='submit']")
    check(f"{role} desktop report validation", page.locator("[data-lf-field='error']").is_visible())
    page.click("#lfUploadCloseX")
    page.wait_for_timeout(250)

    items = api_items(page)
    page.click(".lf-card")
    page.wait_for_selector("#detailModal.is-open")
    check(f"{role} desktop detail single close", page.locator("#detailModal .lf-dialog-close-x").count() == 1)
    check(f"{role} desktop detail shows reference", "reference" in page.inner_text("#lfDialogFacts").lower())
    page.click("#lfDialogCloseX")
    page.wait_for_timeout(250)
    check(f"{role} desktop detail scroll restored", page.evaluate("document.body.style.overflow || ''") == "")

    expected_lost = sum(1 for i in items if i.get("type") == "lost")
    page.click(".lf-tabs [data-type='lost']")
    page.wait_for_timeout(150)
    check(f"{role} lost tab count", page.inner_text("#lfResultCount").strip() == f"{expected_lost} items",
          page.inner_text("#lfResultCount"))

    page.click(".lf-tabs [data-type='all']")
    expected_electronics = sum(1 for i in items if i.get("category") == "electronics")
    page.click(".lf-cat-chip[data-cat='electronics']")
    page.wait_for_timeout(150)
    check(f"{role} category count", page.inner_text("#lfResultCount").strip() == f"{expected_electronics} items",
          page.inner_text("#lfResultCount"))

    page.click(".lf-cat-chip[data-cat='all']")
    page.fill("#lfSearchInput", "calculator")
    page.wait_for_timeout(150)
    calc_expected = sum(1 for i in items if "calculator" in " ".join([
        i.get("title", ""), i.get("description", ""), i.get("location", ""), i.get("refId", "")
    ]).lower())
    check(f"{role} search count", page.inner_text("#lfResultCount").strip() ==
          f"{calc_expected} item" + ("" if calc_expected == 1 else "s"), page.inner_text("#lfResultCount"))
    page.click("#lfClearSearchBtn")
    page.wait_for_timeout(150)

    if len(items) > 12:
        first_before = page.get_attribute(".lf-card", "data-item-id")
        page.click(".lf-page-btn[data-page='2']")
        page.wait_for_timeout(200)
        first_after = page.get_attribute(".lf-card", "data-item-id")
        check(f"{role} pagination advances", first_before != first_after)
    check(f"{role} desktop no page errors", not errors, errors[:4])


def mobile_interactions(page, role):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(BASE + PAGES[0][1] if role == "teacher" else BASE + PAGES[1][1], wait_until="networkidle")
    page.wait_for_selector(".lf-card")

    page.click("#lfReportBtn")
    page.wait_for_selector(".ngis-sheet-backdrop")
    rows = page.locator("[data-lf-report-value]").all_text_contents()
    check(f"{role} mobile report sheet options", len(rows) == 2 and
          "Report Lost Item" in " ".join(rows) and "Report Found Item" in " ".join(rows), rows)
    page.locator("[data-lf-report-value='found']").click()
    page.wait_for_timeout(350)
    check(f"{role} mobile report fullscreen", page.locator(".ngis-sheet-backdrop--fullscreen").count() == 1)
    check(f"{role} mobile report status", page.input_value("[data-lf-field='type']") == "found")
    check(f"{role} mobile report floating submit", page.locator(".lf-upload-fullview [data-lf-action='submit']").count() == 1)
    page.click(".lf-upload-fullview .ngis-sheet-back")
    page.wait_for_timeout(350)

    page.click("#lfFilterBtn")
    page.wait_for_selector(".ngis-sheet-panel--filter")
    check(f"{role} mobile filter sheet groups", page.locator(".ngis-sheet-group-label").count() == 2)
    page.locator(".ngis-sheet-option", has_text="Sensok").click()
    page.click(".ngis-sheet-apply-btn")
    page.wait_for_timeout(350)

    page.click(".lf-card")
    page.wait_for_selector(".lf-fullview")
    check(f"{role} mobile detail back", page.locator(".lf-fullview .ngis-sheet-back").is_visible())
    check(f"{role} mobile detail no duplicate close", not page.locator(".lf-fullview .ngis-sheet-close").is_visible())
    check(f"{role} mobile detail has content", page.locator(".lf-fullview .lf-detail-title").count() == 1)
    check(f"{role} mobile detail no nested overflow", page.evaluate(
        "document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 1)
    page.click(".lf-fullview .ngis-sheet-back")
    page.wait_for_timeout(350)
    check(f"{role} mobile no page errors", not errors, errors[:4])


def main():
    source_guards()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for role, path in PAGES:
            for width in WIDTHS:
                page = browser.new_page(viewport={"width": width, "height": 900})
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
                page.goto(BASE + path, wait_until="networkidle", timeout=30000)
                page.wait_for_selector(".lf-card", timeout=15000)
                page.wait_for_timeout(450)
                image = page.locator(".lf-card-media img").first
                if image.count():
                    image.scroll_into_view_if_needed()
                    page.wait_for_timeout(250)
                m = page_metrics(page)
                label = f"{role} {width}px"
                check(f"{label} single h1", m["h1"] == 1 and m["title"] == "Lost & Found", m)
                check(f"{label} no hero", m["hero"] == 0)
                check(f"{label} single report button", m["reportButtons"] == 1, m["reportButtons"])
                check(f"{label} cards rendered", m["cards"] >= 1 and m["cards"] == m["uniqueIds"], m)
                check(f"{label} status tags", m["statusTags"] == m["cards"])
                check(f"{label} no page overflow", m["pageOverflow"] <= 1, m["pageOverflow"])
                check(f"{label} loaded images", m["imgsLoaded"] == m["imgs"], m)
                check(f"{label} no eye placeholder", m["eyeIcons"] == 0)
                check(f"{label} grid columns", 1 <= m["gridCols"] <= 5, m["gridCols"])
                expected_filter = "none" if width > 900 else "flex"
                check(f"{label} filter button visibility", m["filterDisplay"] == expected_filter, m["filterDisplay"])
                check(f"{label} freshness hidden", m["freshnessDisplay"] == "none", m["freshnessDisplay"])
                check(f"{label} no runtime errors", not errors, errors[:4])
                page.close()

        desktop_interactions(browser.new_page(viewport={"width": 1440, "height": 900}), "teacher")
        desktop_interactions(browser.new_page(viewport={"width": 1440, "height": 900}), "student")
        mobile_interactions(browser.new_page(viewport={"width": 375, "height": 812}), "teacher")
        mobile_interactions(browser.new_page(viewport={"width": 375, "height": 812}), "student")
        browser.close()

    print(f"Lost & Found marketplace probe: {count - len(failures)}/{count} checks passed")
    for f in failures:
        print("FAIL", f)
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
