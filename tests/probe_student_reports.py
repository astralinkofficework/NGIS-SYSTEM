"""E2E regression probe: Student Academic Reports & Records redesign (v2.0).

Locks in the approved document-library architecture:
  - no banner / stats cards / permanent two-panel viewer
  - compact title + context, search + year filter, four-tab segmented control
  - grouped clickable document rows, on-demand desktop popup / mobile full-screen
  - real PDF.js + image rendering, essential controls, scroll lock + restore
  - 320 / 375 / 390 / 430 / 768 / 1024 / 1280 / 1440 / 1920 responsive sweep

Run with:  py -3.14 tests/probe_student_reports.py
"""
import asyncio
import os
import sys

from playwright.async_api import async_playwright

BASE = os.environ.get(
    "NGIS_TEST_BASE", "http://127.0.0.1:3000/pages/student/student-grades.html"
)
WIDTHS = [320, 375, 390, 430, 768, 1024, 1280, 1440, 1920]
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS" if ok else "FAIL") + f" - {name}" + (f" | {detail}" if detail else ""))


def two_page_pdf():
    """Minimal valid 2-page PDF used only to exercise page navigation."""
    streams = [
        b"BT /F1 18 Tf 72 700 Td (Page One) Tj ET",
        b"BT /F1 18 Tf 72 700 Td (Page Two) Tj ET",
    ]
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R 4 0 R] /Count 2 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 5 0 R >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 6 0 R >>",
        b"<< /Length " + str(len(streams[0])).encode() + b" >>\nstream\n" + streams[0] + b"\nendstream",
        b"<< /Length " + str(len(streams[1])).encode() + b" >>\nstream\n" + streams[1] + b"\nendstream",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for i, obj in enumerate(objs, start=1):
        offsets.append(len(out))
        out += str(i).encode() + b" 0 obj\n" + obj + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 " + str(len(objs) + 1).encode() + b"\n"
    out += b"0000000000 65535 f \n"
    for off in offsets[1:]:
        out += f"{off:010d} 00000 n \n".encode()
    out += b"trailer\n<< /Size " + str(len(objs) + 1).encode() + b" /Root 1 0 R >>\n"
    out += b"startxref\n" + str(xref).encode() + b"\n%%EOF\n"
    return bytes(out)


async def open_page(browser, width=1440, height=900):
    page = await browser.new_page(viewport={"width": width, "height": height})
    errors = []
    page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    page.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
    await page.goto(BASE, wait_until="networkidle")
    await page.wait_for_selector(".sr-doc-row", timeout=15000)
    return page, errors


async def sweep(browser):
    print("\n── Responsive sweep (9 widths) ──")
    for width in WIDTHS:
        page, errors = await open_page(browser, width, 900 if width >= 768 else 844)
        info = await page.evaluate("""() => {
          const de = document.documentElement;
          const tabs = [...document.querySelectorAll('#srTabs [role=tab]')];
          const rows = [...document.querySelectorAll('.sr-doc-row')];
          const tabData = tabs.map(t => {
            const r = t.getBoundingClientRect();
            return {x: r.x, right: r.right, w: r.width,
                    visible: getComputedStyle(t).display !== 'none' &&
                             getComputedStyle(t).visibility !== 'hidden',
                    clipped: t.scrollWidth > t.clientWidth + 1};
          });
          return {
            overflow: de.scrollWidth - de.clientWidth,
            tabData, rows: rows.length,
            rowWidths: rows.map(r => r.getBoundingClientRect().width),
            titleSize: parseFloat(getComputedStyle(document.querySelector('.sr-page-title')).fontSize),
            docTitleSize: parseFloat(getComputedStyle(document.querySelector('.sr-doc-title')).fontSize),
            title: document.querySelector('.sr-page-title').textContent.trim(),
            hasSegmentedSlider: !!document.querySelector('#srTabs .ngis-seg-indicator'),
            viewerHidden: document.getElementById('srViewer').hidden,
            countAll: document.getElementById('countAll').textContent,
            countMonthly: document.getElementById('countMonthly').textContent,
            countSemester: document.getElementById('countSemester').textContent,
            countAnnual: document.getElementById('countAnnual').textContent
          };
        }""")
        expected_title = 23 if width <= 767 else (27 if width < 1024 else 29)
        expected_doc = 15 if width <= 767 else 15.5
        overlaps = any(
            info["tabData"][i]["right"] > info["tabData"][i + 1]["x"] + 1
            for i in range(len(info["tabData"]) - 1)
        )
        check(f"w{width}: no horizontal overflow", info["overflow"] <= 0, f"delta={info['overflow']}")
        check(f"w{width}: all 4 tabs visible", all(t["visible"] and t["w"] > 0 for t in info["tabData"]))
        check(f"w{width}: tabs not clipped/overlapping",
              not overlaps and not any(t["clipped"] for t in info["tabData"]))
        check(f"w{width}: 5 rows rendered", info["rows"] == 5, f"rows={info['rows']}")
        check(f"w{width}: rows fit container", all(w > 0 for w in info["rowWidths"]))
        check(f"w{width}: title {expected_title}px", info["titleSize"] == expected_title,
              f"got={info['titleSize']}")
        check(f"w{width}: doc title {expected_doc}px", info["docTitleSize"] == expected_doc,
              f"got={info['docTitleSize']}")
        check(f"w{width}: counts 5/3/1/1",
              [info["countAll"], info["countMonthly"], info["countSemester"], info["countAnnual"]]
              == ["5", "3", "1", "1"])
        check(f"w{width}: no viewer on load", info["viewerHidden"])
        check(f"w{width}: segmented slider mounted", info["hasSegmentedSlider"])
        check(f"w{width}: no console errors", not errors, "; ".join(errors[:2]))
        await page.close()


