import json
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000"

def login(ctx):
    r = ctx.request.post(BASE + "/api/auth/login", data=json.dumps({"email": "student@ngis.edu.kh", "password": "password123"}), headers={"Content-Type": "application/json"})
    d = r.json()["data"]
    return d

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-proxy-server"])
    ctx = b.new_context(viewport={"width": 1440, "height": 1000})
    pg = ctx.new_page()
    d = login(ctx)
    pg.goto(BASE + "/index.html", wait_until="domcontentloaded")
    pg.evaluate("(d) => { localStorage.setItem('ngis_token', d.token); localStorage.setItem('ngis_user', JSON.stringify(d.user)); }", d)
    me = ctx.request.get(BASE + "/api/account/me", headers={"Authorization": "Bearer " + d["token"]}).json()
    print("ME:", json.dumps(me, indent=1)[:3000])
    classes = ctx.request.get(BASE + "/api/student-classes?ids=self", headers={"Authorization": "Bearer " + d["token"]})
    print("CLASSES status:", classes.status, classes.text()[:1200])
    pg.goto(BASE + "/pages/student/student-profile.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(2500)
    pg.screenshot(path="scratch/profile-z4/before-desktop.png", full_page=True)
    print("ROOT HTML:", pg.evaluate("document.getElementById('accountSettingsRoot').innerHTML.slice(0,4000)"))
    ctx.close()

    ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    d = login(ctx)
    pg.goto(BASE + "/index.html", wait_until="domcontentloaded")
    pg.evaluate("(d) => { localStorage.setItem('ngis_token', d.token); localStorage.setItem('ngis_user', JSON.stringify(d.user)); }", d)
    pg.goto(BASE + "/pages/student/student-profile.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(2500)
    pg.screenshot(path="scratch/profile-z4/before-mobile.png", full_page=True)
    ctx.close()
    b.close()
