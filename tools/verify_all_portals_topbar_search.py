from playwright.sync_api import sync_playwright

urls = [
    'http://127.0.0.1:3000/pages/shared/department.html?id=english&portal=student',
    'http://127.0.0.1:3000/pages/shared/departments.html?portal=student',
    'http://127.0.0.1:3000/pages/student/student.html',
    'http://127.0.0.1:3000/pages/student/student-profile.html',
    'http://127.0.0.1:3000/pages/shared/announcements.html?portal=student',
]

with sync_playwright() as p:
    browser = p.chromium.launch()
    all_passed = True
    
    for url in urls:
        page = browser.new_page(viewport={'width': 1440, 'height': 900})
        page.goto(url, wait_until='networkidle')
        page.wait_for_timeout(400)
        
        sw = page.locator('.ngis-nav-search-wrap:visible, .htb-search-wrap:visible').first
        if sw.count() > 0:
            bg = sw.evaluate('el => window.getComputedStyle(el).backgroundColor')
            radius = sw.evaluate('el => window.getComputedStyle(el).borderRadius')
            height = sw.evaluate('el => window.getComputedStyle(el).height')
            
            # Check kbd badge
            kbd = sw.locator('kbd').first
            kbd_bg = kbd.evaluate('el => window.getComputedStyle(el).backgroundColor') if kbd.count() > 0 else 'none'
            
            # Transparent means rgba(0, 0, 0, 0)
            is_transparent = (bg == 'rgba(0, 0, 0, 0)')
            print(f"[{url.split('/')[-1]}] bg={bg} (transparent={is_transparent}), radius={radius}, height={height}, kbd_bg={kbd_bg}")
            if not is_transparent:
                all_passed = False
        else:
            print(f"[{url.split('/')[-1]}] No topbar search found")
        page.close()
        
    print(f"\nALL PAGES TOPBAR SEARCH TRANSPARENT: {'PASSED' if all_passed else 'FAILED'}")
    browser.close()
