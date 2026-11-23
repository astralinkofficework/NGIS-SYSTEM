import os
import sys
from playwright.sync_api import sync_playwright

BASE_URL = "http://127.0.0.1:3000"
ARTIFACTS_DIR = r"C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536"

PAGES_TO_TEST = [
    {"name": "Landing", "url": f"{BASE_URL}/index.html", "portal": "Public"},
    {"name": "Student Dashboard", "url": f"{BASE_URL}/pages/student/student.html", "portal": "Student"},
    {"name": "Student Assignments", "url": f"{BASE_URL}/pages/student/student-assignments.html", "portal": "Student"},
    {"name": "Student Grades", "url": f"{BASE_URL}/pages/student/student-grades.html", "portal": "Student"},
    {"name": "Student Attendance", "url": f"{BASE_URL}/pages/student/student-attendance.html", "portal": "Student"},
    {"name": "Student Calendar", "url": f"{BASE_URL}/pages/student/student-calendar.html", "portal": "Student"},
    {"name": "Admin Dashboard", "url": f"{BASE_URL}/pages/admin/admin.html", "portal": "Admin"},
    {"name": "Admin Attendance", "url": f"{BASE_URL}/pages/admin/admin-attendance.html", "portal": "Admin"},
    {"name": "Teacher Dashboard", "url": f"{BASE_URL}/pages/teacher/teacher.html", "portal": "Teacher"},
    {"name": "Teacher Attendance", "url": f"{BASE_URL}/pages/teacher/teacher-attendance.html", "portal": "Teacher"},
    {"name": "Principal Dashboard", "url": f"{BASE_URL}/pages/principal/principal.html", "portal": "Principal"},
    {"name": "Shared Calendar", "url": f"{BASE_URL}/pages/shared/calendar.html", "portal": "Shared"},
]

VIEWPORTS = [
    {"name": "Mobile 320", "width": 320, "height": 640},
    {"name": "Mobile 375", "width": 375, "height": 667},
    {"name": "Mobile 390", "width": 390, "height": 844},
    {"name": "Mobile 430", "width": 430, "height": 932},
    {"name": "Tablet 768", "width": 768, "height": 1024},
    {"name": "Tablet 1024", "width": 1024, "height": 768},
    {"name": "Desktop 1440", "width": 1440, "height": 900},
    {"name": "Desktop 1920", "width": 1920, "height": 1080},
]

