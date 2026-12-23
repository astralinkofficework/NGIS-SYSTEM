import sys
from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
PAGES=[
 "index.html",
 "pages/shared/announcements.html?portal=teacher",
 "pages/shared/news.html?portal=teacher",
 "pages/teacher/teacher.html",
 "pages/teacher/teacher-roster.html",
 "pages/teacher/teacher-submissions.html",
 "pages/teacher/teacher-reports.html",
 "pages/teacher/teacher-lessons.html",
 "pages/teacher/teacher-incident-reports.html",
 "pages/teacher/teacher-calendar.html",
 "pages/teacher/teacher-notifications.html",
 "pages/student/student.html",
 "pages/admin/admin.html",
 "pages/principal/principal.html",
]
WIDTHS=[390, 768, 1024, 1280, 1920]
lo,hi = int(sys.argv[1]), int(sys.argv[2])
fails=[]
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":800})
    pg.route("**/*", lambda r: r.abort() if "fonts.google" in r.request.url or "fonts.gstatic" in r.request.url else r.continue_())
    errs=[]
    pg.on("pageerror", lambda e: errs.append(str(e)))
    for path in PAGES[lo:hi]:
        for w in WIDTHS:
            errs.clear()
            pg.set_viewport_size({"width":w,"height":800})
            pg.goto(BASE+"/"+path, wait_until="domcontentloaded", timeout=15000)
            pg.wait_for_timeout(300)
            ov=pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            order=pg.evaluate("""(()=>{const l=[...document.head.querySelectorAll('link[rel=stylesheet]')].map(x=>x.getAttribute('href')||'');
                const f=l.findIndex(x=>x.includes('flat-surfaces.css'));
                const b=l.findIndex(x=>x.includes('ngis-buttons.css'));
                const s=l.findIndex(x=>x.includes('stitch-design.css'));
                return {f,b,s,n:l.length};})()""")
            flat_ok = order["f"] != -1 and order["f"] > order["b"] and order["f"] > order["s"]
            if ov>2 or errs or not flat_ok:
                fails.append((path,w,ov,list(errs),flat_ok,order))
    print("BATCH",lo,hi,"CHECKS:", (hi-lo)*len(WIDTHS), "FAILS:", len(fails))
    for f in fails[:20]: print("  FAIL", f)
    b.close()
