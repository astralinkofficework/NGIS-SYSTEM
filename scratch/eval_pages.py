from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    
    # 1. Check student-exams.html
    page.goto("http://127.0.0.1:3000/pages/student/student-exams.html?dept=english&portal=student")
    page.wait_for_timeout(1000)
    fw = page.evaluate("() => window.getComputedStyle(document.querySelector('.exam-cal-title')).fontWeight")
    tag_name = page.evaluate("() => document.querySelector('.exam-cal-title')?.outerHTML")
    print(f"Exam Calendar fontWeight: {fw}, HTML: {tag_name}")
    page.screenshot(path="scratch/current_exam_calendar.png")
    
    # 2. Check student-grades.html
    page.goto("http://127.0.0.1:3000/pages/student/student-grades.html?dept=english")
    page.wait_for_timeout(1000)
    icons_info = page.evaluate("""() => {
        return Array.from(document.querySelectorAll('.sr-info-bar img, .sr-info-bar [data-ngis-icon]')).map(el => ({
            tag: el.tagName,
            src: el.src || null,
            icon: el.getAttribute('data-ngis-icon'),
            complete: el.complete || null
        }));
    }""")
    print(f"Grades bar icons: {icons_info}")
    page.screenshot(path="scratch/current_grades_bar.png")
    
    # 3. Check student-notebook.html
    page.goto("http://127.0.0.1:3000/pages/student/student-notebook.html")
    page.wait_for_timeout(1000)
    # Trigger editor view via window.NB or DOM
    page.evaluate("""() => {
        const ws = document.getElementById('nbEditorWorkspace');
        if (ws) ws.style.display = 'flex';
        const canvas = document.getElementById('nbDriveWorkspace');
        if (canvas) canvas.style.display = 'none';
    }""")
    page.wait_for_timeout(500)
    page.screenshot(path="scratch/current_notebook_editor.png")
    print("Notebook editor screenshot taken.")
    
    browser.close()
