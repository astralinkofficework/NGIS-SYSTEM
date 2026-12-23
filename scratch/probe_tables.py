from playwright.sync_api import sync_playwright
PAGES=["teacher-submissions","teacher-roster","teacher-reports","teacher-lessons"]
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
    for name in PAGES:
        pg.goto("http://127.0.0.1:3000/pages/teacher/"+name+".html", wait_until="domcontentloaded")
        pg.wait_for_timeout(700)
        d=pg.evaluate("""(()=>{
          return [...document.querySelectorAll('table')].filter(t=>{const r=t.getBoundingClientRect();return r.height>2;}).map(t=>{
            const th=t.querySelector('thead th'), td=t.querySelector('tbody td');
            return {id:t.id,cls:String(t.className).slice(0,40),thPad:th?getComputedStyle(th).padding:null,tdPad:td?getComputedStyle(td).padding:null};
          });
        })()""")
        print(name, d)
    b.close()
