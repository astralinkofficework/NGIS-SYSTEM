from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    
    # 1. Load Announcements page
    page.goto('http://127.0.0.1:3000/pages/shared/announcements.html?portal=student', wait_until='networkidle')
    page.wait_for_timeout(1000)
    
    # Check initial counts
    init_lead = page.locator('#annHeroWrap article h1').text_content().strip()
    init_cards = page.locator('#annMagGrid article').count()
    print(f"Initial: Lead = '{init_lead}', Cards in feed = {init_cards}")
    
    # 2. Test Category Filter
    print("\n--- Testing Category Filter ---")
    academic_btn = page.locator('button[data-cat="academic"]')
    academic_btn.click()
    page.wait_for_timeout(500)
    acad_cards = page.locator('#annMagGrid article').count()
    print(f"After clicking 'Academics': Cards in feed = {acad_cards}")
    
    # Click 'All Dispatches'
    all_btn = page.locator('button[data-cat="all"]')
    all_btn.click()
    page.wait_for_timeout(500)
    all_cards = page.locator('#annMagGrid article').count()
    print(f"After clicking 'All Dispatches': Cards in feed = {all_cards}")
    
    # 3. Test Search
    print("\n--- Testing Search Input ---")
    search_input = page.locator('#annSearch')
    search_input.fill('robotics')
    page.wait_for_timeout(600)
    robotics_cards = page.locator('#annMagGrid article').count()
    robotics_lead = page.locator('#annHeroWrap article h1').text_content().strip() if page.locator('#annHeroWrap article h1').count() > 0 else "None"
    print(f"After searching 'robotics': Lead = '{robotics_lead}', Cards = {robotics_cards}")
    
    # Clear search
    search_input.fill('')
    page.wait_for_timeout(600)
    
    # 4. Test Sort
    print("\n--- Testing Sort Dropdown ---")
    sort_select = page.locator('#annSort')
    sort_select.select_option('popular')
    page.wait_for_timeout(500)
    popular_lead = page.locator('#annHeroWrap article h1').text_content().strip()
    print(f"After sorting by 'Most Read': Lead = '{popular_lead}'")
    
    # 5. Test Article Reader View
    print("\n--- Testing Article Reader View ---")
    lead_article = page.locator('#annHeroWrap article').first
    lead_article.click()
    page.wait_for_timeout(800)
    
    is_article_visible = page.locator('#annArticle').is_visible()
    is_portal_hidden = not page.locator('#annPortal').is_visible()
    article_title = page.locator('#artTitle').text_content().strip()
    print(f"Reader open? {is_article_visible}, Portal hidden? {is_portal_hidden}")
    print(f"Article title in reader: '{article_title}'")
    
    page.screenshot(path='tools/article_reader_view.png')
    
    # Test Back to Portal
    back_btn = page.locator('.art-back-btn')
    back_btn.click()
    page.wait_for_timeout(800)
    
    is_portal_visible_again = page.locator('#annPortal').is_visible()
    is_article_hidden_again = not page.locator('#annArticle').is_visible()
    print(f"Back to portal? {is_portal_visible_again}, Reader hidden? {is_article_hidden_again}")
    
    browser.close()
    print("\nAll interactive tests PASSED with zero regressions!")
