from playwright.sync_api import sync_playwright
BASE='http://127.0.0.1:8933'
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={'width':1440,'height':900}); pg=ctx.new_page()
    msgs=[]
    pg.on('console', lambda m: msgs.append(m.type+': '+m.text[:200]))
    pg.on('pageerror', lambda e: msgs.append('PAGEERROR: '+str(e)[:200]))
    pg.on('request', lambda r: None)
    pg.goto(BASE+'/pages/teacher/teacher-roster.html', wait_until='networkidle'); pg.wait_for_timeout(1500)
    pg.evaluate("window.__m='alive'")
    res = pg.evaluate("""async ()=>{ try { const r = await window.NGISRouter.navigate('teacher-student-profile.html?id=2026-STD-0142'); return {ok:r}; } catch(e){ return {err:String(e)}; } }""")
    pg.wait_for_timeout(2500)
    print('navigate result', res)
    print('marker', pg.evaluate("()=>window.__m"))
    print('url', pg.url)
    print('console tail', [m for m in msgs if 'NGISRouter' in m or 'ERROR' in m or 'error' in m][:6])
    b.close()
