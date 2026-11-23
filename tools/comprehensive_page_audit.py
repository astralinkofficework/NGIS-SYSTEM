import os
from playwright.sync_api import sync_playwright

pages_to_test = [
    ("student-services", "http://127.0.0.1:3000/pages/student/student-services.html"),
    ("student-attendance", "http://127.0.0.1:3000/pages/student/student-attendance.html"),
    ("student-calendar", "http://127.0.0.1:3000/pages/student/student-calendar.html"),
    ("announcements", "http://127.0.0.1:3000/pages/shared/announcements.html?portal=student"),
    ("student-timetable", "http://127.0.0.1:3000/pages/student/student-timetable.html"),
    ("student-exams", "http://127.0.0.1:3000/pages/student/student-exams.html"),
    ("student-grades", "http://127.0.0.1:3000/pages/student/student-grades.html"),
    ("student-assignments", "http://127.0.0.1:3000/pages/student/student-assignments.html"),
    ("student-lost-found", "http://127.0.0.1:3000/pages/student/student-lost-found.html"),
    ("student-dashboard", "http://127.0.0.1:3000/pages/student/student.html")
]

results = []

with sync_playwright() as p:
    browser = p.chromium.launch()
    for name, url in pages_to_test:
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.goto(url, wait_until="networkidle")
        page.wait_for_timeout(500)
        
        data = page.evaluate('''() => {
            const nav = document.getElementById('ngisGlobalNavbar');
            const hero = document.getElementById('heroBanner') || document.querySelector('.hero');
            const content = document.querySelector('.subpage-container, .cal-workspace, #annPortal, .main > div:not(.hero)');
            
            const navBox = nav ? nav.getBoundingClientRect() : null;
            const heroBox = hero ? hero.getBoundingClientRect() : null;
            const contentBox = content ? content.getBoundingClientRect() : null;
            
            const navStyle = nav ? window.getComputedStyle(nav) : null;
            const heroStyle = hero ? window.getComputedStyle(hero) : null;
            
            // Check text contrast on nav
            const brandTitle = nav ? nav.querySelector('.ngis-nav-brand-title') : null;
            const brandColor = brandTitle ? window.getComputedStyle(brandTitle).color : null;
            
            // Check hero text
            const heroTitle = hero ? hero.querySelector('.hero-title') : null;
            const heroTitleColor = heroTitle ? window.getComputedStyle(heroTitle).color : null;
            
            // Check gap: distance between bottom of hero and top of content
            let gap = null;
            let overlap = null;
            if (heroBox && contentBox) {
                // If contentBox.top < heroBox.bottom, it is overlapping!
                overlap = Math.round(heroBox.bottom - contentBox.top);
                gap = Math.round(contentBox.top - heroBox.bottom);
            }
            
            // Check distance between nav and hero:
            let navHeroGap = null;
            if (navBox && heroBox) {
                navHeroGap = Math.round(heroBox.top - navBox.bottom);
            }
            
            return {
                hasNav: !!nav,
                navBg: navStyle ? navStyle.backgroundColor : null,
                navClass: nav ? nav.className : null,
                brandColor: brandColor,
                hasHero: !!hero,
                heroBg: heroStyle ? heroStyle.backgroundColor : null,
                heroTitle: heroTitle ? heroTitle.textContent.trim() : null,
                heroTitleColor: heroTitleColor,
                heroHeight: heroBox ? Math.round(heroBox.height) : null,
                navHeroGap: navHeroGap,
                overlap: overlap,
                contentTop: contentBox ? Math.round(contentBox.top) : null
            };
        }''')
        data['name'] = name
        results.append(data)
        page.close()
    browser.close()

print(f"{'PAGE':<22} | {'NAV BG':<18} | {'NAV COLOR':<18} | {'NAV-HERO GAP':<12} | {'HERO BG':<18} | {'HERO TITLE':<20} | {'OVERLAP'}")
print("-" * 125)
for r in results:
    nav_bg = r['navBg'] or 'None'
    brand = r['brandColor'] or 'None'
    nh_gap = str(r['navHeroGap']) if r['navHeroGap'] is not None else 'N/A'
    hero_bg = r['heroBg'] or 'None'
    ht = (r['heroTitle'] or 'None')[:18]
    ov = str(r['overlap']) + 'px' if r['overlap'] is not None else 'N/A'
    print(f"{r['name']:<22} | {nav_bg:<18} | {brand:<18} | {nh_gap:<12} | {hero_bg:<18} | {ht:<20} | {ov}")
