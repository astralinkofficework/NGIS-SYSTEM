import asyncio
from playwright.async_api import async_playwright

async def run():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(viewport={"width": 1440, "height": 900})
        await page.goto("http://127.0.0.1:3000/pages/student/student-services.html")
        await page.wait_for_load_state("domcontentloaded")
        await page.wait_for_timeout(1000)

        # Open the modal
        print("Clicking #openNewRequestHeroBtn...")
        await page.locator("#openNewRequestHeroBtn").click()
        await page.wait_for_timeout(500)

        for step in range(1, 5):
            print(f"--- STEP {step} ---")
            next_visible = await page.locator("#srvNextBtn").is_visible()
            next_display = await page.evaluate("() => window.getComputedStyle(document.getElementById('srvNextBtn')).display")
            submit_visible = await page.locator("#srvSubmitBtn").is_visible()
            submit_display = await page.evaluate("() => window.getComputedStyle(document.getElementById('srvSubmitBtn')).display")
            prev_disabled = await page.locator("#srvPrevBtn").is_disabled()
            
            print(f"NextBtn visible: {next_visible}, display: {next_display}")
            print(f"SubmitBtn visible: {submit_visible}, display: {submit_display}")
            print(f"PrevBtn disabled: {prev_disabled}")

            if step < 4:
                await page.locator("#srvNextBtn").click()
                await page.wait_for_timeout(300)

        # On step 4, check screenshot
        await page.screenshot(path="C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/wizard_step4_current.png")
        print("Saved step 4 screenshot to wizard_step4_current.png")
        await browser.close()

asyncio.run(run())
