from playwright.sync_api import sync_playwright

def run():
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        page = b.new_page(viewport={'width': 1280, 'height': 800})

        # 1. departments.html
        page.goto('http://localhost:3000/pages/shared/departments.html?portal=student')
        page.wait_for_load_state('networkidle')
        page.wait_for_timeout(300)
        depts = page.evaluate("""() => ({
            cardCount: document.querySelectorAll('.dept-card').length,
            deptNames: Array.from(document.querySelectorAll('.dept-card')).map(el => el.getAttribute('data-dept')),
            bodyText: document.body.innerText
        })""")
        print("departments.html:", depts['cardCount'], depts['deptNames'])
        assert depts['cardCount'] == 3, f"Expected 3 dept cards, got {depts['cardCount']}"
        assert set(depts['deptNames']) == {'english', 'khmer', 'chinese'}
        assert 'Need academic advisory' not in depts['bodyText']
        assert 'Overview of academic programs' not in depts['bodyText']
        page.screenshot(path='C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/cleanup_departments.png')

        # 2. student-attendance.html
        page.goto('http://localhost:3000/pages/student/student-attendance.html')
        page.wait_for_load_state('networkidle')
        page.wait_for_timeout(300)
        att_txt = page.evaluate("() => document.body.innerText")
        assert 'Real-time attendance logs' not in att_txt
        print("student-attendance.html: subtitle removed OK")

        # 3. student-grades.html
        page.goto('http://localhost:3000/pages/student/student-grades.html')
        page.wait_for_load_state('networkidle')
        page.wait_for_timeout(300)
        grd_txt = page.evaluate("() => document.body.innerText")
        assert 'Official semester records, monthly reviews, and performance evaluations' not in grd_txt
        print("student-grades.html: subtitle removed OK")

        # 4. student-exams.html?dept=english
        page.goto('http://localhost:3000/pages/student/student-exams.html?dept=english')
        page.wait_for_load_state('networkidle')
        page.wait_for_timeout(300)
        exm = page.evaluate("""() => ({
            kpiCount: document.querySelectorAll('.exams-kpi-card').length,
            heroBodyCount: document.querySelectorAll('.hero-body').length,
            calVisible: !!document.querySelector('.exam-cal-card'),
            bodyText: document.body.innerText
        })""")
        print("student-exams.html:", exm['kpiCount'], exm['heroBodyCount'], exm['calVisible'])
        assert exm['kpiCount'] == 0, "KPI cards should be removed"
        assert exm['heroBodyCount'] == 0, "hero-body should be removed"
        assert exm['calVisible'], "Exam calendar should remain visible"
        assert 'Official English Literature assessment dates' not in exm['bodyText']
        page.screenshot(path='C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/cleanup_student_exams.png')

        b.close()
        print("ALL CLEANUP VERIFICATIONS PASSED!")

if __name__ == '__main__':
    run()
