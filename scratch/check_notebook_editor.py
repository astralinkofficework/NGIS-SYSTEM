import os
from playwright.sync_api import sync_playwright

def check():
    os.makedirs('scratch/screenshots', exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={'width': 1440, 'height': 900})
        page.goto('http://127.0.0.1:3000/pages/student/student-notebook.html')
        page.wait_for_timeout(1000)
        
        # Take screenshot of notebook drive
        page.screenshot(path='scratch/screenshots/notebook_drive_current.png')
        
        # Click "New" -> "New Document" to enter editor
        page.click('#nbNewBtn')
        page.wait_for_timeout(300)
        page.click('[data-create="document"]')
        page.wait_for_timeout(1000)
        
        # Take screenshot of editor
        page.screenshot(path='scratch/screenshots/notebook_editor_current.png')
        
        # Check elements in editor
        print("Editor visible:", page.is_visible('#nbEditorWorkspace'))
        print("Drive visible:", page.is_visible('#nbDriveWorkspace'))
        
        browser.close()

if __name__ == '__main__':
    check()
