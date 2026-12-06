import asyncio
from playwright.async_api import async_playwright
async def main():
    print("Starting async driver",flush=True)
    async with async_playwright() as p:
        print("Driver connected",flush=True)
        browser=await p.chromium.launch(timeout=10000)
        page=await browser.new_page()
        await page.set_content("<h1>Teacher design preflight</h1>")
        assert await page.locator("h1").inner_text()=="Teacher design preflight"
        print("PASS rendered async preflight",flush=True)
        await browser.close()
asyncio.run(main())
