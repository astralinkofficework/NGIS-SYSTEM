import json
from playwright.sync_api import sync_playwright

PAGES = [
    ("student_services", "http://127.0.0.1:3000/pages/student/student-services.html"),
    ("student_dashboard", "http://127.0.0.1:3000/pages/student/student.html"),
    ("student_timetable", "http://127.0.0.1:3000/pages/student/student-timetable.html"),
    ("admin_dashboard", "http://127.0.0.1:3000/pages/admin/admin.html"),
    ("teacher_dashboard", "http://127.0.0.1:3000/pages/teacher/teacher.html"),
    ("principal_dashboard", "http://127.0.0.1:3000/pages/principal/principal.html")
]

def inspect():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()
        
        for name, url in PAGES:
            print(f"\n=== Inspecting {name} ({url}) ===")
            page.goto(url, wait_until="networkidle")
            page.wait_for_timeout(300)
            
            nav_info = page.evaluate('''() => {
                const nav = document.getElementById('ngisGlobalNavbar');
                if (!nav) return { exists: false };
                const cs = window.getComputedStyle(nav);
                const rect = nav.getBoundingClientRect();
                
                // Find next element
                let next = nav.nextElementSibling;
                while (next && (next.tagName === 'SCRIPT' || next.tagName === 'LINK')) {
                    next = next.nextElementSibling;
                }
                const nextRect = next ? next.getBoundingClientRect() : null;
                const nextTag = next ? next.tagName : null;
                const nextClass = next ? next.className : null;
                
                // Find hero
                const hero = document.querySelector('.hero, #heroBanner');
                const heroRect = hero ? hero.getBoundingClientRect() : null;
                const heroTitle = hero ? hero.querySelector('.hero-title, h1') : null;
                const heroTitleRect = heroTitle ? heroTitle.getBoundingClientRect() : null;
                
                return {
                    exists: true,
                    position: cs.position,
                    top: cs.top,
                    marginTop: cs.marginTop,
                    height: rect.height,
                    navY: rect.y,
                    navBottom: rect.bottom,
                    isSticky: cs.position === 'sticky' || cs.position === 'fixed',
                    onHeroClass: nav.classList.contains('ngis-navbar-on-hero'),
                    nextTag: nextTag,
                    nextClass: nextClass,
                    nextY: nextRect ? nextRect.y : null,
                    heroY: heroRect ? heroRect.y : null,
                    heroBottom: heroRect ? heroRect.bottom : null,
                    heroTitleText: heroTitle ? heroTitle.textContent.trim() : null,
                    heroTitleY: heroTitleRect ? heroTitleRect.y : null,
                    overlapTitle: heroTitleRect ? (heroTitleRect.y < rect.bottom) : false
                };
            }''')
            print(json.dumps(nav_info, indent=2))
            page.screenshot(path=f"test_artifacts/topbar_{name}_initial.png")
            
            # Now scroll down 300px and check if navbar follows or scrolls away
            page.evaluate("window.scrollBy(0, 300)")
            page.wait_for_timeout(200)
            
            scroll_info = page.evaluate('''() => {
                const nav = document.getElementById('ngisGlobalNavbar');
                if (!nav) return {};
                const rect = nav.getBoundingClientRect();
                return {
                    scrollY: window.scrollY,
                    navY: rect.y,
                    navVisibleInViewport: rect.bottom > 0
                };
            }''')
            print("After scrollBy(0, 300):", scroll_info)
            page.screenshot(path=f"test_artifacts/topbar_{name}_scrolled.png")
            
        browser.close()

if __name__ == "__main__":
    inspect()
