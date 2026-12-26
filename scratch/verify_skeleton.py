from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    skel_events=[]
    pg.expose_function("__sk", lambda t: skel_events.append(t))
    pg.goto(BASE+"/pages/teacher/teacher-submissions.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(1400)
    # slow the destination fetch so we can observe skeleton clearly
    pg.route("**/teacher-roster.html", lambda r: (pg.wait_for_timeout(1), r.continue_()))
    def delay(route):
        import time; time.sleep(0.45); route.continue_()
    pg.unroute("**/teacher-roster.html")
    pg.route("**/teacher-roster.html", delay)
    # click and immediately read skeleton (synchronous)
    pg.evaluate("""()=>{const a=[...document.querySelectorAll('#sidebar a[href]')].find(e=>e.getAttribute('href').includes('teacher-roster.html')); a.click();}""")
    imm=pg.evaluate("""(()=>{const s=document.getElementById('ngisRouteSkeleton');
      return {exists:!!s, type:s&&s.getAttribute('data-skeleton-type'),
        ariaBusy:document.querySelector('.main')?.getAttribute('aria-busy'),
        nav:document.querySelectorAll('#ngisGlobalNavbar').length,
        side:document.querySelectorAll('#sidebar').length,
        brand:[...document.querySelectorAll('*')].filter(e=>e.children.length===0&&/New Gateway International School/i.test(e.textContent||'')).length,
        width:s?s.getBoundingClientRect().width:0,
        overflow:document.documentElement.scrollWidth>window.innerWidth+1};})()""")
    print("IMMEDIATE (T+0ms):", imm)
    pg.screenshot(path="scratch/skeleton_visible.png", full_page=False)
    pg.wait_for_timeout(1200)
    done=pg.evaluate("""(()=>{const s=document.getElementById('ngisRouteSkeleton');
      return {url:location.pathname, skeletonGone:!s, ariaBusy:document.querySelector('.main')?.getAttribute('aria-busy'),
        nav:document.querySelectorAll('#ngisGlobalNavbar').length, side:document.querySelectorAll('#sidebar').length,
        brand:[...document.querySelectorAll('*')].filter(e=>e.children.length===0&&/New Gateway International School/i.test(e.textContent||'')).length,
        rosterRows:document.querySelectorAll('#rosterTable tbody tr').length};})()""")
    print("SETTLED:", done)
    print("JS ERRORS:", errs)
    b.close()
