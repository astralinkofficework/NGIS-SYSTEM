import asyncio
from playwright.async_api import async_playwright

URL = "http://127.0.0.1:3000/pages/teacher/teacher-calendar.html"

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        pg = await browser.new_page(viewport={"width":1440,"height":900})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(URL, wait_until="networkidle")
        await pg.wait_for_timeout(1300)

        opts = await pg.evaluate("Array.from(document.getElementById('teacherSelector').options).map(o=>o.value)")
        print("options:", len(opts))

        # teacher with no published lessons
        await pg.select_option("#teacherSelector", opts[-1])
        await pg.wait_for_timeout(1000)
        state_title = await pg.evaluate("(document.querySelector('.ttw-state-title')||{}).textContent || 'grid-shown'")
        print("last teacher shows:", state_title)

        # error + retry
        await pg.route("**/api/timetable/published/**", lambda route: asyncio.ensure_future(route.abort()))
        await pg.select_option("#teacherSelector", "t_K1")
        await pg.wait_for_timeout(1000)
        err_title = await pg.evaluate("(document.querySelector('.ttw-state-title')||{}).textContent || 'none'")
        retry = await pg.evaluate("!!document.querySelector('.ttw-retry')")
        print("error state:", err_title, "retry:", retry)
        await pg.unroute("**/api/timetable/published/**")
        await pg.click(".ttw-retry")
        await pg.wait_for_timeout(1200)
        recovered = await pg.evaluate("document.querySelectorAll('.ttw-desktop .ttw-lesson').length")
        print("after retry lessons:", recovered, "| page errors:", errs)
        await pg.close()
        await browser.close()

asyncio.run(main())
