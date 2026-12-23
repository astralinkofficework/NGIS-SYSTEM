from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1280,"height":1024})
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-roster.html",wait_until="networkidle"); pg.wait_for_timeout(900)
    print(pg.evaluate("""() => {
      const out={};
      const bar=document.querySelector('.roster-filter-bar');
      for (const sel of ['.ngis-search','#rosterSearchInput','.roster-select-wrap','#rosterClassFilter','#rosterStatusFilter','#rosterSortBy','.roster-reset-btn']) {
        const e=bar.querySelector(sel); if(!e){out[sel]='none';continue;}
        const s=getComputedStyle(e);
        out[sel]={bg:s.backgroundColor,border:s.border,radius:s.borderRadius,h:s.height,pad:s.padding,minH:s.minHeight,appearance:s.appearance};
      }
      return out;
    }"""))
    b.close()
