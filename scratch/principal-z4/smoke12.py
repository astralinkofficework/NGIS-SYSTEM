import asyncio
from playwright.async_api import async_playwright

BASE='http://127.0.0.1:3000'
PAGES={'inc':'principal-incident-reports.html','svc':'principal-services.html','ann':'principal-announcements.html'}

async def new_page(b, w, h):
    ctx=await b.new_context(viewport={'width':w,'height':h})
    await ctx.add_init_script("""
      try{
        localStorage.setItem('ngis_token','mock-jwt-token-principal');
        localStorage.setItem('ngis_user', JSON.stringify({name:'Dr. Ly Bunheng',role:'principal',email:'principal@ngis.edu.kh'}));
      }catch(e){}
    """)
    return ctx

async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        for key,slug in PAGES.items():
            ctx=await new_page(b,1440,900)
            pg=await ctx.new_page()
            errs=[]
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.on('console', lambda m: errs.append('console:'+m.text) if m.type=='error' else None)
            await pg.goto(f'{BASE}/pages/principal/{slug}', wait_until='networkidle', timeout=45000)
            await pg.wait_for_timeout(1800)
            info=await pg.evaluate("""()=>({
              h1: Array.from(document.querySelectorAll('main h1')).map(e=>e.textContent.trim()),
              rootHtml: (document.getElementById('peRoot')||{}).innerHTML ? document.getElementById('peRoot').innerHTML.length : 0,
              sw: document.documentElement.scrollWidth, iw: window.innerWidth,
              text: (document.getElementById('peRoot')||{textContent:''}).textContent.replace(/\\s+/g,' ').slice(0,300)
            })""")
            print(key, 'h1=',info['h1'], 'rootLen=',info['rootHtml'], 'sw/iw=',info['sw'],info['iw'])
            print('   text:', info['text'][:220])
            if errs: print('   ERRS:', errs[:5])
            await pg.screenshot(path=f'scratch/principal-z4/smoke12-{key}-1440.png', full_page=True)
            await ctx.close()
        await b.close()

asyncio.run(main())
