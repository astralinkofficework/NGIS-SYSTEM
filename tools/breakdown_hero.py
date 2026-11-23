from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1024, "height": 768})
    page.goto('http://127.0.0.1:3000/pages/student/student-attendance.html', wait_until='networkidle')
    page.wait_for_timeout(800)
    
    res = page.evaluate("""() => {
        const h = document.getElementById('heroBanner');
        const before = window.getComputedStyle(h, '::before');
        const after = window.getComputedStyle(h, '::after');
        const children = Array.from(h.children).map(c => ({
            tag: c.tagName,
            cls: c.className,
            bg: window.getComputedStyle(c).backgroundColor,
            rect: c.getBoundingClientRect()
        }));
        
        return {
            hBg: window.getComputedStyle(h).backgroundColor,
            hBgImage: window.getComputedStyle(h).backgroundImage,
            hBoxShadow: window.getComputedStyle(h).boxShadow,
            hBorder: window.getComputedStyle(h).border,
            beforeContent: before.content,
            beforeBg: before.backgroundColor,
            beforeRect: before ? { top: before.top, height: before.height } : null,
            afterContent: after.content,
            afterBg: after.backgroundColor,
            children
        };
    }""")
    print("Hero breakdown:", res)
    b.close()
