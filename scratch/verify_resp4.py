from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
PAGES=["teacher-roster","teacher-submissions","teacher-reports","teacher-lessons"]
WIDTHS=[390,768,1024,1280,1920]
fails=[]
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    for name in PAGES:
        for w in WIDTHS:
            errs.clear(); pg.set_viewport_size({"width":w,"height":900})
            pg.goto(BASE+"/pages/teacher/"+name+".html", wait_until="domcontentloaded")
            pg.wait_for_timeout(250)
            ov=pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            if ov>2 or errs: fails.append((name,w,ov,list(errs)))
    print("CHECKS:",len(PAGES)*len(WIDTHS),"FAILS:",len(fails))
    for f in fails: print("  FAIL",f)
    b.close()
