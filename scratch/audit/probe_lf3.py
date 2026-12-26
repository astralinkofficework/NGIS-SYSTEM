import time
from playwright.sync_api import sync_playwright
URL="http://127.0.0.1:3000/pages/student/student-lost-found.html"
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-proxy-server"])
    pg = b.new_context(viewport={"width":1440,"height":900}).new_page()
    for i in range(4):
        try:
            pg.goto(URL, wait_until="domcontentloaded", timeout=20000); break
        except Exception: time.sleep(2)
    pg.wait_for_timeout(2500)
    print(pg.evaluate("""() => {
      const out = {};
      const tabs = document.querySelector('.lf-tabs');
      if (tabs) { const r=tabs.getBoundingClientRect(); const cs=getComputedStyle(tabs);
        out.tabs = {rect:r.toJSON(), cls:tabs.className, display:cs.display, bg:cs.backgroundColor, ind: !!tabs.querySelector('.ngis-seg-indicator')};
        const btn=tabs.querySelector('button');
        if(btn){const br=btn.getBoundingClientRect(); out.btn={rect:br.toJSON(), color:getComputedStyle(btn).color, fs:getComputedStyle(btn).fontSize, bg:getComputedStyle(btn).backgroundColor};}
      }
      const strip = document.querySelector('.lf-category-strip');
      if (strip) { const cs=getComputedStyle(strip); out.strip={sw:strip.scrollWidth, cw:strip.clientWidth, overflowX:cs.overflowX, display:cs.display, flexWrap:cs.flexWrap}; }
      const shell = document.querySelector('.lf-shell'); if (shell) out.shell={rect:shell.getBoundingClientRect().toJSON(), pad:getComputedStyle(shell).padding, maxw:getComputedStyle(shell).maxWidth};
      return out;
    }"""))
    b.close()
