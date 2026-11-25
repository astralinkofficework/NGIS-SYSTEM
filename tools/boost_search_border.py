with open('assets/css/navbar.css', 'r', encoding='utf-8') as f:
    content = f.read()

target = """body:has(.hero-body) .ngis-navbar .ngis-nav-search-wrap,
body:has(#heroBanner .hero-body) .ngis-navbar .ngis-nav-search-wrap,
body:has(.hero-main .hero-body) .ngis-navbar .ngis-nav-search-wrap,
body:has(.hero .hero-body) .ngis-navbar .ngis-nav-search-wrap,
body:has(.hero-subpage-strip) .ngis-navbar .ngis-nav-search-wrap,
body:has(.hero-strip) .ngis-navbar .ngis-nav-search-wrap,
.ngis-navbar-on-hero .ngis-nav-search-wrap {
  background: transparent !important;
  background-color: transparent !important;
  border-color: rgba(255, 255, 255, 0.3) !important;
  box-shadow: none !important;
}"""

replacement = """body:has(.hero-body) .ngis-navbar .ngis-nav-search-wrap,
body:has(#heroBanner .hero-body) .ngis-navbar .ngis-nav-search-wrap,
body:has(.hero-main .hero-body) .ngis-navbar .ngis-nav-search-wrap,
body:has(.hero .hero-body) .ngis-navbar .ngis-nav-search-wrap,
body:has(.hero-subpage-strip) .ngis-navbar .ngis-nav-search-wrap,
body:has(.hero-strip) .ngis-navbar .ngis-nav-search-wrap,
.ngis-navbar-on-hero .ngis-nav-search-wrap {
  background: transparent !important;
  background-color: transparent !important;
  border-color: rgba(255, 255, 255, 0.45) !important;
  box-shadow: none !important;
}"""

if target in content:
    new_content = content.replace(target, replacement, 1)
    with open('assets/css/navbar.css', 'w', encoding='utf-8') as f:
        f.write(new_content)
    print("SUCCESS: Boosted navbar search border contrast!")
