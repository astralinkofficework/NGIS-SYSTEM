from playwright.sync_api import sync_playwright
BASE='http://127.0.0.1:8933'
with sync_playwright() as p:
    b=p.chromium.launch()
    # incident reports desktop
    ctx=b.new_context(viewport={'width':1440,'height':900}); pg=ctx.new_page()
    pg.goto(BASE+'/pages/teacher/teacher-incident-reports.html', wait_until='networkidle'); pg.wait_for_timeout(1200)
    print('incident: element at center', pg.evaluate("""()=>{const e=document.elementFromPoint(700,450);const s=getComputedStyle(e);return e.tagName+'.'+[...e.classList].slice(0,3).join('.')+' ovY='+s.overflowY+' osb='+s.overscrollBehaviorY}"""))
    print(pg.evaluate("""()=>{let e=document.elementFromPoint(700,450);const out=[];while(e&&e!==document.body){const s=getComputedStyle(e);if(s.overflowY==='auto'||s.overflowY==='scroll'||s.overscrollBehaviorY!=='auto')out.push(e.tagName+'.'+[...e.classList].slice(0,2).join('.')+' ovY='+s.overflowY+' osbY='+s.overscrollBehaviorY+' sh='+e.scrollHeight+' ch='+e.clientHeight);e=e.parentElement;}return out;}"""))
    ctx.close()
    # admin users mobile
    ctx=b.new_context(viewport={'width':390,'height':844}); pg=ctx.new_page()
    pg.goto(BASE+'/pages/admin/admin-users-students.html', wait_until='networkidle'); pg.wait_for_timeout(1400)
    print('users: body padding-bottom', pg.evaluate("()=>getComputedStyle(document.body).paddingBottom"))
    print(pg.evaluate("""()=>{scrollTo(0,1e7);const dock=document.getElementById('ngisChipDock');const dr=dock?dock.getBoundingClientRect():null;const main=document.querySelector('main,.main,.tp-workspace,.page')||document.body;let last=null;main.querySelectorAll('button,a[href],input,select,textarea,tr,.card,li').forEach(el=>{const r=el.getBoundingClientRect();const s=getComputedStyle(el);if(r.height&&s.visibility!=='hidden'&&s.position!=='fixed'&&!(dock&&dock.contains(el))&&!el.closest('#sidebar,.sidebar,[role=dialog]')){if(!last||r.bottom>last.r.bottom)last={r,el:el.tagName+'.'+[...el.classList].slice(0,2).join('.')};}});return {dockTop:dr?Math.round(dr.top):null,lastBottom:last?Math.round(last.r.bottom):null,lastSel:last?last.el:null,scrollH:document.documentElement.scrollHeight,innerH:innerHeight};}"""))
    b.close()
