from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
PAGES=["pages/student/student.html","pages/student/student-assignments.html","pages/teacher/teacher.html","pages/teacher/teacher-reports.html","pages/admin/admin.html","pages/principal/principal.html","pages/principal/principal-reports.html"]
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
    for u in PAGES:
        pg.goto(BASE+"/"+u, wait_until="domcontentloaded")
        pg.wait_for_timeout(1000)
        d=pg.evaluate("""(()=>{const vis=e=>{const c=getComputedStyle(e),r=e.getBoundingClientRect();return c.display!=='none'&&c.visibility!=='hidden'&&r.width>1&&r.height>1;};
          const q=s=>[...document.querySelectorAll(s)].filter(vis);
          return {heroTopbar:q('.hero-topbar').length, htbBrand:q('.htb-brand-wrap').length, htbProfile:q('.htb-profile-chip').length,
                  navBrand:q('.ngis-nav-brand-wrap').length, sideBrand:q('.side-brand-info').length,
                  heroClass:document.querySelector('.hero')?document.querySelector('.hero').className:'-'};})()""")
        print(u, d)
    b.close()
