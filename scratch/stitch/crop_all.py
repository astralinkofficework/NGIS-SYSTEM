from playwright.sync_api import sync_playwright
TARGETS=[("teacher-reports.html","#reportsTableCard .flex.flex-wrap.items-center.gap-2","reports_filter.png"),
         ("teacher-incident-reports.html",".inc-toolbar","incident_filter.png"),
         ("teacher-submissions.html",".tp-filter-bar","submissions_filter.png"),
         ("teacher-lessons.html",".tp-filter-bar","lessons_filter.png")]
with sync_playwright() as p:
    b=p.chromium.launch()
    for f,sel,out in TARGETS:
        pg=b.new_page(viewport={"width":1432,"height":900})
        pg.goto("http://127.0.0.1:3000/pages/teacher/"+f,wait_until="networkidle"); pg.wait_for_timeout(900)
        el=pg.locator(sel).first
        if el.count(): el.screenshot(path="scratch/stitch/"+out); print("saved",out)
        else: print("NOT FOUND",f,sel)
        pg.close()
    b.close()
