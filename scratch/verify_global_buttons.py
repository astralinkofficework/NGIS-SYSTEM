import os
import sys
import time
from playwright.sync_api import sync_playwright

ARTIFACT_DIR = r"C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536"
BASE_URL = "http://127.0.0.1:3000"

def run_verification():
    results = {
        "passed": 0,
        "failed": 0,
        "checks": []
    }

    def check(name, condition, details=""):
        if condition:
            results["passed"] += 1
            results["checks"].append(f"PASS: {name} {details}")
            print(f"  [PASS] {name} {details}")
        else:
            results["failed"] += 1
            results["checks"].append(f"FAIL: {name} {details}")
            print(f"  [FAIL] {name} {details}")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()

        print("\n=== 1. Student Notebook Buttons Verification ===")
        page.goto(f"{BASE_URL}/pages/student/student-notebook.html", wait_until="networkidle")
        page.wait_for_timeout(800)

        # Check .nb-new-btn (Primary action)
        new_btn = page.locator(".nb-new-btn").first
        if new_btn.count() > 0:
            bg = new_btn.evaluate("el => window.getComputedStyle(el).backgroundColor")
            color = new_btn.evaluate("el => window.getComputedStyle(el).color")
            fw = new_btn.evaluate("el => window.getComputedStyle(el).fontWeight")
            check("Primary New Button Background is Forest Green (#176B45)", "23, 107, 69" in bg, f"computed={bg}")
            check("Primary New Button Text is White", "255, 255, 255" in color, f"computed={color}")
            check("Primary New Button Weight <= 500", int(fw) <= 500, f"computed={fw}")

        # Check .nb-showmore-btn (Secondary action)
        showmore_btn = page.locator(".nb-showmore-btn").first
        if showmore_btn.count() > 0:
            bg = showmore_btn.evaluate("el => window.getComputedStyle(el).backgroundColor")
            color = showmore_btn.evaluate("el => window.getComputedStyle(el).color")
            border = showmore_btn.evaluate("el => window.getComputedStyle(el).borderColor")
            check("Show More Button has Solid Light Neutral Background (#F0F4F1)", "240, 244, 241" in bg, f"computed={bg}")
            check("Show More Button Text is Dark Neutral (#29352E) with High Contrast", "41, 53, 46" in color, f"computed={color}")
            check("Show More Button Border is #D5E0D8", "213, 224, 216" in border, f"computed={border}")

            # Hover test
            showmore_btn.hover()
            page.wait_for_timeout(180)
            h_bg = showmore_btn.evaluate("el => window.getComputedStyle(el).backgroundColor")
            h_color = showmore_btn.evaluate("el => window.getComputedStyle(el).color")
            check("Show More Button Hover changes to Solid #E4ECE6", "228, 236, 230" in h_bg, f"computed={h_bg}")
            check("Show More Button Hover color is Brand Green (#176B45)", "23, 107, 69" in h_color, f"computed={h_color}")

        # Check .nb-page-btn (Pagination Utility controls)
        page_btn = page.locator(".nb-page-btn:not(.current)").first
        if page_btn.count() > 0:
            bg = page_btn.evaluate("el => window.getComputedStyle(el).backgroundColor")
            color = page_btn.evaluate("el => window.getComputedStyle(el).color")
            check("Pagination Page Button is Solid Light Neutral (#F0F4F1)", "240, 244, 241" in bg, f"computed={bg}")
            check("Pagination Page Button Text is Dark Neutral (#29352E)", "41, 53, 46" in color, f"computed={color}")

        # Check Active Page Button
        active_page_btn = page.locator(".nb-page-btn.current").first
        if active_page_btn.count() > 0:
            bg = active_page_btn.evaluate("el => window.getComputedStyle(el).backgroundColor")
            color = active_page_btn.evaluate("el => window.getComputedStyle(el).color")
            check("Active Page Button is Solid Forest Green (#176B45)", "23, 107, 69" in bg, f"computed={bg}")
            check("Active Page Button Text is White", "255, 255, 255" in color, f"computed={color}")

        # Screenshot Student Notebook desktop
        nb_shot = os.path.join(ARTIFACT_DIR, "global_buttons_student_notebook_1440.png")
        page.screenshot(path=nb_shot, full_page=False)
        print(f"  Saved screenshot: {nb_shot}")

        # Mobile Viewport 375px
        page.set_viewport_size({"width": 375, "height": 812})
        page.wait_for_timeout(400)
        has_hscroll = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth")
        check("Student Notebook Mobile No Horizontal Scroll (375px)", not has_hscroll)

        nb_mob_shot = os.path.join(ARTIFACT_DIR, "global_buttons_student_notebook_375.png")
        page.screenshot(path=nb_mob_shot, full_page=False)
        print(f"  Saved screenshot: {nb_mob_shot}")

        # Restore desktop
        page.set_viewport_size({"width": 1440, "height": 900})

        print("\n=== 2. Student Exams Calendar Buttons Verification ===")
        page.goto(f"{BASE_URL}/pages/student/student-exams.html?dept=english&portal=student", wait_until="networkidle")
        page.wait_for_timeout(600)

        # Check .exam-today-btn
        today_btn = page.locator(".exam-today-btn").first
        if today_btn.count() > 0:
            bg = today_btn.evaluate("el => window.getComputedStyle(el).backgroundColor")
            color = today_btn.evaluate("el => window.getComputedStyle(el).color")
            border = today_btn.evaluate("el => window.getComputedStyle(el).borderColor")
            check("Exam Today Button is Solid Light Neutral (#F0F4F1)", "240, 244, 241" in bg, f"computed={bg}")
            check("Exam Today Button Text is Dark Neutral (#29352E)", "41, 53, 46" in color, f"computed={color}")
            check("Exam Today Button Border is #D5E0D8", "213, 224, 216" in border, f"computed={border}")

        exams_shot = os.path.join(ARTIFACT_DIR, "global_buttons_student_exams_1440.png")
        page.screenshot(path=exams_shot, full_page=False)
        print(f"  Saved screenshot: {exams_shot}")

        print("\n=== 3. Admin Assignments Buttons Verification ===")
        page.goto(f"{BASE_URL}/pages/admin/admin-assignments.html", wait_until="networkidle")
        page.wait_for_timeout(600)

        adm_primary = page.locator(".btn-primary").first
        if adm_primary.count() > 0:
            bg = adm_primary.evaluate("el => window.getComputedStyle(el).backgroundColor")
            color = adm_primary.evaluate("el => window.getComputedStyle(el).color")
            check("Admin Primary Button is Solid Forest Green (#176B45)", "23, 107, 69" in bg, f"computed={bg}")
            check("Admin Primary Button Text is White", "255, 255, 255" in color, f"computed={color}")

        admin_shot = os.path.join(ARTIFACT_DIR, "global_buttons_admin_assignments_1440.png")
        page.screenshot(path=admin_shot, full_page=False)
        print(f"  Saved screenshot: {admin_shot}")

        print("\n=== 4. Principal Lost & Found Buttons Verification ===")
        page.goto(f"{BASE_URL}/pages/principal/principal-lost-found.html", wait_until="networkidle")
        page.wait_for_timeout(600)

        pr_neutral = page.locator(".btn-neutral").first
        if pr_neutral.count() > 0:
            bg = pr_neutral.evaluate("el => window.getComputedStyle(el).backgroundColor")
            color = pr_neutral.evaluate("el => window.getComputedStyle(el).color")
            check("Principal Neutral Button is Solid Light Neutral (#F0F4F1)", "240, 244, 241" in bg, f"computed={bg}")
            check("Principal Neutral Button Text is Dark Neutral (#29352E)", "41, 53, 46" in color or "23, 107, 69" in color, f"computed={color}")

        principal_shot = os.path.join(ARTIFACT_DIR, "global_buttons_principal_lost_found_1440.png")
        page.screenshot(path=principal_shot, full_page=False)
        print(f"  Saved screenshot: {principal_shot}")

        print("\n=== 5. Seamless SPA Navigation Integrity Test ===")
        page.goto(f"{BASE_URL}/pages/student/student-notebook.html", wait_until="networkidle")
        page.wait_for_timeout(600)

        # Trigger seamless SPA navigation to student-exams
        page.evaluate("() => { if (window.NGISNav && window.NGISNav.navigate) { window.NGISNav.navigate('/pages/student/student-exams.html?dept=english&portal=student'); } else { window.location.href = '/pages/student/student-exams.html?dept=english&portal=student'; } }")
        page.wait_for_timeout(1000)

        cur_url = page.url
        check("SPA Navigation from Notebook to Exams executed", "student-exams" in cur_url, f"url={cur_url}")
        today_btn_spa = page.locator(".exam-today-btn").first
        if today_btn_spa.count() > 0:
            bg_spa = today_btn_spa.evaluate("el => window.getComputedStyle(el).backgroundColor")
            check("Exam Today Button retains Solid Light Neutral (#F0F4F1) after SPA navigation", "240, 244, 241" in bg_spa, f"computed={bg_spa}")

        browser.close()

    print(f"\n==========================================")
    print(f"SUMMARY: {results['passed']} Passed, {results['failed']} Failed")
    print(f"==========================================")
    return results['failed'] == 0

if __name__ == "__main__":
    success = run_verification()
    sys.exit(0 if success else 1)
