import asyncio
from playwright.async_api import async_playwright

async def verify():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        
        # 1. Desktop Test
        page = await browser.new_page(viewport={'width': 1440, 'height': 900})
        await page.goto('http://127.0.0.1:3000/pages/shared/department.html?id=english&portal=student', wait_until='networkidle')
        
        # Check 6 cards
        cards = await page.query_selector_all('#hubCardsGrid .hub-card')
        print(f'Total cards found: {len(cards)}')
        assert len(cards) == 6, 'Must find 6 cards'
        
        # Check descriptions
        descs = await page.query_selector_all('#hubCardsGrid .hub-card-desc')
        print(f'Total descriptions found: {len(descs)} (Expected: 0)')
        assert len(descs) == 0, 'No descriptions should exist'
        
        # Check each card's 3D icon
        for i, card in enumerate(cards):
            card_id = await card.get_attribute('id')
            title_el = await card.query_selector('.hub-card-title')
            title = await title_el.inner_text()
            img = await card.query_selector('.hub-card-icon img.ngis-3d-icon')
            assert img is not None, f'Missing 3D icon image in {card_id}'
            src = await img.get_attribute('src')
            natural_width = await page.evaluate('(el) => el ? el.naturalWidth : 0', img)
            assert natural_width > 0, f'Image failed to load: {src}'
            
            # Check icon wrapper background and border
            icon_box = await card.query_selector('.hub-card-icon')
            bg = await page.evaluate('(el) => window.getComputedStyle(el).backgroundColor', icon_box)
            border = await page.evaluate('(el) => window.getComputedStyle(el).borderStyle', icon_box)
            
            # Wrapper must have transparent background (rgba(0, 0, 0, 0) or transparent) and no border
            assert bg in ['rgba(0, 0, 0, 0)', 'transparent'], f'Wrapper bg must be transparent, got {bg}'
            assert border in ['none', 'hidden'], f'Wrapper border must be none, got {border}'
            
            # Check image computed size (approximately 36-44px)
            box = await img.bounding_box()
            bw = box['width']
            bh = box['height']
            print(f'Card [{card_id}] "{title}": img={src}, loaded={natural_width}px, rendered={bw}x{bh}px, wrapperBg={bg}, border={border}')
            assert 36 <= bw <= 44, f'Icon width {bw} out of range 36-44'
        
        # Screenshot desktop
        desktop_screenshot = r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\student_dept_hub_3d_desktop.png'
        await page.screenshot(path=desktop_screenshot, full_page=False)
        print('Saved desktop screenshot to:', desktop_screenshot)

        # 2. Mobile Test (390px)
        await page.set_viewport_size({'width': 390, 'height': 844})
        await page.wait_for_timeout(300)
        
        # Verify mobile icon dimensions
        for card in cards:
            img = await card.query_selector('.hub-card-icon img.ngis-3d-icon')
            box = await img.bounding_box()
            bw = box['width']
            assert 34 <= bw <= 40, f'Mobile icon width {bw} out of range'
        
        mobile_screenshot = r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536\student_dept_hub_3d_mobile.png'
        await page.screenshot(path=mobile_screenshot, full_page=False)
        print('Saved mobile screenshot to:', mobile_screenshot)

        # 3. Test changing department (e.g. to Math and Science)
        await page.goto('http://127.0.0.1:3000/pages/shared/department.html?id=math&portal=student', wait_until='networkidle')
        title_text = await (await page.query_selector('#hubTitle')).inner_text()
        print(f'Math hub title: {title_text}')
        assert 'Mathematics' in title_text

        await browser.close()
        print('ALL CHECKS PASSED SUCCESSFULLY!')

asyncio.run(verify())
