from playwright.sync_api import sync_playwright
import os

ARTIFACT_DIR = r"C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536"

def verify_student_timetable():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        
        # 1. Desktop Test (1280x900)
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.goto("http://127.0.0.1:3000/pages/student/student-timetable.html", wait_until="networkidle")
        page.wait_for_timeout(1000)

        print("\n--- 1. Desktop Timetable Verification ---")
        # Check metadata strip exists
        meta_strip = page.locator("#wkttMetaStrip")
        assert meta_strip.count() == 1, "Meta strip must exist"
        meta_text = meta_strip.text_content()
        print(f"Metadata strip text: {meta_text}")
        assert "Published (v1)" in meta_text
        assert "Effective 2026-11-16" in meta_text
        assert "Class 10A" in meta_text
        assert "Khmer Program" in meta_text

        # Verify NO old .wktt-chip pills
        old_chips = page.locator(".wktt-chip")
        assert old_chips.count() == 0, "No old .wktt-chip elements should exist"

        # Verify NO old .wktt-today-tag pill
        old_today_tag = page.locator(".wktt-today-tag")
        assert old_today_tag.count() == 0, "No old .wktt-today-tag elements should exist"

        # Verify today indicator (if Monday or active day)
        today_text = page.locator(".wktt-today-text")
        if today_text.count() > 0:
            print(f"Today indicator count: {today_text.count()}, text: '{today_text.first.text_content()}'")
            # Ensure background is transparent
            bg = today_text.first.evaluate("el => window.getComputedStyle(el).backgroundColor")
            print(f"Today indicator computed backgroundColor: {bg}")
            assert bg in ["rgba(0, 0, 0, 0)", "transparent"], "Today text must have transparent background"

        # Verify subject codes have NO colored pill background
        codes = page.locator(".wktt-code")
        print(f"Subject code badges count: {codes.count()}")
        assert codes.count() > 0, "Subject codes should be present"
        for i in range(min(5, codes.count())):
            code_el = codes.nth(i)
            bg = code_el.evaluate("el => window.getComputedStyle(el).backgroundColor")
            assert bg in ["rgba(0, 0, 0, 0)", "transparent"], f"Code badge must have transparent background, got {bg}"
        print("Verified subject codes have clean transparent background (no colored pills)!")

        # Verify action buttons
        export_btn = page.locator('.wktt-btn-action[data-action="export"]')
        print_btn = page.locator('.wktt-btn-action[data-action="print"]')
        assert export_btn.count() == 1, "Export button must exist"
        assert print_btn.count() == 1, "Print button must exist"

        # Verify icons are transparent SVGs
        icons = page.locator("#wkttCard [data-ngis-icon], #wkttCard .ngis-icon-inline")
        for i in range(min(4, icons.count())):
            bg = icons.nth(i).evaluate("el => window.getComputedStyle(el).backgroundColor")
            assert bg in ["rgba(0, 0, 0, 0)", "transparent"], f"Icon must have transparent background, got {bg}"
        print("Verified all icons are unpainted!")

        # Take desktop screenshot
        shot_desktop = os.path.join(ARTIFACT_DIR, "student_timetable_desktop_clean.png")
        page.screenshot(path=shot_desktop)
        print(f"Captured: {shot_desktop}")

        # 2. Test Day Filtering
        print("\n--- 2. Day Filter Testing ---")
        page.locator('.wktt-day-btn[data-day="ច័ន្ទ"]').click()
        page.wait_for_timeout(400)
        day_heads = page.locator(".wktt-day-head")
        assert day_heads.count() == 1, "Only 1 day header should be visible when filtering Monday"
        assert "Monday" in day_heads.first.text_content()
        print("Filtered Monday successfully!")

        # Reset to All days
        page.locator('.wktt-day-btn[data-day="all"]').click()
        page.wait_for_timeout(400)
        assert page.locator(".wktt-day-head").count() > 1
        print("Reset to all days successfully!")

        # 3. Tablet Test (768x1024)
        print("\n--- 3. Tablet Viewport Testing ---")
        page.set_viewport_size({"width": 768, "height": 1024})
        page.wait_for_timeout(400)
        shot_tablet = os.path.join(ARTIFACT_DIR, "student_timetable_tablet_clean.png")
        page.screenshot(path=shot_tablet)
        print(f"Captured: {shot_tablet}")

        # 4. Mobile Test (390x844)
        print("\n--- 4. Mobile Viewport Testing ---")
        page.set_viewport_size({"width": 390, "height": 844})
        page.wait_for_timeout(400)
        
        # Check that rows don't overflow horizontally
        card_box = page.locator("#wkttCard").bounding_box()
        first_row = page.locator(".wktt-row").first.bounding_box()
        print(f"Card width: {card_box['width']}, First row width: {first_row['width']}")
        assert first_row["width"] <= card_box["width"] + 2, "Row must not overflow card"

        shot_mobile = os.path.join(ARTIFACT_DIR, "student_timetable_mobile_clean.png")
        page.screenshot(path=shot_mobile)
        print(f"Captured: {shot_mobile}")

        browser.close()
        print("\nAll student timetable clean design verifications passed successfully!")

if __name__ == "__main__":
    verify_student_timetable()
