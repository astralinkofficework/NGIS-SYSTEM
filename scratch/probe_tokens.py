from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-submissions.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(1400)
    print(pg.evaluate("""(()=>{
      const links=[...document.head.querySelectorAll('link[rel=stylesheet]')].map(l=>l.getAttribute('href')).slice(-8);
      const b=getComputedStyle(document.body);
      const r=getComputedStyle(document.documentElement);
      return {links, bodySidebarW:b.getPropertyValue('--sidebar-w'), rootSidebarW:r.getPropertyValue('--sidebar-w'),
        bodyPagePx:b.getPropertyValue('--page-px'), bodySectionGap:b.getPropertyValue('--section-gap'),
        bodyTablePadY:b.getPropertyValue('--ngis-table-pad-y'),
        sidebarW:document.querySelector('#sidebar').getBoundingClientRect().width,
        navBrandDisplay:getComputedStyle(document.querySelector('.ngis-nav-brand-wrap')).display,
        sbSearchDisplay:getComputedStyle(document.querySelector('.sb-search-wrap')).display,
        collapseDisplay:getComputedStyle(document.querySelector('#sidebarCollapseBtn')).display};
    })()"""))
    b.close()
