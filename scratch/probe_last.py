from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":800})
    pg.route("**/*", lambda r: r.abort() if "fonts.google" in r.request.url or "fonts.gstatic" in r.request.url else r.continue_())
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    for path in ["pages/teacher/teacher-roster.html","pages/student/student.html","pages/teacher/teacher-submissions.html"]:
        errs.clear()
        pg.goto(BASE+"/"+path, wait_until="domcontentloaded")
        pg.wait_for_timeout(800)
        print("===",path,"===")
        print("  last:", pg.evaluate("document.head.lastElementChild && document.head.lastElementChild.outerHTML.slice(0,140)"))
        print("  flat links:", pg.evaluate("[...document.head.querySelectorAll('link')].filter(l=>l.href.includes('flat-surfaces')).map(l=>l.href)"))
        print("  layout.js:", pg.evaluate("!!document.querySelector('script[src*=layout.js]')"))
        print("  errs:", errs)
    b.close()
