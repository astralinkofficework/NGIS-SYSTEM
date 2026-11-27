from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    page.goto("http://127.0.0.1:3000/pages/student/student-exams.html?dept=english&portal=student")
    page.wait_for_timeout(1000)
    page.evaluate("() => window.scrollTo(0, 0)")
    page.wait_for_timeout(500)
    page.screenshot(path="scratch/exam_top.png")
    
    # Check if there is any scroll offset
    scroll_y = page.evaluate("() => window.scrollY")
    print(f"scrollY: {scroll_y}")
    browser.close()
