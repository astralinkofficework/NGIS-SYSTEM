from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-submissions.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(1400)
    pg.evaluate("""()=>{
      const orig=window.fetch;
      window.fetch=function(u,i){
        const p=orig.apply(this,arguments);
        if(String(u).includes('teacher-roster.html')){
          return new Promise(res=>setTimeout(()=>res(p),9000));
        }
        return p;
      };
    }""")
    pg.evaluate("()=>{const a=[...document.querySelectorAll('#sidebar a[href]')].find(e=>e.getAttribute('href').includes('teacher-roster.html')); a.click();}")
    pg.wait_for_timeout(300)
    print("SKELETON:", pg.evaluate("(()=>{const s=document.getElementById('ngisRouteSkeleton');return s?{type:s.dataset.skeletonType,html:s.innerHTML.slice(0,120)}:null;})()"))
    pg.screenshot(path="scratch/skeleton_table.png", full_page=False)
    b.close()
