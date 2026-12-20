from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(headless=True)
    for w in (390,768,1440):
        c=b.new_context(viewport={"width":w,"height":844})
        c.route("**/api/auth/me",lambda r:r.fulfill(status=200,content_type="application/json",body='{"data":{"firstName":"Sarah","lastName":"Jenkins","role":"teacher"}}'))
        pg=c.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.goto('http://127.0.0.1:3000/pages/student/student-assignments.html',wait_until='domcontentloaded'); pg.wait_for_timeout(1600)
        d=pg.evaluate("""() => {const ls=[...document.querySelectorAll('[data-ngis-row-limit]')];
          return {width:innerWidth, instances:window.NGIS_ROWS?.instances.filter(i=>!i.disposed).length,
           lists:ls.map(l=>({id:l.id,total:l.getAttribute('data-ngis-rows-total'),rows:[...l.children].filter(x=>!x.matches('.ngis-rows-empty')).length,
             visible:getComputedStyle(l).display!=='none'})),
           visiblePagers:[...document.querySelectorAll('.ngis-pagination-wrapper')].filter(e=>e.getBoundingClientRect().width>0).length,
           overflow:document.documentElement.scrollWidth>innerWidth+1};}""")
        print(w,d,'errors',errs[:2]); c.close()
    b.close()
