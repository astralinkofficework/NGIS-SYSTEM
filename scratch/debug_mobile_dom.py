from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 375, "height": 667})
    page.goto("http://127.0.0.1:3000/pages/student/student.html", wait_until="networkidle")
    page.wait_for_timeout(500)

    # Check all elements with toggle-sidebar or hamburger
    buttons = page.evaluate("""() => {
        const els = Array.from(document.querySelectorAll('[data-action="toggle-sidebar"], .hamburger-btn, .htb-hamburger, #menuBtn'));
        return els.map(el => {
            const rect = el.getBoundingClientRect();
            const s = window.getComputedStyle(el);
            return {
                tag: el.tagName,
                id: el.id,
                className: el.className,
                rect: { x: rect.x, y: rect.y, width: rect.width, height: rect.height },
                display: s.display,
                visibility: s.visibility,
                opacity: s.opacity
            };
        });
    }""")
    print("Hamburger/toggle buttons found:", len(buttons))
    for b in buttons:
        print(b)

    # Check bottom nav elements
    bnavs = page.evaluate("""() => {
        const els = Array.from(document.querySelectorAll('#mobBottomNav, .mob-bottomnav, .bottomnav, [data-purpose="bottom-navigation-bar"]'));
        return els.map(el => {
            const rect = el.getBoundingClientRect();
            const s = window.getComputedStyle(el);
            return {
                id: el.id,
                className: el.className,
                childCount: el.children.length,
                innerHtmlLen: el.innerHTML.length,
                rect: { x: rect.x, y: rect.y, width: rect.width, height: rect.height },
                display: s.display,
                visibility: s.visibility
            };
        });
    }""")
    print("\nBottom nav elements found:", len(bnavs))
    for bn in bnavs:
        print(bn)

    browser.close()
