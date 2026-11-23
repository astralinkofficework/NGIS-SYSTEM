import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        context = await browser.new_context(viewport={'width': 1440, 'height': 900})
        page = await context.new_page()
        
        await page.goto('http://127.0.0.1:3000/pages/student/student.html', wait_until='networkidle')
        await page.wait_for_timeout(1000)
        
        # Check card titles
        titles = await page.query_selector_all('.workspace-card-title')
        print(f"Found {len(titles)} card titles.")
        for idx, t in enumerate(titles):
            text = (await t.inner_text()).strip()
            imgs = await t.query_selector_all('img, svg, [data-ngis-icon]')
            print(f"Title {idx+1}: '{text}' - icons inside: {len(imgs)}")
            assert len(imgs) == 0, f"Card title '{text}' still contains icons!"

        # Screenshot of the 3-column deck
        deck = await page.query_selector('.workspace-deck-3col')
        if deck:
            await deck.screenshot(path='student_deck_headers_no_icons.png')
            print("Captured student_deck_headers_no_icons.png")
            
        # Full page screenshot
        await page.screenshot(path='student_dashboard_no_header_icons.png')
        print("Captured student_dashboard_no_header_icons.png")

        # Mobile viewport check
        await page.set_viewport_size({'width': 390, 'height': 844})
        await page.wait_for_timeout(500)
        await page.screenshot(path='student_dashboard_mobile_no_header_icons.png')
        print("Captured student_dashboard_mobile_no_header_icons.png")

        await browser.close()
        print("Verification completed successfully!")

if __name__ == '__main__':
    asyncio.run(main())
