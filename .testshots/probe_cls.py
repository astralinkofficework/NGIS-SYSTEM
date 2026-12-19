from playwright.sync_api import sync_playwright
BASE='http://127.0.0.1:3000'
with sync_playwright() as pw:
    b=pw.chromium.launch(); ctx=b.new_context(viewport={'width':390,'height':844}); p=ctx.new_page()
    p.goto(BASE+'/pages/teacher/teacher-incident-reports.html?z=3', wait_until='networkidle')
    p.wait_for_selector('.inc-card'); p.click('#btnCreateIncidentReport'); p.wait_for_timeout(400)
    print(p.evaluate('''() => { const o=document.getElementById('incCreateModal'); const c=o.querySelector('.inc-modal-card');
      const out={clsC:c.className, clsO:o.className, cardIsPanel: c.matches('.ngis-modal-panel--form'), ovIsPanel: o.matches('.ngis-modal-panel--form'),
        mfRule: [...document.styleSheets].filter(s=>(s.href||'').includes('modal-foundation')).map(s=>{try{return [...s.cssRules].length}catch(e){return 'x'}})[0],
        mq: matchMedia('(max-width: 640px)').matches, mqMin: matchMedia('(min-width: 641px)').matches, rad: getComputedStyle(c).borderRadius};
      return JSON.stringify(out,null,1); }'''))
    ctx.close(); b.close()