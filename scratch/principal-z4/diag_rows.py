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
        reqs=[]
        pg.on('request', lambda r: reqs.append(r.method+' '+r.url) if '/api/' in r.url else None)
        pg.on('response', lambda r: reqs.append('  ->'+str(r.status)+' '+r.url) if '/api/' in r.url else None)
        await pg.goto(f'{BASE}/pages/principal/principal-incident-reports.html', wait_until='networkidle', timeout=45000)
        await pg.wait_for_timeout(2500)
        for x in reqs: print(x)
        info=await pg.evaluate("""()=>{
          const tb=document.querySelector('#peRoot tbody');
          return {
            tbodyRows: tb? tb.children.length : -1,
            firstHtml: tb && tb.firstElementChild ? tb.firstElementChild.outerHTML.slice(0,600) : '',
            recList: (document.querySelector('#peIncCards')||{}).childElementCount,
            stateIncidents: (window.PEZip && window.PEZip.state) ? Object.keys(window.PEZip.state.incidents||{}).length : 'n/a',
            sample: JSON.stringify((window.PEZip && window.PEZip.state && window.PEZip.state.incidents||[]).slice(0,2))
          };
        }""")
        print(json.dumps(info, indent=1)[:2500])
        await b.close()
asyncio.run(main())
