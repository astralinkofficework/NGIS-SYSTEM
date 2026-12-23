from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1432,"height":900})
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-submissions.html",wait_until="networkidle"); pg.wait_for_timeout(900)
    print(pg.evaluate("""() => {
      const btn=document.querySelector('button[aria-label="Reset Filters"]');
      const inp=document.getElementById('searchStudent');
      const ico=inp.parentElement.querySelector('.ngis-search-icon');
      return {bodyPage:document.body.getAttribute('data-page'),
        btnInBar:!!document.querySelector('.tp-filter-bar')?.contains(btn),
        btnStyle:btn?{disp:getComputedStyle(btn).display,border:getComputedStyle(btn).border}:null,
        iconStyle:ico?{left:getComputedStyle(ico).left,parentLeft:ico.parentElement.getBoundingClientRect().left,icoLeft:ico.getBoundingClientRect().left}:null,
        inputBg:getComputedStyle(inp).backgroundColor};
    }"""))
    b.close()
