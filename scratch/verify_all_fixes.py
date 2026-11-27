import sys
import json
from playwright.sync_api import sync_playwright

def verify_all():
    results = {}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        
        # ── Test 1: Access Denied Page (403) ──────────────────────────
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        console_errors_403 = []
        page.on("pageerror", lambda err: console_errors_403.append(str(err)))
        page.on("console", lambda m: console_errors_403.append(m.text) if m.type == "error" else None)
        
        page.goto("http://127.0.0.1:3000/pages/shared/access-denied.html?attempted=teacher-submissions.html&role=student&needed=teacher", wait_until="networkidle")
        page.wait_for_timeout(1000)
        
        # Check that 'gpp_maybe' text is NOT displayed
        body_text = page.locator("body").inner_text()
        has_raw_gpp = "gpp_maybe" in body_text
        
        # Check shield SVG exists
        shield_svg = page.locator(".denied-icon-wrap svg")
        has_shield_svg = shield_svg.count() > 0
        
        # Check button primary
        btn_portal = page.locator("#btnMyPortal")
        btn_class = btn_portal.get_attribute("class") or ""
        is_btn_primary = "btn-primary" in btn_class
        btn_color = btn_portal.evaluate("el => window.getComputedStyle(el).backgroundColor")
        
        page.screenshot(path="C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/access_denied_verified.png")
        
        results["access_denied"] = {
            "has_raw_gpp_text": has_raw_gpp,
            "has_shield_svg": has_shield_svg,
            "is_btn_primary": is_btn_primary,
            "btn_bg_color": btn_color,
            "console_errors": console_errors_403
        }
        page.close()
        
        # ── Test 2: Student Notebook Google Docs-Inspired Editor ──────────
        page2 = browser.new_page(viewport={"width": 1440, "height": 900})
        console_errors_nb = []
        page2.on("pageerror", lambda err: console_errors_nb.append(str(err)))
        page2.on("console", lambda m: console_errors_nb.append(m.text) if m.type == "error" else None)
        
        page2.goto("http://127.0.0.1:3000/pages/student/student-notebook.html", wait_until="networkidle")
        page2.wait_for_timeout(1200)
        
        # Open document
        open_res = page2.evaluate("""async () => {
            if (window.NGISNotebookDrive && window.NGISNotebookDrive.createNewDocument) {
                await window.NGISNotebookDrive.createNewDocument();
                return { method: 'createNewDocument' };
            }
            return { method: 'none' };
        }""")
        page2.wait_for_timeout(2000)
        
        editor_metrics = page2.evaluate("""() => {
            const ed = document.getElementById('nbEditorWorkspace');
            const outline = document.getElementById('nbOutlinePanel');
            const tabsList = document.getElementById('nbSectionTabsList');
            const ruler = document.getElementById('nbCanvasRuler');
            const vRuler = document.getElementById('nbVerticalRuler');
            const surface = document.getElementById('nbDocSurface');
            const aiAss = document.getElementById('nbAiFloatingAssistant');
            const submitBtn = document.getElementById('nbAiSubmitBtn');
            const submitSvg = submitBtn ? submitBtn.querySelector('svg') : null;
            
            return {
                editorVisible: ed ? window.getComputedStyle(ed).display === 'flex' : false,
                outlineVisible: outline ? window.getComputedStyle(outline).display !== 'none' : false,
                activeTabTitle: tabsList && tabsList.querySelector('.nb-section-tab-row.active .nb-sec-tab-title')
                    ? tabsList.querySelector('.nb-section-tab-row.active .nb-sec-tab-title').textContent : null,
                rulerVisible: ruler ? window.getComputedStyle(ruler).display !== 'none' : false,
                vRulerVisible: vRuler ? window.getComputedStyle(vRuler).display !== 'none' : false,
                surfacePadding: surface ? window.getComputedStyle(surface).padding : null,
                surfaceBg: surface ? window.getComputedStyle(surface).backgroundColor : null,
                aiAssistantVisible: aiAss ? window.getComputedStyle(aiAss).display !== 'none' : false,
                hasUpArrowIcon: !!(submitSvg && submitSvg.innerHTML.includes('M8 15a.5.5'))
            };
        }""")
        
        # Test AI prompt insertion: click "Match writing style" or "Templates"
        page2.click('[data-ai-prompt="templates"]')
        page2.wait_for_timeout(800)
        
        content_after_ai = page2.evaluate("() => document.getElementById('nbDocSurface').innerText.length")
        
        # Capture desktop screenshot
        page2.screenshot(path="C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/google_docs_editor_full_desktop.png")
        
        # Crop editor element
        page2.locator("#nbEditorWorkspace").screenshot(path="C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/google_docs_editor_canvas_focus.png")
        
        # Mobile 375px view
        page2.set_viewport_size({"width": 375, "height": 812})
        page2.wait_for_timeout(800)
        page2.screenshot(path="C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/google_docs_editor_mobile_375.png")
        
        results["editor"] = {
            "metrics": editor_metrics,
            "content_length_after_template": content_after_ai,
            "console_errors": console_errors_nb
        }
        
        browser.close()

    print("VERIFICATION RESULTS:")
    print(json.dumps(results, indent=2))

if __name__ == "__main__":
    verify_all()
