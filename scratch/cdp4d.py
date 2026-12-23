from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    ctx=b.new_context(viewport={"width":1280,"height":900})
    pg=ctx.new_page()
    def route(r):
        u=r.request.url
        if "fonts.google" in u or "fonts.gstatic" in u or "flat-surfaces.css" in u: return r.abort()
        return r.continue_()
    pg.route("**/*", route)
    pg.goto(BASE+"/pages/teacher/teacher-submissions.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(600)
    print("sheets:", pg.evaluate("[...document.styleSheets].map(s=>(s.href||'INLINE').split('/').pop()).filter(x=>x.includes('flat')||x==='INLINE')"))
    print("flat rules count:", pg.evaluate("[...document.styleSheets].filter(s=>s.href&&s.href.includes('flat-surfaces')).map(s=>s.cssRules.length)"))
    print("--flat-bg defined:", pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--flat-bg')"))
    print("#searchStudent bg:", pg.evaluate("getComputedStyle(document.querySelector('#searchStudent')).backgroundColor"))
    b.close()
