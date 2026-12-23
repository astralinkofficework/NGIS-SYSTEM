from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.goto(BASE+"/pages/teacher/teacher-submissions.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(800)
    print(pg.evaluate("""(()=>{
      const out=[];
      document.querySelectorAll('*').forEach(e=>{
        const r=e.getBoundingClientRect();
        if(e.children.length<=1 && r.left>200 && r.left<260 && r.top<50 && r.width>0 && r.height>0 && (e.textContent||'').trim().length<15){
          out.push({tag:e.tagName,cls:String(e.className).slice(0,40),txt:(e.textContent||'').trim(),x:Math.round(r.left),y:Math.round(r.top),w:Math.round(r.width),h:Math.round(r.height)});
        }
      });
      return out;
    })()"""))
    b.close()
