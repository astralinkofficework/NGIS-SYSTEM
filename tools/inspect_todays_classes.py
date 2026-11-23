from playwright.sync_api import sync_playwright
import json

def inspect_todays_classes():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.goto("http://127.0.0.1:3000/pages/student/student.html", wait_until="networkidle")
        page.wait_for_timeout(400)
        
        info = page.evaluate('''() => {
            const card = document.querySelector('#todayClassesList').closest('.workspace-card');
            const rows = Array.from(document.querySelectorAll('#todayClassesList .workspace-row, #todayClassesList .workspace-today-class-row')).map(r => {
                const cs = window.getComputedStyle(r);
                return {
                    text: r.textContent.trim(),
                    className: r.className,
                    bg: cs.backgroundColor,
                    borderLeft: cs.borderLeft,
                    boxShadow: cs.boxShadow,
                    height: cs.height,
                    padding: cs.padding,
                    children: Array.from(r.children).map(c => ({
                        tag: c.tagName,
                        className: c.className,
                        text: c.textContent.trim(),
                        html: c.outerHTML
                    }))
                };
            });
            return {
                cardTitle: card ? card.querySelector('.workspace-card-title').textContent.trim() : null,
                rowsCount: rows.length,
                rows: rows
            };
        }''')
        print(json.dumps(info, indent=2))
        
        # Take focused screenshot of the Today's Classes card
        card_el = page.query_selector('#todayClassesList').evaluate_handle('el => el.closest(".workspace-card")')
        if card_el:
            card_el.as_element().screenshot(path="test_artifacts/current_todays_classes_card.png")
            print("Card screenshot saved to test_artifacts/current_todays_classes_card.png")
            
        browser.close()

if __name__ == "__main__":
    inspect_todays_classes()
