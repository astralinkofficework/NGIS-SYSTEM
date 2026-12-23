from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.goto(BASE+"/pages/teacher/teacher-submissions.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(800)
    pg.screenshot(path="scratch/crop_top.png", clip={"x":0,"y":0,"width":700,"height":100})
    # inspect all brand-related elements with positions
    print(pg.evaluate("""(()=>{
      const els=[...document.querySelectorAll('*')].filter(e=>/New Gateway|NGIS/i.test(e.textContent||'')&&e.children.length<=2&&e.getBoundingClientRect().width>0&&e.getBoundingClientRect().height>0&&e.getBoundingClientRect().top<90);
      return els.map(e=>{const r=e.getBoundingClientRect();return {cls:String(e.className).slice(0,40),tag:e.tagName,x:Math.round(r.left),y:Math.round(r.top),w:Math.round(r.width),txt:(e.textContent||'').trim().slice(0,40)};});
    })()"""))
    b.close()
