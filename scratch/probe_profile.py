from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
    pg.goto("http://127.0.0.1:3000/pages/admin/admin.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(1200)
    print(pg.evaluate("""(()=>{
      const vis=e=>{const c=getComputedStyle(e),r=e.getBoundingClientRect();return c.display!=='none'&&c.visibility!=='hidden'&&r.width>1&&r.height>1;};
      return [...document.querySelectorAll('[class*=profile-chip], [class*=profile-meta], [class*=nav-profile], [class*=user-chip]')].map(e=>({cls:String(e.className).slice(0,45),vis:vis(e),txt:(e.textContent||'').trim().slice(0,40)}));
    })()"""))
    b.close()
