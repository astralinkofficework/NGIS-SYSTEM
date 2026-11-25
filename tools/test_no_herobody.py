from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    
    for page_name in ['student-notifications.html', 'student-profile.html']:
        page = browser.new_page(viewport={'width': 1440, 'height': 900})
        page.goto(f'http://127.0.0.1:3000/pages/student/{page_name}', wait_until='networkidle')
        page.wait_for_timeout(500)
        
        # Simulate showHeroBody: false
        page.evaluate('''() => {
            const body = document.querySelector('.hero-body');
            if (body) body.remove();
            const hero = document.querySelector('.hero');
            if (hero) {
                hero.classList.add('hero-subpage-strip');
                let strip = hero.querySelector('.hero-strip');
                if (!strip) {
                    strip = document.createElement('div');
                    strip.className = 'hero-strip';
                    strip.setAttribute('aria-hidden', 'true');
                    hero.appendChild(strip);
                }
            }
        }''')
        page.wait_for_timeout(300)
        
        hero_box = page.locator('header.hero, .hero').first.bounding_box()
        subpage = page.locator('.subpage-container').first.bounding_box()
        print(f'=== {page_name} ===')
        print('Hero box:', hero_box)
        print('Subpage box:', subpage)
        if hero_box and subpage:
            hero_bottom = hero_box['y'] + hero_box['height']
            overlap = hero_bottom - subpage['y']
            print(f'Hero Bottom: {hero_bottom}, Subpage Top: {subpage["y"]}, Overlap: {overlap}')
            
        page.screenshot(path=f'test_no_herobody_{page_name}.png')
        
    browser.close()
    print('Testing complete')
