import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        # full sweep again
        for w,h in [(320,700),(375,812),(390,844),(430,932),(560,800),(768,1024),(1024,768),(1280,800),(1440,900),(1920,1080)]:
            pg = await browser.new_page(viewport={"width":w,"height":h})
            errs = []
            pg.on("pageerror", lambda e, es=errs: es.append(str(e)))
            pg.on("console", lambda m, es=errs: es.append(m.text) if m.type=="error" else None)
            await pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-calendar.html", wait_until="networkidle")
            await pg.wait_for_timeout(1300)
            ov = await pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            mode = await pg.evaluate("""() => {
              const d = document.querySelector('.ttw-desktop'), m = document.querySelector('.ttw-mobile');
              const dd = getComputedStyle(d).display !== 'none', md = getComputedStyle(m).display !== 'none';
              return dd && !md ? 'grid' : (!dd && md ? 'day-list' : 'both!');
            }""")
            lessons = await pg.evaluate("document.querySelectorAll('.ttw-lesson').length")
            await pg.screenshot(path=f"tt_after_{w}.png", full_page=(w in (1440,390,768)))
            print(f"{w}: mode={mode} lessons={lessons} overflow={ov} errors={errs}")
            await pg.close()

        # print
        pg = await browser.new_page(viewport={"width":1280,"height":900})
        await pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-calendar.html", wait_until="networkidle")
        await pg.wait_for_timeout(1300)
        print("heroBanner exists:", await pg.evaluate("!!document.getElementById('heroBanner')"))
        await pg.emulate_media(media="print")
        print("print heroBanner display:", await pg.evaluate("(function(){var el=document.getElementById('heroBanner'); return el?getComputedStyle(el).display:'MISSING';})()"))
        print("print filter-bar display:", await pg.evaluate("(function(){var el=document.querySelector('.tp-filter-bar'); return el?getComputedStyle(el).display:'MISSING';})()"))
        await pg.emulate_media(media="screen")
        await pg.close()
        await browser.close()

asyncio.run(main())
