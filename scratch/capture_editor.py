from playwright.sync_api import sync_playwright

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.goto("http://127.0.0.1:3000/pages/student/student-notebook.html", wait_until="networkidle")
        page.wait_for_timeout(1000)
        # Open editor
        page.evaluate("""() => {
            const drive = document.getElementById('nbDriveWorkspace');
            const editor = document.getElementById('nbEditorWorkspace');
            if (drive) drive.style.display = 'none';
            if (editor) {
                editor.classList.add('active');
                editor.style.display = 'flex';
            }
        }""")
        page.wait_for_timeout(1000)
        page.screenshot(path="C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/current_editor_view.png", full_page=False)
        browser.close()
    print("Done screenshot")

if __name__ == "__main__":
    main()
