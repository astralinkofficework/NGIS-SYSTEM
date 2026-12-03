from playwright.sync_api import sync_playwright
BASE='http://127.0.0.1:8933'
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={'width':390,'height':844}); pg=ctx.new_page()
    pg.goto(BASE+'/pages/admin/admin-users-students.html', wait_until='networkidle'); pg.wait_for_timeout(1200)
    print('body class', pg.evaluate("()=>document.body.className"))
    print('body attrs', pg.evaluate("()=>[...document.body.attributes].map(a=>a.name+'='+a.value).join(' | ')"))
    print('dock clearance var', pg.evaluate("()=>getComputedStyle(document.documentElement).getPropertyValue('--ngis-dock-clearance')"))
    print('dock height var', pg.evaluate("()=>getComputedStyle(document.documentElement).getPropertyValue('--ngis-dock-height')"))
    print('bottom-nav css loaded', pg.evaluate("()=>[...document.styleSheets].some(s=>(s.href||'').includes('bottom-nav'))"))
    print('design-system loaded', pg.evaluate("()=>[...document.styleSheets].filter(s=>(s.href||'').includes('design-system')).map(s=>s.href)"))
    b.close()
