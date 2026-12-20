from playwright.sync_api import sync_playwright
PAGES=[
 '/pages/principal/principal-classes.html','/pages/admin/admin-campus.html',
 '/pages/principal/principal-services.html','/pages/principal/principal-activity.html',
 '/pages/student/student-assignments.html','/pages/admin/admin-subjects.html']
with sync_playwright() as p:
    b=p.chromium.launch(headless=True); c=b.new_context(viewport={"width":1440,"height":900})
    c.add_init_script("""() => {localStorage.setItem('ngis_token','mock-jwt-token-teacher');localStorage.setItem('ngis_demo_mode','0');
      localStorage.setItem('ngis_user',JSON.stringify({id:'TCH-2024-042',name:'Dr. Sarah Jenkins',role:'teacher'}));}""")
    c.route("**/api/auth/me",lambda r:r.fulfill(status=200,content_type="application/json",body='{"data":{"firstName":"Sarah","lastName":"Jenkins","role":"teacher"}}'))
    pg=c.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    for path in PAGES:
        pg.goto('http://127.0.0.1:3000'+path,wait_until='domcontentloaded'); pg.wait_for_timeout(1700)
        s=pg.evaluate("""() => {const t=document.querySelector('[data-ngis-row-limit]');
          if(!t) return {opt:false};
          return {opt:true,id:t.id||t.className.slice(0,25), rows:t.querySelectorAll('tbody tr:not(.ngis-rows-empty)').length,
            total:t.getAttribute('data-ngis-rows-total'),page:t.getAttribute('data-ngis-rows-page'),
            pager:!!document.querySelector('.ngis-pagination-wrapper'),
            summary:document.querySelector('.ngis-pagination-summary')?.textContent,
            size:!!document.querySelector('.ngis-rows-size'),
            footers:document.querySelectorAll('.ngis-rows-footer').length};}""")
        print(path.split('/')[-1],s)
    print('errors',errs[:6]); c.close();b.close()
