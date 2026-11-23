from playwright.sync_api import sync_playwright

def inspect():
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page()
        for w in [1440, 768, 375, 320]:
            page.set_viewport_size({"width": w, "height": 800})
            page.goto('http://127.0.0.1:3000/pages/student/student-timetable.html', wait_until='networkidle')
            page.wait_for_timeout(500)
            res = page.evaluate("""() => {
                const hb = document.querySelector('.hero-body');
                const ht = document.querySelector('.hero-text');
                const h = document.getElementById('heroBanner') || document.querySelector('.hero');
                const sub = document.querySelector('.subpage-container');
                return {
                    heroHeight: h ? h.getBoundingClientRect().height : null,
                    heroBodyPadding: hb ? window.getComputedStyle(hb).padding : null,
                    heroPaddingTop: h ? window.getComputedStyle(h).paddingTop : null,
                    heroMarginTop: h ? window.getComputedStyle(h).marginTop : null,
                    subMarginTop: sub ? window.getComputedStyle(sub).marginTop : null,
                    htBottom: ht ? ht.getBoundingClientRect().bottom : null,
                    subTop: sub ? sub.getBoundingClientRect().top : null,
                    diff: (ht && sub) ? (sub.getBoundingClientRect().top - ht.getBoundingClientRect().bottom) : null
                };
            }""")
            print(f"Viewport {w}: {res}")
        b.close()

if __name__ == '__main__':
    inspect()
