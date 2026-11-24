import asyncio
from playwright.async_api import async_playwright

VIEWPORTS = [
    ('mobile_320', 320, 700),
    ('mobile_375', 375, 812),
    ('mobile_390', 390, 844),
    ('tablet_768', 768, 1024),
    ('tablet_1024', 1024, 768),
    ('desktop_1440', 1440, 900)
]

async def run_tests():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        
        # 1. Test viewports & capture screenshots
        for label, w, h in VIEWPORTS:
            page = await browser.new_page(viewport={'width': w, 'height': h})
            url = 'http://127.0.0.1:3000/pages/shared/department.html?id=english&portal=student'
            await page.goto(url, wait_until='networkidle')
            
            # Check horizontal overflow
            scroll_width = await page.evaluate('document.documentElement.scrollWidth')
            client_width = await page.evaluate('document.documentElement.clientWidth')
            has_h_overflow = scroll_width > client_width
            print(f'[{label}] viewport {w}x{h}: scrollWidth={scroll_width}, clientWidth={client_width}, h_overflow={has_h_overflow}')
            
            # Check overlap
            overlap_info = await page.evaluate('''() => {
                const hero = document.querySelector('.hero') || document.querySelector('header');
                const subpage = document.querySelector('.subpage-container');
                const firstToolbar = document.querySelector('.subpage-container > div');
                return {
                    heroBottom: hero ? hero.getBoundingClientRect().bottom : null,
                    firstToolbarTop: firstToolbar ? firstToolbar.getBoundingClientRect().top : null,
                    duplicateTitle: Array.from(document.querySelectorAll('h1, h2, h3')).some(el => {
                        return el.closest('.subpage-container') && el.textContent.trim() === 'English Department Hub';
                    })
                };
            }''')
            print(f'  overlap info: {overlap_info}')
            assert not overlap_info['duplicateTitle'], "Duplicate title found in subpage container!"
            
            # Save screenshot
            shot_path = f'tools/hub_{label}.png'
            await page.screenshot(path=shot_path, full_page=False)
            print(f'  screenshot saved to {shot_path}')
            await page.close()

        # 2. Test switcher tabs functionality
        page = await browser.new_page(viewport={'width': 1440, 'height': 900})
        await page.goto('http://127.0.0.1:3000/pages/shared/department.html?id=english&portal=student', wait_until='networkidle')
        
        # Switch to Mathematics
        await page.click('button.dept-tab[data-dept="math"]')
        await page.wait_for_timeout(200)
        math_data = await page.evaluate('''() => {
            return {
                heroTitle: document.querySelector('.hero-title')?.textContent.trim(),
                courseName: document.getElementById('studentCourseName')?.textContent.trim(),
                courseMeta: document.getElementById('studentCourseMeta')?.textContent.trim(),
                advisor: document.getElementById('advisorName')?.textContent.trim(),
                attBadge: document.getElementById('badgeAttendance')?.textContent.trim()
            };
        }''')
        print(f'Switched to Math: {math_data}')
        assert 'Mathematics' in math_data['heroTitle'] and 'Advanced Mathematics' in math_data['courseName'] and 'Sreymom Chea' in math_data['courseMeta'], "Switch to math failed"

        # Switch to Science
        await page.click('button.dept-tab[data-dept="science"]')
        await page.wait_for_timeout(200)
        sci_data = await page.evaluate('''() => {
            return {
                heroTitle: document.querySelector('.hero-title')?.textContent.trim(),
                courseName: document.getElementById('studentCourseName')?.textContent.trim(),
                courseMeta: document.getElementById('studentCourseMeta')?.textContent.trim()
            };
        }''')
        print(f'Switched to Science: {sci_data}')
        assert 'Science' in sci_data['heroTitle'] and 'Physics' in sci_data['courseName'] and 'Pov Sophea' in sci_data['courseMeta'], "Switch to science failed"

        # Verify 3D Icons
        icons_info = await page.evaluate('''() => {
            return Array.from(document.querySelectorAll('.hub-card img.ngis-3d-icon')).map(img => ({
                alt: img.alt,
                naturalWidth: img.naturalWidth,
                naturalHeight: img.naturalHeight,
                parentBg: window.getComputedStyle(img.parentElement).backgroundColor
            }));
        }''')
        print(f'Verified {len(icons_info)} 3D icons on hub cards:')
        for ic in icons_info:
            print(' ', ic)
            assert ic['naturalWidth'] > 0, f"Icon failed to load: {ic['alt']}"

        # Verify Back button
        back_href = await page.get_attribute('.hub-back-btn', 'href')
        print(f'Back button href: {back_href}')
        assert 'departments.html' in back_href, "Back button does not link to departments.html"

        await browser.close()
        print('ALL DEPARTMENT HUB TESTS PASSED SUCCESSFULLY!')

asyncio.run(run_tests())
