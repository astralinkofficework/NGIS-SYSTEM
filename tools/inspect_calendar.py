import json
from playwright.sync_api import sync_playwright

def inspect_calendar():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        # Using 1366x768 - standard laptop size shown in user screenshot
        page = browser.new_page(viewport={"width": 1366, "height": 768})
        page.goto("http://127.0.0.1:3000/pages/student/student-calendar.html", wait_until="networkidle")
        page.wait_for_timeout(500)
        
        info = page.evaluate("""() => {
            const sidePanel = document.querySelector('#calendarDetailDrawer, #eventDrawer, #eventDetailPanel, .event-drawer, .calendar-detail-drawer, [id*="Drawer"], [id*="Detail"]');
            const dayHeaders = Array.from(document.querySelectorAll('.calendar-day-header, .grid-header, [data-weekday], .cal-header-cell')).map(el => ({
                text: el.textContent.trim(),
                x: el.getBoundingClientRect().x,
                width: el.getBoundingClientRect().width,
                right: el.getBoundingClientRect().right
            }));
            const calendarContainer = document.querySelector('.calendar-container, #calendarContainer, .calendar-view, #monthGrid, .calendar-grid-month, [data-view="month"]');
            
            return {
                windowWidth: window.innerWidth,
                dayHeaders: dayHeaders,
                containerRect: calendarContainer ? calendarContainer.getBoundingClientRect() : null,
                sidePanel: sidePanel ? {
                    id: sidePanel.id,
                    className: sidePanel.className,
                    rect: sidePanel.getBoundingClientRect(),
                    display: window.getComputedStyle(sidePanel).display
                } : null
            };
        }""")
        print("Initial calendar info:")
        print(json.dumps(info, indent=2))
        page.screenshot(path="test_artifacts/calendar_initial_1366.png")
        
        # Now click on an event to open the drawer/details panel like in user screenshot
        event_el = page.query_selector(".cal-event, .calendar-event, [data-event-id], .event-chip")
        if event_el:
            print("Clicking event element:", event_el.text_content())
            event_el.click()
            page.wait_for_timeout(500)
            
            info_after = page.evaluate("""() => {
                const sidePanel = document.querySelector('#calendarDetailDrawer, #eventDrawer, #eventDetailPanel, .event-drawer, .calendar-detail-drawer, [id*="Drawer"], [id*="Detail"]');
                const dayHeaders = Array.from(document.querySelectorAll('.calendar-day-header, .grid-header, [data-weekday], .cal-header-cell')).map(el => ({
                    text: el.textContent.trim(),
                    x: el.getBoundingClientRect().x,
                    width: el.getBoundingClientRect().width,
                    right: el.getBoundingClientRect().right
                }));
                const calendarContainer = document.querySelector('.calendar-container, #calendarContainer, .calendar-view, #monthGrid, .calendar-grid-month, [data-view="month"]');
                return {
                    windowWidth: window.innerWidth,
                    dayHeaders: dayHeaders,
                    containerRect: calendarContainer ? calendarContainer.getBoundingClientRect() : null,
                    sidePanel: sidePanel ? {
                        id: sidePanel.id,
                        className: sidePanel.className,
                        rect: sidePanel.getBoundingClientRect(),
                        display: window.getComputedStyle(sidePanel).display
                    } : null
                };
            }""")
            print("\nAfter opening event drawer:")
            print(json.dumps(info_after, indent=2))
            page.screenshot(path="test_artifacts/calendar_with_drawer_1366.png")
            
        browser.close()

if __name__ == "__main__":
    inspect_calendar()
