from playwright.sync_api import sync_playwright

viewports = [
    ('mobile_320', 320, 640),
    ('mobile_375', 375, 667),
    ('mobile_390', 390, 844),
    ('mobile_430', 430, 932),
    ('tablet_768', 768, 1024),
    ('desktop_1024', 1024, 768),
    ('desktop_1440', 1440, 900),
    ('desktop_1920', 1920, 1080)
]

with sync_playwright() as p:
    browser = p.chromium.launch()
    print("=== TESTING PORTAL VIEW ===")
    for name, w, h in viewports:
        page = browser.new_page(viewport={'width': w, 'height': h})
        page.goto('http://127.0.0.1:3000/pages/shared/announcements.html?portal=student', wait_until='networkidle')
        
        overflow = page.evaluate('''() => {
            const doc = document.documentElement;
            const body = document.body;
            return {
                docScroll: doc.scrollWidth,
                docClient: doc.clientWidth,
                bodyScroll: body.scrollWidth,
                bodyClient: body.clientWidth,
                hasOverflow: doc.scrollWidth > doc.clientWidth || body.scrollWidth > body.clientWidth
            };
        }''')
        
        # Check controls bar
        controls = page.evaluate('''() => {
            const search = document.querySelector('.ann-controls-bar .ngis-search');
            const sort = document.querySelector('#annSort');
            const filter = document.querySelector('#annFilterToggle');
            const hero = document.querySelector('#annHeroWrap');
            return {
                searchW: search ? search.offsetWidth : 0,
                sortW: sort ? sort.offsetWidth : 0,
                filterW: filter ? filter.offsetWidth : 0,
                heroW: hero ? hero.offsetWidth : 0
            };
        }''')
        
        print(f"{name} ({w}x{h}): overflow={overflow['hasOverflow']}, searchWidth={controls['searchW']}, heroWidth={controls['heroW']}")
        if name in ['mobile_375', 'tablet_768', 'desktop_1440']:
            page.screenshot(path=f"C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/announcements_{name}.png")
            
    print("\n=== TESTING ARTICLE READING VIEW ===")
    for name, w, h in [('article_mobile_375', 375, 667), ('article_tablet_768', 768, 1024), ('article_desktop_1440', 1440, 900)]:
        page = browser.new_page(viewport={'width': w, 'height': h})
        page.goto('http://127.0.0.1:3000/pages/shared/announcements.html?portal=student', wait_until='networkidle')
        
        # Click first article
        page.evaluate("() => { if (typeof openArticle === 'function' && ARTICLES && ARTICLES.length) openArticle(ARTICLES[0].id); }")
        page.wait_for_timeout(500)
        
        art_overflow = page.evaluate('''() => {
            const doc = document.documentElement;
            const body = document.body;
            const art = document.getElementById('annArticle');
            return {
                docScroll: doc.scrollWidth,
                docClient: doc.clientWidth,
                artW: art ? art.offsetWidth : 0,
                hasOverflow: doc.scrollWidth > doc.clientWidth || body.scrollWidth > body.clientWidth
            };
        }''')
        print(f"{name} ({w}x{h}): article overflow={art_overflow['hasOverflow']}, client={art_overflow['docClient']}")
        page.screenshot(path=f"C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/{name}.png")

    browser.close()
print("All responsive tests complete!")