async def filtering(browser):
    print("\n── Filtering, search & counts ──")
    page, errors = await open_page(browser, 1440, 900)

    async def state():
        return await page.evaluate("""() => ({
          rows: document.querySelectorAll('.sr-doc-row').length,
          counts: ['countAll','countMonthly','countSemester','countAnnual']
                    .map(id => document.getElementById(id).textContent),
          groups: document.querySelectorAll('.sr-group-heading').length,
          empty: !!document.querySelector('[data-empty-state=reports]')
        })""")

    for label, tab, rows, counts in [
        ("All", "#srTabAll", 5, ["5", "3", "1", "1"]),
        ("Monthly", "#srTabMonthly", 3, ["5", "3", "1", "1"]),
        ("Semester", "#srTabSemester", 1, ["5", "3", "1", "1"]),
        ("Annual", "#srTabAnnual", 1, ["5", "3", "1", "1"]),
    ]:
        await page.click(tab)
        await page.wait_for_timeout(120)
        s = await state()
        check(f"tab {label}: {rows} rows", s["rows"] == rows, f"got={s['rows']}")
        check(f"tab {label}: counts unchanged", s["counts"] == counts, str(s["counts"]))

    await page.click("#srTabAll")
    await page.fill("#srSearchInput", "March")
    await page.wait_for_timeout(350)
    s = await state()
    check("search 'March': 2 rows", s["rows"] == 2, f"got={s['rows']}")
    check("search 'March': counts recalculated", s["counts"] == ["2", "2", "0", "0"], str(s["counts"]))

    await page.click("#srTabMonthly")
    await page.wait_for_timeout(120)
    s = await state()
    check("search + Monthly tab: 2 rows", s["rows"] == 2, f"got={s['rows']}")

    await page.select_option("#srYearSelect", "2025–2026")
    await page.wait_for_timeout(120)
    s = await state()
    check("search + year + tab: 2 rows", s["rows"] == 2, f"got={s['rows']}")

    await page.fill("#srSearchInput", "nonexistent-report")
    await page.wait_for_timeout(350)
    s = await state()
    check("empty state shown", s["empty"] and s["rows"] == 0)
    check("empty state: counts zero", s["counts"] == ["0", "0", "0", "0"], str(s["counts"]))

    await page.click("#srSearchClear")
    await page.wait_for_timeout(250)
    s = await state()
    check("clear search restores rows", s["rows"] == 3, f"got={s['rows']}")  # Monthly + year
    check("grouped by academic year", s["groups"] == 1, f"groups={s['groups']}")
    check("filtering: no console errors", not errors, "; ".join(errors[:2]))
    await page.close()


