import asyncio
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:3000/pages/student/student-grades.html"

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1440, "height": 900})
        errors = []
        requests = []
        page.on("pageerror", lambda e: errors.append("PAGEERROR: " + str(e)))
        page.on("console", lambda m: errors.append("CONSOLE: " + m.text) if m.type == "error" else None)
        page.on("response", lambda r: requests.append((r.status, r.url)) if ("transcript" in r.url or "pdf" in r.url.lower()) else None)
        await page.goto(BASE, wait_until="networkidle")
        await page.wait_for_timeout(800)

        # Click a PNG row (March monthly)
        await page.click('[data-record-id="tr_eng_mar_0142"]')
        await page.wait_for_timeout(1200)
        print("=== PNG viewer ===")
        print("visible:", await page.locator("#srViewer").is_visible())
        print("title:", await page.locator("#srViewerTitle").text_content())
        print("meta:", await page.locator("#srViewerMeta").text_content())
        print("img:", await page.locator("#srReportImage").count(), "naturalWidth:", await page.evaluate("() => {let i=document.getElementById('srReportImage');return i?i.naturalWidth:0}"))
        print("toolbar hidden:", await page.locator("#srViewerToolbar").get_attribute("hidden"))
        print("body locked:", await page.evaluate("() => document.body.classList.contains('sr-viewer-active')"))
        await page.screenshot(path="scratch/grades-redesign/viewer-png.png")

        # Zoom in
        await page.click("#srZoomInBtn")
        await page.wait_for_timeout(200)
        print("zoom after +:", await page.locator("#srZoomReadout").text_content())
        await page.click("#srFitWidthBtn")
        await page.wait_for_timeout(200)
        print("zoom after fit:", await page.locator("#srZoomReadout").text_content())

        # Close
        await page.click("#srViewerClose")
        await page.wait_for_timeout(500)
        print("closed:", await page.locator("#srViewer").is_hidden())

        # Click a PDF row (annual)
        await page.click('[data-record-id="tr_eng_ann_0142"]')
        await page.wait_for_timeout(1800)
        print("=== PDF viewer ===")
        print("visible:", await page.locator("#srViewer").is_visible())
        print("title:", await page.locator("#srViewerTitle").text_content())
        print("canvas:", await page.locator("#srPdfCanvas").count())
        print("canvas size:", await page.evaluate("() => {let c=document.getElementById('srPdfCanvas');return c?[c.width,c.height,c.style.width,c.style.height]:null}"))
        print("page indicator:", await page.locator("#srPageIndicator").text_content())
        print("page controls hidden:", await page.locator("#srPdfPageControls").get_attribute("hidden"))
        print("toolbar hidden:", await page.locator("#srViewerToolbar").get_attribute("hidden"))
        await page.screenshot(path="scratch/grades-redesign/viewer-pdf.png")

        # Test download via button (intercept download)
        async with page.expect_download() as dl_info:
            await page.click("#srViewerDownload")
        dl = await dl_info.value
        print("download filename:", dl.suggested_filename)

        # Close via Escape
        await page.keyboard.press("Escape")
        await page.wait_for_timeout(500)
        print("escape closed:", await page.locator("#srViewer").is_hidden())
        print("body unlocked:", await page.evaluate("() => !document.body.classList.contains('sr-viewer-active')"))

        print("=== network ===")
        for s,u in requests: print(s, u.split('/api/')[-1][:100])
        print("=== errors ===")
        for e in errors[:15]: print(e)
        await browser.close()

asyncio.run(main())
