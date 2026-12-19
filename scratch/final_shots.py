import asyncio
from playwright.async_api import async_playwright
BASE="http://127.0.0.1:3000/pages/student/student-grades.html"
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        for name,w,h in [("final-desktop",1440,900),("final-mobile",390,844)]:
            pg=await b.new_page(viewport={"width":w,"height":h})
            await pg.goto(BASE,wait_until="networkidle")
            await pg.wait_for_selector(".sr-doc-row")
            await pg.wait_for_timeout(500)
            await pg.screenshot(path=f"scratch/grades-redesign/{name}.png",full_page=True)
            if name=="final-mobile":
                await pg.click('[data-record-id="tr_eng_feb_0142"]')
                await pg.wait_for_selector("#srPdfCanvas",timeout=20000)
                await pg.wait_for_timeout(700)
                await pg.screenshot(path="scratch/grades-redesign/final-mobile-viewer.png")
            else:
                await pg.click('[data-record-id="tr_eng_ann_0142"]')
                await pg.wait_for_selector("#srPdfCanvas",timeout=20000)
                await pg.wait_for_timeout(700)
                await pg.screenshot(path="scratch/grades-redesign/final-desktop-viewer.png")
            await pg.close()
        await b.close()
asyncio.run(main())
