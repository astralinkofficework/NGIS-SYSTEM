import sys
import time
from playwright.sync_api import sync_playwright

VIEWPORTS = [
    {"name": "mobile_320", "width": 320, "height": 700},
    {"name": "mobile_375", "width": 375, "height": 812},
    {"name": "mobile_390", "width": 390, "height": 844},
    {"name": "mobile_430", "width": 430, "height": 932},
    {"name": "tablet_768", "width": 768, "height": 1024},
    {"name": "tablet_1024", "width": 1024, "height": 768},
    {"name": "desktop_1440", "width": 1440, "height": 900},
    {"name": "desktop_1920", "width": 1920, "height": 1080},
]

PAGES_TO_VERIFY = [
    ("http://127.0.0.1:3000/pages/shared/departments.html?portal=student", "#dept-search"),
    ("http://127.0.0.1:3000/pages/student/student-services.html", "#mobileSearchInput"),
    ("http://127.0.0.1:3000/pages/student/student-lost-found.html", "#lfSearchInput"),
    ("http://127.0.0.1:3000/pages/teacher/teacher-roster.html", "#rosterSearchInput"),
    ("http://127.0.0.1:3000/pages/teacher/teacher-services.html", "#searchInput"),
    ("http://127.0.0.1:3000/pages/principal/principal-classes.html", "#classSearchInput"),
    ("http://127.0.0.1:3000/pages/principal/principal-departments.html", "#deptSearchInput"),
    ("http://127.0.0.1:3000/pages/admin/admin-campus.html", "#campusSearchInput"),
    ("http://127.0.0.1:3000/pages/admin/admin-classes.html", "#classSearchInput"),
    ("http://127.0.0.1:3000/pages/shared/announcements.html?portal=student", "#annSearch"),
    ("http://127.0.0.1:3000/pages/student/student.html", "#htbSearchInput"),
]

