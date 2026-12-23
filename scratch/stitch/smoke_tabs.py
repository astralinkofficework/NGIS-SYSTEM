from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1432,"height":900})
    for f,tid in [("teacher-submissions.html","submissionTabs"),("teacher-reports.html","reportTabs")]:
        pg.goto("http://127.0.0.1:3000/pages/teacher/"+f,wait_until="networkidle"); pg.wait_for_timeout(900)
        def slider():
            return pg.evaluate("""(tid)=>{const e=document.getElementById(tid); const s=e.querySelector('.ngis-seg-slider'); const a=e.querySelector('.active'); return {sliderW:s?Math.round(s.getBoundingClientRect().width):null,sliderX:s?Math.round(s.getBoundingClientRect().x):null,activeW:a?Math.round(a.getBoundingClientRect().width):null,activeX:a?Math.round(a.getBoundingClientRect().x):null};}""",tid)
        s1=slider()
        tabs=pg.locator(f"#{tid} > [role=tab]")
        tabs.nth(1).click(); pg.wait_for_timeout(400)
        s2=slider()
        print(f,"initial",s1,"after click tab2",s2)
    b.close()
