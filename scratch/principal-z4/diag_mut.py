import asyncio, json
from playwright.async_api import async_playwright

BASE = 'http://127.0.0.1:3000'

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width':1440,'height':900})
        await ctx.add_init_script("""
          try{localStorage.setItem('ngis_token','mock-jwt-token-principal');
          localStorage.setItem('ngis_user', JSON.stringify({name:'Dr. Ly Bunheng',role:'principal',email:'principal@ngis.edu.kh'}));}catch(e){}
        """)
        pg = await ctx.new_page()
        reqs=[]
        pg.on('request', lambda r: reqs.append((r.method, r.url)))
        pg.on('console', lambda m: print('CONSOLE', m.type, m.text[:300]) if m.type in ('error','warning') else None)
        pg.on('pageerror', lambda e: print('PAGEERROR', str(e)[:300]))
        await pg.goto(f'{BASE}/pages/principal/principal-incident-reports.html', wait_until='networkidle', timeout=60000)
        await pg.wait_for_timeout(1500)
        print('--- after load, api reqs:')
        for m,u in reqs:
            if '/api/' in u: print('  ', m, u)

        inc_id = await pg.evaluate("()=>document.querySelector('[data-pe-inc-view]').getAttribute('data-pe-inc-view')")
        print('inc_id=', inc_id)
        await pg.goto(f'{BASE}/pages/principal/principal-incident-reports.html#detail/{inc_id}', wait_until='networkidle', timeout=60000)
        await pg.wait_for_timeout(1500)
        print('--- detail buttons present:')
        print(await pg.evaluate("""()=>Array.from(document.querySelectorAll('[data-pe-inc-review],[data-pe-inc-resolve],[data-pe-inc-respond],[data-pe-inc-ack]')).map(e=>e.getAttribute('data-pe-inc-review')||e.getAttribute('data-pe-inc-resolve')||e.getAttribute('data-pe-inc-respond')||e.getAttribute('data-pe-inc-ack')+':'+(e.disabled?'dis':'en'))"""))
        reqs.clear()
        await pg.evaluate("()=>document.querySelector('[data-pe-inc-review]').click()")
        await pg.wait_for_timeout(2000)
        print('--- after review click, reqs:')
        for m,u in reqs: print('  ', m, u)
        print('--- toast text:')
        print(await pg.evaluate("()=>document.body.innerText.match(/.*(acknowledge|review|failed|Report).*/gi)?.slice(0,4)"))
        await b.close()

asyncio.run(main())
