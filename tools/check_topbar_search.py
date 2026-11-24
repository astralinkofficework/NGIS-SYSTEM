from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/shared/department.html?id=english&portal=student', wait_until='networkidle')
    page.wait_for_timeout(500)
    
    search_wrap = page.locator('.htb-search-wrap, .ngis-search, .ngis-nav-search-wrap').all()
    print('Search wraps found:', len(search_wrap))
    for i, sw in enumerate(search_wrap):
        cls = sw.get_attribute('class')
        tag = sw.evaluate('el => el.tagName')
        vis = sw.is_visible()
        bg = sw.evaluate('el => window.getComputedStyle(el).backgroundColor')
        border = sw.evaluate('el => window.getComputedStyle(el).border')
        print(f'[{i}] <{tag} class="{cls}"> visible={vis} bg={bg} border={border}')

    # Let's also check the actual navbar element
    navbar = page.locator('#heroBanner, .hero, .ngis-navbar, header').all()
    print('Headers found:', len(navbar))
    for i, nb in enumerate(navbar):
        cid = nb.get_attribute('id')
        cls = nb.get_attribute('class')
        print(f'Header [{i}]: id={cid} class={cls}')

    # Screenshot the top 80px
    page.screenshot(path='tools/department_topbar_actual.png', clip={'x': 0, 'y': 0, 'width': 1440, 'height': 80})
    browser.close()
