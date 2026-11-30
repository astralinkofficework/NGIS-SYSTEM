"""Before/after screenshot capture for Teacher Portal standardization.

Usage: python scratch/teacher_ui_capture.py before|after <outdir>
Captures every real Teacher Portal page at desktop 1440 and mobile 390.
"""
import sys, os, json
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000/pages/teacher/"
PAGES = [
    "teacher.html", "teacher-reports.html", "teacher-roster.html",
    "teacher-submissions.html", "teacher-lessons.html", "teacher-exams.html",
    "teacher-calendar.html", "teacher-timetable.html",
    "teacher-notifications.html", "teacher-profile.html",
    "teacher-services.html", "teacher-lost-found.html",
    "teacher-student-profile.html",
]
VIEWPORTS = [("1440", 900), ("390", 844)]


def main(mode, outdir):
    os.makedirs(outdir, exist_ok=True)
    console_errors = {}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for w, h in VIEWPORTS:
            for page_name in PAGES:
                ctx = browser.new_context(viewport={"width": int(w), "height": h})
                pg = ctx.new_page()
                errs = []
                pg.on("pageerror", lambda e: errs.append(str(e)))
                pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
                url = BASE + page_name
                if page_name == "teacher-student-profile.html":
                    url += "?student=ST-1001"
                try:
                    pg.goto(url, wait_until="networkidle", timeout=30000)
                except Exception:
                    pg.goto(url, wait_until="load", timeout=30000)
                pg.wait_for_timeout(1200)
                pg.screenshot(path=os.path.join(outdir, f"{mode}_{page_name.replace('.html','')}_{w}.png"), full_page=True)
                if errs:
                    console_errors[f"{page_name}@{w}"] = errs[:5]
                ctx.close()
        browser.close()
    print(json.dumps({"captured": len(PAGES) * len(VIEWPORTS), "console_errors": console_errors}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
