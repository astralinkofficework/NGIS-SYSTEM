from playwright.sync_api import sync_playwright
BASE='http://127.0.0.1:8933'
JS="""()=>{scrollTo(0,1e7);const dock=document.getElementById('ngisChipDock');const dr=dock?dock.getBoundingClientRect():null;const main=document.querySelector('main,.main,.tp-workspace,.page')||document.body;let last=null;main.querySelectorAll('button,a[href],input,select,textarea,tr,.card,li').forEach(el=>{const r=el.getBoundingClientRect();const s=getComputedStyle(el);if(r.height&&s.visibility!=='hidden'&&s.position!=='fixed'&&!(dock&&dock.contains(el))&&!el.closest('#sidebar,.sidebar,[role=dialog]')){if(!last||r.bottom>last.r.bottom)last={r,el:el.tagName+'.'+[...el.classList].slice(0,3).join('.')};}});return {dockTop:dr?Math.round(dr.top):null,lastBottom:last?Math.round(last.r.bottom):null,lastSel:last?last.el:null};}"""
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={'width':390,'height':844}); pg=ctx.new_page()
    for path in ['pages/principal/principal-timetable-builder.html','pages/admin/admin-dashboard-content.html','pages/principal/principal-calendar.html']:
        pg.goto(BASE+'/'+path, wait_until='networkidle'); pg.wait_for_timeout(1500)
        print(path, pg.evaluate(JS))
        print('   h-overflow', pg.evaluate("()=>{const w=innerWidth;let worst=null;document.querySelectorAll('body *').forEach(el=>{const r=el.getBoundingClientRect();if(r.right>w+1&&r.width>20&&getComputedStyle(el).position!=='fixed'){if(!worst||r.right>worst.r)worst={r:Math.round(r.right),el:el.tagName+'.'+[...el.classList].slice(0,3).join('.')};}});return worst;}"))
    b.close()
