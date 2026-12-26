from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
TESTS=[
 ("student","pages/student/student-assignments.html"),
 ("teacher","pages/teacher/teacher-roster.html"),
 ("admin","pages/admin/admin.html"),
 ("principal","pages/principal/principal.html"),
]
def snap(pg,tag):
    d=pg.evaluate("""(()=>{
      const vis=e=>{const c=getComputedStyle(e),r=e.getBoundingClientRect();return c.display!=='none'&&c.visibility!=='hidden'&&r.width>1&&r.height>1;};
      const q=s=>[...document.querySelectorAll(s)].filter(vis);
      return {url:location.pathname,
        nav:q('.ngis-navbar').length, side:q('#sidebar').length,
        brand:q('.side-brand-info, .ngis-nav-brand-wrap, .hero-brand, .mobile-brand, [class*=brand]').length,
        allBrandText:[...document.querySelectorAll('*')].filter(e=>e.children.length===0&&/New Gateway International School/i.test(e.textContent||'')&&vis(e)).length,
        profile:q('[class*=profile-chip], [class*=profile-meta], [class*=nav-profile], [class*=user-chip]').length,
        main:q('.main, main').length, hero:q('.hero, .hero-body, .hero-topbar').length,
        skel:q('[class*=ngis-sk], [class*=skeleton]').length,
        bodyKids:document.body.children.length};
    })()""")
    print(f"[{tag}]", d)
    return d
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
    for role,start in TESTS:
        pg.goto(BASE+"/"+start, wait_until="domcontentloaded")
        pg.wait_for_timeout(1400)
        snap(pg,role+" INITIAL")
        # click first visible sidebar link that differs
        links=pg.eval_on_selector_all("#sidebar a[href*='.html']", "els=>els.map(e=>e.getAttribute('href'))")
        print("   sidebar links sample:", links[:6])
        if links:
            pg.eval_on_selector("#sidebar a[href*='.html']:nth-of-type(2)", "el=>el.click()") if False else None
            # click a link to another page
            target=None
            for l in links:
                if l and l.split('/')[-1] != start.split('/')[-1] and 'logout' not in l.lower():
                    target=l; break
            if target:
                pg.evaluate("(u)=>{const a=[...document.querySelectorAll('#sidebar a[href]')].find(e=>e.getAttribute('href').includes(u.split('/').pop())); if(a) a.click();}", target)
                pg.wait_for_timeout(1400)
                snap(pg,role+" AFTER NAV")
                pg.screenshot(path=f"scratch/portal_{role}_after.png", full_page=False)
    b.close()
