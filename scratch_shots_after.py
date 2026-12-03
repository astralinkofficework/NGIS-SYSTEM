import asyncio, json
from playwright.async_api import async_playwright

URL = "http://127.0.0.1:3000/pages/teacher/teacher-calendar.html"
WIDTHS = [(320,700),(375,812),(390,844),(430,932),(768,1024),(1024,768),(1280,800),(1440,900),(1920,1080)]

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        errors_all = {}
        for w,h in WIDTHS:
            pg = await browser.new_page(viewport={"width":w,"height":h})
            errors = []
            pg.on("console", lambda m, e=errors: e.append(m.text) if m.type == "error" else None)
            pg.on("pageerror", lambda ex, e=errors: e.append(str(ex)))
            await pg.goto(URL, wait_until="networkidle")
            await pg.wait_for_timeout(1500)
            tag = f"{w}"
            await pg.screenshot(path=f"tt_after_{tag}.png", full_page=True)
            # check horizontal overflow
            overflow = await pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            lessons = await pg.evaluate("document.querySelectorAll('.ttw-lesson').length")
            frees = await pg.evaluate("document.querySelectorAll('.ttw-empty').length")
            dashed = await pg.evaluate("document.querySelectorAll('.slot-free, [class*=dashed]').length")
            tname = await pg.evaluate("(document.getElementById('teacherNameDisplay')||{}).textContent")
            times = await pg.evaluate("Array.from(document.querySelectorAll('.ttw-time-span, .ttw-m-time-span')).slice(0,3).map(e=>e.textContent)")
            errors_all[w] = errors
            print(f"{w}x{h}: overflow={overflow}px lessons={lessons} empty={frees} dashed={dashed} teacher={tname!r} times={times} errors={errors}")
            await pg.close()
        # interactions on desktop
        pg = await browser.new_page(viewport={"width":1440,"height":900})
        errs = []
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda ex: errs.append(str(ex)))
        await pg.goto(URL, wait_until="networkidle")
        await pg.wait_for_timeout(1200)
        # switch to monthly
        await pg.click("#viewMonthlyBtn")
        await pg.wait_for_timeout(600)
        label = await pg.evaluate("document.getElementById('calMonthLabel').textContent")
        vis = await pg.evaluate("getComputedStyle(document.getElementById('teacherMonthlyView')).display")
        print("monthly view:", label, "display:", vis)
        await pg.click("text=Next month", strict=False) if False else None
        await pg.evaluate("calShift(1)")
        await pg.wait_for_timeout(300)
        label2 = await pg.evaluate("document.getElementById('calMonthLabel').textContent")
        print("after next:", label2)
        await pg.evaluate("calToday()")
        await pg.wait_for_timeout(300)
        await pg.screenshot(path="tt_after_monthly_1440.png", full_page=True)
        # back to weekly
        await pg.click("#viewWeeklyBtn")
        await pg.wait_for_timeout(600)
        wv = await pg.evaluate("getComputedStyle(document.getElementById('teacherWeeklyView')).display")
        print("weekly restored:", wv)
        # mobile day switching
        pg2 = await browser.new_page(viewport={"width":390,"height":844})
        pg2.on("pageerror", lambda ex: errs.append(str(ex)))
        await pg2.goto(URL, wait_until="networkidle")
        await pg2.wait_for_timeout(1200)
        active = await pg2.evaluate("(document.querySelector('.ttw-day-chip.active')||{}).textContent")
        chips = await pg2.evaluate("Array.from(document.querySelectorAll('.ttw-day-chip')).map(c=>c.textContent)")
        await pg2.evaluate("selectMobileDay('\\u1796\\u17bb\\u1792')")  # ពុធ (Wednesday)
        await pg2.wait_for_timeout(500)
        active2 = await pg2.evaluate("(document.querySelector('.ttw-day-chip.active')||{}).textContent")
        title = await pg2.evaluate("(document.querySelector('.ttw-m-day-title')||{}).textContent")
        await pg2.screenshot(path="tt_after_mobile_dayswitch_390.png", full_page=True)
        print("mobile day chips:", chips, "default:", active, "after switch:", active2, title)
        # ICS export smoke
        dl = await pg.evaluate("""async () => { try { exportTeacherICS(); return 'ok'; } catch(e){ return e.message; } }""")
        print("ics export:", dl)
        print("interaction errors:", errs)
        await pg.close(); await pg2.close()
        await browser.close()

asyncio.run(main())
