from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
targets=[
 ("announcements", "pages/shared/announcements.html?portal=teacher", 1280, 800),
 ("dashboard", "pages/teacher/teacher.html", 1280, 800),
 ("submissions", "pages/teacher/teacher-submissions.html", 1280, 800),
]
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    for name,path,w,h in targets:
        pg=b.new_page(viewport={"width":w,"height":h})
        pg.route("**/*", lambda r: r.abort() if "fonts.googleapis" in r.request.url or "fonts.gstatic" in r.request.url else r.continue_())
        errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
        pg.goto(BASE+"/"+path, wait_until="domcontentloaded", timeout=20000)
        pg.wait_for_timeout(1600)
        pg.screenshot(path=f"scratch/after_{name}.png")
        sels=[".ann-cat-tab:not(.active)",".ann-cat-tab.active",".htb-search-wrap",".htb-search-kbd",".htb-ctrl-btn",".htb-profile-chip",".ann-select",".ann-ctrl-btn",".ngis-nav-search-wrap",".ngis-nav-search-kbd",".ngis-nav-btn",".ngis-nav-profile-chip","#submissionTabs > [role=tab]:not(.active)","#submissionTabs > [role=tab].active","#searchStudent"]
        for s in sels:
            el=pg.query_selector(s)
            if el:
                st=el.evaluate("e=>{const c=getComputedStyle(e);return {bg:c.backgroundColor,bd:c.border,r:c.borderRadius,color:c.color,h:c.height}}")
                print(name,s,st)
        print("last link:", pg.evaluate("document.head.lastElementChild.getAttribute('href')"))
        print(name,"errs",errs)
        pg.close()
    b.close()
