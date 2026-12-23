from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
PAGES=["teacher-roster","teacher-submissions","teacher-reports","teacher-lessons"]
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    ctx=b.new_context(viewport={"width":1280,"height":900})
    pg=ctx.new_page()
    cdp=ctx.new_cdp_session(pg); cdp.send("Network.enable"); cdp.send("Network.setCacheDisabled",{"cacheDisabled":True})
    def route(r):
        u=r.request.url
        if "fonts.google" in u or "fonts.gstatic" in u: return r.abort()
        if "flat-surfaces.css" in u: return r.abort()
        return r.continue_()
    pg.route("**/*", route)
    for name in PAGES:
        pg.goto(BASE+"/pages/teacher/"+name+".html", wait_until="domcontentloaded")
        pg.wait_for_timeout(700)
        pg.screenshot(path=f"scratch/preflat4_{name}.png")
        print("===",name,"===")
        ctrls=pg.evaluate("""(()=>{
          const sels=['.roster-filter-bar select','.roster-select-wrap','.ngis-dd-trigger',
            '.tp-filter-bar select','#searchStudent','#submissionTabs > [role=tab]',
            '#reportTabs > [role=tab]','#searchReportInput','#cohort-select','#term-select',
            '.ngis-seg-slider','#submissionTabs','#reportTabs'];
          return sels.map(s=>{const e=document.querySelector(s); if(!e)return null; const c=getComputedStyle(e);
            return [s,{bg:c.backgroundColor,bd:c.border,r:c.borderRadius}];}).filter(Boolean);})()""")
        for s,v in ctrls: print("  ",s,v)
    b.close()
