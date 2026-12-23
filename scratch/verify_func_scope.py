from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(BASE+"/pages/teacher/teacher-submissions.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(1200)
    w0=pg.evaluate("document.querySelector('#sidebar').getBoundingClientRect().width")
    nb0=pg.evaluate("document.querySelector('.ngis-navbar').getBoundingClientRect().left")
    pg.click("#navSidebarCollapseBtn")
    pg.wait_for_timeout(500)
    w1=pg.evaluate("document.querySelector('#sidebar').getBoundingClientRect().width")
    nb1=pg.evaluate("document.querySelector('.ngis-navbar').getBoundingClientRect().left")
    expVis=pg.evaluate("(()=>{const e=document.querySelector('#sidebarExpandBtn');return e?getComputedStyle(e).display+' '+e.getBoundingClientRect().width:null;})()")
    print("TOGGLE:", w0, "->", w1, "navbarLeft", nb0, "->", nb1, "expandBtn", expVis)
    # Re-open via hamburger again
    pg.click("#navSidebarCollapseBtn")
    pg.wait_for_timeout(500)
    w2=pg.evaluate("document.querySelector('#sidebar').getBoundingClientRect().width")
    print("REOPEN:", w2)
    pg.wait_for_timeout(700)
    tabs=pg.evaluate("""(()=>{const t=document.querySelector('#submissionTabs');return {tabs:t?t.querySelectorAll('[role=tab]').length:0,slider:!!t?.querySelector('.ngis-seg-slider')};})()""")
    print("TABS:", tabs)
    sel=pg.evaluate("""(()=>{const s=document.querySelector('.tp-filter-bar select');return s?{val:s.value,opts:s.options.length}:null;})()""")
    print("SELECT:", sel)
    for u in ["pages/student/student.html","pages/admin/admin.html","pages/principal/principal.html"]:
        pg.goto(BASE+"/"+u, wait_until="domcontentloaded")
        pg.wait_for_timeout(650)
        d=pg.evaluate("""(()=>{const sb=document.querySelector('#sidebar');
          const brands=[...document.querySelectorAll('*')].filter(e=>e.children.length===0&&/New Gateway International School/i.test(e.textContent||'')).length;
          return {sbW:sb?Math.round(sb.getBoundingClientRect().width):null,brands,hasTeacherSpacing:!!document.querySelector('link[href*=teacher-spacing]')};})()""")
        print("SCOPE", u, d)
    print("JS ERRORS:", errs)
    b.close()
