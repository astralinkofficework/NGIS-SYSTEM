from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/shared/departments.html?portal=student', wait_until='networkidle')
    page.wait_for_timeout(500)

    cards = page.locator('.dept-card').all()
    print(f"Total department cards found: {len(cards)}")

    all_passed = True
    for i, card in enumerate(cards):
        # Measure document-relative position so viewport scrolling does not produce false positives
        pos_before = card.evaluate("el => ({ y: el.getBoundingClientRect().top + window.scrollY, x: el.getBoundingClientRect().left + window.scrollX, transform: window.getComputedStyle(el).transform })")
        card.hover()
        page.wait_for_timeout(100)
        pos_hover = card.evaluate("el => ({ y: el.getBoundingClientRect().top + window.scrollY, x: el.getBoundingClientRect().left + window.scrollX, transform: window.getComputedStyle(el).transform })")

        y_diff = abs(pos_hover['y'] - pos_before['y'])
        x_diff = abs(pos_hover['x'] - pos_before['x'])
        t_hover = pos_hover['transform']
        passed = y_diff == 0 and x_diff == 0 and (t_hover == 'none' or t_hover == 'matrix(1, 0, 0, 1, 0, 0)')
        print(f"Card {i+1}: y_diff={y_diff}px, x_diff={x_diff}px, transform={t_hover} -> {'PASS' if passed else 'FAIL'}")
        if not passed:
            all_passed = False

    print(f"\nOVERALL RESULT: {'ALL CARDS PASSED (0px motion)' if all_passed else 'SOME CARDS FAILED'}")

    # Generate screenshots
    page.screenshot(path='tools/departments_clean_desktop_1440.png')
    page.set_viewport_size({'width': 768, 'height': 1024})
    page.wait_for_timeout(300)
    page.screenshot(path='tools/departments_clean_tablet_768.png')
    page.set_viewport_size({'width': 375, 'height': 667})
    page.wait_for_timeout(300)
    page.screenshot(path='tools/departments_clean_mobile_375.png')

    browser.close()
