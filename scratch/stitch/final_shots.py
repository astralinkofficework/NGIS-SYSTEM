from playwright.sync_api import sync_playwright
TARGETS=[("teacher-roster.html",".roster-filter-bar","final_roster_filter.png"),
         ("teacher-reports.html","#reportsTableCard .flex.flex-wrap.items-center.gap-2","final_reports_filter.png"),
         ("teacher-incident-reports.html",".inc-toolbar","final_incident_filter.png"),
         ("teacher-submissions.html",".tp-filter-bar","final_submissions_filter.png")]
with sync_playwright() as p:
    b=p.chromium.launch()
    for f,sel,out in TARGETS:
        pg=b.new_page(viewport={"width":1432,"height":900})
        pg.goto("http://127.0.0.1:3000/pages/teacher/"+f,wait_until="networkidle"); pg.wait_for_timeout(900)
        pg.locator(sel).first.screenshot(path="scratch/stitch/"+out)
        pg.close()
    b.close()
