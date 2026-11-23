import re

with open('assets/css/navbar.css', 'r', encoding='utf-8') as f:
    content = f.read()

start_marker = "/* ── 6b. Hero Surface Contrast Adaptation (White elements when sitting over green hero banner) ── */"
end_marker = "/* ── 7. Floating Dropdown Panels with Upward Caret Pointer ─────────────────── */"

start_idx = content.find(start_marker)
end_idx = content.find(end_marker)

new_section_6b = """/* ── 6b. Hero Surface Contrast Adaptation (White elements when sitting over green hero banner) ── */
body:has(#heroBanner) .ngis-navbar,
body:has(.hero-main) .ngis-navbar,
body:has(.hero-body) .ngis-navbar,
body:has(.hero-strip) .ngis-navbar,
body:has(.hero-subpage-strip) .ngis-navbar,
.ngis-navbar.ngis-navbar-on-hero {
  background: #176B45 !important;
  background-color: #176B45 !important;
  border-bottom: none !important;
  box-shadow: none !important;
}

body:has(#heroBanner) .ngis-navbar .ngis-nav-brand-title,
body:has(.hero-main) .ngis-navbar .ngis-nav-brand-title,
body:has(.hero-body) .ngis-navbar .ngis-nav-brand-title,
.ngis-navbar.ngis-navbar-on-hero .ngis-nav-brand-title {
  color: #FFFFFF !important;
}

body:has(#heroBanner) .ngis-navbar .ngis-nav-brand-sub,
body:has(.hero-main) .ngis-navbar .ngis-nav-brand-sub,
body:has(.hero-body) .ngis-navbar .ngis-nav-brand-sub,
.ngis-navbar.ngis-navbar-on-hero .ngis-nav-brand-sub {
  color: rgba(255, 255, 255, 0.82) !important;
}

body:has(#heroBanner) .ngis-navbar .ngis-nav-btn,
body:has(.hero-main) .ngis-navbar .ngis-nav-btn,
body:has(.hero-body) .ngis-navbar .ngis-nav-btn,
.ngis-navbar.ngis-navbar-on-hero .ngis-nav-btn {
  color: #FFFFFF !important;
}

body:has(#heroBanner) .ngis-navbar .ngis-profile-name,
body:has(.hero-main) .ngis-navbar .ngis-profile-name,
body:has(.hero-body) .ngis-navbar .ngis-profile-name,
.ngis-navbar.ngis-navbar-on-hero .ngis-profile-name {
  color: #FFFFFF !important;
}

body:has(#heroBanner) .ngis-navbar .ngis-profile-role,
body:has(.hero-main) .ngis-navbar .ngis-profile-role,
body:has(.hero-body) .ngis-navbar .ngis-profile-role,
.ngis-navbar.ngis-navbar-on-hero .ngis-profile-role {
  color: rgba(255, 255, 255, 0.85) !important;
}

body:has(#heroBanner) .ngis-navbar .ngis-profile-caret,
body:has(.hero-main) .ngis-navbar .ngis-profile-caret,
body:has(.hero-body) .ngis-navbar .ngis-profile-caret,
.ngis-navbar.ngis-navbar-on-hero .ngis-profile-caret {
  color: rgba(255, 255, 255, 0.85) !important;
}

body:has(#heroBanner) .ngis-navbar .ngis-nav-search-wrap,
body:has(.hero-main) .ngis-navbar .ngis-nav-search-wrap,
body:has(.hero-body) .ngis-navbar .ngis-nav-search-wrap,
.ngis-navbar.ngis-navbar-on-hero .ngis-nav-search-wrap {
  background: rgba(255, 255, 255, 0.16) !important;
  border-color: rgba(255, 255, 255, 0.28) !important;
}

body:has(#heroBanner) .ngis-navbar .ngis-nav-search-wrap:hover,
body:has(.hero-main) .ngis-navbar .ngis-nav-search-wrap:hover,
body:has(.hero-body) .ngis-navbar .ngis-nav-search-wrap:hover,
.ngis-navbar.ngis-navbar-on-hero .ngis-nav-search-wrap:hover {
  border-color: rgba(255, 255, 255, 0.5) !important;
}

body:has(#heroBanner) .ngis-navbar .ngis-nav-search-wrap:focus-within,
body:has(.hero-main) .ngis-navbar .ngis-nav-search-wrap:focus-within,
body:has(.hero-body) .ngis-navbar .ngis-nav-search-wrap:focus-within,
.ngis-navbar.ngis-navbar-on-hero .ngis-nav-search-wrap:focus-within {
  border-color: #FFFFFF !important;
  box-shadow: 0 0 0 3px rgba(255, 255, 255, 0.25) !important;
}

body:has(#heroBanner) .ngis-navbar .ngis-nav-search-input,
body:has(.hero-main) .ngis-navbar .ngis-nav-search-input,
body:has(.hero-body) .ngis-navbar .ngis-nav-search-input,
.ngis-navbar.ngis-navbar-on-hero .ngis-nav-search-input,
.ngis-navbar.ngis-navbar-on-hero input[type="search"].ngis-nav-search-input {
  color: #FFFFFF !important;
}

body:has(#heroBanner) .ngis-navbar .ngis-nav-search-input::placeholder,
body:has(.hero-main) .ngis-navbar .ngis-nav-search-input::placeholder,
body:has(.hero-body) .ngis-navbar .ngis-nav-search-input::placeholder,
.ngis-navbar.ngis-navbar-on-hero .ngis-nav-search-input::placeholder,
.ngis-navbar.ngis-navbar-on-hero input[type="search"].ngis-nav-search-input::placeholder {
  color: rgba(255, 255, 255, 0.78) !important;
}

body:has(#heroBanner) .ngis-navbar .ngis-nav-search-icon,
body:has(.hero-main) .ngis-navbar .ngis-nav-search-icon,
body:has(.hero-body) .ngis-navbar .ngis-nav-search-icon,
.ngis-navbar.ngis-navbar-on-hero .ngis-nav-search-icon {
  color: rgba(255, 255, 255, 0.88) !important;
}

body:has(#heroBanner) .ngis-navbar .ngis-nav-search-kbd,
body:has(.hero-main) .ngis-navbar .ngis-nav-search-kbd,
body:has(.hero-body) .ngis-navbar .ngis-nav-search-kbd,
.ngis-navbar.ngis-navbar-on-hero .ngis-nav-search-kbd {
  background: rgba(255, 255, 255, 0.2) !important;
  border-color: rgba(255, 255, 255, 0.35) !important;
  color: #FFFFFF !important;
}

body:has(#heroBanner) .ngis-navbar .ngis-mobile-avatar-btn,
body:has(.hero-main) .ngis-navbar .ngis-mobile-avatar-btn,
body:has(.hero-body) .ngis-navbar .ngis-mobile-avatar-btn,
.ngis-navbar.ngis-navbar-on-hero .ngis-mobile-avatar-btn {
  border-color: rgba(255, 255, 255, 0.4) !important;
}

body:has(#heroBanner) .ngis-navbar .ngis-nav-notif-dot,
body:has(.hero-main) .ngis-navbar .ngis-nav-notif-dot,
body:has(.hero-body) .ngis-navbar .ngis-nav-notif-dot,
.ngis-navbar.ngis-navbar-on-hero .ngis-nav-notif-dot {
  border-color: #176B45 !important;
}

"""

if start_idx != -1 and end_idx != -1:
    content = content[:start_idx] + new_section_6b + content[end_idx:]
    with open('assets/css/navbar.css', 'w', encoding='utf-8') as f:
        f.write(content)
    print("Cleaned section 6b with 100% valid CSS selectors!")
else:
    print("Could not find section 6b bounds in navbar.css!")
