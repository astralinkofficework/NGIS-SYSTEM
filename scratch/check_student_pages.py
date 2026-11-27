from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    
    page.goto("http://127.0.0.1:3000/pages/student/student-exams.html?dept=english&portal=student")
    page.wait_for_timeout(1000)
    page.screenshot(path="scratch/exams_page.png")
    
    page.goto("http://127.0.0.1:3000/pages/student/student-grades.html?dept=english")
    page.wait_for_timeout(1000)
    page.screenshot(path="scratch/grades_page.png")
    
    browser.close()
print("Captured exams and grades.")
