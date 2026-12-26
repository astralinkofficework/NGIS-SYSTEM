from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-submissions.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(1200)
    pg.evaluate("""()=>{
      window.__BODY_ADDS=[];
      new MutationObserver(muts=>muts.forEach(m=>m.addedNodes.forEach(n=>{if(n.id)window.__BODY_ADDS.push(n.id);}))).observe(document.body,{childList:true});
    }""")
    pg.evaluate("()=>{const a=[...document.querySelectorAll('#sidebar a[href]')].find(e=>e.getAttribute('href').includes('teacher-roster.html')); console.log('CLICK', a && a.href); a.click();}")
    pg.wait_for_timeout(1600)
    print("URL:", pg.evaluate("location.pathname"))
    print("BODY IDS ADDED DURING NAV:", pg.evaluate("window.__BODY_ADDS"))
    print("htbDropdown count:", pg.evaluate("document.querySelectorAll('#htbDropdown').length"))
    b.close()
