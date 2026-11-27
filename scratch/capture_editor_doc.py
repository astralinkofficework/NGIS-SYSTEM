from playwright.sync_api import sync_playwright

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.goto("http://127.0.0.1:3000/pages/student/student-notebook.html", wait_until="networkidle")
        page.wait_for_timeout(1000)
        
        # Trigger openDocument via window.NGISNotebookEditor.openDocument or clicking New Document
        page.evaluate("""async () => {
            if (window.NGISNotebookEditor && window.NGISNotebookEditor.openNewDocument) {
                await window.NGISNotebookEditor.openNewDocument();
            } else {
                const btn = document.querySelector('[data-create="document"]');
                if (btn) btn.click();
            }
        }""")
        page.wait_for_timeout(1500)
        page.screenshot(path="C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/editor_new_doc_view.png", full_page=False)
        browser.close()
    print("Done screenshot")

if __name__ == "__main__":
    main()
