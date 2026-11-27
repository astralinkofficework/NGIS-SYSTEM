import json
import os
import shutil
from playwright.sync_api import sync_playwright

def test_editor():
    os.makedirs('scratch/screenshots', exist_ok=True)
    artifact_dir = r'C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536'
    
    with sync_playwright() as p:
        browser = p.chromium.launch()
        
        # 1. Desktop Test (1440x900)
        page = browser.new_page(viewport={'width': 1440, 'height': 900})
        
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
        
        page.goto('http://127.0.0.1:3000/pages/student/student-notebook.html')
        page.wait_for_timeout(1000)
        
        # Click "New" -> "New Document"
        page.click('#nbNewBtn')
        page.wait_for_timeout(300)
        page.click('[data-create="document"]')
        page.wait_for_timeout(1000)
        
        # Check elements
        elements_to_check = [
            '#nbEditorWorkspace',
            '#nbDocTitleInput',
            '#nbSaveStatus',
            '#nbMenubar',
            '#nbShareDocBtn',
            '#nbFormatToolbar',
            '#nbOutlinePanel',
            '#nbCanvasRuler',
            '#nbDocSurface',
            '#nbAiFloatingAssistant'
        ]
        
        results = {}
        for sel in elements_to_check:
            results[sel] = page.is_visible(sel)
            
        print("Desktop Elements Visibility:", json.dumps(results, indent=2))
        
        # Take full desktop screenshot of editor
        desktop_img_path = 'scratch/screenshots/google_docs_editor_desktop.png'
        page.screenshot(path=desktop_img_path)
        
        # Click "File" menu to verify dropdown opening
        page.click('[data-menu="file"]')
        page.wait_for_timeout(400)
        file_menu_visible = page.is_visible('[data-menu-panel="file"]')
        print("File menu visible on click:", file_menu_visible)
        
        # Take screenshot of open menu
        page.screenshot(path='scratch/screenshots/google_docs_editor_menu_open.png')
        
        # Click outside to close menu
        page.click('#nbDocSurface')
        page.wait_for_timeout(300)
        
        # Click AI chip "Templates" to test AI assistant
        page.click('[data-ai-prompt="templates"]')
        page.wait_for_timeout(500)
        
        # Check if template content was inserted
        content_text = page.inner_text('#nbDocSurface')
        has_template = "Lecture Notes" in content_text or "Essential Concepts" in content_text
        print("Template content inserted successfully:", has_template)
        
        # Take screenshot of document with template content
        page.screenshot(path='scratch/screenshots/google_docs_editor_template_inserted.png')
        
        # Copy to artifact dir
        for fname in ['google_docs_editor_desktop.png', 'google_docs_editor_menu_open.png', 'google_docs_editor_template_inserted.png']:
            src = os.path.join('scratch/screenshots', fname)
            dst = os.path.join(artifact_dir, fname)
            shutil.copy2(src, dst)
            print(f"Copied {fname} to artifacts.")
            
        # 2. Mobile Test (375x812)
        page_mobile = browser.new_page(viewport={'width': 375, 'height': 812})
        page_mobile.goto('http://127.0.0.1:3000/pages/student/student-notebook.html')
        page_mobile.wait_for_timeout(1000)
        
        page_mobile.click('#nbMobileNewDocBtn')
        page_mobile.wait_for_timeout(1000)
        
        mobile_img_path = 'scratch/screenshots/google_docs_editor_mobile_375.png'
        page_mobile.screenshot(path=mobile_img_path)
        shutil.copy2(mobile_img_path, os.path.join(artifact_dir, 'google_docs_editor_mobile_375.png'))
        print("Copied google_docs_editor_mobile_375.png to artifacts.")
        
        print("Console errors:", [e for e in errors if "favicon" not in e and "404" not in e])
        browser.close()

if __name__ == '__main__':
    test_editor()
