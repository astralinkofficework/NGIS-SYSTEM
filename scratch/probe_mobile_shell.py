from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    for w in (390, 768, 1024, 1280):
        pg=b.new_page(viewport={"width":w,"height":900})
        pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
        pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-submissions.html", wait_until="domcontentloaded")
        pg.wait_for_timeout(1100)
        print(w, pg.evaluate("""(()=>{
          const vis=e=>{const c=getComputedStyle(e),r=e.getBoundingClientRect();return c.display!=='none'&&c.visibility!=='hidden'&&r.width>1&&r.height>1;};
          const q=s=>[...document.querySelectorAll(s)].filter(vis);
          return {
            sidebarVis:q('#sidebar').length,
            mobileBrand:q('.ngis-nav-mobile-row .ngis-nav-brand-wrap').length,
            desktopBrand:q('.ngis-nav-desktop-row .ngis-nav-brand-wrap').length,
            sideBrand:q('.side-brand-info').length,
            brandImgs:q('.ngis-nav-brand-crest, .side-brand-crest, .htb-brand-logo-img').length,
            profileChip:q('.ngis-nav-profile-chip').length,
            mobileAvatar:q('.ngis-mobile-avatar-btn').length,
            hamburger:q('#navSidebarCollapseBtn, #ngisMobileMenuBtn, .htb-hamburger').length,
            navbars:q('.ngis-navbar').length
          };
        })()"""))
        pg.close()
    b.close()
