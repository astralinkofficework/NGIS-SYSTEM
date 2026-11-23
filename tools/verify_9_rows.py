import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        context = await browser.new_context(viewport={'width': 1440, 'height': 900})
        page = await context.new_page()

        await page.goto('http://127.0.0.1:3000/pages/student/student.html', wait_until='networkidle')
        await page.wait_for_timeout(1000)

        # Check rows in todayClassesList
        rows = await page.query_selector_all('#todayClassesList .workspace-row')
        print(f"Total rows in Today's Classes: {len(rows)}")
        assert len(rows) == 9, f"Expected 9 rows, got {len(rows)}"

        # Get texts of all 9 rows
        for idx, row in enumerate(rows, 1):
            time_el = await row.query_selector('.workspace-row-time')
            time_text = (await time_el.inner_text()).strip() if time_el else ''
            heading_el = await row.query_selector('.workspace-row-heading')
            heading_text = (await heading_el.inner_text()).strip() if heading_el else ''
            sub_el = await row.query_selector('.workspace-row-sub')
            sub_text = (await sub_el.inner_text()).strip() if sub_el else ''
            print(f"Row {idx}: {time_text} | {heading_text} | {sub_text}")

        # Capture screenshot of Today's Classes card
        today_card = await page.query_selector('.workspace-deck-3col > .workspace-card:nth-child(1)')
        if today_card:
            await today_card.screenshot(path='student_todays_classes_9rows.png')
            await today_card.screenshot(path=r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\student_todays_classes_9rows.png')
            print("Captured student_todays_classes_9rows.png")

        # Capture screenshot of entire 3-column deck
        deck = await page.query_selector('.workspace-deck-3col')
        if deck:
            await deck.screenshot(path='student_deck_3col_9rows.png')
            await deck.screenshot(path=r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\student_deck_3col_9rows.png')
            print("Captured student_deck_3col_9rows.png")

        await browser.close()
        print("Verification completed successfully!")

if __name__ == '__main__':
    asyncio.run(main())
