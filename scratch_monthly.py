import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        pg = await browser.new_page(viewport={"width":1440,"height":900})
        await pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-calendar.html", wait_until="networkidle")
        await pg.wait_for_timeout(1300)
        await pg.click("#viewMonthlyBtn")
        await pg.wait_for_timeout(500)
        await pg.screenshot(path="tt_after_monthly_1440.png", full_page=True)
        await browser.close()
asyncio.run(main())
