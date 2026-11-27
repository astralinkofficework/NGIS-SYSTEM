from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 375, "height": 667})
    
    logs = []
    page.on("console", lambda m: logs.append(f"[{m.type}] {m.text}"))
    page.goto("http://127.0.0.1:3000/pages/student/student.html", wait_until="networkidle")
    page.wait_for_timeout(1000)

    scripts = page.evaluate("() => Array.from(document.querySelectorAll('script')).map(s => s.src)")
    print("Scripts loaded:", [s.split('/')[-1] for s in scripts if s])
    
    chip_dock = page.evaluate("() => Boolean(document.getElementById('ngisChipDock'))")
    print("ngisChipDock exists?", chip_dock)
    
    if not chip_dock:
        print("Console logs:")
        for l in logs[-15:]:
            print(" ", l)

    browser.close()
