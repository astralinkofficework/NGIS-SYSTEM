import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        for h in [620,900]:
            pg=await b.new_page(viewport={"width":1440,"height":h})
            await pg.goto("http://127.0.0.1:3000/pages/student/student-grades.html",wait_until="networkidle")
            await pg.wait_for_timeout(500)
            print(h,"baseline:",await pg.evaluate("""() => {const d=document.getElementById('ngisChipDock');return {exists:!!d,display:d?getComputedStyle(d).display:null,cls:d?d.className:null,body:document.body.className}}"""))
            await pg.close()
        await b.close()
asyncio.run(main())
