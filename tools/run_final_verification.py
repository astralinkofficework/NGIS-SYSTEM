import os
from playwright.sync_api import sync_playwright
from PIL import Image

VIEWPORTS = [
    ('desktop_1440', 1440, 900),
    ('tablet_1024', 1024, 768),
    ('tablet_768', 768, 1024),
    ('mobile_375', 375, 812),
]

PAGES = [
    ('student-attendance.html', 'http://127.0.0.1:3000/pages/student/student-attendance.html'),
    ('student-timetable.html', 'http://127.0.0.1:3000/pages/student/student-timetable.html'),
    ('student-services.html', 'http://127.0.0.1:3000/pages/student/student-services.html'),
]

ARTIFACT_DIR = r"C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536"

with sync_playwright() as p:
    b = p.chromium.launch()
    for p_name, url in PAGES:
        prefix = p_name.replace('.html', '')
        print(f"\n=== Testing {p_name} ===")
        for vp_name, w, h in VIEWPORTS:
            page = b.new_page(viewport={"width": w, "height": h})
            page.goto(url, wait_until='networkidle')
            page.wait_for_timeout(500)
            
            shot_file = f"verified_{prefix}_{vp_name}.png"
            shot_path = os.path.join(ARTIFACT_DIR, shot_file)
            page.screenshot(path=shot_path)
            
            im = Image.open(shot_path)
            
            # Check navbar background color (at x=w//2 or x=100 depending on screen)
            x_test = min(100, w - 20)
            nav_bg = im.getpixel((x_test, 36))
            hero_bg = im.getpixel((x_test, 100))
            
            data = page.evaluate("""() => {
                const nav = document.getElementById('ngisGlobalNavbar');
                const hero = document.getElementById('heroBanner');
                const heroBody = hero ? hero.querySelector('.hero-body') : null;
                const sub = document.querySelector('.subpage-container');
                const heroText = hero ? hero.querySelector('.hero-text') : null;
                
                const navRect = nav ? nav.getBoundingClientRect() : null;
                const heroRect = hero ? hero.getBoundingClientRect() : null;
                const subRect = sub ? sub.getBoundingClientRect() : null;
                const textRect = heroText ? heroText.getBoundingClientRect() : null;
                
                return {
                    navClasses: nav ? nav.className : null,
                    navBg: nav ? window.getComputedStyle(nav).backgroundColor : null,
                    heroBg: hero ? window.getComputedStyle(hero).backgroundColor : null,
                    coversText: (textRect && subRect) ? subRect.top < textRect.bottom : false,
                    clearance: (textRect && subRect) ? (subRect.top - textRect.bottom) : null
                };
            }""")
            
            print(f"[{vp_name}] Nav pixel: {nav_bg}, Hero pixel: {hero_bg}, Clearance: {data['clearance']}px, Covers: {data['coversText']}")
            page.close()
    b.close()
