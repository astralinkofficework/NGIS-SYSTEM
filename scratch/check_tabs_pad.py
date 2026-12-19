import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        pg=await b.new_page(viewport={"width":320,"height":844})
        await pg.goto("http://127.0.0.1:3000/pages/student/student-grades.html",wait_until="networkidle")
        await pg.wait_for_timeout(400)
        print(await pg.evaluate("""() => {const t=document.querySelector('#srTabs button');const c=getComputedStyle(t);const p=getComputedStyle(document.getElementById('srTabs'));return {btn:{padL:c.paddingLeft,padR:c.paddingRight,gap:c.gap,font:c.fontSize,minW:c.minWidth,box:c.boxSizing},bar:{padL:p.paddingLeft,padR:p.paddingRight,gap:p.gap,display:p.display}}}"""))
        await b.close()
asyncio.run(main())
