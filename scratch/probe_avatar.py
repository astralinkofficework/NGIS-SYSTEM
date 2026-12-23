from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-submissions.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(900)
    print(pg.evaluate("""(()=>{
      const av=document.querySelector('#submissionsTable .ngis-id-avatar, .tp-table .ngis-id-avatar');
      if(!av) return 'no avatar';
      const par=av.closest('td');
      const kids=[...par.children].map(e=>({cls:String(e.className).slice(0,30),gap:getComputedStyle(e).gap}));
      return {tdPad:getComputedStyle(par).padding, tdGap:getComputedStyle(par).gap, tdDisplay:getComputedStyle(par).display, kids, avW:av.getBoundingClientRect().width,
        nextRect: par.children[1]?Math.round(par.children[1].getBoundingClientRect().left - av.getBoundingClientRect().right):null};
    })()"""))
    b.close()