async def viewer_desktop(browser):
    print("\n── Desktop viewer ──")
    page, errors = await open_page(browser, 1440, 620)

    # Scroll down first so restore can be verified.
    await page.evaluate("window.scrollTo(0, 180)")
    await page.wait_for_timeout(100)
    y_before = await page.evaluate("window.scrollY")
    dock_baseline = await page.evaluate(
        "getComputedStyle(document.getElementById('ngisChipDock')).display")

    # PNG document
    await page.click('[data-record-id="tr_eng_mar_0142"]')
    await page.wait_for_selector("#srReportImage", timeout=15000)
    await page.wait_for_timeout(300)
    info = await page.evaluate("""() => {
      const v = document.getElementById('srViewer');
      const r = v.getBoundingClientRect();
      const img = document.getElementById('srReportImage');
      return {
        visible: getComputedStyle(v).visibility === 'visible' && !v.hidden,
        title: document.getElementById('srViewerTitle').textContent,
        naturalWidth: img.naturalWidth,
        cssWidth: parseFloat(img.style.width),
        bodyLocked: document.body.classList.contains('sr-viewer-active'),
        dockHidden: getComputedStyle(document.getElementById('ngisChipDock')).display === 'none',
        backDisplay: getComputedStyle(document.getElementById('srViewerBack')).display,
        titleSize: parseFloat(getComputedStyle(document.getElementById('srViewerTitle')).fontSize),
        w: Math.round(r.width), h: Math.round(r.height),
        toolbarHidden: document.getElementById('srViewerToolbar').hidden
      };
    }""")
    check("PNG viewer opens", info["visible"])
    check("PNG viewer: correct title", "March 2026 Monthly" in info["title"], info["title"])
    check("PNG viewer: real image rendered", info["naturalWidth"] > 500, f"w={info['naturalWidth']}")
    check("PNG viewer: fit-to-width applied", info["cssWidth"] > 100, f"css={info['cssWidth']}")
    check("PNG viewer: popup <=1000px", info["w"] <= 1000, f"w={info['w']}")
    check("PNG viewer: height <=90dvh", info["h"] <= 0.9 * 620 + 2, f"h={info['h']}")
    check("PNG viewer: background locked", info["bodyLocked"])
    check("PNG viewer: bottom dock suppressed", info["dockHidden"] or dock_baseline == "none")
    check("desktop Back button hidden", info["backDisplay"] == "none", info["backDisplay"])
    check("desktop viewer title 16.5px", info["titleSize"] == 16.5, f"got={info['titleSize']}")
    check("PNG viewer: toolbar visible", not info["toolbarHidden"])

    await page.click("#srZoomInBtn")
    await page.wait_for_timeout(120)
    zoomed = await page.evaluate("parseFloat(document.getElementById('srZoomReadout').textContent)")
    await page.click("#srFitWidthBtn")
    await page.wait_for_timeout(120)
    fitted = await page.evaluate("parseFloat(document.getElementById('srZoomReadout').textContent)")
    check("zoom in changes scale", zoomed > 0, f"zoom={zoomed}")
    check("fit width restores scale", fitted != zoomed, f"fit={fitted}")

    await page.click("#srViewerClose")
    await page.wait_for_timeout(400)
    restored = await page.evaluate("""() => ({
      hidden: document.getElementById('srViewer').hidden,
      locked: document.body.classList.contains('sr-viewer-active'),
      dock: getComputedStyle(document.getElementById('ngisChipDock')).display,
      y: window.scrollY
    })""")
    check("close hides viewer", restored["hidden"])
    check("close unlocks scroll", not restored["locked"])
    check("close restores bottom dock baseline", restored["dock"] == dock_baseline,
          f"baseline={dock_baseline} after={restored['dock']}")
    check("close restores scroll position", abs(restored["y"] - y_before) <= 2,
          f"before={y_before} after={restored['y']}")

    # PDF document (reopen after close — regression for stale `hidden` class).
    await page.click('[data-record-id="tr_eng_ann_0142"]')
    await page.wait_for_selector("#srPdfCanvas", timeout=20000)
    await page.wait_for_timeout(400)
    pdf = await page.evaluate("""() => {
      const c = document.getElementById('srPdfCanvas');
      return {
        visible: !document.getElementById('srViewer').hidden &&
                 getComputedStyle(document.getElementById('srViewer')).visibility === 'visible',
        cls: document.getElementById('srViewer').className,
        title: document.getElementById('srViewerTitle').textContent,
        canvasW: c.width, cssW: parseFloat(c.style.width),
        pageIndicator: document.getElementById('srPageIndicator').textContent,
        pageControlsHidden: document.getElementById('srPdfPageControls').hidden,
        toolbarHidden: document.getElementById('srViewerToolbar').hidden
      };
    }""")
    check("PDF viewer reopens after close", pdf["visible"], f"class={pdf['cls']}")
    check("PDF viewer: correct title", "Annual Academic" in pdf["title"], pdf["title"])
    check("PDF.js canvas rendered", pdf["canvasW"] > 300 and pdf["cssW"] > 300,
          f"canvas={pdf['canvasW']} css={pdf['cssW']}")
    check("single-page: page nav hidden", pdf["pageControlsHidden"])
    check("single-page: indicator correct", pdf["pageIndicator"] == "Page 1 / 1",
          pdf["pageIndicator"])
    check("PDF: toolbar visible", not pdf["toolbarHidden"])

    async with page.expect_download(timeout=15000) as dl_info:
        await page.click("#srViewerDownload")
    dl = await dl_info.value
    check("download returns correct file",
          dl.suggested_filename == "English_Annual_Academic_Report_2025_2026.pdf",
          dl.suggested_filename)

    await page.keyboard.press("Escape")
    await page.wait_for_timeout(400)
    check("Escape closes viewer", await page.evaluate("document.getElementById('srViewer').hidden"))
    check("desktop viewer: no console errors", not errors, "; ".join(errors[:2]))
    await page.close()


