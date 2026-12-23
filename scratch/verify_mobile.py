from playwright.sync_api import sync_playwright
PAGES=["teacher-submissions","teacher-roster","teacher-reports","teacher-lessons","teacher-calendar","teacher-exams"]
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":390,"height":844})
    pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
    bad=[]
    for name in PAGES:
        pg.goto("http://127.0.0.1:3000/pages/teacher/"+name+".html", wait_until="domcontentloaded")
        pg.wait_for_timeout(650)
        d=pg.evaluate("""(()=>{
          const vis=e=>{const c=getComputedStyle(e),r=e.getBoundingClientRect();return c.display!=='none'&&r.width>1&&r.height>1;};
          const hamb=[...document.querySelectorAll('.hamburger-btn, [data-action=toggle-sidebar]')].filter(vis).length;
          return {hamb, overflow:document.documentElement.scrollWidth>window.innerWidth+1, scrollW:document.documentElement.scrollWidth};
        })()""")
        if d["overflow"] or d["hamb"]<1: bad.append((name,d))
        print(name, d)
    print("MOBILE FAILURES:", bad)
    b.close()
