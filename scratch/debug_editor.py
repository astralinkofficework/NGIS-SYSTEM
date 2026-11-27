from playwright.sync_api import sync_playwright

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.on("console", lambda msg: print(f"CONSOLE [{msg.type}]: {msg.text}"))
        
        page.goto("http://127.0.0.1:3000/pages/student/student-notebook.html", wait_until="networkidle")
        page.wait_for_timeout(1000)
        
        res = page.evaluate("""async () => {
            // Find existing document or click new doc
            const docItem = document.querySelector('[data-doc-id], .nb-file-card[data-id]');
            if (docItem) {
                docItem.click();
                return { clicked: 'existing' };
            }
            if (window.NGISNotebookDrive && window.NGISNotebookDrive.createNewDocument) {
                await window.NGISNotebookDrive.createNewDocument();
                return { clicked: 'new_via_drive' };
            }
            // Fallback click New -> New Document
            const newBtn = document.getElementById('nbNewBtn');
            if (newBtn) newBtn.click();
            const newDocBtn = document.querySelector('[data-create="document"]');
            if (newDocBtn) newDocBtn.click();
            return { clicked: 'dom_click' };
        }""")
        print("Action:", res)
        page.wait_for_timeout(2500)
        
        state = page.evaluate("""() => {
            const ed = document.getElementById('nbEditorWorkspace');
            const drive = document.getElementById('nbDriveWorkspace');
            return {
                editorDisplay: ed ? window.getComputedStyle(ed).display : 'none',
                editorClasses: ed ? ed.className : '',
                driveDisplay: drive ? window.getComputedStyle(drive).display : 'none',
                bodyClasses: document.body.className
            };
        }""")
        print("State:", state)
        page.screenshot(path="C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/editor_actual.png", full_page=False)
        browser.close()

if __name__ == "__main__":
    main()
