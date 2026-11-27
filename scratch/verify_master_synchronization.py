import os
import sys
import time
from playwright.sync_api import sync_playwright

BASE_URL = "http://127.0.0.1:3000"
ARTIFACTS_DIR = r"C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536"

PAGES_TO_TEST = [
    {"url": f"{BASE_URL}/pages/student/student.html", "portal": "student", "title": "Student Dashboard"},
    {"url": f"{BASE_URL}/pages/student/student-grades.html?dept=english", "portal": "student", "title": "Student Grades"},
    {"url": f"{BASE_URL}/pages/student/student-exams.html?dept=english&portal=student", "portal": "student", "title": "Student Exams"},
    {"url": f"{BASE_URL}/pages/student/student-notebook.html", "portal": "student", "title": "Student Notebook"},
    {"url": f"{BASE_URL}/pages/teacher/teacher.html", "portal": "teacher", "title": "Teacher Dashboard"},
    {"url": f"{BASE_URL}/pages/teacher/teacher-roster.html", "portal": "teacher", "title": "Teacher Roster"},
    {"url": f"{BASE_URL}/pages/principal/principal.html", "portal": "principal", "title": "Principal Dashboard"},
    {"url": f"{BASE_URL}/pages/principal/principal-lost-found.html", "portal": "principal", "title": "Principal Lost & Found"},
    {"url": f"{BASE_URL}/pages/admin/admin.html", "portal": "admin", "title": "Admin Dashboard"},
    {"url": f"{BASE_URL}/pages/admin/admin-courses.html", "portal": "admin", "title": "Admin Courses"},
    {"url": f"{BASE_URL}/PAGE_TEMPLATE.html", "portal": "student", "title": "Page Template"},
]

VIEWPORTS = [
    {"name": "320px (Small Phone)", "width": 320, "height": 650},
    {"name": "375px (iPhone SE)", "width": 375, "height": 667},
    {"name": "768px (Tablet Portrait)", "width": 768, "height": 1024},
    {"name": "1024px (Tablet Landscape)", "width": 1024, "height": 768},
    {"name": "1440px (Desktop Full)", "width": 1440, "height": 900},
]

results = {
    "total_checks": 0,
    "passed_checks": 0,
    "failed_checks": 0,
    "details": []
}

def log_check(test_name, passed, detail=""):
    results["total_checks"] += 1
    if passed:
        results["passed_checks"] += 1
        print(f"  [PASS] {test_name}: {detail}")
    else:
        results["failed_checks"] += 1
        print(f"  [FAIL] {test_name}: {detail}")
    results["details"].append({"name": test_name, "passed": passed, "detail": detail})

