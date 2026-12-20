"""Runtime DOM inventory of every page: tables, rows, pagination, title icons."""
import json, os
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE="http://127.0.0.1:3000"
pages=['/'+str(p).replace('\\','/') for p in sorted(Path('pages').glob('**/*.html'))]
PROBE = r"""() => {
  const vis = e => { const r=e.getBoundingClientRect(), s=getComputedStyle(e);
    return r.width>0&&r.height>0&&s.display!=='none'&&s.visibility!=='hidden'; };
  const h1=document.querySelector('h1');
  let titleIcon=null;
  if(h1){
    const c=[...h1.querySelectorAll('[data-ngis-icon],svg,.material-symbols-outlined,[class*="icon"]')];
    if(c.length) titleIcon=c.map(e=>e.getAttribute('data-ngis-icon')||e.getAttribute('class')||e.tagName).slice(0,3);
  }
  const bannerIcons=[...document.querySelectorAll('.ngis-page-banner-icon,.tp-title-icon,.sa-title-icon,.nb-title-icon,.sr-page-icon')].map(e=>e.className);
  const tables=[...document.querySelectorAll('table')].map(t=>({
    cls:(t.className||'').toString().slice(0,80),
    id:t.id||'',
    rows:[...t.querySelectorAll('tbody tr')].filter(vis).length,
    headers:[...t.querySelectorAll('thead th')].length,
    visible:vis(t)
  }));
  const listRows={};
  ['.sr-doc-row','.lf-card','.ngis-mobile-records > *','.sa-assignment-row','.nb-file-row','.ann-item','.hpd-item'].forEach(sel=>{
    const n=document.querySelectorAll(sel); if(n.length) listRows[sel]=[...n].filter(vis).length;
  });
  const pag=[...document.querySelectorAll('.ngis-pagination-wrapper,.ngis-pag-btn,.pagination,[class*="pagination"],[class*="pager"],[id*="agination"]')]
    .filter(vis).map(e=>(e.className||'').toString().slice(0,70)).slice(0,8);
  const pageSize=[...document.querySelectorAll('select')].filter(vis)
    .filter(s=>/page|per|rows|size|limit/i.test((s.id||'')+' '+(s.className||'')+' '+[...s.options].map(o=>o.textContent).join(' ')))
    .map(s=>({id:s.id,cls:(s.className||'').toString().slice(0,50),opts:[...s.options].map(o=>o.textContent.trim()).slice(0,8)}));
  const search=[...document.querySelectorAll('input')].filter(vis)
    .filter(i=>/search|filter|find|query/i.test((i.type||'')+' '+(i.id||'')+' '+(i.placeholder||'')+' '+(i.className||'')))
    .map(i=>({id:i.id,ph:i.placeholder})).slice(0,6);
  return {title:h1?h1.textContent.trim().replace(/\s+/g,' ').slice(0,90):'',titleIcon,bannerIcons,
    tables,listRows,pag,pageSize,search,
    skeleton:[...document.querySelectorAll('.ngis-sk-shimmer,[class*="skeleton"],[aria-busy="true"]')].filter(vis).length,
    empty:[...document.querySelectorAll('[data-empty-state],.ngis-empty-state,.sr-state-box')].filter(vis).length,
    buttons:document.querySelectorAll('button').length};
}"""
out=[]; errs=[]
with sync_playwright() as p:
    b=p.chromium.launch(headless=True)
    ctx=b.new_context(viewport={"width":1440,"height":900})
    ctx.add_init_script("""() => {localStorage.setItem('ngis_token','mock-jwt-token-teacher');
      localStorage.setItem('ngis_demo_mode','0');
      localStorage.setItem('ngis_user',JSON.stringify({id:'TCH-2024-042',name:'Dr. Sarah Jenkins',role:'teacher'}));}""")
    ctx.route("**/api/auth/me", lambda r: r.fulfill(status=200,content_type="application/json",
        body='{"data":{"firstName":"Sarah","lastName":"Jenkins","role":"teacher"}}'))
    pg=ctx.new_page()
    pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
    for i,path in enumerate(pages):
        try:
            pg.goto(BASE+path,wait_until="domcontentloaded",timeout=20000)
            pg.wait_for_timeout(420)
            d=pg.evaluate(PROBE); d['page']=path; d['portal']=path.split('/')[2]
            out.append(d)
        except Exception as e:
            out.append({'page':path,'portal':path.split('/')[2],'error':str(e)[:160]})
        if (i+1)%25==0: print('...',i+1,'/',len(pages),flush=True)
    ctx.close(); b.close()
Path('scratch/runtime_inventory.json').write_text(json.dumps({'pages':out,'errors':errs},indent=1),encoding='utf-8')
print('errors',len(errs),errs[:5])
