from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1440,"height":900})
    pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-notifications.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(1400)
    print(pg.evaluate("""(()=>({
      bodyRole:document.body.getAttribute('data-role'),
      bodyPortal:document.body.getAttribute('data-portal'),
      tailLinks:[...document.head.querySelectorAll('link[rel=stylesheet]')].slice(-6).map(l=>l.getAttribute('href')),
      hasSpacing:!!document.querySelector('link[href*=teacher-spacing]'),
      sbW:document.querySelector('#sidebar').getBoundingClientRect().width,
      brandsDisplay:[...document.querySelectorAll('.ngis-nav-brand-wrap, .side-brand-school')].map(e=>[e.className,getComputedStyle(e).display])
    }))()"""))
    print("ERRS", errs)
    b.close()
