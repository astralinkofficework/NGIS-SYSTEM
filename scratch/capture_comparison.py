from playwright.sync_api import sync_playwright

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.goto("http://127.0.0.1:3000/pages/student/student-notebook.html", wait_until="networkidle")
        page.wait_for_timeout(1000)
        
        # Open document
        page.evaluate("""async () => {
            if (window.NGISNotebookDrive && window.NGISNotebookDrive.createNewDocument) {
                await window.NGISNotebookDrive.createNewDocument();
            }
        }""")
        page.wait_for_timeout(2000)
        
        # Take full editor screenshot
        editor_el = page.locator("#nbEditorWorkspace")
        editor_el.screenshot(path="C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/editor_element_cropped.png")
        
        # Also take full viewport screenshot
        page.screenshot(path="C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/full_page_editor.png")
        browser.close()
    print("Screenshots captured successfully")

if __name__ == "__main__":
    main()
