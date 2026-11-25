import os
from playwright.sync_api import sync_playwright

output_dir = r"C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536"

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1280, 'height': 900})
    errors = []
    page.on('pageerror', lambda err: errors.append(str(err)))

    page.goto('http://localhost:3000/pages/student/student-lost-found.html')
    page.wait_for_timeout(1000)

    # 1. Verify Page 1 Cards Count
    cards_p1 = page.query_selector_all('#lfGridContainer > article')
    print(f"Page 1 cards count: {len(cards_p1)} (expected 12)")
    assert len(cards_p1) == 12, f"Expected 12 cards, got {len(cards_p1)}"

    # Check pagination text
    pag_text = page.query_selector('#lfPaginationContainer').inner_text()
    print(f"Pagination text: {pag_text}")
    assert "1–12 of 23" in pag_text, f"Expected '1–12 of 23' in {pag_text}"

    # Scroll to pagination
    page.query_selector('#lfPaginationContainer').scroll_into_view_if_needed()
    page.wait_for_timeout(300)
    # Screenshot Page 1
    page.screenshot(path=os.path.join(output_dir, "lost_found_page1_12items.png"))

    # 2. Click Next Page
    next_btn = page.query_selector('#lfPaginationContainer button[aria-label="Next page"]')
    assert next_btn is not None, "Next button should exist"
    next_btn.click()
    page.wait_for_timeout(500)

    # Verify Page 2 Cards Count
    cards_p2 = page.query_selector_all('#lfGridContainer > article')
    print(f"Page 2 cards count: {len(cards_p2)} (expected 11)")
    assert len(cards_p2) == 11, f"Expected 11 cards, got {len(cards_p2)}"

    pag_text_p2 = page.query_selector('#lfPaginationContainer').inner_text()
    print(f"Page 2 Pagination text: {pag_text_p2}")
    assert "13–23 of 23" in pag_text_p2, f"Expected '13–23 of 23' in {pag_text_p2}"

    page.query_selector('#lfPaginationContainer').scroll_into_view_if_needed()
    page.wait_for_timeout(300)
    # Screenshot Page 2
    page.screenshot(path=os.path.join(output_dir, "lost_found_page2_restitems.png"))

    # 3. Click Previous Page
    prev_btn = page.query_selector('#lfPaginationContainer button[aria-label="Previous page"]')
    assert prev_btn is not None, "Previous button should exist"
    prev_btn.click()
    page.wait_for_timeout(500)

    cards_p1_return = page.query_selector_all('#lfGridContainer > article')
    print(f"Returned to Page 1 cards count: {len(cards_p1_return)} (expected 12)")
    assert len(cards_p1_return) == 12

    # 4. Switch to List View
    list_btn = page.query_selector('#viewBtnList')
    if list_btn:
        list_btn.click()
        page.wait_for_timeout(500)
        list_rows = page.query_selector_all('#lfGridContainer > article')
        print(f"List view Page 1 rows count: {len(list_rows)} (expected 12)")
        assert len(list_rows) == 12
        page.screenshot(path=os.path.join(output_dir, "lost_found_list_view_12rows.png"))

    # 5. Mobile view test
    page.set_viewport_size({'width': 375, 'height': 812})
    page.wait_for_timeout(500)
    page.query_selector('#lfPaginationContainer').scroll_into_view_if_needed()
    page.wait_for_timeout(300)
    page.screenshot(path=os.path.join(output_dir, "lost_found_mobile_pagination.png"))

    print(f"Console errors: {errors}")
    assert len(errors) == 0, f"Errors found: {errors}"
    browser.close()

print("All pagination tests passed successfully!")
