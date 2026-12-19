import asyncio
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:3000/pages/student/student-grades.html"
JS = """() => {
  const v = document.getElementById('srViewer');
  const b = document.getElementById('srViewerBackdrop');
  return {
    viewerHidden: v.hasAttribute('hidden'),
    viewerClass: v.className,
    computedDisplay: getComputedStyle(v).display,
    computedVisibility: getComputedStyle(v).visibility,
    computedOpacity: getComputedStyle(v).opacity,
    backdropHidden: b.hasAttribute('hidden'),
    backdropClass: b.className,
    bodyClass: document.body.className
  };
}"""

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1440, "height": 900})
        await page.goto(BASE, wait_until="networkidle")
        await page.wait_for_timeout(800)

        async def snap(label):
            print(label, await page.evaluate(JS))

        await snap("initial")
        await page.click('[data-record-id="tr_eng_mar_0142"]')
        await page.wait_for_timeout(1000)
        await snap("PNG opened")
        await page.click("#srViewerClose")
        await page.wait_for_timeout(500)
        await snap("after close")
        await page.click('[data-record-id="tr_eng_ann_0142"]')
        await page.wait_for_timeout(200)
        await snap("PDF +200ms")
        await page.wait_for_timeout(1000)
        await snap("PDF +1200ms")
        await browser.close()

asyncio.run(main())
