import asyncio
from playwright.async_api import async_playwright

async def verify():
    async with async_playwright() as p:
        browser = await p.chromium.launch()

        # 1. Test Attendance Page
        page = await browser.new_page(viewport={'width': 1280, 'height': 800})
        await page.goto('http://127.0.0.1:3000/pages/student/student-attendance.html', wait_until='networkidle')

        # Check for 3D icons in stat grid
        att_icons = await page.query_selector_all('.stat-grid img')
        print(f'Attendance stat-grid icons found: {len(att_icons)} (Expected: 0)')
        assert len(att_icons) == 0, 'No icons should exist in attendance stat-grid'

        rate_val = await (await page.query_selector('#statRate')).inner_text()
        present_val = await (await page.query_selector('#statPresent')).inner_text()
        late_val = await (await page.query_selector('#statLate')).inner_text()
        absent_val = await (await page.query_selector('#statAbsent')).inner_text()
        print(f'Attendance stats: rate={rate_val}, present={present_val}, late={late_val}, absent={absent_val}')
        assert '98' in rate_val
        assert present_val == '44'

        att_screenshot = r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\attendance_no_stat_icons.png'
        await page.screenshot(path=att_screenshot, full_page=False)
        print('Saved attendance screenshot to:', att_screenshot)

        # 2. Test Grades Page
        await page.goto('http://127.0.0.1:3000/pages/student/student-grades.html?dept=khmer', wait_until='networkidle')

        # Check for 3D icons in grades stat grid
        grades_icons = await page.query_selector_all('.grades-stat-grid img')
        print(f'Grades stat-grid icons found: {len(grades_icons)} (Expected: 0)')
        assert len(grades_icons) == 0, 'No icons should exist in grades stat-grid'

        cards = await page.query_selector_all('.grades-stat-grid .stat-item-card')
        print(f'Grades stat cards found: {len(cards)} (Expected: 4)')
        assert len(cards) == 4

        grades_screenshot = r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\grades_no_stat_icons.png'
        await page.screenshot(path=grades_screenshot, full_page=False)
        print('Saved grades screenshot to:', grades_screenshot)

        await browser.close()
        print('ALL CHECKS PASSED!')

asyncio.run(verify())
