from playwright.sync_api import sync_playwright
PAGES=['/pages/admin/admin-campus.html','/pages/principal/principal-activity.html','/pages/student/student-assignments.html','/pages/admin/admin-subjects.html']
with sync_playwright() as p:
    b=p.chromium.launch(headless=True); c=b.new_context(viewport={"width":1440,"height":900})
    c.add_init_script("""() => {localStorage.setItem('ngis_token','mock-jwt-token-teacher');localStorage.setItem('ngis_demo_mode','0');
      localStorage.setItem('ngis_user',JSON.stringify({id:'TCH-2024-042',name:'Dr. Sarah Jenkins',role:'teacher'}));}""")
    c.route("**/api/auth/me",lambda r:r.fulfill(status=200,content_type="application/json",body='{"data":{"firstName":"Sarah","lastName":"Jenkins","role":"teacher"}}'))
    pg=c.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    for path in PAGES:
        pg.goto('http://127.0.0.1:3000'+path,wait_until='domcontentloaded'); pg.wait_for_timeout(1500)
        def st(label):
            d=pg.evaluate("""() => {const t=document.querySelector('[data-ngis-row-limit]');
              const inst=(window.NGIS_ROWS?.instances||[]).filter(i=>!i.disposed);
              return {total:t?.getAttribute('data-ngis-rows-total'),page:t?.getAttribute('data-ngis-rows-page'),
                domRows:t?.querySelectorAll('tbody tr').length,
                inst:inst.map(i=>({rows:i.rows.length,query:i.query,limit:i.limit,page:i.page,mode:i.filterMode,
                  host:i.host?.id||i.host?.tagName,rootInDoc:document.contains(i.root)})),
                summary:document.querySelector('.ngis-pagination-summary')?.textContent};}""")
            print(' ',label,d)
        print('===',path); st('initial')
        s=pg.locator("#campusSearchInput,#searchInput,#saSearchInput,#subjectSearch").first
        s.fill('zzzzz-no-match'); pg.wait_for_timeout(700); st('search')
        s.fill(''); pg.wait_for_timeout(900); st('cleared')
    print('errors',errs[:6]); c.close();b.close()
