from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-submissions.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(1200)
    print(pg.evaluate("""(()=>{
      const nav=document.querySelector('#sidebar .side-nav');
      const foot=document.querySelector('#sidebar .side-foot');
      const labels=[...document.querySelectorAll('#sidebar .nav-link-label')].map(e=>({t:e.textContent.trim(),w:Math.round(e.getBoundingClientRect().width),sw:e.scrollWidth,clipped:e.scrollWidth>e.clientWidth+1}));
      return {navScrollH:nav.scrollHeight,navClientH:nav.clientHeight,footTop:Math.round(foot.getBoundingClientRect().top),clipped:labels.filter(x=>x.clipped),labels:labels.map(x=>x.t)};
    })()"""))
    b.close()
