import asyncio
from playwright.async_api import async_playwright

async def verify():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={'width': 1440, 'height': 900})

        # ── 1. Test Student Assignments ──
        print('=== TESTING STUDENT ASSIGNMENTS ===')
        await page.goto('http://127.0.0.1:3000/pages/student/student-assignments.html', wait_until='networkidle')

        # Active Cards Check
        cards = await page.query_selector_all('#tasksList .task-card')
        print(f'Active assignment cards found: {len(cards)}')
        assert len(cards) == 4, 'Must have 4 active assignment cards'

        expected_card_icons = [
            'calculator.png',
            'pencil.png',
            'physics.png',
            'open-book.png'
        ]

        for i, card in enumerate(cards):
            img = await card.query_selector('.ngis-icon-slot img.ngis-3d-icon')
            assert img is not None, f'Card {i+1} missing 3D icon img'
            src = await img.get_attribute('src')
            nw = await page.evaluate('(el) => el ? el.naturalWidth : 0', img)
            box = await img.bounding_box()
            bw = box['width']
            bh = box['height']
            
            # Check wrapper background
            slot = await card.query_selector('.ngis-icon-slot')
            bg = await page.evaluate('(el) => window.getComputedStyle(el).backgroundColor', slot)
            border_w = await page.evaluate('(el) => window.getComputedStyle(el).borderWidth', slot)
            border_s = await page.evaluate('(el) => window.getComputedStyle(el).borderStyle', slot)

            print(f'Card {i+1}: src={src}, loaded={nw}px, size={bw}x{bh}px, bg={bg}, border={border_w} {border_s}')
            assert expected_card_icons[i] in src, f'Expected {expected_card_icons[i]} in src, got {src}'
            assert nw > 0, f'Image failed to load: {src}'
            assert 32 <= bw <= 42, f'Card icon width {bw} out of 32-42px range'
            assert bg in ['rgba(0, 0, 0, 0)', 'transparent']
            assert border_w in ['0px', ''] or border_s in ['none', 'hidden']

        # Completed Table Check
        table_rows = await page.query_selector_all('tbody.divide-y tr')
        print(f'Completed coursework rows found: {len(table_rows)}')
        assert len(table_rows) == 4, 'Must have 4 completed coursework rows'

        expected_row_icons = [
            'calculator.png',
            'microscope.png',
            'open-book.png',
            'documents.png'
        ]

        for j, row in enumerate(table_rows):
            img = await row.query_selector('td:first-child img.ngis-3d-icon')
            assert img is not None, f'Table row {j+1} missing 3D icon'
            src = await img.get_attribute('src')
            nw = await page.evaluate('(el) => el ? el.naturalWidth : 0', img)
            box = await img.bounding_box()
            bw = box['width']
            bh = box['height']

            wrapper = await row.query_selector('td:first-child .w-7.h-7')
            bg = await page.evaluate('(el) => window.getComputedStyle(el).backgroundColor', wrapper)
            border_w = await page.evaluate('(el) => window.getComputedStyle(el).borderWidth', wrapper)
            border_s = await page.evaluate('(el) => window.getComputedStyle(el).borderStyle', wrapper)

            print(f'Table Row {j+1}: src={src}, loaded={nw}px, size={bw}x{bh}px, bg={bg}, border={border_w} {border_s}')
            assert expected_row_icons[j] in src, f'Expected {expected_row_icons[j]} in src, got {src}'
            assert nw > 0, f'Image failed to load: {src}'
            assert 24 <= bw <= 28, f'Table icon width {bw} out of 24-28px range'
            assert bg in ['rgba(0, 0, 0, 0)', 'transparent']
            assert border_w in ['0px', ''] or border_s in ['none', 'hidden']

        # Screenshot Assignments
        asgn_ss = r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\student_assignments_3d_icons.png'
        await page.screenshot(path=asgn_ss, full_page=False)
        print('Saved assignments screenshot:', asgn_ss)

        # ── 2. Test Student Grades ──
        print('\n=== TESTING STUDENT GRADES ===')
        await page.goto('http://127.0.0.1:3000/pages/student/student-grades.html?dept=khmer', wait_until='networkidle')

        records = await page.query_selector_all('.record-row-card')
        print(f'Grade record row cards found: {len(records)}')
        assert len(records) == 4, 'Must have 4 record row cards'

        expected_record_icons = [
            'test-passed.png',
            'bar-chart.png',
            'calendar.png',
            'trophy.png'
        ]

        for k, rec in enumerate(records):
            img = await rec.query_selector('.record-left-group img.ngis-3d-icon')
            assert img is not None, f'Record {k+1} missing 3D icon'
            src = await img.get_attribute('src')
            nw = await page.evaluate('(el) => el ? el.naturalWidth : 0', img)
            box = await img.bounding_box()
            bw = box['width']
            bh = box['height']

            wrapper = await rec.query_selector('.record-left-group .ngis-icon-slot')
            bg = await page.evaluate('(el) => window.getComputedStyle(el).backgroundColor', wrapper)
            border_w = await page.evaluate('(el) => window.getComputedStyle(el).borderWidth', wrapper)
            border_s = await page.evaluate('(el) => window.getComputedStyle(el).borderStyle', wrapper)

            print(f'Record {k+1}: src={src}, loaded={nw}px, size={bw}x{bh}px, bg={bg}, border={border_w} {border_s}')
            assert expected_record_icons[k] in src, f'Expected {expected_record_icons[k]} in src, got {src}'
            assert nw > 0, f'Image failed to load: {src}'
            assert 32 <= bw <= 42, f'Record icon width {bw} out of 32-42px range'
            assert bg in ['rgba(0, 0, 0, 0)', 'transparent']
            assert border_w in ['0px', ''] or border_s in ['none', 'hidden']

        # Screenshot Grades
        grd_ss = r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\student_grades_3d_icons.png'
        await page.screenshot(path=grd_ss, full_page=False)
        print('Saved grades screenshot:', grd_ss)

        await browser.close()
        print('\nALL CHECKS PASSED!')

asyncio.run(verify())
