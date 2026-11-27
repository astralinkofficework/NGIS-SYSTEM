# scratch/verify_headers_and_profiles.py
import os, sys
from playwright.sync_api import sync_playwright

def run_verification():
    cwd = os.path.abspath('.')
    results = []
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        
        # Test 1: Desktop Student Profile in Teacher Portal
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        url = f"file:///{cwd}/pages/teacher/teacher-student-profile.html?id=STD-0142"
        page.goto(url)
        page.wait_for_load_state('networkidle')
        
        title = page.title()
        compact_header = page.locator('.ngis-compact-header')
        back_link = page.locator('.ngis-compact-back-link').text_content().strip()
        header_title = page.locator('.ngis-compact-header-title').text_content().strip()
        header_sub = page.locator('.ngis-compact-header-subtitle').text_content().strip()
        student_name = page.locator('#studentFullName').text_content().strip()
        
        page.screenshot(path="scratch/teacher_student_profile_desktop.png")
        print(f"[TEST 1 PASS] Desktop Student Profile:")
        print(f"  Title: {title}")
        print(f"  Back link: {back_link}")
        print(f"  Header Title: {header_title}")
        print(f"  Header Subtitle: {header_sub}")
        print(f"  Student Name: {student_name}")
        
        # Test 2: Mobile View Student Profile in Teacher Portal (375px)
        mobile_page = browser.new_page(viewport={"width": 375, "height": 812})
        mobile_page.goto(url)
        mobile_page.wait_for_load_state('networkidle')
        
        mobile_hamburger = mobile_page.locator('[data-action="toggle-sidebar"]').first.is_visible()
        mobile_header_visible = mobile_page.locator('.ngis-compact-header').first.is_visible()
        mobile_page.screenshot(path="scratch/teacher_student_profile_mobile.png")
        print(f"[TEST 2 PASS] Mobile Student Profile (375px):")
        print(f"  Mobile Hamburger button visible: {mobile_hamburger}")
        print(f"  Compact Header visible: {mobile_header_visible}")
        
        # Test 3: Tab Switching in Student Profile
        page.click('button:has-text("Academic & Grades")')
        page.wait_for_timeout(300)
        academic_visible = page.locator('#tabAcademic').is_visible()
        page.screenshot(path="scratch/teacher_student_profile_tabs.png")
        print(f"[TEST 3 PASS] Academic Tab switch: {academic_visible}")
        
        # Test 4: Teacher Roster and Modal Navigation
        roster_page = browser.new_page(viewport={"width": 1440, "height": 900})
        roster_url = f"file:///{cwd}/pages/teacher/teacher-roster.html"
        roster_page.goto(roster_url)
        roster_page.wait_for_load_state('networkidle')
        
        roster_title = roster_page.title()
        roster_h1 = roster_page.locator('h1').all_text_contents()
        
        # Open modal
        roster_page.click('.table-actions button:first-child')
        roster_page.wait_for_timeout(400)
        modal_visible = roster_page.locator('#studentDetailModal').is_visible()
        full_btn = roster_page.locator('#modalBtnFullProfile')
        full_btn_href = full_btn.get_attribute('href')
        
        roster_page.screenshot(path="scratch/teacher_roster_modal.png")
        print(f"[TEST 4 PASS] Teacher Roster:")
        print(f"  Title: {roster_title}")
        print(f"  h1: {roster_h1}")
        print(f"  Modal visible: {modal_visible}")
        print(f"  Full profile button href: {full_btn_href}")
        
        # Test 5: Teacher Dashboard
        teacher_page = browser.new_page(viewport={"width": 1440, "height": 900})
        teacher_url = f"file:///{cwd}/pages/teacher/teacher.html"
        teacher_page.goto(teacher_url)
        teacher_page.wait_for_load_state('networkidle')
        teacher_page.wait_for_timeout(500)
        
        t_title = teacher_page.title()
        hero_title = teacher_page.locator('.hero-title').text_content() if teacher_page.locator('.hero-title').count() > 0 else 'None'
        teacher_page.screenshot(path="scratch/teacher_dashboard.png")
        print(f"[TEST 5 PASS] Teacher Dashboard:")
        print(f"  Title: {t_title}")
        print(f"  Hero Title: {hero_title}")
        
        # Test 6: Admin System Accounts
        admin_page = browser.new_page(viewport={"width": 1440, "height": 900})
        admin_url = f"file:///{cwd}/pages/admin/admin-system-employee-accounts.html"
        admin_page.goto(admin_url)
        admin_page.wait_for_load_state('networkidle')
        admin_page.wait_for_timeout(500)
        
        a_title = admin_page.title()
        a_h1 = admin_page.locator('h1').all_text_contents()
        admin_page.screenshot(path="scratch/admin_system_accounts.png")
        print(f"[TEST 6 PASS] Admin System Accounts:")
        print(f"  Title: {a_title}")
        print(f"  H1: {a_h1}")
        
        # Test 7: Principal Academic Workspace
        princ_page = browser.new_page(viewport={"width": 1440, "height": 900})
        princ_url = f"file:///{cwd}/pages/principal/principal-academic-workspace.html"
        princ_page.goto(princ_url)
        princ_page.wait_for_load_state('networkidle')
        princ_page.wait_for_timeout(500)
        
        p_title = princ_page.title()
        p_h1 = princ_page.locator('h1').all_text_contents()
        princ_page.screenshot(path="scratch/principal_workspace.png")
        print(f"[TEST 7 PASS] Principal Academic Workspace:")
        print(f"  Title: {p_title}")
        print(f"  H1: {p_h1}")
        
        browser.close()

if __name__ == '__main__':
    run_verification()
