from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000"
PAGES = [
    ("teacher", "/pages/teacher/teacher-lost-found.html"),
    ("student", "/pages/student/student-lost-found.html"),
]
WIDTHS = [1440, 375]

with sync_playwright() as p:
    browser = p.chromium.launch()
    for role, path in PAGES:
        for width in WIDTHS:
            page = browser.new_page(viewport={"width": width, "height": 900})
            errors = []
            page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
            page.goto(BASE + path, wait_until="networkidle", timeout=30000)
            page.wait_for_timeout(700)
            data = page.evaluate("""() => ({
              url: location.href,
              cards: document.querySelectorAll('.lf-card').length,
              count: document.querySelector('#lfResultCount')?.textContent || '',
              overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
              reportButtons: document.querySelectorAll('[data-lf-report], #lfReportBtn').length,
              hero: document.querySelectorAll('.lf-hero-banner').length,
              imgs: document.querySelectorAll('.lf-card-media img').length,
              placeholders: document.querySelectorAll('.lf-photo-placeholder').length,
              title: document.querySelector('h1')?.textContent || '',
              category: document.querySelectorAll('.lf-cat-chip').length,
              tabs: document.querySelectorAll('.lf-tabs button').length,
              filterVisible: !!document.querySelector('#lfFilterBtn') && getComputedStyle(document.querySelector('#lfFilterBtn')).display !== 'none'
            })""")
            print(role, width, data)
            print("errors", errors[:6])
            page.screenshot(path=f"tests/lfafter_{role}_{width}.png", full_page=True)
            page.close()
    browser.close()