def run_tests():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()

        total_checks = 0
        passed_checks = 0
        failed_checks = []

        print("=== 1. Testing Search Dimensions & Styling Across All 8 Viewports ===")
        for vp in VIEWPORTS:
            page.set_viewport_size({"width": vp["width"], "height": vp["height"]})
            subset = [
                "http://127.0.0.1:3000/pages/shared/departments.html?portal=student",
                "http://127.0.0.1:3000/pages/student/student-services.html",
                "http://127.0.0.1:3000/pages/student/student-lost-found.html",
                "http://127.0.0.1:3000/pages/teacher/teacher-roster.html",
                "http://127.0.0.1:3000/pages/principal/principal-departments.html",
                "http://127.0.0.1:3000/pages/admin/admin-classes.html",
                "http://127.0.0.1:3000/pages/shared/announcements.html?portal=student"
            ]

            for url in subset:
                page.goto(url, wait_until="networkidle", timeout=15000)
                time.sleep(0.2)

                # Check horizontal overflow
                total_checks += 1
                scroll_w = page.evaluate("() => document.documentElement.scrollWidth")
                client_w = page.evaluate("() => document.documentElement.clientWidth")
                if scroll_w <= client_w + 3:
                    passed_checks += 1
                else:
                    failed_checks.append(f"Horizontal overflow on {url} at {vp['name']} (scrollWidth={scroll_w}, clientWidth={client_w})")

                # Measure all visible search inputs
                search_boxes = page.evaluate("""() => {
                    const els = Array.from(document.querySelectorAll('.ngis-search, .htb-search-wrap, .ngis-nav-search-wrap, .search'));
                    return els.filter(el => {
                        const r = el.getBoundingClientRect();
                        return r.width > 0 && r.height > 0 && window.getComputedStyle(el).display !== 'none';
                    }).map(el => {
                        const cs = window.getComputedStyle(el);
                        return {
                            className: el.className,
                            height: parseFloat(cs.height),
                            borderRadius: cs.borderRadius,
                            borderWidth: cs.borderWidth,
                            boxShadow: cs.boxShadow,
                            width: parseFloat(cs.width)
                        };
                    });
                }""")

                for box in search_boxes:
                    total_checks += 1
                    h = box['height']
                    br = box['borderRadius']
                    is_height_ok = 44 <= h <= 48
                    is_radius_ok = '8px' in br or '8.0' in br
                    is_not_pill = '9999' not in br and '999' not in br and '50%' not in br

                    if is_height_ok and is_not_pill and is_radius_ok:
                        passed_checks += 1
                    else:
                        failed_checks.append(f"Box styling issue on {url} at {vp['name']}: height={h}px, borderRadius={br}, class={box['className']}")

        print(f"Viewport pass: {passed_checks}/{total_checks} checks passed.")

        print("\n=== 2. Testing Search Interactivity (Typing, Clear Button, Escape Key) ===")
        page.set_viewport_size({"width": 1440, "height": 900})

        for url, input_sel in PAGES_TO_VERIFY:
            page.goto(url, wait_until="networkidle", timeout=15000)
            time.sleep(0.3)

            inp = page.locator(input_sel).first
            if inp.count() == 0:
                print(f"Skipping {url}: input {input_sel} not found.")
                continue

            parent = inp.locator("xpath=..")
            clear_btn = parent.locator(".ngis-search-clear, #dept-search-clear, #mobileClearSearchBtn, #lfClearSearchBtn, #clearDeptSearch, #campusSearchClear, #annClearSearch, #clearSearchBtn").first

            # Test typing reveals clear button
            total_checks += 1
            inp.fill("Academic Search Query")
            time.sleep(0.2)

            is_clear_visible = clear_btn.is_visible() if clear_btn.count() > 0 else False
            if is_clear_visible:
                passed_checks += 1
                print(f"  [OK] Clear button revealed on typing: {input_sel} on {url.split('/')[-1]}")
            else:
                failed_checks.append(f"Clear button NOT visible after typing in {url} ({input_sel})")

            # Test clicking clear button
            if is_clear_visible:
                total_checks += 1
                clear_btn.click()
                time.sleep(0.2)
                val = inp.input_value()
                if val == "":
                    passed_checks += 1
                    print(f"  [OK] Clear button cleared input: {input_sel} on {url.split('/')[-1]}")
                else:
                    failed_checks.append(f"Clear button failed to clear text on {url}, val='{val}'")

            # Test Escape key
            total_checks += 1
            inp.fill("Escape Test Query")
            time.sleep(0.1)
            inp.press("Escape")
            time.sleep(0.2)
            val = inp.input_value()
            if val == "":
                passed_checks += 1
                print(f"  [OK] Escape key cleared input: {input_sel} on {url.split('/')[-1]}")
            else:
                failed_checks.append(f"Escape key failed to clear text on {url}, val='{val}'")

        print("\n=== 3. Capturing High-Resolution Deliverable Artifact Screenshots ===")
        # 1. Desktop Departments Page (matches user's reference image)
        page.set_viewport_size({"width": 1440, "height": 900})
        page.goto("http://127.0.0.1:3000/pages/shared/departments.html?portal=student", wait_until="networkidle")
        time.sleep(0.4)
        page.screenshot(path="C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/search_std_departments_desktop.png")

        # 2. Desktop with text typed + clear button active
        page.locator("#dept-search").fill("English Department")
        time.sleep(0.2)
        page.screenshot(path="C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/search_std_typed_active.png")

        # 3. Mobile Viewport (375px)
        page.set_viewport_size({"width": 375, "height": 812})
        page.goto("http://127.0.0.1:3000/pages/shared/departments.html?portal=student", wait_until="networkidle")
        time.sleep(0.4)
        page.screenshot(path="C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/search_std_departments_mobile_375.png")

        # 4. Student Services Hub
        page.goto("http://127.0.0.1:3000/pages/student/student-services.html", wait_until="networkidle")
        time.sleep(0.4)
        page.screenshot(path="C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/search_std_services_mobile_375.png")

        # 5. Teacher Portal Roster Search (Desktop)
        page.set_viewport_size({"width": 1440, "height": 900})
        page.goto("http://127.0.0.1:3000/pages/teacher/teacher-roster.html", wait_until="networkidle")
        time.sleep(0.4)
        page.screenshot(path="C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/search_std_teacher_roster_desktop.png")

        # 6. Topbar Search on Green Hero (Department Hub)
        page.goto("http://127.0.0.1:3000/pages/shared/department.html?id=english&portal=student", wait_until="networkidle")
        time.sleep(0.4)
        page.screenshot(path="C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/search_std_topbar_hero_english.png")

        browser.close()

        print(f"\n==========================================")
        print(f"FINAL TEST SUMMARY: {passed_checks}/{total_checks} checks passed.")
        if failed_checks:
            print(f"FAILURES ({len(failed_checks)}):")
            for f in failed_checks[:10]:
                print("  - ", f)
        else:
            print("ALL CHECKS PASSED WITH 100% SUCCESS!")
        print(f"==========================================")

if __name__ == "__main__":
    run_tests()
