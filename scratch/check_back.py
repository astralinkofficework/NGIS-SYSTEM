import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width":1440,"height":900})
        await pg.goto("http://127.0.0.1:3000/pages/student/student-grades.html", wait_until="networkidle")
        await pg.click('[data-record-id="tr_eng_ann_0142"]')
        await pg.wait_for_timeout(1500)
        print(await pg.evaluate("""() => {const e=document.getElementById('srViewerBack');const s=getComputedStyle(e);return {display:s.display, cls:e.className, w:e.getBoundingClientRect().width}}"""))
        await b.close()
asyncio.run(main())
