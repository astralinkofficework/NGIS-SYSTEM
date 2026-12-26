from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
    pg.goto(BASE+"/pages/teacher/teacher-submissions.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(1200)
    def snap(tag):
        d=pg.evaluate("""(()=>{
          const ids=['htbDropdown','htbNotifPanel','htbSearchPanel','htbBackdrop','heroBanner'];
          const counts={}; ids.forEach(id=>counts[id]=document.querySelectorAll('#'+id).length);
          return {url:location.pathname, counts,
            heroHeaders:document.querySelectorAll('header.hero').length,
            htbProfileChips:document.querySelectorAll('.htb-profile-chip').length,
            navProfileChips:document.querySelectorAll('.ngis-nav-profile-chip').length,
            sideBrands:document.querySelectorAll('.side-brand-info').length,
            navBrands:document.querySelectorAll('.ngis-nav-brand-wrap').length};
        })()""")
        print(tag, d)
    snap("INIT")
    for i,target in enumerate(["teacher-roster","teacher-reports","teacher-lessons","teacher-submissions"]):
        pg.evaluate("(t)=>{const a=[...document.querySelectorAll('#sidebar a[href]')].find(e=>e.getAttribute('href').includes(t+'.html')); if(a) a.click();}", target)
        pg.wait_for_timeout(1200)
        snap(f"NAV{i+1} {target}")
    b.close()
