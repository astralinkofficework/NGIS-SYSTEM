from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1280,"height":1024})
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-roster.html",wait_until="networkidle")
    pg.wait_for_timeout(1000)
    print("=== ACTIVE SIDEBAR ===")
    print(pg.evaluate("""() => { const e=[...document.querySelectorAll('#sidebar a,#sidebar button')].find(x=>/active|selected/i.test(x.className)); return e?e.outerHTML.slice(0,500):'none'; }"""))
    print("=== STATUS PILL ===")
    print(pg.evaluate("""() => { const e=[...document.querySelectorAll('td span,td div')].find(x=>x.textContent.trim()==='Active'); return e?e.outerHTML.slice(0,600):'none'; }"""))
    print("=== EYE BTN ===")
    print(pg.evaluate("""() => { const e=[...document.querySelectorAll('td button,td a')].find(x=>x.innerHTML.includes('svg')||x.querySelector('[data-ngis-icon]')); return e?e.outerHTML.slice(0,600):'none'; }"""))
    print("=== OTHER CLASSES BTN ===")
    print(pg.evaluate("""() => { const e=[...document.querySelectorAll('td button')].find(x=>/Other Classes/i.test(x.textContent)); return e?e.outerHTML.slice(0,600):'none'; }"""))
    b.close()
