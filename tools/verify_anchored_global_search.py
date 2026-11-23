import asyncio
import os
import sys
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536"

async def test_search():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)

        # ── 1. Desktop Student Portal Test ────────────────────────────────────
        print("=== Test 1: Desktop Student Portal (1280x800) ===")
        context = await browser.new_context(viewport={"width": 1280, "height": 800})
        page = await context.new_page()
        await page.goto("http://127.0.0.1:3000/pages/student/student.html", wait_until="networkidle")

        # Check search input exists
        search_input = page.locator("#ngisGlobalSearchInput")
        assert await search_input.count() == 1, "Desktop search input #ngisGlobalSearchInput not found"

        # Check no modal dialog is open or exists in top layer
        dialog_count = await page.locator(".ngis-global-search-dialog").count()
        assert dialog_count == 0, f"Expected 0 .ngis-global-search-dialog, found {dialog_count}"

        # Click search input to open anchored dropdown
        await search_input.click()
        await page.wait_for_timeout(300)

        # Dropdown should be visible and anchored
        dropdown = page.locator("#ngisSearchDropdown")
        assert await dropdown.is_visible(), "Anchored dropdown #ngisSearchDropdown should be visible on focus"

        # Check no dialog is in top layer or open
        dialogs = await page.locator("dialog[open]").count()
        assert dialogs == 0, f"Expected 0 open dialogs, found {dialogs}"

        # Check category pills for student
        pills = await page.locator("#ngisSearchPills .ngis-search-pill").all_text_contents()
        print(f"Student category pills: {pills}")
        expected_pills = ["All Results", "Classes", "Lessons", "Assignments", "Timetable", "Grades", "Exams", "Departments", "Attendance"]
        for exp in expected_pills:
            assert any(exp in p for p in pills), f"Expected pill '{exp}' not found in student search pills: {pills}"

        # Check recent searches appear initially
        recent_head = await page.locator(".ngis-search-recent-head, .ngis-search-empty-prompt").count()
        assert recent_head > 0, "Recent searches or empty prompt should appear initially"

        # Type "Math" in search input
        await search_input.fill("Math")
        await page.wait_for_timeout(500) # wait for debounce & fetch

        # Verify results
        results = page.locator("#ngisSearchResultsList .ngis-search-result-row")
        res_count = await results.count()
        print(f"Search results count for 'Math': {res_count}")
        assert res_count > 0, "Expected at least 1 result for 'Math'"

        first_title = await results.first.locator(".ngis-search-result-title").text_content()
        first_meta = await results.first.locator(".ngis-search-result-meta").text_content()
        print(f"First result: {first_title} | {first_meta}")

        # Check clear button is visible
        clear_btn = page.locator("#ngisDesktopSearchClear")
        assert await clear_btn.is_visible(), "Clear button #ngisDesktopSearchClear should be visible when input has text"

        # Test keyboard navigation (ArrowDown)
        await page.keyboard.press("ArrowDown")
        await page.wait_for_timeout(100)
        is_selected = await results.first.evaluate("el => el.classList.contains('is-selected')")
        print(f"First row is-selected after ArrowDown: {is_selected}")
        assert is_selected, "First row should have .is-selected class after ArrowDown"

        # Capture Desktop Student Screenshot with open dropdown
        ss_path = os.path.join(ARTIFACT_DIR, "search_dropdown_student_desktop.png")
        await page.screenshot(path=ss_path)
        print(f"Saved {ss_path}")

        # Test clear button
        await clear_btn.click()
        await page.wait_for_timeout(300)
        inp_val = await search_input.input_value()
        assert inp_val == "", f"Input should be empty after clear, got '{inp_val}'"

        # Test Escape to close
        await page.keyboard.press("Escape")
        await page.wait_for_timeout(200)
        assert not await dropdown.is_visible(), "Dropdown should close on Escape"

        # Test Ctrl+K to re-open
        await page.keyboard.press("Control+k")
        await page.wait_for_timeout(300)
        assert await dropdown.is_visible(), "Dropdown should re-open on Ctrl+K"

        # Test click outside to close
        await page.mouse.click(100, 400)
        await page.wait_for_timeout(200)
        assert not await dropdown.is_visible(), "Dropdown should close on outside click"

        await context.close()

        # ── 2. Desktop Teacher Portal Test ────────────────────────────────────
        print("\n=== Test 2: Desktop Teacher Portal (1280x800) ===")
        context = await browser.new_context(viewport={"width": 1280, "height": 800})
        page = await context.new_page()
        await page.goto("http://127.0.0.1:3000/pages/teacher/teacher.html", wait_until="networkidle")

        search_input = page.locator("#ngisGlobalSearchInput")
        await search_input.click()
        await page.wait_for_timeout(300)

        # Check category pills for teacher
        pills = await page.locator("#ngisSearchPills .ngis-search-pill").all_text_contents()
        print(f"Teacher category pills: {pills}")
        expected_teacher = ["All Results", "My Classes", "Students", "Assignments", "Lessons", "Attendance", "Gradebook", "Timetable"]
        for exp in expected_teacher:
            assert any(exp in p for p in pills), f"Expected pill '{exp}' not found in teacher search pills: {pills}"

        # Type "Chemistry"
        await search_input.fill("Chemistry")
        await page.wait_for_timeout(500)
        teacher_results = page.locator("#ngisSearchResultsList .ngis-search-result-row")
        t_count = await teacher_results.count()
        print(f"Teacher search results count for 'Chemistry': {t_count}")

        # Capture Teacher Screenshot
        ss_path = os.path.join(ARTIFACT_DIR, "search_dropdown_teacher_desktop.png")
        await page.screenshot(path=ss_path)
        print(f"Saved {ss_path}")

        await context.close()

        # ── 3. Desktop Admin Portal Test ──────────────────────────────────────
        print("\n=== Test 3: Desktop Admin Portal (1280x800) ===")
        context = await browser.new_context(viewport={"width": 1280, "height": 800})
        page = await context.new_page()
        await page.goto("http://127.0.0.1:3000/pages/admin/admin.html", wait_until="networkidle")

        search_input = page.locator("#ngisGlobalSearchInput")
        await search_input.click()
        await page.wait_for_timeout(300)

        # Check category pills for admin
        pills = await page.locator("#ngisSearchPills .ngis-search-pill").all_text_contents()
        print(f"Admin category pills: {pills}")
        expected_admin = ["All Results", "Student Accounts", "Teacher Accounts", "Users", "Roles & Permissions", "Campuses", "Departments", "Classes", "Timetable Management"]
        for exp in expected_admin:
            assert any(exp in p for p in pills), f"Expected pill '{exp}' not found in admin search pills: {pills}"

        # Capture Admin Screenshot
        ss_path = os.path.join(ARTIFACT_DIR, "search_dropdown_admin_desktop.png")
        await page.screenshot(path=ss_path)
        print(f"Saved {ss_path}")

        await context.close()

        # ── 4. Tablet Test (820x1180) ─────────────────────────────────────────
        print("\n=== Test 4: Tablet Viewport (820x1180) ===")
        context = await browser.new_context(viewport={"width": 820, "height": 1180})
        page = await context.new_page()
        await page.goto("http://127.0.0.1:3000/pages/student/student.html", wait_until="networkidle")

        search_input = page.locator("#ngisGlobalSearchInput")
        await search_input.click()
        await page.wait_for_timeout(300)

        # Verify dropdown does not clip off right side of screen
        dropdown = page.locator("#ngisSearchDropdown")
        box = await dropdown.bounding_box()
        print(f"Tablet Dropdown Bounding Box: {box}")
        assert box["x"] >= 0, f"Dropdown left is clipped: {box['x']}"
        assert box["x"] + box["width"] <= 820, f"Dropdown right clipped: {box['x'] + box['width']} > 820"

        await search_input.fill("Physics")
        await page.wait_for_timeout(500)

        ss_path = os.path.join(ARTIFACT_DIR, "search_dropdown_tablet.png")
        await page.screenshot(path=ss_path)
        print(f"Saved {ss_path}")

        await context.close()

        # ── 5. Mobile Test (390x844) ──────────────────────────────────────────
        print("\n=== Test 5: Mobile Viewport (390x844) ===")
        context = await browser.new_context(viewport={"width": 390, "height": 844})
        page = await context.new_page()
        await page.goto("http://127.0.0.1:3000/pages/student/student.html", wait_until="networkidle")

        # In mobile, search button should be in topbar
        mobile_search_btn = page.locator("#ngisMobileSearchBtn")
        assert await mobile_search_btn.is_visible(), "Mobile search button #ngisMobileSearchBtn should be visible"

        # Click mobile search button
        await mobile_search_btn.click()
        await page.wait_for_timeout(300)

        # Mobile panel should be visible
        mobile_panel = page.locator("#ngisMobileSearchPanel")
        assert await mobile_panel.is_visible(), "Mobile search panel #ngisMobileSearchPanel should slide down"

        # Check mobile search input
        m_input = page.locator("#ngisMobileSearchInput")
        assert await m_input.is_visible(), "Mobile search input should be visible"

        # Type in mobile search
        await m_input.fill("Literature")
        await page.wait_for_timeout(500)

        m_results = page.locator("#ngisMobileSearchResultsList .ngis-search-result-row")
        m_count = await m_results.count()
        print(f"Mobile search results for 'Literature': {m_count}")
        assert m_count > 0, "Expected results in mobile search"

        ss_path = os.path.join(ARTIFACT_DIR, "search_dropdown_mobile.png")
        await page.screenshot(path=ss_path)
        print(f"Saved {ss_path}")

        # Click cancel
        cancel_btn = page.locator("#ngisMobileSearchCancel")
        await cancel_btn.click()
        await page.wait_for_timeout(300)
        assert not await mobile_panel.is_visible(), "Mobile panel should close on Cancel"

        await context.close()
        await browser.close()
        print("\nALL GLOBAL SEARCH VERIFICATION TESTS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    asyncio.run(test_search())