def run_tests():
    print("=================================================================")
    print("NGIS MASTER SYNCHRONIZATION PLAYWRIGHT VERIFICATION SUITE")
    print("=================================================================")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()

        # Capture console errors
        console_errors = []
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)

        # -------------------------------------------------------------
        # TEST SUITE 1: Desktop Sidebar Collapse & Full Workspace Expansion
        # -------------------------------------------------------------
        print("\n--- Test Suite 1: Desktop Sidebar Collapse & Expansion ---")
        page.set_viewport_size({"width": 1440, "height": 900})
        for test_page in [PAGES_TO_TEST[0], PAGES_TO_TEST[4], PAGES_TO_TEST[6], PAGES_TO_TEST[8]]:
            print(f"\nChecking Desktop Sidebar on {test_page['title']} ({test_page['url']})...")
            page.goto(test_page["url"], wait_until="networkidle", timeout=15000)
            page.wait_for_timeout(500)

            # 1.1 Verify initial expanded sidebar width
            sidebar = page.locator("#sidebar")
            main = page.locator("#mainContent, .main, main").first
            
            sb_box = sidebar.bounding_box()
            main_box = main.bounding_box()
            
            has_sidebar = sb_box is not None and sb_box["width"] > 200
            log_check(f"{test_page['title']} Initial Sidebar Width", has_sidebar, f"Width: {sb_box['width'] if sb_box else 0}px")

            # 1.2 Trigger desktop collapse via topbar menu button or collapse button
            toggle_btn = page.locator("#menuBtn, #htbHamburger, .htb-hamburger, [data-action='toggle-sidebar']").first
            if toggle_btn.is_visible():
                toggle_btn.click()
                page.wait_for_timeout(400)
                
                # Check sidebar is collapsed completely (0px width or offscreen)
                is_collapsed = page.evaluate("""() => {
                    const sb = document.querySelector('#sidebar');
                    if (!sb) return false;
                    const style = window.getComputedStyle(sb);
                    const rect = sb.getBoundingClientRect();
                    return sb.classList.contains('collapsed') && (rect.width === 0 || style.visibility === 'hidden' || style.display === 'none' || rect.right <= 0);
                }""")
                log_check(f"{test_page['title']} Sidebar Completely Hidden (No Icon Rail)", is_collapsed)

                # Check main content expands to full width
                main_expanded = page.evaluate("""() => {
                    const m = document.querySelector('#mainContent, .main, main');
                    if (!m) return false;
                    const style = window.getComputedStyle(m);
                    const rect = m.getBoundingClientRect();
                    return rect.left < 50 && rect.width >= (window.innerWidth - 30);
                }""")
                log_check(f"{test_page['title']} Main Content Expands to 100% Workspace", main_expanded)

                # 1.3 Reopen sidebar via topbar toggle button
                toggle_btn.click()
                page.wait_for_timeout(400)
                is_reopened = page.evaluate("""() => {
                    const sb = document.querySelector('#sidebar');
                    return sb && !sb.classList.contains('collapsed');
                }""")
                log_check(f"{test_page['title']} Sidebar Re-expands via Topbar Button", is_reopened)

        # -------------------------------------------------------------
        # TEST SUITE 2: Multi-Viewport Responsive Layout & Zero Horizontal Scroll
        # -------------------------------------------------------------
        print("\n--- Test Suite 2: Multi-Viewport Responsive Layout & Zero Horizontal Scroll ---")
        for vp in VIEWPORTS:
            page.set_viewport_size({"width": vp["width"], "height": vp["height"]})
            print(f"\nEvaluating Viewport {vp['name']} ({vp['width']}x{vp['height']})...")

            for test_page in [PAGES_TO_TEST[0], PAGES_TO_TEST[1], PAGES_TO_TEST[4], PAGES_TO_TEST[8]]:
                page.goto(test_page["url"], wait_until="networkidle", timeout=15000)
                page.wait_for_timeout(500)

                # Verify zero horizontal overflow
                overflow_x = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth")
                scroll_w = page.evaluate("() => document.documentElement.scrollWidth")
                log_check(
                    f"{test_page['title']} at {vp['width']}px Zero Overflow",
                    not overflow_x,
                    f"ScrollWidth: {scroll_w}px vs Viewport: {vp['width']}px"
                )

                # If mobile (<= 768px), check hamburger button exists and mobile bottom nav is mounted
                if vp["width"] <= 768:
                    has_hamburger = page.evaluate("""() => {
                        const candidates = Array.from(document.querySelectorAll("#ngisMobileMenuBtn, #menuBtn, #htbHamburger, .htb-hamburger, .hamburger-btn, [data-action='toggle-sidebar']"));
                        const visible = candidates.find(b => b.offsetWidth > 0 && b.offsetHeight > 0);
                        return Boolean(visible);
                    }""")
                    log_check(f"{test_page['title']} at {vp['width']}px Hamburger Button Present & Sized", has_hamburger)

                    # Check mobile bottom nav exists and has 4-5 items
                    bnav_info = page.evaluate("""() => {
                        const bn = document.querySelector("#ngisChipDock, #mobBottomNav, .mob-bottomnav, .bottomnav, .ngis-chip-dock");
                        if (!bn) return { exists: false, count: 0 };
                        const items = bn.querySelectorAll(".ngis-chip-item, .mob-bn-item, .bn-item, a");
                        const style = window.getComputedStyle(bn);
                        return { exists: true, count: items.length, visible: style.display !== 'none' && style.visibility !== 'hidden' };
                    }""")
                    log_check(
                        f"{test_page['title']} at {vp['width']}px Mobile Bottom Nav",
                        bnav_info["exists"] and bnav_info["count"] >= 4,
                        f"Items count: {bnav_info['count']}"
                    )

        # -------------------------------------------------------------
        # TEST SUITE 3: Global Button Solid Background Hierarchy
        # -------------------------------------------------------------
        print("\n--- Test Suite 3: Global Button Solid Background Hierarchy ---")
        page.set_viewport_size({"width": 1440, "height": 900})
        for test_page in [PAGES_TO_TEST[0], PAGES_TO_TEST[1], PAGES_TO_TEST[3], PAGES_TO_TEST[4], PAGES_TO_TEST[8]]:
            page.goto(test_page["url"], wait_until="networkidle", timeout=15000)
            page.wait_for_timeout(400)

            btn_eval = page.evaluate("""() => {
                const btns = Array.from(document.querySelectorAll('button.btn, a.btn, .btn-primary, .btn-secondary, button:not([class*="icon"]):not(#menuBtn):not(#htbHamburger):not(.htb-ctrl-btn)'));
                let solidPrimary = 0;
                let solidSecondary = 0;
                let outlineOnly = 0;
                
                btns.forEach(b => {
                    const s = window.getComputedStyle(b);
                    const bg = s.backgroundColor;
                    const isTransparent = bg === 'rgba(0, 0, 0, 0)' || bg === 'transparent';
                    if (b.classList.contains('btn-primary') || b.classList.contains('ngis-btn-primary') || bg.includes('23, 107, 69') || bg.includes('15, 81, 50')) {
                        solidPrimary++;
                    } else if (b.classList.contains('btn-secondary') || b.classList.contains('ngis-btn-secondary') || (!isTransparent && bg !== 'rgba(0, 0, 0, 0)')) {
                        solidSecondary++;
                    } else if (isTransparent && b.offsetWidth > 60) {
                        outlineOnly++;
                    }
                });
                return { total: btns.length, solidPrimary, solidSecondary, outlineOnly };
            }""")
            log_check(
                f"{test_page['title']} Solid Button Hierarchy",
                btn_eval["solidPrimary"] > 0 or btn_eval["solidSecondary"] > 0,
                f"Primary: {btn_eval['solidPrimary']}, Secondary: {btn_eval['solidSecondary']}, OutlineOnly: {btn_eval['outlineOnly']}"
            )

        # -------------------------------------------------------------
        # TEST SUITE 4: Strict NO BOLD Typography Verification
        # -------------------------------------------------------------
        print("\n--- Test Suite 4: Strict NO BOLD Typography Verification ---")
        for test_page in [PAGES_TO_TEST[0], PAGES_TO_TEST[1], PAGES_TO_TEST[2], PAGES_TO_TEST[4], PAGES_TO_TEST[6], PAGES_TO_TEST[8]]:
            page.goto(test_page["url"], wait_until="networkidle", timeout=15000)
            page.wait_for_timeout(300)

            bold_count = page.evaluate("""() => {
                const elements = Array.from(document.querySelectorAll('h1, h2, h3, h4, h5, h6, .btn, .nav-link, .hero-title, .hero-date, .badge'));
                let heavyCount = 0;
                elements.forEach(el => {
                    const s = window.getComputedStyle(el);
                    const w = parseInt(s.fontWeight, 10);
                    if (w > 500) {
                        heavyCount++;
                    }
                });
                return heavyCount;
            }""")
            log_check(f"{test_page['title']} NO BOLD Compliance (fontWeight <= 500)", bold_count == 0, f"Heavy weight elements (>500): {bold_count}")

        # -------------------------------------------------------------
        # TEST SUITE 5: Seamless SPA Navigation & Top Progress Bar
        # -------------------------------------------------------------
        print("\n--- Test Suite 5: Seamless SPA Navigation & Top Progress Bar ---")
        page.set_viewport_size({"width": 1440, "height": 900})
        page.goto(f"{BASE_URL}/pages/student/student.html", wait_until="networkidle")
        page.wait_for_timeout(800)

        # 5.1 Trigger SPA navigation to student-grades.html
        has_nav = page.evaluate("() => Boolean(window.NGISNav || window.NGISRouter)")
        log_check("Global SPA Router Mounted on Window", has_nav)
        
        # Trigger navigation with absolute URL
        page.evaluate("() => { const n = window.NGISNav || window.NGISRouter; if (n) n.navigate('/pages/student/student-grades.html?dept=english'); }")
        page.wait_for_timeout(1500)
        
        curr_url = page.url
        navigated_grades = "student-grades.html" in curr_url
        has_progress = page.evaluate("() => Boolean(document.getElementById('ngisProgress'))")
        log_check("Seamless SPA Navigation to Student Grades", navigated_grades, f"Current URL: {curr_url}")
        log_check("Global Top Progress Bar Element Active", has_progress)

        # 5.2 Trigger SPA navigation to student-notebook.html
        page.evaluate("() => { const n = window.NGISNav || window.NGISRouter; if (n) n.navigate('/pages/student/student-notebook.html'); }")
        page.wait_for_timeout(1500)
        curr_url2 = page.url
        navigated_notebook = "student-notebook.html" in curr_url2
        log_check("Seamless SPA Navigation to Student Notebook", navigated_notebook, f"Current URL: {curr_url2}")

        # -------------------------------------------------------------
        # TEST SUITE 6: Capture Verification Screenshots
        # -------------------------------------------------------------
        print("\n--- Test Suite 6: Capturing Portal Screenshots ---")
        screenshots_to_capture = [
            ("student_dashboard_1440.png", f"{BASE_URL}/pages/student/student.html", 1440, 900),
            ("student_dashboard_375.png", f"{BASE_URL}/pages/student/student.html", 375, 667),
            ("student_grades_1440.png", f"{BASE_URL}/pages/student/student-grades.html?dept=english", 1440, 900),
            ("student_grades_375.png", f"{BASE_URL}/pages/student/student-grades.html?dept=english", 375, 667),
            ("teacher_dashboard_1440.png", f"{BASE_URL}/pages/teacher/teacher.html", 1440, 900),
            ("teacher_dashboard_375.png", f"{BASE_URL}/pages/teacher/teacher.html", 375, 667),
            ("principal_dashboard_1440.png", f"{BASE_URL}/pages/principal/principal.html", 1440, 900),
            ("principal_dashboard_375.png", f"{BASE_URL}/pages/principal/principal.html", 375, 667),
            ("admin_dashboard_1440.png", f"{BASE_URL}/pages/admin/admin.html", 1440, 900),
            ("admin_dashboard_375.png", f"{BASE_URL}/pages/admin/admin.html", 375, 667),
            ("page_template_1440.png", f"{BASE_URL}/PAGE_TEMPLATE.html", 1440, 900),
        ]

        for filename, url, w, h in screenshots_to_capture:
            page.set_viewport_size({"width": w, "height": h})
            page.goto(url, wait_until="networkidle", timeout=15000)
            page.wait_for_timeout(400)
            target_path = os.path.join(ARTIFACTS_DIR, filename)
            page.screenshot(path=target_path)
            print(f"Captured: {filename} ({w}x{h})")

        # Capture Desktop Sidebar Collapsed View
        page.set_viewport_size({"width": 1440, "height": 900})
        page.goto(f"{BASE_URL}/pages/student/student.html", wait_until="networkidle")
        page.evaluate("() => window.setSidebarCollapsed && window.setSidebarCollapsed(true)")
        page.wait_for_timeout(400)
        page.screenshot(path=os.path.join(ARTIFACTS_DIR, "student_sidebar_collapsed_1440.png"))
        print("Captured: student_sidebar_collapsed_1440.png (Desktop Full Collapse)")

        browser.close()

    print("\n=================================================================")
    print(f"VERIFICATION SUMMARY: {results['passed_checks']} / {results['total_checks']} Passed ({results['failed_checks']} Failed)")
    print("=================================================================")
    return results["failed_checks"] == 0

if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
