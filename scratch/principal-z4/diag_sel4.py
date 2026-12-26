import asyncio, json
from playwright.async_api import async_playwright
BASE='http://127.0.0.1:3000'
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        ctx=await b.new_context(viewport={'width':1440,'height':900})
        await ctx.add_init_script("""
          try{localStorage.setItem('ngis_token','mock-jwt-token-principal');
          localStorage.setItem('ngis_user', JSON.stringify({name:'Dr. Ly Bunheng',role:'principal',email:'principal@ngis.edu.kh'}));}catch(e){}
        """)
        pg=await ctx.new_page()
        await pg.goto(f'{BASE}/pages/principal/principal-incident-reports.html', wait_until='networkidle', timeout=45000)
        await pg.wait_for_timeout(2000)
        info=await pg.evaluate("""()=>{
          const sel=document.querySelector('.pe-op-filters select');
          const out=[];
          for (const sheet of document.styleSheets) {
            let rules; try{rules=sheet.cssRules;}catch(e){continue;}
            const walk=(list, media)=>{
              for (const r of list) {
                if (r.cssRules && r.conditionText !== undefined) { walk(r.cssRules, (r.conditionText||'')+' >> '+(media||'')); continue; }
                if (!r.selectorText) continue;
                let m=false; try{m=sel.matches(r.selectorText);}catch(e){}
                if (m && (r.style.width || r.style.getPropertyValue('width'))) {
                  out.push({href:(sheet.href||'inline').split('/').pop(), media:media||'', sel:r.selectorText.slice(0,90), width:r.style.width, imp:r.style.getPropertyPriority('width'), mediaMatch: media? window.matchMedia(media.split(' >> ')[0].trim()).matches : 'n/a'});
                }
              }
            };
            walk(rules, '');
          }
          return out;
        }""")
        print(json.dumps(info, indent=1))
        await b.close()
asyncio.run(main())
