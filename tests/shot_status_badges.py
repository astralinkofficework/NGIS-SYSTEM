"""Visual spot-check: screenshot exam pages (desktop + mobile) after badge fix."""
from playwright.sync_api import sync_playwright

PAGES = [
    ("http://127.0.0.1:3000/pages/teacher/teacher-exams.html", "teacher-exams"),
    ("http://127.0.0.1:3000/pages/admin/admin-exams.html", "admin-exams"),
    ("http://127.0.0.1:3000/pages/shared/exams.html", "shared-exams"),
]

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    for url, name in PAGES:
        try:
            page.goto(url, wait_until="networkidle", timeout=25000)
        except Exception:
            page.goto(url, wait_until="load")
        page.wait_for_timeout(700)
        page.screenshot(path=f"tests/badge_shot_{name}.png", full_page=False)
        print("saved", name)
    # mobile viewport on the worst offender
    mctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                         user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X)")
    mp = mctx.new_page()
    mp.goto("http://127.0.0.1:3000/pages/teacher/teacher-exams.html", wait_until="load", timeout=25000)
    mp.wait_for_timeout(900)
    mp.screenshot(path="tests/badge_shot_teacher-exams-mobile.png")
    print("saved teacher-exams-mobile")
    b.close()
