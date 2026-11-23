import os
import sys
from playwright.sync_api import sync_playwright

ARTIFACT_DIR = r"C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536"
BASE_URL = "http://127.0.0.1:3000"

def test_calendar():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        # Use exact 1366x768 laptop resolution from user's screenshot
        page = browser.new_page(viewport={"width": 1366, "height": 768})
        
        print("\n--- 1. Testing 1366x768 Calendar Responsiveness & 7-Day Grid ---")
        page.goto(f"{BASE_URL}/pages/student/student-calendar.html", wait_until="networkidle")
        page.wait_for_timeout(1000)
        
        # Check all 7 column headers
        heads = page.locator(".cal-month-head")
        assert heads.count() == 7, f"Expected 7 day headers, got {heads.count()}"
        day_names = [heads.nth(i).text_content().strip() for i in range(7)]
        print(f"Calendar column headers: {day_names}")
        assert day_names == ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
        
        # Check that Fri and Sat are fully visible within the main column bounding box
        main_col_box = page.locator(".cal-main-col").bounding_box()
        fri_box = heads.nth(5).bounding_box()
        sat_box = heads.nth(6).bounding_box()
        print(f"Main col box: {main_col_box}")
        print(f"Fri box: {fri_box}")
        print(f"Sat box: {sat_box}")
        
        # Fri and Sat right edges must be <= main_col_box right edge
        main_right = main_col_box["x"] + main_col_box["width"]
        sat_right = sat_box["x"] + sat_box["width"]
        print(f"Sat right edge: {sat_right:.1f}, Main col right edge: {main_right:.1f}")
        assert sat_right <= main_right + 2, "Saturday must be completely visible inside main column!"

        # Take screenshot of 1366px view showing all 7 days
        shot1 = os.path.join(ARTIFACT_DIR, "calendar_1366_7days_full_view.png")
        page.screenshot(path=shot1)
        print(f"Captured: {shot1}")

        # --- 2. Test Clicking on a Free Cell in Month View to Add Event ---
        print("\n--- 2. Testing Click on Free Month Cell to Add Event ---")
        # Target a free day cell (e.g. Wednesday Nov 25, 2026)
        cell_nov25 = page.locator('.cal-day-cell[data-date="2026-11-25"]')
        assert cell_nov25.count() == 1, "Cell for 2026-11-25 must exist"
        cell_nov25.click()
        page.wait_for_timeout(500)
        
        modal = page.locator("#calAddEditModal")
        assert modal.is_visible(), "Add Event modal must be open after clicking free cell"
        
        # Verify date prefill
        date_val = page.locator("#evtFormDate").input_value()
        print(f"Prefilled date in modal: {date_val}")
        assert date_val == "2026-11-25", f"Expected prefilled date 2026-11-25, got {date_val}"
        
        # Fill in event details
        page.locator("#evtFormTitle").fill("Grade 12 Physics Study Circle")
        page.locator("#evtFormLocation").fill("Room 302 - Central Campus")
        
        # Screenshot of open modal with prefilled date
        shot_modal = os.path.join(ARTIFACT_DIR, "calendar_click_to_add_modal.png")
        page.screenshot(path=shot_modal)
        print(f"Captured: {shot_modal}")
        
        # Submit form
        page.locator('#calAddEditForm button[type="submit"]').click()
        page.wait_for_timeout(500)
        
        # Verify event now exists in the cell for 2026-11-25
        new_event = page.locator('.cal-day-cell[data-date="2026-11-25"] .cal-chip-title')
        print(f"New event in Nov 25 cell: {new_event.text_content()}")
        assert "Grade 12 Physics Study Circle" in new_event.text_content()
        
        shot_added = os.path.join(ARTIFACT_DIR, "calendar_event_added_success.png")
        page.screenshot(path=shot_added)
        print(f"Captured: {shot_added}")

        # --- 3. Test Details Panel Close & Re-open ---
        print("\n--- 3. Testing Details Panel Close Button (X) ---")
        close_btn = page.locator('[data-action="close-details"]')
        close_btn.click()
        page.wait_for_timeout(400)
        
        panel = page.locator("#calDetailsPanel")
        assert not panel.is_visible(), "Details panel must be hidden after clicking X"
        
        # Take screenshot of expanded calendar with details closed
        shot_expanded = os.path.join(ARTIFACT_DIR, "calendar_details_closed_expanded.png")
        page.screenshot(path=shot_expanded)
        print(f"Captured: {shot_expanded}")
        
        # Click an event to re-open details
        new_event.click()
        page.wait_for_timeout(400)
        assert panel.is_visible(), "Details panel must re-open when event is clicked"
        title_in_details = page.locator(".cal-details-event-title").text_content()
        print(f"Details panel event title: {title_in_details}")
        assert "Grade 12 Physics Study Circle" in title_in_details

        # --- 4. Test Week View Click on Free Hour Slot ---
        print("\n--- 4. Testing Week View Click to Add ---")
        page.locator('.cal-view-pill[data-view="week"]').click()
        page.wait_for_timeout(500)
        
        # Click a free hour slot: 2026-11-18 (Wednesday of active week) at 14:00
        hour_slot = page.locator('.cal-hour-cell[data-date="2026-11-18"][data-hour="14"]')
        assert hour_slot.count() == 1, "Expected hour slot for 2026-11-18 14:00"
        hour_slot.click()
        page.wait_for_timeout(500)
        
        assert modal.is_visible(), "Modal must open when clicking free hour slot in week view"
        start_val = page.locator("#evtFormStart").input_value()
        date_val = page.locator("#evtFormDate").input_value()
        print(f"Prefilled date in week view modal: {date_val}, time: {start_val}")
        assert date_val == "2026-11-18"
        assert start_val == "14:00"
        
        # Close modal
        page.locator('.cal-modal-close').first.click()
        page.wait_for_timeout(300)

        # --- 5. Mobile Viewport Test (390px) ---
        print("\n--- 5. Testing Mobile Viewport (390px) ---")
        page.set_viewport_size({"width": 390, "height": 844})
        page.wait_for_timeout(400)
        
        # If details drawer is open, close it
        panel_open = page.locator('#calDetailsPanel.is-open')
        if panel_open.count() > 0:
            page.locator('#calDetailsPanel.is-open .cal-details-close-btn').click()
            page.wait_for_timeout(300)
            
        month_pill = page.locator('.cal-view-pill[data-view="month"]')
        month_pill.scroll_into_view_if_needed()
        month_pill.click()
        page.wait_for_timeout(500)
        
        shot_mobile = os.path.join(ARTIFACT_DIR, "calendar_mobile_responsive_390.png")
        page.screenshot(path=shot_mobile)
        print(f"Captured: {shot_mobile}")

        browser.close()
        print("\nAll calendar tests passed successfully!")

if __name__ == "__main__":
    test_calendar()