async def multipage_fixture(browser):
    print("\n── Multi-page PDF navigation (fixture) ──")
    page, errors = await open_page(browser, 1440, 900)
    pdf_bytes = two_page_pdf()

    async def fixture(route):
        await route.fulfill(status=200, body=pdf_bytes,
                            headers={"Content-Type": "application/pdf"})

    await page.route("**/api/academic/transcripts/view/tr_eng_feb_0142", fixture)
    await page.click('[data-record-id="tr_eng_feb_0142"]')
    await page.wait_for_selector("#srPdfCanvas", timeout=20000)
    await page.wait_for_timeout(500)
    before = await page.evaluate("""() => ({
      indicator: document.getElementById('srPageIndicator').textContent,
      controlsHidden: document.getElementById('srPdfPageControls').hidden,
      prevDisabled: document.getElementById('srPrevPageBtn').disabled,
      nextDisabled: document.getElementById('srNextPageBtn').disabled
    })""")
    check("2-page PDF: controls visible", not before["controlsHidden"])
    check("2-page PDF: indicator 1 / 2", before["indicator"] == "Page 1 / 2", before["indicator"])
    check("2-page PDF: prev disabled on first page", before["prevDisabled"])
    check("2-page PDF: next enabled on first page", not before["nextDisabled"])

    await page.click("#srNextPageBtn")
    await page.wait_for_timeout(450)
    after = await page.evaluate("""() => ({
      indicator: document.getElementById('srPageIndicator').textContent,
      prevDisabled: document.getElementById('srPrevPageBtn').disabled,
      nextDisabled: document.getElementById('srNextPageBtn').disabled,
      canvas: document.getElementById('srPdfCanvas').width
    })""")
    check("next page advances indicator", after["indicator"] == "Page 2 / 2", after["indicator"])
    check("next page: prev enabled", not after["prevDisabled"])
    check("next page: next disabled", after["nextDisabled"])
    check("next page: canvas re-rendered", after["canvas"] > 300, f"w={after['canvas']}")
    check("multipage: no console errors", not errors, "; ".join(errors[:2]))
    await page.close()


