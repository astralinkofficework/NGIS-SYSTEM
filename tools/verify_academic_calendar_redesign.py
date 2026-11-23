import os
import sys
import time
from playwright.sync_api import sync_playwright

def main():
    artifact_dir = r"C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536"
    os.makedirs(artifact_dir, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # ── Test 1: Desktop View (1440x900) - Student Portal ──
        desktop_ctx = browser.new_context(viewport={"width": 1440, "height": 950})
        page = desktop_ctx.new_page()

        print("1. Loading Student Calendar at 1440px...")
        page.goto("http://127.0.0.1:3000/pages/student/student-calendar.html", wait_until="networkidle")
        time.sleep(1)

        # Verify KPI Cards
        kpi_cards = page.locator(".cal-kpi-card")
        kpi_count = kpi_cards.count()
        print(f"KPI cards count: {kpi_count}")
        assert kpi_count == 4, f"Expected 4 KPI cards, got {kpi_count}"

        # Verify Month Grid (7 columns: Sun - Sat)
        headers = page.locator(".cal-month-head")
        header_texts = [headers.nth(i).inner_text().strip() for i in range(headers.count())]
        print(f"Month column headers: {header_texts}")
        assert header_texts == ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'], f"Unexpected headers: {header_texts}"

        # Verify Right-Side Details Panel exists & shows default event
        details_panel = page.locator("#calDetailsPanel")
        assert details_panel.is_visible(), "Right-side details panel is not visible on desktop"

        title_el = details_panel.locator(".cal-details-event-title")
        assert title_el.is_visible(), "Event title not visible in details panel"
        initial_title = title_el.inner_text().strip()
        print(f"Initial selected event title: {initial_title}")

        # Verify student permissions: NO Add Event button, NO Edit/Delete buttons
        add_btn = page.locator('[data-action="add-event"]')
        assert add_btn.count() == 0, "Student should not have Add Event button"
        edit_btn = details_panel.locator('[data-action="edit-event"]')
        assert edit_btn.count() == 0, "Student should not have Edit Event button"

        # Click another event chip (e.g. Law Project)
        law_chip = page.locator('.cal-event-chip[data-event-id="EVT-2026-102"]')
        if law_chip.count() > 0:
            law_chip.first.click()
            time.sleep(0.3)
            updated_title = page.locator(".cal-details-event-title").inner_text().strip()
            print(f"After click, selected event title: {updated_title}")
            assert "Law Project" in updated_title, f"Expected Law Project, got {updated_title}"

        # Test Category Filter (Examinations)
        exam_filter = page.locator('.cal-filter-pill[data-category="exam"]')
        exam_filter.click()
        time.sleep(0.3)
        exam_chips = page.locator('.cal-event-chip.cat-exam')
        print(f"Exam chips visible after filter: {exam_chips.count()}")
        assert exam_chips.count() > 0, "Expected exam chips to be visible"

        # Return to All Events
        all_filter = page.locator('.cal-filter-pill[data-category="all"]')
        all_filter.click()
        time.sleep(0.3)

        # Test View Switcher: Week View
        week_pill = page.locator('.cal-view-pill[data-view="week"]')
        week_pill.click()
        time.sleep(0.4)
        week_grid = page.locator('.cal-week-grid')
        assert week_grid.is_visible(), "Week grid is not visible"
        print("Week view rendered successfully")

        # Test View Switcher: Day View
        day_pill = page.locator('.cal-view-pill[data-view="day"]')
        day_pill.click()
        time.sleep(0.4)
        day_view = page.locator('.cal-day-view-container')
        assert day_view.is_visible(), "Day view is not visible"
        print("Day view rendered successfully")

        # Return to Month View
        month_pill = page.locator('.cal-view-pill[data-view="month"]')
        month_pill.click()
        time.sleep(0.4)

        # Take Desktop Screenshot
        shot_desktop = os.path.join(artifact_dir, "academic_calendar_desktop_1440.png")
        page.screenshot(path=shot_desktop, full_page=False)
        print(f"Saved desktop screenshot: {shot_desktop}")

        # ── Test 2: Admin Portal (Testing Add & Edit Permissions) ──
        admin_page = desktop_ctx.new_page()
        print("\n2. Loading Admin Calendar at 1440px...")
        admin_page.goto("http://127.0.0.1:3000/pages/admin/admin-calendar.html", wait_until="networkidle")
        time.sleep(1)

        admin_add_btn = admin_page.locator('[data-action="add-event"]')
        assert admin_add_btn.is_visible(), "Admin should have Add Event button"

        admin_details = admin_page.locator("#calDetailsPanel")
        admin_edit_btn = admin_details.locator('[data-action="edit-event"]')
        admin_del_btn = admin_details.locator('[data-action="delete-event"]')
        assert admin_edit_btn.is_visible(), "Admin should have Edit button"
        assert admin_del_btn.is_visible(), "Admin should have Delete button"
        print("Admin permissions verified successfully")

        # Open Add Event Modal
        admin_add_btn.click()
        time.sleep(0.3)
        modal = admin_page.locator("#calAddEditModal")
        assert modal.is_visible(), "Add Event Modal did not open"
        print("Add Event Modal opened successfully")

        # Close Modal
        modal.locator('.cal-modal-close').click()
        time.sleep(0.3)
        assert not modal.is_visible(), "Modal still visible after close"

        shot_admin = os.path.join(artifact_dir, "academic_calendar_admin_1440.png")
        admin_page.screenshot(path=shot_admin, full_page=False)
        print(f"Saved admin desktop screenshot: {shot_admin}")

        # ── Test 3: Tablet View (768px) ──
        tablet_ctx = browser.new_context(viewport={"width": 768, "height": 1024})
        tab_page = tablet_ctx.new_page()
        print("\n3. Loading Tablet Calendar at 768px...")
        tab_page.goto("http://127.0.0.1:3000/pages/student/student-calendar.html", wait_until="networkidle")
        time.sleep(1)

        # In tablet mode, panel is initially offscreen or closed
        # Click an event to open slide-over drawer
        first_evt = tab_page.locator(".cal-event-chip").first
        first_evt.click()
        time.sleep(0.4)

        tab_panel = tab_page.locator("#calDetailsPanel")
        assert tab_panel.is_visible(), "Drawer did not open on tablet after event click"
        tab_backdrop = tab_page.locator("#calDetailsBackdrop")
        assert tab_backdrop.is_visible(), "Backdrop did not appear on tablet"

        shot_tablet = os.path.join(artifact_dir, "academic_calendar_tablet_768.png")
        tab_page.screenshot(path=shot_tablet, full_page=False)
        print(f"Saved tablet screenshot: {shot_tablet}")

        # ── Test 4: Mobile View (390px) ──
        mobile_ctx = browser.new_context(viewport={"width": 390, "height": 844})
        mob_page = mobile_ctx.new_page()
        print("\n4. Loading Mobile Calendar at 390px...")
        mob_page.goto("http://127.0.0.1:3000/pages/student/student-calendar.html", wait_until="networkidle")
        time.sleep(1)

        # Check mobile calendar layout
        shot_mobile = os.path.join(artifact_dir, "academic_calendar_mobile_390.png")
        mob_page.screenshot(path=shot_mobile, full_page=False)
        print(f"Saved mobile screenshot: {shot_mobile}")

        # Click event on mobile to show full-screen sheet
        mob_evt = mob_page.locator(".cal-event-chip").first
        mob_evt.click()
        time.sleep(0.4)

        mob_panel = mob_page.locator("#calDetailsPanel")
        assert mob_panel.is_visible(), "Mobile sheet did not open on event click"

        shot_mobile_sheet = os.path.join(artifact_dir, "academic_calendar_mobile_sheet_390.png")
        mob_page.screenshot(path=shot_mobile_sheet, full_page=False)
        print(f"Saved mobile sheet screenshot: {shot_mobile_sheet}")

        browser.close()
        print("\nALL CALENDAR REDESIGN VERIFICATION TESTS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    main()
