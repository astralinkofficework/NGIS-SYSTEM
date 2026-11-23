import json
from playwright.sync_api import sync_playwright

VIEWPORTS = [
    ("mobile_320", 320, 600),
    ("mobile_375", 375, 667),
    ("mobile_430", 430, 932),
    ("tablet_768", 768, 1024),
    ("tablet_1024", 1024, 768),
    ("desktop_1440", 1440, 900),
    ("desktop_1920", 1920, 1080)
]

PAGES = [
    ("student_services", "http://127.0.0.1:3000/pages/student/student-services.html"),
    ("student_dashboard", "http://127.0.0.1:3000/pages/student/student.html"),
    ("student_timetable", "http://127.0.0.1:3000/pages/student/student-timetable.html"),
    ("admin_dashboard", "http://127.0.0.1:3000/pages/admin/admin.html"),
    ("teacher_dashboard", "http://127.0.0.1:3000/pages/teacher/teacher.html"),
    ("principal_dashboard", "http://127.0.0.1:3000/pages/principal/principal.html")
]

def verify_all():
    results = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        
        for vp_name, width, height in VIEWPORTS:
            results[vp_name] = {}
            context = browser.new_context(viewport={"width": width, "height": height})
            page = context.new_page()
            
            for page_name, url in PAGES:
                page.goto(url, wait_until="networkidle")
                page.wait_for_timeout(200)
                
                # Check initial state
                initial_info = page.evaluate('''() => {
                    const nav = document.getElementById('ngisGlobalNavbar');
                    if (!nav) return { exists: false };
                    const cs = window.getComputedStyle(nav);
                    const rect = nav.getBoundingClientRect();
                    
                    const hero = document.querySelector('.hero, #heroBanner');
                    // Find visible hero title if any
                    let heroTitle = null;
                    if (hero) {
                        const titles = Array.from(hero.querySelectorAll('.hero-title, h1'));
                        heroTitle = titles.find(t => {
                            const r = t.getBoundingClientRect();
                            return r.width > 0 && r.height > 0 && window.getComputedStyle(t).display !== 'none';
                        });
                    }
                    const heroTitleRect = heroTitle ? heroTitle.getBoundingClientRect() : null;
                    
                    return {
                        exists: true,
                        position: cs.position,
                        navY: rect.y,
                        navHeight: rect.height,
                        navBottom: rect.bottom,
                        heroTitleY: heroTitleRect ? heroTitleRect.y : null,
                        titleOverlapsNav: heroTitleRect ? (heroTitleRect.y < rect.bottom) : false,
                        isTransparent: cs.backgroundColor === 'rgba(0, 0, 0, 0)' || cs.backgroundColor === 'transparent',
                        onHero: nav.classList.contains('ngis-navbar-on-hero')
                    };
                }''')
                
                # Scroll down 300px
                page.evaluate("window.scrollBy(0, 300)")
                page.wait_for_timeout(150)
                
                scroll_info = page.evaluate('''() => {
                    const nav = document.getElementById('ngisGlobalNavbar');
                    if (!nav) return { exists: false };
                    const rect = nav.getBoundingClientRect();
                    return {
                        scrollY: window.scrollY,
                        navY: rect.y,
                        navVisible: rect.bottom > 0
                    };
                }''')
                
                results[vp_name][page_name] = {
                    "initial": initial_info,
                    "scrolled": scroll_info
                }
                
                # Take screenshot on 375, 768, 1440 for artifacts
                if vp_name in ["mobile_375", "tablet_768", "desktop_1440"] and page_name in ["student_services", "admin_dashboard", "student_timetable"]:
                    page.screenshot(path=f"test_artifacts/topbar_{page_name}_{vp_name}_scrolled.png")
                    # Scroll back up to 0 for initial screenshot
                    page.evaluate("window.scrollTo(0, 0)")
                    page.wait_for_timeout(150)
                    page.screenshot(path=f"test_artifacts/topbar_{page_name}_{vp_name}_initial.png")
            
            context.close()
        
        browser.close()
    
    print(json.dumps(results, indent=2))
    
    # Validation summary
    print("\n=== VALIDATION SUMMARY ===")
    all_passed = True
    for vp_name, pages in results.items():
        for page_name, data in pages.items():
            init = data["initial"]
            scrl = data["scrolled"]
            
            # Checks:
            # 1. nav exists
            # 2. position is relative (not sticky/fixed)
            # 3. title does NOT overlap nav initially
            # 4. when scrolled, nav is NOT visible (scrolled away naturally)
            if not init.get("exists"):
                print(f"FAIL: {vp_name} {page_name} - navbar missing")
                all_passed = False
            if init.get("position") != "relative":
                print(f"FAIL: {vp_name} {page_name} - position is {init.get('position')}, expected relative")
                all_passed = False
            if init.get("titleOverlapsNav"):
                print(f"FAIL: {vp_name} {page_name} - title overlaps nav initially!")
                all_passed = False
            if scrl.get("navVisible"):
                print(f"FAIL: {vp_name} {page_name} - nav still visible after scrolling 300px!")
                all_passed = False
    
    if all_passed:
        print("ALL VIEWPORT AND PAGE CHECKS PASSED PERFECTLY!")

if __name__ == "__main__":
    verify_all()
