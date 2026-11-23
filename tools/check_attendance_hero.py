from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page()
    page.goto('http://127.0.0.1:3000/pages/student/student-attendance.html')
    data = page.evaluate("""() => {
        const h = document.querySelector('.hero, #heroBanner');
        const b = document.querySelector('.hero-body');
        return {
            hBg: h ? window.getComputedStyle(h).backgroundColor : null,
            hBgImg: h ? window.getComputedStyle(h).backgroundImage : null,
            bBg: b ? window.getComputedStyle(b).backgroundColor : null,
            bBgImg: b ? window.getComputedStyle(b).backgroundImage : null,
            classes: h ? h.className : null
        };
    }""")
    print("Attendance:", data)
    b.close()
