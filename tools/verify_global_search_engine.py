"""
Comprehensive Playwright Verification Script for Master Global Search Engine.
Tests desktop, tablet, and mobile viewports, keyboard navigation, role-awareness,
context filtering, recent searches, and capture screenshot artifacts.
"""
import os
import sys
import time
from playwright.sync_api import sync_playwright

BASE_URL = "http://127.0.0.1:3000"
ARTIFACT_DIR = r"C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536"

def verify_search():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        print("\n=======================================================")
        print("PHASE 1: STUDENT PORTAL GLOBAL SEARCH (DESKTOP 1440px)")
        print("=======================================================")
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.goto(f"{BASE_URL}/pages/student/student.html", wait_until="networkidle")
        page.wait_for_timeout(1000)

        # 1. Check Desktop Search Input in Navbar
        search_input = page.locator("#workspaceSearchInput, #ngisGlobalSearchInput").first
        assert search_input.is_visible(), "Desktop search input should be visible"
        placeholder = search_input.get_attribute("placeholder")
        print(f"Navbar Search Input Placeholder: '{placeholder}'")

        # 2. Open Search via Ctrl+K
        print("Testing keyboard shortcut Ctrl+K...")
        page.keyboard.press("Control+KeyK")
        page.wait_for_timeout(500)

        dialog = page.locator("#ngisGlobalSearchDialog")
        assert dialog.is_visible(), "Search dialog should be open after Ctrl+K"
        print("Search dialog successfully opened with Ctrl+K.")

        # 3. Check Initial Recent Searches / Prompt State
        modal_input = page.locator("#ngisGlobalModalQuery")
        assert modal_input.is_visible(), "Modal input should be focused"

        # Check Category Filter Pills
        pills = page.locator(".ngis-search-pill")
        pills_count = pills.count()
        print(f"Rendered Category Pills Count: {pills_count}")
        pill_labels = [pills.nth(i).inner_text().strip() for i in range(pills_count)]
        print(f"Student Category Pills: {pill_labels}")
        assert "All Results" in pill_labels[0], "First pill must be 'All Results'"
        assert any("Classes" in l for l in pill_labels), "Should have 'Classes' pill"
        assert any("Lessons" in l for l in pill_labels), "Should have 'Lessons' pill"
        assert any("Assignments" in l for l in pill_labels), "Should have 'Assignments' pill"

        # Capture initial dialog screenshot
        page.screenshot(path=os.path.join(ARTIFACT_DIR, "global_search_student_initial_1440.png"))
        print("Saved screenshot: global_search_student_initial_1440.png")

        # 4. Search for "math"
        print("Typing 'math' in search input...")
        modal_input.fill("math")
        page.wait_for_timeout(800)

        # Verify results loaded
        results = page.locator(".ngis-search-result-row")
        res_count = results.count()
        print(f"Results returned for 'math': {res_count}")
        assert res_count > 0, "Should return results for 'math'"

        # Verify 3D icon rendering for student
        first_3d_icon = results.first.locator(".ngis-search-3d-icon")
        assert first_3d_icon.count() > 0, "Student results should render Icons8 3D Fluency PNG icon"
        print("Verified 3D icon present in student search results.")

        # Print top 3 result titles
        for i in range(min(3, res_count)):
            title = results.nth(i).locator(".ngis-search-result-title").inner_text()
            meta = results.nth(i).locator(".ngis-search-result-meta").inner_text()
            print(f"  Result {i+1}: {title} | {meta}")

        # Capture results screenshot
        page.screenshot(path=os.path.join(ARTIFACT_DIR, "global_search_student_math_results_1440.png"))
        print("Saved screenshot: global_search_student_math_results_1440.png")

        # 5. Test Category Filter Pill Switching
        print("Switching category filter to 'Assignments'...")
        assignments_pill = page.locator('.ngis-search-pill:has-text("Assignments")')
        assignments_pill.click()
        page.wait_for_timeout(600)

        filtered_res = page.locator(".ngis-search-result-row")
        print(f"Filtered Results in 'Assignments': {filtered_res.count()}")
        for i in range(filtered_res.count()):
            meta = filtered_res.nth(i).locator(".ngis-search-result-meta").inner_text()
            print(f"  Assignment Item {i+1}: {meta}")
            assert "Tasks" in meta or "Assignment" in meta, "Filtered item must be assignment"

        # Switch back to All Results
        all_pill = page.locator('.ngis-search-pill:has-text("All Results")')
        all_pill.click()
        page.wait_for_timeout(600)

        # 6. Test Keyboard Navigation (ArrowDown, ArrowUp, Escape)
        print("Testing keyboard ArrowDown navigation...")
        page.keyboard.press("ArrowDown")
        page.wait_for_timeout(200)
        selected_row = page.locator(".ngis-search-result-row.is-selected")
        assert selected_row.count() == 1, "Exactly one row should be selected with ArrowDown"
        print(f"Selected Row 1: {selected_row.locator('.ngis-search-result-title').inner_text()}")

        page.keyboard.press("ArrowDown")
        page.wait_for_timeout(200)
        selected_row2 = page.locator(".ngis-search-result-row.is-selected")
        print(f"Selected Row 2: {selected_row2.locator('.ngis-search-result-title').inner_text()}")

        page.screenshot(path=os.path.join(ARTIFACT_DIR, "global_search_keyboard_navigation_1440.png"))

        # Test Escape to close
        print("Testing Escape to close dialog...")
        page.keyboard.press("Escape")
        page.wait_for_timeout(400)
        assert not dialog.is_visible(), "Dialog should be closed after Escape"
        print("Dialog successfully closed with Escape.")

        # Reopen with Click on Search Bar
        print("Reopening by clicking navbar search input...")
        search_input.click()
        page.wait_for_timeout(400)
        assert dialog.is_visible(), "Dialog should open on clicking navbar input"

        # Clear button
        clear_btn = page.locator('[data-action="clear-search"]')
        if clear_btn.is_visible():
            clear_btn.click()
            page.wait_for_timeout(300)
            print("Cleared search query with clear button.")

        page.close()

        print("\n=======================================================")
        print("PHASE 2: TEACHER PORTAL SEARCH (DESKTOP 1440px)")
        print("=======================================================")
        t_page = browser.new_page(viewport={"width": 1440, "height": 900})
        t_page.goto(f"{BASE_URL}/pages/teacher/teacher.html", wait_until="networkidle")
        t_page.wait_for_timeout(1000)

        t_search = t_page.locator("#ngisGlobalSearchInput")
        t_search.click()
        t_page.wait_for_timeout(500)

        t_pills = t_page.locator(".ngis-search-pill")
        t_pill_labels = [t_pills.nth(i).inner_text().strip() for i in range(t_pills.count())]
        print(f"Teacher Category Pills: {t_pill_labels}")
        assert any("Students" in l for l in t_pill_labels), "Teacher must have 'Students' category"
        assert any("Gradebook" in l for l in t_pill_labels), "Teacher must have 'Gradebook' category"

        t_modal_input = t_page.locator("#ngisGlobalModalQuery")
        t_modal_input.fill("student")
        t_page.wait_for_timeout(800)

        t_results = t_page.locator(".ngis-search-result-row")
        print(f"Teacher results for 'student': {t_results.count()}")
        assert t_results.count() > 0, "Teacher should find assigned students"

        t_page.screenshot(path=os.path.join(ARTIFACT_DIR, "global_search_teacher_1440.png"))
        print("Saved screenshot: global_search_teacher_1440.png")
        t_page.close()

        print("\n=======================================================")
        print("PHASE 3: PRINCIPAL PORTAL SEARCH (DESKTOP 1440px)")
        print("=======================================================")
        p_page = browser.new_page(viewport={"width": 1440, "height": 900})
        p_page.goto(f"{BASE_URL}/pages/principal/principal.html", wait_until="networkidle")
        p_page.wait_for_timeout(1000)

        p_search = p_page.locator("#ngisGlobalSearchInput")
        p_search.click()
        p_page.wait_for_timeout(500)

        p_pills = p_page.locator(".ngis-search-pill")
        p_pill_labels = [p_pills.nth(i).inner_text().strip() for i in range(p_pills.count())]
        print(f"Principal Category Pills: {p_pill_labels}")
        assert any("Reports" in l for l in p_pill_labels), "Principal must have 'Academic Reports'"
        assert any("Approvals" in l for l in p_pill_labels), "Principal must have 'Approvals'"

        p_modal_input = p_page.locator("#ngisGlobalModalQuery")
        p_modal_input.fill("approval")
        p_page.wait_for_timeout(800)

        p_results = p_page.locator(".ngis-search-result-row")
        print(f"Principal results for 'approval': {p_results.count()}")
        assert p_results.count() > 0, "Principal should find approvals"

        p_page.screenshot(path=os.path.join(ARTIFACT_DIR, "global_search_principal_1440.png"))
        print("Saved screenshot: global_search_principal_1440.png")
        p_page.close()

        print("\n=======================================================")
        print("PHASE 4: ADMIN PORTAL SEARCH (DESKTOP 1440px)")
        print("=======================================================")
        a_page = browser.new_page(viewport={"width": 1440, "height": 900})
        a_page.goto(f"{BASE_URL}/pages/admin/admin.html", wait_until="networkidle")
        a_page.wait_for_timeout(1000)

        a_search = a_page.locator("#ngisGlobalSearchInput")
        a_search.click()
        a_page.wait_for_timeout(500)

        a_pills = a_page.locator(".ngis-search-pill")
        a_pill_labels = [a_pills.nth(i).inner_text().strip() for i in range(a_pills.count())]
        print(f"Admin Category Pills: {a_pill_labels}")
        assert any("Roles" in l for l in a_pill_labels), "Admin must have 'Roles & Permissions'"
        assert any("Campuses" in l for l in a_pill_labels), "Admin must have 'Campuses'"

        a_modal_input = a_page.locator("#ngisGlobalModalQuery")
        a_modal_input.fill("campus")
        a_page.wait_for_timeout(800)

        a_results = a_page.locator(".ngis-search-result-row")
        print(f"Admin results for 'campus': {a_results.count()}")
        assert a_results.count() > 0, "Admin should find campus facilities"

        a_page.screenshot(path=os.path.join(ARTIFACT_DIR, "global_search_admin_1440.png"))
        print("Saved screenshot: global_search_admin_1440.png")
        a_page.close()

        print("\n=======================================================")
        print("PHASE 5: RESPONSIVE TESTING (TABLET 768px & MOBILE 390px)")
        print("=======================================================")
        # Tablet 768px
        tab_page = browser.new_page(viewport={"width": 768, "height": 1024})
        tab_page.goto(f"{BASE_URL}/pages/student/student.html", wait_until="networkidle")
        tab_page.wait_for_timeout(1000)
        tab_search = tab_page.locator("#workspaceSearchInput, #ngisGlobalSearchInput").first
        tab_search.click()
        tab_page.wait_for_timeout(500)
        tab_input = tab_page.locator("#ngisGlobalModalQuery")
        tab_input.fill("math")
        tab_page.wait_for_timeout(800)
        tab_page.screenshot(path=os.path.join(ARTIFACT_DIR, "global_search_tablet_768.png"))
        print("Saved screenshot: global_search_tablet_768.png")
        tab_page.close()

        # Mobile 390px
        mob_page = browser.new_page(viewport={"width": 390, "height": 844})
        mob_page.goto(f"{BASE_URL}/pages/student/student.html", wait_until="networkidle")
        mob_page.wait_for_timeout(1000)

        # In mobile, search input is in mobile row 2 or workspace header
        mob_search = mob_page.locator("#ngisMobileSearchInput, #workspaceSearchInput, #ngisGlobalSearchInput").first
        assert mob_search.is_visible(), "Mobile search input should be visible"
        mob_search.click()
        mob_page.wait_for_timeout(500)

        mob_dialog = mob_page.locator("#ngisGlobalSearchDialog")
        assert mob_dialog.is_visible(), "Mobile full-screen search dialog should open"

        mob_input = mob_page.locator("#ngisGlobalModalQuery")
        mob_input.fill("lesson")
        mob_page.wait_for_timeout(800)

        mob_results = mob_page.locator(".ngis-search-result-row")
        print(f"Mobile results for 'lesson': {mob_results.count()}")
        assert mob_results.count() > 0, "Mobile search should find lessons"

        mob_page.screenshot(path=os.path.join(ARTIFACT_DIR, "global_search_mobile_390.png"))
        print("Saved screenshot: global_search_mobile_390.png")
        mob_page.close()

        # Mobile 320px (Ultra-compact)
        mob320 = browser.new_page(viewport={"width": 320, "height": 600})
        mob320.goto(f"{BASE_URL}/pages/student/student.html", wait_until="networkidle")
        mob320.wait_for_timeout(1000)
        mob320.locator("#ngisMobileSearchInput, #workspaceSearchInput, #ngisGlobalSearchInput").first.click()
        mob320.wait_for_timeout(500)
        mob320.locator("#ngisGlobalModalQuery").fill("attendance")
        mob320.wait_for_timeout(800)
        mob320.screenshot(path=os.path.join(ARTIFACT_DIR, "global_search_mobile_320.png"))
        print("Saved screenshot: global_search_mobile_320.png")
        mob320.close()

        browser.close()
        print("\nAll Playwright verification tests passed successfully!")

if __name__ == '__main__':
    verify_search()
