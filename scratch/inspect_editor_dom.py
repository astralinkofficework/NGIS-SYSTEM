from playwright.sync_api import sync_playwright

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.goto("http://127.0.0.1:3000/pages/student/student-notebook.html", wait_until="networkidle")
        page.wait_for_timeout(1000)
        
        page.evaluate("""async () => {
            if (window.NGISNotebookDrive && window.NGISNotebookDrive.createNewDocument) {
                await window.NGISNotebookDrive.createNewDocument();
            }
        }""")
        page.wait_for_timeout(2000)
        
        info = page.evaluate("""() => {
            const getBox = id => {
                const el = document.getElementById(id);
                if (!el) return null;
                const r = el.getBoundingClientRect();
                const s = window.getComputedStyle(el);
                return {
                    id,
                    visible: s.display !== 'none' && s.visibility !== 'hidden',
                    top: r.top, left: r.left, width: r.width, height: r.height,
                    bg: s.backgroundColor,
                    color: s.color,
                    borderRadius: s.borderRadius
                };
            };
            
            return {
                outlinePanel: getBox('nbOutlinePanel'),
                outlineTitle: document.querySelector('.nb-outline-title') ? document.querySelector('.nb-outline-title').textContent : null,
                outlineHead: document.querySelector('.nb-outline-head') ? document.querySelector('.nb-outline-head').innerHTML : null,
                sectionTabs: document.getElementById('nbSectionTabsList') ? document.getElementById('nbSectionTabsList').innerHTML : null,
                ruler: getBox('nbCanvasRuler'),
                verticalRuler: getBox('nbVerticalRuler'),
                surface: getBox('nbDocSurface'),
                aiAssistant: getBox('nbAiFloatingAssistant'),
                aiChips: document.querySelector('.nb-ai-chips-row') ? document.querySelector('.nb-ai-chips-row').children.length : 0,
                aiInput: getBox('nbAiPromptInput'),
                toolbar: getBox('nbFormatToolbar'),
                topbar: getBox('nbEdBackBtn')
            };
        }""")
        import json
        print("DOM Info:\n", json.dumps(info, indent=2))
        browser.close()

if __name__ == "__main__":
    main()