def verify_typography():
    results = []
    print("=== STARTING NGIS GLOBAL TYPOGRAPHY VERIFICATION ===")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()

        for page_info in PAGES_TO_TEST:
            print(f"\nTesting {page_info['portal']} -> {page_info['name']} ({page_info['url']})")
            try:
                response = page.goto(page_info["url"], wait_until="networkidle", timeout=15000)
                if not response or response.status >= 400:
                    print(f"  [ERROR] Page failed to load with status {response.status if response else 'None'}")
                    continue
                
                # Wait for fonts to load
                page.wait_for_timeout(1000)

                # Evaluate computed styles
                eval_data = page.evaluate("""() => {
                    const getStyle = (el, prop) => el ? window.getComputedStyle(el).getPropertyValue(prop) : null;
                    
                    const body = document.body;
                    const h1 = document.querySelector('h1, .page-title, .dash-hero-title');
                    const h2 = document.querySelector('h2, .section-title, .dash-card-title');
                    const h3 = document.querySelector('h3, .subsection-title, .modal-title');
                    const btn = document.querySelector('button, .btn, .ngis-btn-primary');
                    const input = document.querySelector('input:not([type="checkbox"]):not([type="hidden"]), select, textarea');
                    const dataElem = document.querySelector('.stat-val, .kpi-value, .stat-number, .font-data, td.num');
                    const khmerElem = document.querySelector('.font-khmer, [lang="km"], [data-lang="km"], .ks-h1, .khmer-text, .dept-card-kh');
                    const sideBrand = document.querySelector('.side-brand-name, .nav-link');
                    
                    return {
                        bodyFont: getStyle(body, 'font-family'),
                        bodySize: getStyle(body, 'font-size'),
                        h1Font: getStyle(h1, 'font-family'),
                        h1Weight: getStyle(h1, 'font-weight'),
                        h1Size: getStyle(h1, 'font-size'),
                        h2Font: getStyle(h2, 'font-family'),
                        h2Weight: getStyle(h2, 'font-weight'),
                        btnFont: getStyle(btn, 'font-family'),
                        btnWeight: getStyle(btn, 'font-weight'),
                        inputFont: getStyle(input, 'font-family'),
                        dataFont: getStyle(dataElem, 'font-family'),
                        khmerFont: getStyle(khmerElem, 'font-family'),
                        navFont: getStyle(sideBrand, 'font-family'),
                        fontsLoaded: {
                            plusJakarta: document.fonts.check('16px "Plus Jakarta Sans"'),
                            inter: document.fonts.check('16px "Inter"'),
                            cinzel: document.fonts.check('16px "Cinzel"'),
                            kantumruy: document.fonts.check('16px "Kantumruy Pro"')
                        },
                        hasHorizontalOverflow: document.documentElement.scrollWidth > window.innerWidth
                    };
                }""")

                print(f"  Body Font: {eval_data['bodyFont']}")
                print(f"  H1 Font: {eval_data['h1Font']} (Weight: {eval_data['h1Weight']}, Size: {eval_data['h1Size']})")
                print(f"  Button Font: {eval_data['btnFont']} (Weight: {eval_data['btnWeight']})")
                print(f"  Input Font: {eval_data['inputFont']}")
                print(f"  Data/Number Font: {eval_data['dataFont']}")
                print(f"  Khmer Font: {eval_data['khmerFont']}")
                print(f"  Sidebar Font: {eval_data['navFont']}")
                print(f"  Font Load Status: {eval_data['fontsLoaded']}")
                print(f"  Horizontal Overflow: {eval_data['hasHorizontalOverflow']}")

                results.append({
                    "page": page_info["name"],
                    "portal": page_info["portal"],
                    "data": eval_data
                })

                # Capture representative screenshots
                if page_info["name"] == "Student Dashboard":
                    page.screenshot(path=os.path.join(ARTIFACTS_DIR, "typography_student_dashboard_1440.png"))
                elif page_info["name"] == "Student Attendance":
                    page.screenshot(path=os.path.join(ARTIFACTS_DIR, "typography_student_attendance_1440.png"))
                elif page_info["name"] == "Student Grades":
                    page.screenshot(path=os.path.join(ARTIFACTS_DIR, "typography_student_grades_1440.png"))
                elif page_info["name"] == "Admin Dashboard":
                    page.screenshot(path=os.path.join(ARTIFACTS_DIR, "typography_admin_dashboard_1440.png"))
                elif page_info["name"] == "Teacher Dashboard":
                    page.screenshot(path=os.path.join(ARTIFACTS_DIR, "typography_teacher_dashboard_1440.png"))
                elif page_info["name"] == "Principal Dashboard":
                    page.screenshot(path=os.path.join(ARTIFACTS_DIR, "typography_principal_dashboard_1440.png"))
                elif page_info["name"] == "Shared Calendar":
                    page.screenshot(path=os.path.join(ARTIFACTS_DIR, "typography_shared_calendar_1440.png"))

            except Exception as e:
                print(f"  [ERROR] Exception on {page_info['name']}: {e}")

        # Test responsive viewports on Student Dashboard
        print("\n=== TESTING RESPONSIVE VIEWPORTS ===")
        for vp in VIEWPORTS:
            page.set_viewport_size({"width": vp["width"], "height": vp["height"]})
            page.goto(f"{BASE_URL}/pages/student/student.html", wait_until="networkidle")
            page.wait_for_timeout(500)
            
            overflow = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth")
            body_font = page.evaluate("() => window.getComputedStyle(document.body).fontFamily")
            h1_font = page.evaluate("() => { const h1 = document.querySelector('h1, .page-title, .dash-hero-title'); return h1 ? window.getComputedStyle(h1).fontFamily : null; }")
            print(f"  Viewport {vp['name']} ({vp['width']}x{vp['height']}): Overflow={overflow}, BodyFont={body_font[:30]}, H1Font={h1_font[:30] if h1_font else 'N/A'}")
            
            if vp["name"] == "Mobile 390":
                page.screenshot(path=os.path.join(ARTIFACTS_DIR, "typography_student_dashboard_mobile_390.png"))
            elif vp["name"] == "Tablet 768":
                page.screenshot(path=os.path.join(ARTIFACTS_DIR, "typography_student_dashboard_tablet_768.png"))

        browser.close()
    
    print("\n=== ALL TYPOGRAPHY VERIFICATION COMPLETED ===")
    return results

if __name__ == "__main__":
    verify_typography()
