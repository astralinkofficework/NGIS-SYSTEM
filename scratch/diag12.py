from playwright.sync_api import sync_playwright
BASE='http://127.0.0.1:8933'
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={'width':1440,'height':900}); pg=ctx.new_page()
    pg.goto(BASE+'/pages/teacher/teacher-roster.html', wait_until='networkidle'); pg.wait_for_timeout(1500)
    print(pg.evaluate("""()=>{const i=document.querySelector('input[placeholder*="Search classes"]');if(!i)return null;let el=i;const out=[];for(let k=0;k<4&&el;k++){const s=getComputedStyle(el);out.push(el.tagName+'.'+[...el.classList].slice(0,3).join('.')+' h='+s.height+' rad='+s.borderTopLeftRadius);el=el.parentElement;}return out;}"""))
    b.close()
