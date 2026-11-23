from playwright.sync_api import sync_playwright

def test_clicks():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1366, "height": 768})
        page.goto("http://127.0.0.1:3000/pages/student/student-calendar.html", wait_until="networkidle")
        
        # Test 1: Month view click on empty day cell
        day_10 = page.query_selector(".cal-day-cell[data-date='2026-11-10']")
        print("Day 10 cell exists:", bool(day_10))
        if day_10:
            day_10.click()
            page.wait_for_timeout(300)
            modal = page.query_selector("#calAddEditModal")
            modal_visible = modal and page.evaluate("el => window.getComputedStyle(el).display !== 'none'", modal)
            date_val = page.evaluate("() => document.getElementById('evtFormStartDate') ? document.getElementById('evtFormStartDate').value : null")
            print("Month click: modal visible =", modal_visible, "date =", date_val)
            page.screenshot(path="test_artifacts/calendar_add_modal_month.png")
            
            # Close modal
            cancel_btn = page.query_selector("[data-action='close-add-modal']")
            if cancel_btn:
                cancel_btn.click()
                page.wait_for_timeout(200)

        # Test 2: Switch to Week view
        week_btn = page.query_selector("[data-action='view-week']")
        if week_btn:
            week_btn.click()
            page.wait_for_timeout(300)
            hour_cell = page.query_selector(".cal-hour-cell")
            print("Week hour cell exists:", bool(hour_cell))
            if hour_cell:
                hour_cell.click()
                page.wait_for_timeout(300)
                modal = page.query_selector("#calAddEditModal")
                modal_visible = modal and page.evaluate("el => window.getComputedStyle(el).display !== 'none'", modal)
                print("Week click: modal visible =", modal_visible)
                cancel_btn = page.query_selector("[data-action='close-add-modal']")
                if cancel_btn:
                    cancel_btn.click()
                    page.wait_for_timeout(200)

        # Test 3: Switch to Day view
        day_btn = page.query_selector("[data-action='view-day']")
        if day_btn:
            day_btn.click()
            page.wait_for_timeout(300)
            day_row = page.query_selector(".cal-day-row-slot, .cal-time-slot, [data-time]")
            print("Day row exists:", bool(day_row))
            if day_row:
                day_row.click()
                page.wait_for_timeout(300)
                modal = page.query_selector("#calAddEditModal")
                modal_visible = modal and page.evaluate("el => window.getComputedStyle(el).display !== 'none'", modal)
                print("Day row click: modal visible =", modal_visible)

        browser.close()

if __name__ == "__main__":
    test_clicks()
