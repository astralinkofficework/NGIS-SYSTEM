from playwright.sync_api import sync_playwright
BASE='http://127.0.0.1:8933'
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={'width':1440,'height':900}); pg=ctx.new_page()
    pg.goto(BASE+'/pages/teacher/teacher-roster.html', wait_until='networkidle'); pg.wait_for_timeout(1000)
    print('programmatic scrollTo:', pg.evaluate("()=>{window.scrollTo(0,300);return window.scrollY}"))
    pg.evaluate("window.scrollTo(0,0)")
    print('element at 700,450:', pg.evaluate("""()=>{const e=document.elementFromPoint(700,450);const s=getComputedStyle(e);return e.tagName+'.'+[...e.classList].slice(0,3).join('.')+' ovY='+s.overflowY+' osb='+s.overscrollBehaviorY}"""))
    print('ancestor chain at point:')
    print(pg.evaluate("""()=>{let e=document.elementFromPoint(700,450);const out=[];while(e&&e!==document.body){const s=getComputedStyle(e);out.push(e.tagName+'.'+[...e.classList].slice(0,2).join('.')+' ovY='+s.overflowY+' osbY='+s.overscrollBehaviorY+' h='+Math.round(e.getBoundingClientRect().height)+' sh='+e.scrollHeight);e=e.parentElement;}return out;}"""))
    pg.mouse.move(700,450); pg.mouse.wheel(0,300); pg.wait_for_timeout(400)
    print('wheel 300 ->', pg.evaluate('window.scrollY'))
    pg.mouse.move(700,700); pg.mouse.wheel(0,300); pg.wait_for_timeout(400)
    print('wheel at 700,700 ->', pg.evaluate('window.scrollY'))
    print('wheel handlers:', pg.evaluate("()=>typeof window.__wheelCount"))
    b.close()
