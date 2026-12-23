from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.goto(BASE+"/pages/teacher/teacher-submissions.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(800)
    print(pg.evaluate("""(()=>{
      const s=document.querySelector('#sidebar');
      return {sidebarHTML:s.outerHTML.slice(0,2600)};
    })()"""))
    b.close()
