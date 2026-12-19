import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1440, "height": 900})
        errors = []
        page.on("pageerror", lambda e: errors.append("PAGEERROR: " + str(e)))
        page.on("console", lambda m: errors.append("CONSOLE: " + m.text) if m.type == "error" else None)
        await page.goto("http://127.0.0.1:3000/pages/student/student-grades.html", wait_until="networkidle")
        await page.wait_for_timeout(1000)
        print("title:", await page.title())
        print("rows:", await page.locator(".sr-doc-row").count())
        print("counts:", await page.evaluate("""() => ({
          all: document.getElementById('countAll').textContent,
          monthly: document.getElementById('countMonthly').textContent,
          semester: document.getElementById('countSemester').textContent,
          annual: document.getElementById('countAnnual').textContent,
          context: document.getElementById('srContextLine').textContent,
          slider: !!document.querySelector('#srTabs .ngis-seg-indicator'),
          overflow: document.documentElement.scrollWidth > document.documentElement.clientWidth
        })"""))
        await page.screenshot(path="scratch/grades-redesign/after-desktop.png", full_page=True)
        print("errors:", errors[:10])
        await browser.close()

asyncio.run(main())
