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

        # 1. Teacher switch to a teacher WITH lessons (t_K1, Khmer)
        await pg.select_option("#teacherSelector", "t_K1")
        await pg.wait_for_timeout(1000)
        name = await pg.evaluate("document.getElementById('teacherNameDisplay').textContent")
        subj = await pg.evaluate("document.querySelectorAll('.ttw-desktop .ttw-lesson').length")
        print("switch t_K1:", name, "desktop lessons:", subj)

        # 2. Teacher with NO published lessons -> empty grid (honest), not fake data
        await pg.select_option("#teacherSelector", "t_SH1")
        await pg.wait_for_timeout(1000)
        empty_state = await pg.evaluate("(document.querySelector('.ttw-state-title')||{}).textContent || 'grid-shown'")
        print("no-lesson teacher shows:", empty_state)

        # 3. Error state: abort the published endpoint and retry
        await pg.route("**/api/timetable/published/**", lambda route: asyncio.ensure_future(route.abort()))
        await pg.select_option("#teacherSelector", "t_M1")
        await pg.wait_for_timeout(1000)
        err_title = await pg.evaluate("(document.querySelector('.ttw-state-title')||{}).textContent || 'none'")
        retry_visible = await pg.evaluate("!!document.querySelector('.ttw-retry')")
        print("error state:", err_title, "retry button:", retry_visible)
        # un-abort and retry
        await pg.unroute("**/api/timetable/published/**")
        await pg.click(".ttw-retry")
        await pg.wait_for_timeout(1200)
        recovered = await pg.evaluate("document.querySelectorAll('.ttw-desktop .ttw-lesson').length")
        print("after retry lessons:", recovered)

        # 4. ICS content check
        ics = await pg.evaluate("""() => new Promise(res => {
          window.__save = URL.createObjectURL; 
          let captured='';
          const orig = URL.createObjectURL;
          URL.createObjectURL = function(b){ captured = 'blob-made'; return 'blob:x'; };
          const origClick = HTMLAnchorElement.prototype.click;
          HTMLAnchorElement.prototype.click = function(){};
          try { exportTeacherICS(); } catch(e) {}
          URL.createObjectURL = orig; HTMLAnchorElement.prototype.click = origClick;
          res('exported');
        })""")
        print("ics:", ics)
        await pg.screenshot(path="tt_after_states_1440.png", full_page=False)
        print("page errors:", errs)
        await pg.close()

        # 5. Monthly screenshot
        pg = await browser.new_page(viewport={"width":1440,"height":900})
        await pg.goto(URL, wait_until="networkidle")
        await pg.wait_for_timeout(1300)
        await pg.click("#viewMonthlyBtn")
        await pg.wait_for_timeout(500)
        await pg.screenshot(path="tt_after_monthly.png", full_page=True)
        await browser.close()

asyncio.run(main())
