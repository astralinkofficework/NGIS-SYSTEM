from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-timetable.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(1200)
    print(pg.evaluate("""(()=>{
      return [...document.querySelectorAll('span')].filter(e=>e.textContent.trim()==='K').map(e=>({
        outer:e.outerHTML.slice(0,300), parent:e.parentElement?e.parentElement.outerHTML.slice(0,600):null
      }));
    })()"""))
    b.close()
