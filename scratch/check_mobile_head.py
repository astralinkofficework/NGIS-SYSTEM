import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        pg=await b.new_page(viewport={"width":390,"height":844})
        await pg.goto("http://127.0.0.1:3000/pages/student/student-grades.html",wait_until="networkidle")
        await pg.click('[data-record-id="tr_eng_feb_0142"]')
        await pg.wait_for_timeout(1200)
        print(await pg.evaluate("""() => {
          const t=document.getElementById('srViewerTitle'),h=document.querySelector('.sr-viewer-head');
          const d=document.getElementById('srViewerDownload'),pr=document.getElementById('srViewerPrint');
          return {titleFont:getComputedStyle(t).fontSize,titleH:t.getBoundingClientRect().height,
                  headH:h.getBoundingClientRect().height,
                  dl:getComputedStyle(d).display,pr:getComputedStyle(pr).display,
                  meta:document.getElementById('srViewerMeta').textContent};
        }"""))
        await b.close()
asyncio.run(main())
