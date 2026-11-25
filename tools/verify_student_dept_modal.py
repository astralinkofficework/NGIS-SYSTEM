from playwright.sync_api import sync_playwright

def run():
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        page = b.new_page(viewport={'width': 1280, 'height': 800})

        cases = [
            ('My Classes', 'Select Department for My Classes', 'student-timetable.html?dept=math'),
            ('Assignments', 'Select Department for Assignments', 'student-assignments.html?dept=math'),
            ('Lessons', 'Select Department for Lessons', '../shared/lessons.html?dept=math&portal=student'),
            ('Grades', 'Select Department for Grades', 'student-grades.html?dept=math'),
        ]

        for label, expected_title, expected_href in cases:
            page.goto('http://localhost:3000/pages/student/student.html')
            page.wait_for_load_state('networkidle')
            page.wait_for_timeout(200)

            page.locator('.workspace-nav-card', has_text=label).click()
            page.wait_for_timeout(300)

            modal = page.locator('#deptSelectionModal')
            assert modal.is_visible(), f"Modal should open when clicking {label}"
            title = page.locator('#deptModalTitle').text_content().strip()
            assert title == expected_title, f"Expected '{expected_title}', got '{title}'"

            info = page.evaluate("""() => {
                const d = document.querySelector('#deptSelectionModal .ngis-dept-modal-dialog');
                const mathLink = document.querySelector('#deptModalList a[data-dept-id="math"]');
                const sciLink = document.querySelector('#deptModalList a[data-dept-id="science"]');
                return {
                    dialogWidth: d.getBoundingClientRect().width,
                    mathHref: mathLink ? mathLink.getAttribute('href') : null,
                    sciHref: sciLink ? sciLink.getAttribute('href') : null,
                    rowCount: document.querySelectorAll('#deptModalList a.ngis-dept-row').length
                };
            }""")
            print(f"[{label}] title='{title}' width={info['dialogWidth']} mathHref={info['mathHref']} sciHref={info['sciHref']} rows={info['rowCount']}")
            assert 400 <= info['dialogWidth'] <= 570, f"Expected centered ~560px dialog, got {info['dialogWidth']}"
            assert info['mathHref'] == expected_href, f"Expected href '{expected_href}', got '{info['mathHref']}'"
            assert info['rowCount'] == 8, f"Expected 8 department rows (All + 7 depts), got {info['rowCount']}"

            if label == 'Assignments':
                page.screenshot(path='C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/student_dept_modal_desktop.png')

            # Click Mathematics Department link and verify href navigation
            page.locator('#deptModalList a[data-dept-id="math"]').click()
            page.wait_for_load_state('networkidle')
            page.wait_for_timeout(250)
            print(f"  -> Navigated to: {page.url}")
            assert 'dept=math' in page.url, f"Expected dept=math in URL, got {page.url}"

            if label == 'Assignments':
                assert page.locator('#asgnDeptFilterBanner').is_visible(), "Assignments filter banner should be visible"
            elif label == 'Grades':
                assert page.locator('#gradesDeptFilterBanner').is_visible(), "Grades filter banner should be visible"

        # Mobile viewport test
        page.set_viewport_size({'width': 375, 'height': 812})
        page.goto('http://localhost:3000/pages/student/student.html')
        page.wait_for_load_state('networkidle')
        page.wait_for_timeout(250)

        page.locator('.workspace-nav-card', has_text='Lessons').click()
        page.wait_for_timeout(350)
        mob_metrics = page.evaluate("""() => ({
            scrollWidth: document.documentElement.scrollWidth,
            clientWidth: document.documentElement.clientWidth,
            dialogRect: document.querySelector('#deptSelectionModal .ngis-dept-modal-dialog').getBoundingClientRect()
        })""")
        print("Mobile modal metrics:", mob_metrics)
        assert mob_metrics['scrollWidth'] <= mob_metrics['clientWidth'] + 2, "No horizontal overflow on mobile"
        page.screenshot(path='C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/student_dept_modal_mobile.png')

        # Close via close button
        page.locator('#deptSelectionModal .ngis-dept-modal-close').click()
        page.wait_for_timeout(250)
        assert 'is-open' not in (page.locator('#deptSelectionModal').get_attribute('class') or ''), "Modal should close"

        b.close()
        print("ALL STUDENT DEPT MODAL TESTS PASSED!")

if __name__ == '__main__':
    run()
