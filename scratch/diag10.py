from playwright.sync_api import sync_playwright
BASE='http://127.0.0.1:8933'
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={'width':390,'height':844}); pg=ctx.new_page()
    pg.goto(BASE+'/pages/principal/principal-calendar.html', wait_until='networkidle'); pg.wait_for_timeout(1500)
    print(pg.evaluate("""()=>{const el=document.querySelector('.cal-filter-pill');if(!el)return null;const out=[];let e=el;while(e&&e!==document.body){const s=getComputedStyle(e);out.push(e.tagName+'.'+[...e.classList].slice(0,3).join('.')+' w='+Math.round(e.getBoundingClientRect().width)+' ovX='+s.overflowX+' disp='+s.display+' wrap='+s.flexWrap);e=e.parentElement;}return out;}"""))
    b.close()
