from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
PAGES=["teacher-roster","teacher-submissions","teacher-reports","teacher-lessons"]
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.route("**/*", lambda r: r.abort() if "fonts.google" in r.request.url or "fonts.gstatic" in r.request.url else r.continue_())
    for name in PAGES:
        pg.goto(BASE+"/pages/teacher/"+name+".html", wait_until="domcontentloaded")
        pg.wait_for_timeout(700)
        pg.screenshot(path=f"scratch/flat4_{name}.png")
        print("===",name,"===")
        ctrls=pg.evaluate("""(()=>{
          const sels=['.roster-filter-bar select','.roster-filter-bar input','.roster-select-wrap','.ngis-dd-trigger',
            '.tp-filter-bar select','.tp-filter-bar input','#searchStudent','#submissionTabs > [role=tab]',
            '#reportTabs > [role=tab]','#searchReportInput','#cohort-select','#term-select','.inc-filter-select',
            '.ngis-seg-slider','.tp-table-card','.tp-table thead'];
          return sels.map(s=>{const e=document.querySelector(s); if(!e)return null; const c=getComputedStyle(e);
            return [s,{bg:c.backgroundColor,bd:c.border,r:c.borderRadius}];}).filter(Boolean);})()""")
        for s,v in ctrls: print("  ",s,v)
    b.close()
