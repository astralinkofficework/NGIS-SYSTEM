import os
from playwright.sync_api import sync_playwright

BASE_URL = "http://127.0.0.1:3000"
ARTIFACTS_DIR = r"C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536"

def verify_interaction():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()

        print("Navigating to Student Dashboard...")
        page.goto(f"{BASE_URL}/pages/student/student.html", wait_until="networkidle")
        page.wait_for_timeout(1000)

        # 1. Verify arrows are removed
        rows = page.query_selector_all("#todayClassesList .workspace-row")
        print(f"Found {len(rows)} Today's Classes rows.")

        chevrons = page.query_selector_all("#todayClassesList .workspace-row-chevron, #todayClassesList [data-ngis-icon='chevronRight'], #todayClassesList svg.bi-chevron-right")
        print(f"Number of arrow/chevron icons found: {len(chevrons)} (Expected: 0)")
        assert len(chevrons) == 0, f"Expected 0 chevrons, but found {len(chevrons)}"

        # 2. Check normal computed styles of first row
        first_row = rows[0]
        normal_bg = page.evaluate("(el) => window.getComputedStyle(el).backgroundColor", first_row)
        normal_cursor = page.evaluate("(el) => window.getComputedStyle(el).cursor", first_row)
        print(f"Normal Row Background: {normal_bg}, Cursor: {normal_cursor}")
        assert normal_cursor == "pointer", f"Expected pointer cursor, got {normal_cursor}"

        # Capture normal state of Today's Classes card
        card = page.query_selector(".workspace-card")
        if card:
            card.screenshot(path=os.path.join(ARTIFACTS_DIR, "todays_classes_no_arrows_normal.png"))

        # 3. Hover over second row and inspect hover styles
        second_row = rows[1]
        box = second_row.bounding_box()
        page.mouse.move(box['x'] + 50, box['y'] + 15)
        page.wait_for_timeout(300)

        hover_bg = page.evaluate("(el) => window.getComputedStyle(el).backgroundColor", second_row)
        hover_border_left = page.evaluate("(el) => window.getComputedStyle(el).borderLeftColor", second_row)
        hover_shadow = page.evaluate("(el) => window.getComputedStyle(el).boxShadow", second_row)
        heading_color = page.evaluate("(el) => window.getComputedStyle(el.querySelector('.workspace-row-heading')).color", second_row)
        dot_shadow = page.evaluate("(el) => window.getComputedStyle(el.querySelector('.workspace-status-dot')).boxShadow", second_row)
        print(f"Hovered Row Background: {hover_bg}")
        print(f"Hovered Row Border Left: {hover_border_left}")
        print(f"Hovered Row Inset BoxShadow: {hover_shadow}")
        print(f"Hovered Row Heading Color: {heading_color}")
        print(f"Hovered Row Dot BoxShadow: {dot_shadow}")

        # Capture hovered state
        if card:
            card.screenshot(path=os.path.join(ARTIFACTS_DIR, "todays_classes_row_hovered.png"))

        # 4. Check Mobile view (390px)
        page.set_viewport_size({"width": 390, "height": 844})
        page.wait_for_timeout(400)
        mobile_chevrons = page.query_selector_all("#todayClassesList .workspace-row-chevron, #todayClassesList [data-ngis-icon='chevronRight']")
        print(f"Mobile chevrons found: {len(mobile_chevrons)} (Expected: 0)")
        
        mobile_card = page.query_selector(".workspace-card")
        if mobile_card:
            mobile_card.screenshot(path=os.path.join(ARTIFACTS_DIR, "todays_classes_mobile_390.png"))

        # Full page desktop screenshot
        page.set_viewport_size({"width": 1440, "height": 900})
        page.wait_for_timeout(300)
        page.screenshot(path=os.path.join(ARTIFACTS_DIR, "student_dashboard_todays_classes_tactile.png"))

        browser.close()
        print("All tests passed successfully!")

if __name__ == "__main__":
    verify_interaction()
