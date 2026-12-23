from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    ctx=b.new_context(viewport={"width":1280,"height":900})
    pg=ctx.new_page()
    reqs=[]
    pg.on("request",lambda r: reqs.append(r.url) if "css" in r.url else None)
    def route(r):
        u=r.request.url
        if "fonts.google" in u or "fonts.gstatic" in u: return r.abort()
        if "flat-surfaces.css" in u:
            print("INTERCEPTED",u); return r.fulfill(status=200, content_type="text/css", body="/* disabled */")
        return r.continue_()
    pg.route("**/*", route)
    pg.goto(BASE+"/pages/teacher/teacher-submissions.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(600)
    print("flat in reqs:", [u for u in reqs if "flat" in u])
    b.close()
