with open('scratch/verify_master_synchronization.py', 'r', encoding='utf-8') as f:
    text = f.read()

old_s5_target = """        # 5.1 Trigger SPA navigation to student-grades.html
        has_nav = page.evaluate("() => Boolean(window.NGISNav || window.NGISRouter)")
        log_check("Global SPA Router Mounted on Window", has_nav)
        
        # Trigger navigation
        page.evaluate("() => { const n = window.NGISNav || window.NGISRouter; if (n) n.navigate('pages/student/student-grades.html?dept=english'); }")
        page.wait_for_timeout(1200)
        
        curr_url = page.url
        navigated_grades = "student-grades.html" in curr_url
        has_progress = page.locator("#ngisProgress").count() > 0 or page.evaluate("() => Boolean(document.getElementById('ngisProgress'))")
        log_check("Seamless SPA Navigation to Student Grades", navigated_grades, f"Current URL: {curr_url}")
        log_check("Global Top Progress Bar Element Active", has_progress)

        # 5.2 Trigger SPA navigation to student-notebook.html
        page.evaluate("() => { const n = window.NGISNav || window.NGISRouter; if (n) n.navigate('pages/student/student-notebook.html'); }")
        page.wait_for_timeout(1200)
        curr_url2 = page.url
        navigated_notebook = "student-notebook.html" in curr_url2
        log_check("Seamless SPA Navigation to Student Notebook", navigated_notebook, f"Current URL: {curr_url2}")"""

new_s5_target = """        # 5.1 Trigger SPA navigation to student-grades.html
        has_nav = page.evaluate("() => Boolean(window.NGISNav || window.NGISRouter)")
        log_check("Global SPA Router Mounted on Window", has_nav)
        
        # Trigger navigation with absolute URL
        page.evaluate("() => { const n = window.NGISNav || window.NGISRouter; if (n) n.navigate('/pages/student/student-grades.html?dept=english'); }")
        page.wait_for_timeout(1500)
        
        curr_url = page.url
        navigated_grades = "student-grades.html" in curr_url
        has_progress = page.evaluate("() => Boolean(document.getElementById('ngisProgress'))")
        log_check("Seamless SPA Navigation to Student Grades", navigated_grades, f"Current URL: {curr_url}")
        log_check("Global Top Progress Bar Element Active", has_progress)

        # 5.2 Trigger SPA navigation to student-notebook.html
        page.evaluate("() => { const n = window.NGISNav || window.NGISRouter; if (n) n.navigate('/pages/student/student-notebook.html'); }")
        page.wait_for_timeout(1500)
        curr_url2 = page.url
        navigated_notebook = "student-notebook.html" in curr_url2
        log_check("Seamless SPA Navigation to Student Notebook", navigated_notebook, f"Current URL: {curr_url2}")"""

assert old_s5_target in text, "old_s5_target not found"
text = text.replace(old_s5_target, new_s5_target)

with open('scratch/verify_master_synchronization.py', 'w', encoding='utf-8') as f:
    f.write(text)

print("Updated verify_master_synchronization.py with absolute paths!")
