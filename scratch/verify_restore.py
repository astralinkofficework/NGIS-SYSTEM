from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))

    for name,tabs in [("teacher-submissions","#submissionTabs"),("teacher-reports","#reportTabs")]:
        pg.goto(BASE+"/pages/teacher/"+name+".html", wait_until="domcontentloaded")
        pg.wait_for_timeout(1300)
        def slider(): return pg.evaluate("""(t)=>{const c=document.querySelector(t),s=c.querySelector('.ngis-seg-slider'),a=c.querySelector('[role=tab].active');
          const cr=c.getBoundingClientRect(),sr=s.getBoundingClientRect(),ar=a.getBoundingClientRect();
          return {sW:Math.round(sr.width),aW:Math.round(ar.width),sX:Math.round(sr.left-cr.left),aX:Math.round(ar.left-cr.left),sVis:getComputedStyle(s).display,act:getComputedStyle(a).color};}""",tabs)
        s1=slider()
        pg.click(tabs+" > [role=tab]:nth-of-type(2)")
        pg.wait_for_timeout(300)
        s2=slider()
        print(name,"initial",s1,"after",s2,"ALIGNED:",s1["sW"]==s1["aW"] and s2["sW"]==s2["aW"] and s2["sX"]==s2["aX"])

    pg.goto(BASE+"/pages/teacher/teacher-roster.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(700)
    pg.click(".roster-filter-bar .ngis-dd-trigger")
    pg.wait_for_timeout(200)
    print("roster dropdown opened:", pg.evaluate("!!document.querySelector('.ngis-dd-menu:not([hidden]), .ngis-dd-panel:not([hidden]), [role=listbox]:not([hidden]), .ngis-dd-dropdown.open')"))

    pg.goto(BASE+"/pages/shared/announcements.html?portal=teacher", wait_until="domcontentloaded")
    pg.wait_for_timeout(700)
    print("announcements tab stays flat:", pg.eval_on_selector(".ann-cat-tab:not(.active)","e=>({r:getComputedStyle(e).borderRadius,bg:getComputedStyle(e).backgroundColor})"))
    print("JS ERRORS:", errs)
    b.close()
