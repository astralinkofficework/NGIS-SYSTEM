from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
    errs=[]
    pg.on("pageerror", lambda e: errs.append("PAGEERR "+str(e)))
    pg.on("console", lambda m: errs.append("CONSOLE "+m.type+" "+m.text) if m.type=="error" else None)

    def snapshot(tag):
        d=pg.evaluate("""(()=>{
          const vis=e=>{const c=getComputedStyle(e),r=e.getBoundingClientRect();return c.display!=='none'&&c.visibility!=='hidden'&&r.width>1&&r.height>1;};
          const q=s=>[...document.querySelectorAll(s)].filter(vis);
          return {
            url:location.pathname+location.search,
            bodyChildren:[...document.body.children].map(e=>e.tagName+(e.id?'#'+e.id:'')+(e.className && typeof e.className==='string'?'.'+e.className.trim().split(/\\s+/).slice(0,3).join('.'):'')),
            navbars:q('.ngis-navbar').length,
            sidebars:q('#sidebar').length,
            brands:q('.side-brand-info, .ngis-nav-brand-wrap, .ngis-nav-brand').length,
            sideBrand:q('.side-brand-info').length,
            topBrand:q('.ngis-nav-brand-wrap').length,
            profiles:q('.ngis-user-chip, .ngis-nav-profile, [class*=profile-trigger]').length,
            mains:q('.main, main').length,
            skeletons:q('[class*=ngis-sk], [class*=skeleton]').length,
            progress:!!document.querySelector('#ngisProgress.is-active'),
            scrollY:window.scrollY
          };
        })()""")
        print(f"[{tag}]", d)

    pg.goto(BASE+"/pages/teacher/teacher-submissions.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(1400)
    snapshot("INITIAL submissions")

    # Click sidebar link to roster
    pg.eval_on_selector("#sidebar a[href*='teacher-roster.html']", "el=>el.click()")
    pg.wait_for_timeout(60)
    snapshot("T+60ms after click roster")
    pg.wait_for_timeout(200)
    snapshot("T+260ms")
    pg.wait_for_timeout(800)
    snapshot("T+1060ms settled")
    pg.screenshot(path="scratch/nav_roster_settled.png", full_page=False)

    # Click to reports
    pg.eval_on_selector("#sidebar a[href*='teacher-reports.html']", "el=>el.click()")
    pg.wait_for_timeout(60)
    snapshot("T+60ms after click reports")
    pg.wait_for_timeout(1200)
    snapshot("T+1260ms settled reports")

    print("ERRORS:", errs[:10])
    b.close()
