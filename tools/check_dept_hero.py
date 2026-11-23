from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page()
    page.goto('http://127.0.0.1:3000/pages/shared/department.html?id=khmer&portal=student')
    data = page.evaluate("""() => {
        const h = document.getElementById('heroBanner');
        return {
            heroExists: !!h,
            heroClass: h ? h.className : null,
            heroChildren: h ? Array.from(h.children).map(c => c.className) : [],
            heroDisplay: h ? window.getComputedStyle(h).display : null,
            heroHeight: h ? h.offsetHeight : null
        };
    }""")
    print("Department Hero Info:", data)
    b.close()
