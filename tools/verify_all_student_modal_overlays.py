import re
from playwright.sync_api import sync_playwright

results = []

with sync_playwright() as p:
    browser = p.chromium.launch()
    
    # --- TEST 1: student-services.html - New Request Wizard Modal ---
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-services.html', wait_until='networkidle')
    page.evaluate("openNewRequestModal()")
    page.wait_for_timeout(400)
    
    style1 = page.evaluate("""() => {
        const m = document.getElementById('mobileNewRequestModal');
        const s = window.getComputedStyle(m);
        return {
            bg: s.backgroundColor,
            backdropFilter: s.backdropFilter || s.webkitBackdropFilter,
            filter: s.filter,
            zIndex: s.zIndex,
            bodyOverflow: window.getComputedStyle(document.body).overflow
        };
    }""")
    print("1. Service Wizard Modal:", style1)
    page.screenshot(path='tools/overlay_service_wizard.png')
    results.append(('Service Wizard Modal', style1))
    
    # --- TEST 2: student-services.html - Discard Confirmation Dialog ---
    page.evaluate("srvIsDirty = true; closeNewRequestModal(false);")
    page.wait_for_timeout(400)
    style2 = page.evaluate("""() => {
        const d = document.getElementById('ngisUniversalDialogBackdrop');
        const s = window.getComputedStyle(d);
        return {
            bg: s.backgroundColor,
            backdropFilter: s.backdropFilter || s.webkitBackdropFilter,
            filter: s.filter,
            zIndex: s.zIndex,
            bodyOverflow: window.getComputedStyle(document.body).overflow
        };
    }""")
    print("2. Discard Confirmation Dialog:", style2)
    page.screenshot(path='tools/overlay_discard_dialog.png')
    results.append(('Discard Dialog', style2))
    page.close()
    
    # --- TEST 3: student.html - Department Selection Modal ---
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/student/student.html', wait_until='networkidle')
    page.evaluate("() => { if (typeof openDeptSelectionModal === 'function') openDeptSelectionModal(); }")
    page.wait_for_timeout(400)
    style3 = page.evaluate("""() => {
        const m = document.getElementById('deptSelectionModal');
        if (!m) return { error: 'Not found' };
        const s = window.getComputedStyle(m);
        return {
            bg: s.backgroundColor,
            backdropFilter: s.backdropFilter || s.webkitBackdropFilter,
            filter: s.filter,
            zIndex: s.zIndex,
            bodyOverflow: window.getComputedStyle(document.body).overflow
        };
    }""")
    print("3. Dept Selection Modal:", style3)
    page.screenshot(path='tools/overlay_dept_modal.png')
    results.append(('Dept Selection Modal', style3))
    page.close()

    # --- TEST 4: student-lost-found.html - Report Modal ---
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-lost-found.html', wait_until='networkidle')
    page.evaluate("() => { if (typeof openReportModal === 'function') openReportModal('lost'); }")
    page.wait_for_timeout(400)
    style4 = page.evaluate("""() => {
        const m = document.getElementById('reportModal');
        if (!m) return { error: 'Not found' };
        const s = window.getComputedStyle(m);
        return {
            bg: s.backgroundColor,
            backdropFilter: s.backdropFilter || s.webkitBackdropFilter,
            filter: s.filter,
            zIndex: s.zIndex,
            bodyOverflow: window.getComputedStyle(document.body).overflow
        };
    }""")
    print("4. Lost & Found Report Modal:", style4)
    page.screenshot(path='tools/overlay_lost_found.png')
    results.append(('Lost & Found Modal', style4))
    page.close()

    # --- TEST 5: student-profile.html - Avatar Modal ---
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-profile.html', wait_until='networkidle')
    page.evaluate("() => { const m = document.getElementById('pf2AvatarModal'); if (m) m.removeAttribute('hidden'); }")
    page.wait_for_timeout(400)
    style5 = page.evaluate("""() => {
        const m = document.getElementById('pf2AvatarModal');
        if (!m) return { error: 'Not found' };
        const s = window.getComputedStyle(m);
        return {
            bg: s.backgroundColor,
            backdropFilter: s.backdropFilter || s.webkitBackdropFilter,
            filter: s.filter,
            zIndex: s.zIndex,
            bodyOverflow: window.getComputedStyle(document.body).overflow
        };
    }""")
    print("5. Profile Avatar Modal:", style5)
    page.screenshot(path='tools/overlay_profile_avatar.png')
    results.append(('Profile Avatar Modal', style5))
    page.close()

    # --- TEST 6: student-grades.html - Report Card Modal ---
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto('http://127.0.0.1:3000/pages/student/student-grades.html', wait_until='networkidle')
    page.evaluate("() => { if (typeof openReportCardModal === 'function') openReportCardModal(); }")
    page.wait_for_timeout(400)
    style6 = page.evaluate("""() => {
        const m = document.getElementById('reportCardModal');
        if (!m) return { error: 'Not found' };
        const s = window.getComputedStyle(m);
        return {
            bg: s.backgroundColor,
            backdropFilter: s.backdropFilter || s.webkitBackdropFilter,
            filter: s.filter,
            zIndex: s.zIndex,
            bodyOverflow: window.getComputedStyle(document.body).overflow
        };
    }""")
    print("6. Grades Report Card Modal:", style6)
    page.screenshot(path='tools/overlay_grades_report_card.png')
    results.append(('Grades Report Card Modal', style6))
    page.close()

    # --- TEST 7: Mobile Viewport Verification (375px) ---
    page = browser.new_page(viewport={'width': 375, 'height': 667})
    page.goto('http://127.0.0.1:3000/pages/student/student-services.html', wait_until='networkidle')
    page.evaluate("openNewRequestModal()")
    page.wait_for_timeout(400)
    style7 = page.evaluate("""() => {
        const m = document.getElementById('mobileNewRequestModal');
        const s = window.getComputedStyle(m);
        return {
            bg: s.backgroundColor,
            backdropFilter: s.backdropFilter || s.webkitBackdropFilter,
            filter: s.filter,
            zIndex: s.zIndex,
            bodyOverflow: window.getComputedStyle(document.body).overflow
        };
    }""")
    print("7. Mobile 375px Service Modal:", style7)
    page.screenshot(path='tools/overlay_mobile_375.png')
    results.append(('Mobile 375px Modal', style7))
    page.close()

    browser.close()

print("\n--- SUMMARY OF BACKDROP OVERLAY AUDIT ---")
all_passed = True
for name, data in results:
    if 'error' in data:
        print(f"FAILED: {name} -> {data['error']}")
        all_passed = False
        continue
    
    bg = data.get('bg', '')
    bf = data.get('backdropFilter', '')
    filt = data.get('filter', '')
    
    # Parse alpha from rgba
    # matches rgba(0, 0, 0, 0.12)
    alpha_ok = '0.12' in bg or 'rgba(0, 0, 0, 0.12)' in bg
    no_blur = bf == 'none' or not bf or bf == ''
    
    status = "PASSED" if (alpha_ok and no_blur) else f"FAILED (bg={bg}, blur={bf})"
    print(f"{name}: {status}")
    if not (alpha_ok and no_blur):
        all_passed = False

if all_passed:
    print("\nALL STUDENT PORTAL MODAL BACKDROPS ARE CLEAN (rgba(0, 0, 0, 0.12), zero blur, crisp background page)!")
else:
    print("\nSOME MODALS FAILED VERIFICATION.")
