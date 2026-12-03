from playwright.sync_api import sync_playwright
BASE='http://127.0.0.1:8933'
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={'width':1440,'height':900}); pg=ctx.new_page()
    errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE+'/pages/teacher/teacher-roster.html', wait_until='networkidle'); pg.wait_for_timeout(1500)
    pg.evaluate("window.__spaMarker = 'alive'")
    print('router present', pg.evaluate("()=>!!window.NGISRouter"))
    # click the first eye (view) button
    print('row actions', pg.locator('#rosterTableBody tr').first.inner_html()[:400])
    pg.evaluate("openStudentModal(document.querySelector('#rosterTableBody tr').dataset.studentId)")
    pg.wait_for_timeout(400)
    pg.click('#modalBtnFullProfile')
    pg.wait_for_timeout(2500)
    print('url', pg.url)
    print('marker survived (no full reload):', pg.evaluate("()=>window.__spaMarker==='alive'"))
    print('h1', pg.locator('h1').first.inner_text() if pg.locator('h1').count() else None)
    print('active nav', pg.evaluate("()=>{const a=document.querySelector('.side-nav a.active, .side-nav a[aria-current]');return a?a.textContent.trim():null}"))
    print('errors', errs[:3])
    b.close()