async def viewer_mobile(browser):
    print("\n── Mobile full-screen viewer ──")
    page, errors = await open_page(browser, 390, 844)
    await page.evaluate("window.scrollTo(0, 200)")
    await page.wait_for_timeout(100)
    y_before = await page.evaluate("window.scrollY")

    await page.click('[data-record-id="tr_zh_mar_0142"]')
    await page.wait_for_selector("#srReportImage", timeout=15000)
    await page.wait_for_timeout(350)
    info = await page.evaluate("""() => {
      const v = document.getElementById('srViewer');
      const r = v.getBoundingClientRect();
      return {
        x: Math.round(r.x), y: Math.round(r.y),
        w: Math.round(r.width), h: Math.round(r.height),
        viewportW: window.innerWidth, viewportH: window.innerHeight,
        visible: !v.hidden && getComputedStyle(v).visibility === 'visible',
        backDisplay: getComputedStyle(document.getElementById('srViewerBack')).display,
        title: document.getElementById('srViewerTitle').textContent,
        titleSize: parseFloat(getComputedStyle(document.getElementById('srViewerTitle')).fontSize),
        headHeight: Math.round(document.querySelector('.sr-viewer-head').getBoundingClientRect().height),
        downloadDisplay: getComputedStyle(document.getElementById('srViewerDownload')).display,
        printDisplay: getComputedStyle(document.getElementById('srViewerPrint')).display,
        naturalWidth: document.getElementById('srReportImage').naturalWidth,
        locked: document.body.classList.contains('sr-viewer-active'),
        dockHidden: getComputedStyle(document.getElementById('ngisChipDock')).display === 'none'
      };
    }""")
    check("mobile viewer full-screen", info["visible"] and info["x"] == 0 and info["y"] == 0
          and info["w"] == info["viewportW"],
          f"rect={info['x']},{info['y']},{info['w']}x{info['h']} vs {info['viewportW']}x{info['viewportH']}")
    check("mobile viewer: Back visible", info["backDisplay"] != "none", info["backDisplay"])
    check("mobile viewer: correct document", "Chinese Language" in info["title"], info["title"])
    check("mobile viewer title 14.5px", info["titleSize"] == 14.5, f"got={info['titleSize']}")
    check("mobile viewer header compact", info["headHeight"] <= 105, f"h={info['headHeight']}")
    check("mobile viewer: Download visible", info["downloadDisplay"] != "none", info["downloadDisplay"])
    check("mobile viewer: Print hidden", info["printDisplay"] == "none", info["printDisplay"])
    check("mobile viewer: real image", info["naturalWidth"] > 500, f"w={info['naturalWidth']}")
    check("mobile viewer: scroll locked", info["locked"])
    check("mobile viewer: bottom nav hidden", info["dockHidden"])

    await page.click("#srViewerBack")
    await page.wait_for_timeout(400)
    done = await page.evaluate("""() => ({
      hidden: document.getElementById('srViewer').hidden,
      locked: document.body.classList.contains('sr-viewer-active'),
      dock: getComputedStyle(document.getElementById('ngisChipDock')).display,
      y: window.scrollY
    })""")
    check("mobile Back closes viewer", done["hidden"])
    check("mobile close unlocks scroll", not done["locked"])
    check("mobile close restores bottom nav", done["dock"] != "none", done["dock"])
    check("mobile close restores list position", abs(done["y"] - y_before) <= 2,
          f"before={y_before} after={done['y']}")
    check("mobile viewer: no console errors", not errors, "; ".join(errors[:2]))
    await page.close()


async def source_guard():
    print("\n── Source guard (old clutter must stay gone) ──")
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    html = open(os.path.join(root, "pages/student/student-grades.html"),
                encoding="utf-8").read()
    css = open(os.path.join(root, "pages/student/css/student-reports.css"),
               encoding="utf-8").read()
    js = open(os.path.join(root, "pages/student/js/student-reports.js"),
              encoding="utf-8").read()
    check("hero body disabled", "showHeroBody: false" in html)
    check("no decorative academic info cards", "sr-info-card" not in html and "academic-info" not in html)
    check("no duplicate library heading", html.count("Academic Records Library") == 0)
    check("single document list container", html.count('id="srRecordsList"') == 1)
    check("viewer outside <main>", html.index("</main>") < html.index('id="srViewer"'))
    check("no page-local font-family", "font-family:" not in css)
    check("only 400/500 weights", "font-weight: 600" not in css and "font-weight: 700" not in css)
    check("full-screen mobile viewer rule", "height: 100dvh" in css)
    check("scroll lock owner present", "NGIS_SCROLL_LOCK.acquire" in js)
    check("scroll restore present", "window.scrollTo(0, state.savedScrollY)" in js)


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        try:
            await source_guard()
            await sweep(browser)
            await filtering(browser)
            await viewer_desktop(browser)
            await multipage_fixture(browser)
            await viewer_mobile(browser)
        finally:
            await browser.close()

    failed = [r for r in results if not r[1]]
    print(f"\n{'=' * 60}\n{len(results) - len(failed)}/{len(results)} checks passed")
    if failed:
        print("FAILURES:")
        for name, _, detail in failed:
            print(f"  - {name} | {detail}")
        sys.exit(1)
    print("Student Academic Reports probe: ALL CHECKS PASSED")


if __name__ == "__main__":
    asyncio.run(main())
