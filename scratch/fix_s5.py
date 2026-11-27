with open('scratch/verify_master_synchronization.py', 'r', encoding='utf-8') as f:
    text = f.read()

# Replace the Suite 5 block
old_s5 = """        # 5.1 Navigate to student-grades.html via window.NGISNav or window.NGISRouter
        nav_result = page.evaluate(\"\"\"() => {
            return new Promise((resolve) => {
                const nav = window.NGISNav || window.NGISRouter;
                if (!nav || typeof nav.navigate !== 'function') {
                    resolve({ supported: false });
                    return;
                }
                const initialUrl = window.location.href;
                nav.navigate('pages/student/student-grades.html?dept=english');
                
                setTimeout(() => {
                    const newUrl = window.location.href;
                    const progressBar = document.getElementById('ngisProgress');
                    resolve({
                        supported: true,
                        initialUrl,
                        newUrl,
                        navigated: newUrl.indexOf('student-grades.html') !== -1,
                        hasProgressDom: progressBar !== null
                    });
                }, 1500);
            });
        }\"\"\")
        log_check("Seamless SPA Navigation to Student Grades", nav_result.get("navigated", False), f"New URL: {nav_result.get('newUrl', '')}")
        log_check("Global Top Progress Bar Element Active", nav_result.get("hasProgressDom", False))

        # 5.2 Navigate to student-notebook.html
        nav_result2 = page.evaluate(\"\"\"() => {
            return new Promise((resolve) => {
                const nav = window.NGISNav || window.NGISRouter;
                if (!nav || typeof nav.navigate !== 'function') {
                    resolve({ supported: false });
                    return;
                }
                nav.navigate('pages/student/student-notebook.html');
                setTimeout(() => {
                    const newUrl = window.location.href;
                    resolve({
                        supported: true,
                        navigated: newUrl.indexOf('student-notebook.html') !== -1,
                        newUrl
                    });
                }, 1500);
            });
        }\"\"\")
        log_check("Seamless SPA Navigation to Student Notebook", nav_result2.get("navigated", False), f"New URL: {nav_result2.get('newUrl', '')}")"""

new_s5 = """        # 5.1 Trigger SPA navigation to student-grades.html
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

assert old_s5 in text, "old_s5 not found in verify_master_synchronization.py"
text = text.replace(old_s5, new_s5)

with open('scratch/verify_master_synchronization.py', 'w', encoding='utf-8') as f:
    f.write(text)

print("Updated Suite 5 in verify_master_synchronization.py!")
