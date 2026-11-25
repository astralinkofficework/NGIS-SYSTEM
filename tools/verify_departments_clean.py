from playwright.sync_api import sync_playwright
import shutil, os

artifact_dir = r'C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536'

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/shared/departments.html?portal=student', wait_until='networkidle')
    page.wait_for_timeout(600)

    # 1. Assert no 'Enter Hub' on page
    enter_hub_count = page.locator('text="Enter Hub"').count()
    print(f'Enter Hub count on page: {enter_hub_count}')
    assert enter_hub_count == 0, f'Expected 0 Enter Hub, got {enter_hub_count}'

    # 2. Assert no 'Enrolled' badge inside dept cards
    dept_cards = page.locator('.dept-card')
    card_count = dept_cards.count()
    print(f'Dept cards count: {card_count}')
    assert card_count == 6, f'Expected 6 dept cards, found {card_count}'

    for i in range(card_count):
        card_text = dept_cards.nth(i).text_content()
        assert 'Enrolled' not in card_text, f'Card {i+1} still contains Enrolled!'
        assert 'Enter Hub' not in card_text, f'Card {i+1} still contains Enter Hub!'

    print('All 6 dept cards verified free of Enrolled badge and Enter Hub link!')

    # 3. Check horizontal scroll
    no_overflow_desktop = page.evaluate('() => document.documentElement.scrollWidth <= window.innerWidth')
    assert no_overflow_desktop, 'Desktop has horizontal overflow!'

    page.screenshot(path='departments_clean_desktop_1440.png')
    shutil.copy('departments_clean_desktop_1440.png', os.path.join(artifact_dir, 'departments_clean_desktop_1440.png'))

    # Tablet view
    page.set_viewport_size({'width': 768, 'height': 1024})
    page.wait_for_timeout(300)
    assert page.evaluate('() => document.documentElement.scrollWidth <= window.innerWidth'), 'Tablet has horizontal overflow!'
    page.screenshot(path='departments_clean_tablet_768.png')
    shutil.copy('departments_clean_tablet_768.png', os.path.join(artifact_dir, 'departments_clean_tablet_768.png'))

    # Mobile view
    page.set_viewport_size({'width': 375, 'height': 812})
    page.wait_for_timeout(300)
    assert page.evaluate('() => document.documentElement.scrollWidth <= window.innerWidth'), 'Mobile has horizontal overflow!'
    page.screenshot(path='departments_clean_mobile_375.png')
    shutil.copy('departments_clean_mobile_375.png', os.path.join(artifact_dir, 'departments_clean_mobile_375.png'))

    browser.close()
    print('All department page checks PASSED flawlessly!')
