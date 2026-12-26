from playwright.sync_api import sync_playwright
import threading
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-submissions.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(1400)
    gate=threading.Event()
    def hold(r): gate.wait(timeout=6); r.continue_()
    pg.route("**/teacher-roster.html", hold)
    pg.evaluate("()=>{const a=[...document.querySelectorAll('#sidebar a[href]')].find(e=>e.getAttribute('href').includes('teacher-roster.html'));a.click();}")
    print("T0:", pg.evaluate("""(()=>{
      const vis=e=>{const c=getComputedStyle(e),r=e.getBoundingClientRect();return c.display!=='none'&&c.visibility!=='hidden'&&r.width>1&&r.height>1;};
      const e=document.querySelector('.ngis-nav-desktop-row .ngis-nav-brand-wrap');
      return {brandDisp:getComputedStyle(e).display, bodyCls:document.body.className, sideCls:document.querySelector('#sidebar').className,
        brandTexts:[...document.querySelectorAll('*')].filter(x=>x.children.length===0&&/New Gateway International School/i.test(x.textContent||'')&&vis(x)).map(x=>x.className)};
    })()"""))
    gate.set()
    pg.wait_for_timeout(1400)
    print("SETTLED:", pg.evaluate("""(()=>{
      const links=[...document.head.querySelectorAll('link[rel=stylesheet]')].map(l=>l.getAttribute('href')||'');
      const dup={}; links.forEach(l=>dup[l]=(dup[l]||0)+1);
      return {navCssCount:Object.entries(dup).filter(([k,v])=>k.includes('navbar.css')), totalLinks:links.length};
    })()"""))
    b.close()
