import os
import sys
from playwright.sync_api import sync_playwright

ARTIFACT_DIR = r"C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536"

def verify():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()

        # 1. Student Attendance Page
        print("\n--- 1. Testing Student Attendance ---")
        page.goto("http://127.0.0.1:3000/pages/student/student-attendance.html", wait_until="networkidle")
        page.wait_for_timeout(1000)

        # Check hero-body absence
        hero_body_count = page.locator(".hero-body").count()
        print(f"hero-body count on student-attendance: {hero_body_count} (expected 0)")
        assert hero_body_count == 0, "Expected .hero-body to be absent"

        # Check hero strip presence and styles
        hero_strip = page.locator(".hero-strip")
        assert hero_strip.count() >= 1, "Expected .hero-strip to be present"

        hero_banner = page.locator("#heroBanner")
        box = hero_banner.bounding_box()
        print(f"Hero banner bounding box: {box}")
        assert box is not None and box["height"] >= 100, f"Expected hero banner height >= 100, got {box['height'] if box else None}"

        # Check 3D icons in stat grid
        stat_icons = page.locator(".stat-grid .ngis-3d-icon")
        print(f"Stat grid 3D icons count: {stat_icons.count()} (expected 4)")
        assert stat_icons.count() == 4, f"Expected 4 stat icons, got {stat_icons.count()}"

        summary_icon = page.locator(".card-head .ngis-3d-icon")
        print(f"Summary header 3D icon count: {summary_icon.count()} (expected 1)")
        assert summary_icon.count() == 1, "Expected summary header icon"

        # Check overlap
        subpage_container = page.locator(".subpage-container")
        sub_box = subpage_container.bounding_box()
        print(f"Subpage container top: {sub_box['y']}, Hero banner bottom: {box['y'] + box['height']}")
        # subpage_container top should be less than hero banner bottom (overlapping)
        assert sub_box['y'] < box['y'] + box['height'], "Expected subpage container to overlap hero banner!"

        shot1 = os.path.join(ARTIFACT_DIR, "student_attendance_clean_overlap.png")
        page.screenshot(path=shot1)
        print(f"Captured: {shot1}")

        # 2. Student Grades Page
        print("\n--- 2. Testing Student Grades ---")
        page.goto("http://127.0.0.1:3000/pages/student/student-grades.html", wait_until="networkidle")
        page.wait_for_timeout(1000)

        # Check hero-body absence
        hero_body_count_grades = page.locator(".hero-body").count()
        print(f"hero-body count on student-grades: {hero_body_count_grades} (expected 0)")
        assert hero_body_count_grades == 0, "Expected .hero-body to be absent on grades page"

        # Check 3D icons in overview grid
        grades_icons = page.locator(".grades-stat-grid .ngis-3d-icon")
        print(f"Grades stat grid 3D icons count: {grades_icons.count()} (expected 4)")
        assert grades_icons.count() == 4, f"Expected 4 grades stat icons, got {grades_icons.count()}"

        grades_heading_icon = page.locator(".grades-heading-bar .ngis-3d-icon")
        print(f"Grades heading 3D icon count: {grades_heading_icon.count()} (expected 1)")
        assert grades_heading_icon.count() == 1, "Expected grades heading icon"

        shot2 = os.path.join(ARTIFACT_DIR, "student_grades_clean_overlap.png")
        page.screenshot(path=shot2)
        print(f"Captured: {shot2}")

        # 3. Student Timetable Page
        print("\n--- 3. Testing Student Timetable ---")
        page.goto("http://127.0.0.1:3000/pages/student/student-timetable.html", wait_until="networkidle")
        page.wait_for_timeout(1000)

        hero_body_count_tt = page.locator(".hero-body").count()
        print(f"hero-body count on student-timetable: {hero_body_count_tt} (expected 0)")
        assert hero_body_count_tt == 0, "Expected .hero-body to be absent on timetable page"

        shot3 = os.path.join(ARTIFACT_DIR, "student_timetable_clean_overlap.png")
        page.screenshot(path=shot3)
        print(f"Captured: {shot3}")

        # 4. Mobile Viewport Test (390px)
        print("\n--- 4. Testing Mobile Viewport (390px) ---")
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto("http://127.0.0.1:3000/pages/student/student-attendance.html", wait_until="networkidle")
        page.wait_for_timeout(1000)
        shot4 = os.path.join(ARTIFACT_DIR, "student_attendance_mobile_overlap.png")
        page.screenshot(path=shot4)
        print(f"Captured: {shot4}")

        browser.close()
        print("\nAll verifications passed!")

if __name__ == "__main__":
    verify()
