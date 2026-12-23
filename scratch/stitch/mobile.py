import os
from playwright.sync_api import sync_playwright
PAGES={
 "teacher_dashboard_mobile":"pages/teacher/teacher.html",
 "student_work_submissions_mobile":"pages/teacher/teacher-submissions.html",
 "official_academic_reports_mobile":"pages/teacher/teacher-reports.html",
 "announcements_mobile":"pages/shared/announcements.html?portal=teacher",
 "my_profile_mobile":"pages/teacher/teacher-profile.html",
}
out="scratch/stitch/after"; os.makedirs(out,exist_ok=True)
with sync_playwright() as p:
    b=p.chromium.launch()
    for name,url in PAGES.items():
        pg=b.new_page(viewport={"width":390,"height":884})
        errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
        pg.goto("http://127.0.0.1:3000/"+url,wait_until="networkidle",timeout=45000)
        pg.wait_for_timeout(1000)
        pg.screenshot(path=f"{out}/{name}.png")
        ov=pg.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1")
        print(name,"overflow",ov,"errs",errs[:1])
        pg.close()
    b.close()
