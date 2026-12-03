import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        pg = await browser.new_page(viewport={"width":390,"height":844}, device_scale_factor=2)
        await pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-calendar.html", wait_until="networkidle")
        await pg.wait_for_timeout(1500)
        # scroll the timetable into view (viewport shot, not full page)
        await pg.eval_on_selector(".ttw-daybar", "el => el.scrollIntoView({block:'start'})")
        await pg.wait_for_timeout(400)
        await pg.screenshot(path="tt_after_mobile_viewport.png")
        # scroll to bottom, verify last row not covered by dock
        await pg.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        await pg.wait_for_timeout(400)
        await pg.screenshot(path="tt_after_mobile_bottom.png")
        clip = await pg.evaluate("""() => {
          const rows = document.querySelectorAll('.ttw-m-row');
          const last = rows[rows.length-1].getBoundingClientRect();
          const dock = document.querySelector('.mob-bottomnav');
          const d = dock ? dock.getBoundingClientRect() : null;
          return {lastBottom: last.bottom, dockTop: d ? d.top : null, clear: d ? (d.top - last.bottom) : null};
        }""")
        print("bottom clearance:", clip)
        await browser.close()

asyncio.run(main())
