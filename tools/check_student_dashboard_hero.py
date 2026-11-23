from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1440, "height": 900})
    page.goto('http://127.0.0.1:3000/pages/student/student.html')
    data = page.evaluate("""() => {
        const h = document.querySelector('.hero, #heroBanner, .student-dashboard-hero');
        return {
            heroFound: !!h,
            tag: h ? h.tagName : null,
            classes: h ? h.className : null,
            bg: h ? window.getComputedStyle(h).backgroundColor : null,
            height: h ? h.offsetHeight : null
        };
    }""")
    print("Student Dashboard:", data)
    b.close()
