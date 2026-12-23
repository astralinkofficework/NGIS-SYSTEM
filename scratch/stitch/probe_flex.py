from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1432,"height":900})
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-roster.html",wait_until="networkidle"); pg.wait_for_timeout(900)
    print(pg.evaluate("""() => {
      const out={};
      for(const sel of ['.roster-filter-bar','.roster-filter-bar > .ngis-search','.roster-desktop-filters','.roster-select-wrap','.roster-reset-btn']){
        const e=document.querySelector(sel); const s=getComputedStyle(e);
        out[sel]={flex:s.flex,grow:s.flexGrow,shrink:s.flexShrink,basis:s.flexBasis,minW:s.minWidth,w:s.width};
      }
      return out;
    }"""))
    b.close()
