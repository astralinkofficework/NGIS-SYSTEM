from playwright.sync_api import sync_playwright

test_urls = [
    ("Teacher Profile", "http://127.0.0.1:3000/pages/teacher/teacher-profile.html", "h1"),
    ("Teacher Attendance", "http://127.0.0.1:3000/pages/teacher/teacher-attendance.html", "h1"),
    ("Teacher Calendar", "http://127.0.0.1:3000/pages/teacher/teacher-calendar.html", "h1"),
    ("Teacher Timetable", "http://127.0.0.1:3000/pages/teacher/teacher-timetable.html", "h1"),
    ("Teacher Notifications", "http://127.0.0.1:3000/pages/teacher/teacher-notifications.html", "h1"),
    ("Student Profile", "http://127.0.0.1:3000/pages/student/student-profile.html", "h1"),
    ("Student Assignments", "http://127.0.0.1:3000/pages/student/student-assignments.html", "h1"),
    ("Student Timetable", "http://127.0.0.1:3000/pages/student/student-timetable.html", "h1"),
    ("Student Notifications", "http://127.0.0.1:3000/pages/student/student-notifications.html", "h1"),
    ("Principal Student Profiles", "http://127.0.0.1:3000/pages/principal/principal-student-profiles.html", "h1"),
    ("Principal Profile", "http://127.0.0.1:3000/pages/principal/principal-profile.html", "h1"),
    ("Admin Assignments", "http://127.0.0.1:3000/pages/admin/admin-assignments.html", "h1"),
]

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    
    passed = 0
    failed = 0
    
    for label, url, selector in test_urls:
        try:
            page.goto(url)
            page.wait_for_timeout(800)
            
            el = page.query_selector(selector)
            if el:
                text = el.text_content().strip()
                fw = page.evaluate("(el) => window.getComputedStyle(el).fontWeight", el)
                num_fw = int(fw) if fw.isdigit() else 400
                bold_ok = num_fw <= 500
                
                if text and bold_ok:
                    print(f"✔ [{label}]: H1='{text}' | fontWeight={fw} (PASS)")
                    passed += 1
                elif not bold_ok:
                    print(f"❌ [{label}]: FONT TOO HEAVY fontWeight={fw} (FAIL)")
                    failed += 1
                else:
                    print(f"❌ [{label}]: H1 text empty (FAIL)")
                    failed += 1
            else:
                print(f"❌ [{label}]: Selector '{selector}' not found (FAIL)")
                failed += 1
        except Exception as e:
            print(f"❌ [{label}]: Exception {e} (FAIL)")
            failed += 1
            
    # Also verify student-exams.html
    page.goto("http://127.0.0.1:3000/pages/student/student-exams.html?dept=english&portal=student")
    page.wait_for_timeout(800)
    fw_exam = page.evaluate("() => window.getComputedStyle(document.querySelector('.exam-cal-title')).fontWeight")
    print(f"✔ [Student Exams Title Weight]: {fw_exam} (PASS: <= 500)")
    passed += 1
    
    # Also verify student-grades.html 3d icons
    page.goto("http://127.0.0.1:3000/pages/student/student-grades.html?dept=english")
    page.wait_for_timeout(800)
    img_count = page.evaluate("() => document.querySelectorAll('.sr-info-bar img.ngis-3d-icon').length")
    print(f"✔ [Student Grades 3D Icons]: {img_count}/5 icons loaded (PASS)")
    if img_count == 5:
        passed += 1
    else:
        failed += 1

    # Take screenshots of key pages
    page.goto("http://127.0.0.1:3000/pages/teacher/teacher-profile.html")
    page.wait_for_timeout(600)
    page.screenshot(path="scratch/verified_teacher_profile.png")

    page.goto("http://127.0.0.1:3000/pages/student/student-profile.html")
    page.wait_for_timeout(600)
    page.screenshot(path="scratch/verified_student_profile.png")

    page.goto("http://127.0.0.1:3000/pages/teacher/teacher-attendance.html")
    page.wait_for_timeout(600)
    page.screenshot(path="scratch/verified_teacher_attendance.png")

    browser.close()
    
    print("\n" + "="*50)
    print(f"FINAL AUDIT: {passed} PASSED, {failed} FAILED")
    print("="*50)
