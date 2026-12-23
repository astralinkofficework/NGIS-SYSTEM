from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1432,"height":900})
    for f,tid in [("teacher-submissions.html","submissionTabs"),("teacher-reports.html","reportTabs")]:
        pg.goto("http://127.0.0.1:3000/pages/teacher/"+f,wait_until="networkidle"); pg.wait_for_timeout(900)
        print("===",f)
        print(pg.evaluate("""(tid) => {const e=document.getElementById(tid); const s=getComputedStyle(e); const b=e.querySelector('[role=tab]'); const bs=getComputedStyle(b); return {w:e.getBoundingClientRect().width,disp:s.display,bg:s.backgroundColor,border:s.border,pad:s.padding,r:s.borderRadius,btnW:b.getBoundingClientRect().width,btnFlex:bs.flex,btnBg:bs.backgroundColor,btnBorder:bs.border,btnColor:bs.color};}""",tid))
    b.close()
