import asyncio, json
from playwright.async_api import async_playwright

BASE = 'http://127.0.0.1:3000'

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width':1440,'height':900}, accept_downloads=True)
        await ctx.add_init_script("""
          try{localStorage.setItem('ngis_token','mock-jwt-token-principal');
          localStorage.setItem('ngis_user', JSON.stringify({name:'Dr. Ly Bunheng',role:'principal',email:'principal@ngis.edu.kh'}));}catch(e){}
        """)
        pg = await ctx.new_page()
        pg.on('console', lambda m: print('CONSOLE', m.type, m.text[:250]) if m.type=='error' else None)
        pg.on('pageerror', lambda e: print('PAGEERROR', str(e)[:250]))
        reqs=[]
        pg.on('request', lambda r: reqs.append((r.method, r.url)))

        await pg.goto(f'{BASE}/pages/principal/principal-services.html', wait_until='networkidle', timeout=60000)
        await pg.wait_for_timeout(1500)

        sr_id = await pg.evaluate("""()=>{
          const list=(window.PEZip&&window.PEZip.state&&window.PEZip.state.srRequests)||[];
          return list.length? list[0].id : (document.querySelector('[data-pe-sr-view]')||{getAttribute:()=>''}).getAttribute('data-pe-sr-view');
        }""")
        print('sr_id=', repr(sr_id))
        print('--- api reqs on load:')
        for m,u in reqs:
            if '/api/' in u: print('  ', m, u)

        print('\n--- navigate to detail')
        reqs.clear()
        await pg.goto(f'{BASE}/pages/principal/principal-services.html#detail/{sr_id}', wait_until='networkidle', timeout=60000)
        await pg.wait_for_timeout(2000)
        print('hash=', await pg.evaluate("()=>location.hash"))
        print('state.srRequest=', await pg.evaluate("()=>JSON.stringify((window.PEZip&&window.PEZip.state&&window.PEZip.state.srRequest)||null).slice(0,300)"))
        print('detail btns=', await pg.evaluate("()=>Array.from(document.querySelectorAll('[data-pe-sr-back],[data-pe-sr-approve],[data-pe-sr-note],[data-pe-sr-correct]')).map(e=>e.getAttribute('data-pe-sr-back')!==null?'back':(e.getAttribute('data-pe-sr-approve')||e.getAttribute('data-pe-sr-note')||e.getAttribute('data-pe-sr-correct')))"))
        print('timeline=', await pg.evaluate("()=>!!document.querySelector('.pe-op-timeline')"))
        print('root text=', (await pg.evaluate("()=>document.getElementById('peRoot').textContent.replace(/\\s+/g,' ')"))[:400])
        print('--- api reqs on detail:')
        for m,u in reqs:
            if '/api/' in u: print('  ', m, u)

        print('\n--- export csv')
        dls=[]
        pg.on('download', lambda d: dls.append(d.suggested_filename))
        await pg.goto(f'{BASE}/pages/principal/principal-services.html', wait_until='networkidle', timeout=60000)
        await pg.wait_for_timeout(1500)
        has = await pg.evaluate("()=>!!document.querySelector('[data-pe-sr-export]')")
        print('export btn present=', has)
        await pg.evaluate("()=>document.querySelector('[data-pe-sr-export]')?.click()")
        await pg.wait_for_timeout(2500)
        print('downloads=', dls)
        print('toast=', await pg.evaluate("()=>Array.from(document.querySelectorAll('.ngis-toast, .toast, [class*=toast]')).map(e=>e.textContent.trim()).slice(0,4)"))
        await b.close()

asyncio.run(main())
