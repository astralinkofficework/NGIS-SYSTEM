import os
import sys
import time
from playwright.sync_api import sync_playwright

def main():
    artifact_dir = r"C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536"
    os.makedirs(artifact_dir, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()

        print("Navigating to student dashboard...")
        page.goto("http://127.0.0.1:3000/pages/student/student.html", wait_until="networkidle")
        time.sleep(1)

        # 1. Verify My Classes rows
        rows = page.locator("#myClassesList .workspace-class-row")
        count = rows.count()
        print(f"Total class rows: {count}")
        assert count == 6, f"Expected 6 rows, got {count}"

        # 2. Verify Units and Tasks buttons are removed
        units_btn = page.locator("#myClassesList .workspace-class-pill-btn")
        units_count = units_btn.count()
        print(f"Units/Tasks pill buttons count: {units_count}")
        assert units_count == 0, f"Expected 0 Units/Tasks buttons, found {units_count}"

        # 3. Verify each row has teacher contact elements
        for i in range(count):
            row = rows.nth(i)
            avatar_btn = row.locator('[data-action="open-teacher-profile"]')
            name_el = row.locator('.workspace-teacher-name')
            mail_btn = row.locator('.workspace-class-icon-btn[href^="mailto:"]')

            assert avatar_btn.is_visible(), f"Row {i} avatar button not visible"
            assert name_el.is_visible(), f"Row {i} teacher name not visible"
            assert mail_btn.is_visible(), f"Row {i} mail button not visible"

            teacher_name = name_el.inner_text().strip()
            mailto_link = mail_btn.get_attribute("href")
            print(f"Row {i}: {teacher_name} -> {mailto_link}")

        # Scroll to My Classes
        my_classes_section = page.locator("#myClassesList")
        my_classes_section.scroll_into_view_if_needed()
        time.sleep(0.5)

        # Screenshot classes list without Units/Tasks
        classes_shot_path = os.path.join(artifact_dir, "my_classes_no_units_tasks.png")
        page.screenshot(path=classes_shot_path)
        print(f"Saved classes list screenshot: {classes_shot_path}")

        # 4. Click first teacher avatar (Dr. Pichdara Pen)
        first_avatar = rows.nth(0).locator('[data-action="open-teacher-profile"]')
        first_avatar.click()
        time.sleep(0.5)

        popover = page.locator("#wsTeacherPopover")
        assert popover.is_visible(), "Teacher popover did not appear"

        popover_name = popover.locator(".workspace-teacher-popover-name").inner_text().strip()
        popover_email = popover.locator(".workspace-teacher-popover-email").inner_text().strip()
        print(f"Popover displayed: Name='{popover_name}', Email='{popover_email}'")

        assert popover_name == "Dr. Pichdara Pen", f"Expected 'Dr. Pichdara Pen', got '{popover_name}'"
        assert popover_email == "pichdara.pen@ngis.edu.kh", f"Expected 'pichdara.pen@ngis.edu.kh', got '{popover_email}'"

        # Screenshot popover open on desktop
        popover_desktop_shot = os.path.join(artifact_dir, "teacher_profile_popover_desktop.png")
        page.screenshot(path=popover_desktop_shot)
        print(f"Saved popover desktop screenshot: {popover_desktop_shot}")

        # 5. Test close button
        close_btn = popover.locator("#wsTeacherPopoverClose")
        close_btn.click()
        time.sleep(0.3)
        assert not popover.is_visible(), "Popover still visible after clicking close button"

        # 6. Test another teacher avatar (Mr. James Miller)
        rows.nth(2).locator('[data-action="open-teacher-profile"]').click()
        time.sleep(0.3)
        assert popover.is_visible()
        miller_name = popover.locator(".workspace-teacher-popover-name").inner_text().strip()
        miller_email = popover.locator(".workspace-teacher-popover-email").inner_text().strip()
        print(f"Second teacher popover: Name='{miller_name}', Email='{miller_email}'")
        assert miller_name == "Mr. James Miller"
        assert miller_email == "james.miller@ngis.edu.kh"

        # Test escape key
        page.keyboard.press("Escape")
        time.sleep(0.3)
        assert not popover.is_visible(), "Popover still visible after Escape key"

        # 7. Test mobile viewport (390px)
        mobile_context = browser.new_context(viewport={"width": 390, "height": 844})
        mobile_page = mobile_context.new_page()
        mobile_page.goto("http://127.0.0.1:3000/pages/student/student.html", wait_until="networkidle")
        time.sleep(1)

        mobile_my_classes = mobile_page.locator("#myClassesList")
        mobile_my_classes.scroll_into_view_if_needed()
        time.sleep(0.5)

        # Click first teacher avatar on mobile
        mobile_page.locator("#myClassesList .workspace-class-row").nth(0).locator('[data-action="open-teacher-profile"]').click()
        time.sleep(0.5)

        mobile_popover = mobile_page.locator("#wsTeacherPopover")
        assert mobile_popover.is_visible(), "Mobile teacher popover did not appear"

        popover_mobile_shot = os.path.join(artifact_dir, "teacher_profile_popover_mobile.png")
        mobile_page.screenshot(path=popover_mobile_shot)
        print(f"Saved popover mobile screenshot: {popover_mobile_shot}")

        browser.close()
        print("ALL TESTS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    main()
