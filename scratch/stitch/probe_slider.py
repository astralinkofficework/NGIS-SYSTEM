from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1432,"height":900})
    for f,tid in [("teacher-submissions.html","submissionTabs"),("teacher-reports.html","reportTabs")]:
        pg.goto("http://127.0.0.1:3000/pages/teacher/"+f,wait_until="networkidle"); pg.wait_for_timeout(900)
        print("===",f, pg.evaluate("""(tid)=>{const e=document.getElementById(tid); return {cls:e.className, children:[...e.children].map(c=>c.className), active:e.querySelector('.active')?.outerHTML.slice(0,200)};}""",tid))
    b.close()
