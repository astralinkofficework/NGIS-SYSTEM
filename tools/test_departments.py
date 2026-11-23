import asyncio
import os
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
            url = 'http://127.0.0.1:3000/pages/shared/departments.html?portal=student'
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
                const firstCard = document.querySelector('.dept-card');
                const topToolbar = document.querySelector('.subpage-container > div');
                return {
                    heroBottom: hero ? hero.getBoundingClientRect().bottom : null,
                    topToolbarTop: topToolbar ? topToolbar.getBoundingClientRect().top : null,
                    firstCardTop: firstCard ? firstCard.getBoundingClientRect().top : null,
                    duplicateTitle: Array.from(document.querySelectorAll('h1, h2, h3')).some(el => {
                        return el.closest('.subpage-container') && el.textContent.trim() === 'Academic Departments';
                    })
                };
            }''')
            print(f'  overlap info: {overlap_info}')
            
            # Save screenshot
            shot_path = f'tools/dept_{label}.png'
            await page.screenshot(path=shot_path, full_page=False)
            print(f'  screenshot saved to {shot_path}')
            await page.close()

        # 2. Test interactive search & filtering on desktop
        page = await browser.new_page(viewport={'width': 1440, 'height': 900})
        await page.goto('http://127.0.0.1:3000/pages/shared/departments.html?portal=student', wait_until='networkidle')
        
        # Test typing "physics"
        await page.fill('#dept-search', 'physics')
        await page.wait_for_timeout(200)
        visible_cards = await page.evaluate('''() => {
            return Array.from(document.querySelectorAll('.dept-card')).filter(c => c.style.display !== 'none').map(c => c.querySelector('h2').textContent.trim());
        }''')
        count_text = await page.inner_text('#dept-count-badge')
        print(f'Search "physics" -> visible: {visible_cards}, badge: {count_text}')
        assert len(visible_cards) == 1 and 'Science' in visible_cards[0], "Search filtering failed for physics"
        
        # Test clear button
        await page.click('#dept-search-clear')
        await page.wait_for_timeout(200)
        visible_after_clear = await page.evaluate('''() => {
            return Array.from(document.querySelectorAll('.dept-card')).filter(c => c.style.display !== 'none').length;
        }''')
        print(f'After clear -> visible count: {visible_after_clear}')
        assert visible_after_clear == 6, "Clear button failed to restore all 6 cards"

        # Test category tab "Mathematics"
        await page.click('button[data-filter="math"]')
        await page.wait_for_timeout(200)
        math_cards = await page.evaluate('''() => {
            return Array.from(document.querySelectorAll('.dept-card')).filter(c => c.style.display !== 'none').map(c => c.querySelector('h2').textContent.trim());
        }''')
        print(f'Filter "math" -> visible: {math_cards}')
        assert len(math_cards) == 1 and 'Mathematics' in math_cards[0], "Category filter failed for math"

        # Test reset button
        await page.click('button[data-filter="all"]')
        await page.wait_for_timeout(200)

        # Test empty state
        await page.fill('#dept-search', 'astrophysics xyz')
        await page.wait_for_timeout(200)
        empty_visible = await page.is_visible('#dept-search-empty')
        print(f'Search "astrophysics xyz" -> empty state visible: {empty_visible}')
        assert empty_visible, "Empty state did not appear for non-matching query"

        # Click reset filters
        await page.click('#dept-reset-btn')
        await page.wait_for_timeout(200)
        reset_count = await page.evaluate('''() => {
            return Array.from(document.querySelectorAll('.dept-card')).filter(c => c.style.display !== 'none').length;
        }''')
        print(f'After reset -> visible count: {reset_count}')
        assert reset_count == 6, "Reset button failed to restore all 6 cards"

        # Test 3D Icons
        icon_info = await page.evaluate('''() => {
            const icons = Array.from(document.querySelectorAll('.dept-card img.ngis-3d-icon'));
            return icons.map(img => ({
                src: img.src,
                width: img.width,
                height: img.height,
                naturalWidth: img.naturalWidth,
                naturalHeight: img.naturalHeight,
                parentBg: window.getComputedStyle(img.parentElement).backgroundColor
            }));
        }''')
        print(f'3D Icons verification ({len(icon_info)} icons):')
        for ic in icon_info:
            print(' ', ic)
            assert ic['naturalWidth'] > 0, f"Icon failed to load: {ic['src']}"

        # Test card navigation link
        first_card_link = await page.evaluate('''() => {
            const card = document.querySelector('.dept-card');
            return card.getAttribute('onclick');
        }''')
        print(f'Card onclick: {first_card_link}')

        # Test clicking card
        await page.click('.dept-card[data-dept="english"]')
        await page.wait_for_load_state('networkidle')
        current_url = page.url
        print(f'Navigated to: {current_url}')
        assert 'department.html?id=english' in current_url and 'portal=student' in current_url, "Card click navigation failed"

        await browser.close()
        print('ALL TESTS PASSED SUCCESSFULLY!')

asyncio.run(run_tests())
