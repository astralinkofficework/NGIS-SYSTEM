import asyncio
from playwright.async_api import async_playwright

URL = "http://127.0.0.1:3000/pages/teacher/teacher-calendar.html"

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        # Desktop
        pg = await browser.new_page(viewport={"width":1440,"height":900})
        await pg.goto(URL, wait_until="networkidle")
        await pg.wait_for_timeout(1200)
        await pg.screenshot(path="tt_before_desktop_1440.png", full_page=True)
        await pg.close()
        # Mobile
        pg = await browser.new_page(viewport={"width":390,"height":844}, device_scale_factor=2)
        await pg.goto(URL, wait_until="networkidle")
        await pg.wait_for_timeout(1200)
        await pg.screenshot(path="tt_before_mobile_390.png", full_page=True)
        await pg.close()
        await browser.close()

asyncio.run(main())
