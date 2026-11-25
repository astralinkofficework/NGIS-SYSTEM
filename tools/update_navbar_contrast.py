with open('assets/css/navbar.css', 'r', encoding='utf-8') as f:
    content = f.read()

target = """body:has(.hero-body) .ngis-navbar .ngis-nav-brand-title,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar .ngis-nav-brand-title {
  color: #FFFFFF !important;
}

body:has(.hero-body) .ngis-navbar .ngis-nav-brand-sub,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar .ngis-nav-brand-sub {
  color: rgba(255, 255, 255, 0.82) !important;
}

body:has(.hero-body) .ngis-navbar .ngis-nav-btn,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar .ngis-nav-btn {
  color: #FFFFFF !important;
}

body:has(.hero-body) .ngis-navbar .ngis-profile-name,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar .ngis-profile-name {
  color: #FFFFFF !important;
}

body:has(.hero-body) .ngis-navbar .ngis-profile-role,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar .ngis-profile-role {
  color: rgba(255, 255, 255, 0.85) !important;
}

body:has(.hero-body) .ngis-navbar .ngis-profile-caret,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar .ngis-profile-caret {
  color: rgba(255, 255, 255, 0.85) !important;
}

body:has(.hero-body) .ngis-navbar .ngis-nav-search-wrap,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar .ngis-nav-search-wrap {
  background: transparent !important;
  background-color: transparent !important;
  border-color: rgba(255, 255, 255, 0.3) !important;
  box-shadow: none !important;
}

body:has(.hero-body) .ngis-navbar .ngis-nav-search-wrap:hover,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar .ngis-nav-search-wrap:hover {
  background: transparent !important;
  background-color: transparent !important;
  border-color: rgba(255, 255, 255, 0.55) !important;
}

body:has(.hero-body) .ngis-navbar .ngis-nav-search-wrap:focus-within,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar .ngis-nav-search-wrap:focus-within {
  background: transparent !important;
  background-color: transparent !important;
  border-color: rgba(255, 255, 255, 0.8) !important;
  box-shadow: 0 0 0 2px rgba(255, 255, 255, 0.20) !important;
}

body:has(.hero-body) .ngis-navbar .ngis-nav-search-kbd,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar .ngis-nav-search-kbd {
  background: transparent !important;
  background-color: transparent !important;
  border: 1px solid rgba(255, 255, 255, 0.3) !important;
  color: rgba(255, 255, 255, 0.85) !important;
}

body:has(.hero-body) .ngis-navbar .ngis-nav-search-input,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar .ngis-nav-search-input,
body:has(.hero-body) .ngis-navbar input[type="search"].ngis-nav-search-input,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar input[type="search"].ngis-nav-search-input {
  color: #FFFFFF !important;
}

body:has(.hero-body) .ngis-navbar .ngis-nav-search-input::placeholder,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar .ngis-nav-search-input::placeholder,
body:has(.hero-body) .ngis-navbar input[type="search"].ngis-nav-search-input::placeholder,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar input[type="search"].ngis-nav-search-input::placeholder {
  color: rgba(255, 255, 255, 0.78) !important;
}

body:has(.hero-body) .ngis-navbar .ngis-nav-search-icon,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar .ngis-nav-search-icon {
  color: rgba(255, 255, 255, 0.88) !important;
}

body:has(.hero-body) .ngis-navbar .ngis-mobile-avatar-btn,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar .ngis-mobile-avatar-btn {
  border-color: rgba(255, 255, 255, 0.4) !important;
}

body:has(.hero-body) .ngis-navbar .ngis-nav-notif-dot,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar .ngis-nav-notif-dot {
  border-color: #176B45 !important;
}"""

replacement = """body:has(.hero-body) .ngis-navbar .ngis-nav-brand-title,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar .ngis-nav-brand-title,
body:has(.hero-main:has(.hero-body)) .ngis-navbar .ngis-nav-brand-title,
body:has(.hero:has(.hero-body)) .ngis-navbar .ngis-nav-brand-title,
body:has(.hero-subpage-strip) .ngis-navbar .ngis-nav-brand-title,
body:has(.hero-strip) .ngis-navbar .ngis-nav-brand-title,
.ngis-navbar-on-hero .ngis-nav-brand-title {
  color: #FFFFFF !important;
}

body:has(.hero-body) .ngis-navbar .ngis-nav-brand-sub,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar .ngis-nav-brand-sub,
body:has(.hero-main:has(.hero-body)) .ngis-navbar .ngis-nav-brand-sub,
body:has(.hero:has(.hero-body)) .ngis-navbar .ngis-nav-brand-sub,
body:has(.hero-subpage-strip) .ngis-navbar .ngis-nav-brand-sub,
body:has(.hero-strip) .ngis-navbar .ngis-nav-brand-sub,
.ngis-navbar-on-hero .ngis-nav-brand-sub {
  color: rgba(255, 255, 255, 0.82) !important;
}

body:has(.hero-body) .ngis-navbar .ngis-nav-btn,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar .ngis-nav-btn,
body:has(.hero-main:has(.hero-body)) .ngis-navbar .ngis-nav-btn,
body:has(.hero:has(.hero-body)) .ngis-navbar .ngis-nav-btn,
body:has(.hero-subpage-strip) .ngis-navbar .ngis-nav-btn,
body:has(.hero-strip) .ngis-navbar .ngis-nav-btn,
.ngis-navbar-on-hero .ngis-nav-btn {
  color: #FFFFFF !important;
}

body:has(.hero-body) .ngis-navbar .ngis-profile-name,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar .ngis-profile-name,
body:has(.hero-main:has(.hero-body)) .ngis-navbar .ngis-profile-name,
body:has(.hero:has(.hero-body)) .ngis-navbar .ngis-profile-name,
body:has(.hero-subpage-strip) .ngis-navbar .ngis-profile-name,
body:has(.hero-strip) .ngis-navbar .ngis-profile-name,
.ngis-navbar-on-hero .ngis-profile-name {
  color: #FFFFFF !important;
}

body:has(.hero-body) .ngis-navbar .ngis-profile-role,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar .ngis-profile-role,
body:has(.hero-main:has(.hero-body)) .ngis-navbar .ngis-profile-role,
body:has(.hero:has(.hero-body)) .ngis-navbar .ngis-profile-role,
body:has(.hero-subpage-strip) .ngis-navbar .ngis-profile-role,
body:has(.hero-strip) .ngis-navbar .ngis-profile-role,
.ngis-navbar-on-hero .ngis-profile-role {
  color: rgba(255, 255, 255, 0.85) !important;
}

body:has(.hero-body) .ngis-navbar .ngis-profile-caret,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar .ngis-profile-caret,
body:has(.hero-main:has(.hero-body)) .ngis-navbar .ngis-profile-caret,
body:has(.hero:has(.hero-body)) .ngis-navbar .ngis-profile-caret,
body:has(.hero-subpage-strip) .ngis-navbar .ngis-profile-caret,
body:has(.hero-strip) .ngis-navbar .ngis-profile-caret,
.ngis-navbar-on-hero .ngis-profile-caret {
  color: rgba(255, 255, 255, 0.85) !important;
}

body:has(.hero-body) .ngis-navbar .ngis-nav-search-wrap,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar .ngis-nav-search-wrap,
body:has(.hero-main:has(.hero-body)) .ngis-navbar .ngis-nav-search-wrap,
body:has(.hero:has(.hero-body)) .ngis-navbar .ngis-nav-search-wrap,
body:has(.hero-subpage-strip) .ngis-navbar .ngis-nav-search-wrap,
body:has(.hero-strip) .ngis-navbar .ngis-nav-search-wrap,
.ngis-navbar-on-hero .ngis-nav-search-wrap {
  background: transparent !important;
  background-color: transparent !important;
  border-color: rgba(255, 255, 255, 0.3) !important;
  box-shadow: none !important;
}

body:has(.hero-body) .ngis-navbar .ngis-nav-search-wrap:hover,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar .ngis-nav-search-wrap:hover,
body:has(.hero-main:has(.hero-body)) .ngis-navbar .ngis-nav-search-wrap:hover,
body:has(.hero:has(.hero-body)) .ngis-navbar .ngis-nav-search-wrap:hover,
body:has(.hero-subpage-strip) .ngis-navbar .ngis-nav-search-wrap:hover,
body:has(.hero-strip) .ngis-navbar .ngis-nav-search-wrap:hover,
.ngis-navbar-on-hero .ngis-nav-search-wrap:hover {
  background: transparent !important;
  background-color: transparent !important;
  border-color: rgba(255, 255, 255, 0.55) !important;
}

body:has(.hero-body) .ngis-navbar .ngis-nav-search-wrap:focus-within,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar .ngis-nav-search-wrap:focus-within,
body:has(.hero-main:has(.hero-body)) .ngis-navbar .ngis-nav-search-wrap:focus-within,
body:has(.hero:has(.hero-body)) .ngis-navbar .ngis-nav-search-wrap:focus-within,
body:has(.hero-subpage-strip) .ngis-navbar .ngis-nav-search-wrap:focus-within,
body:has(.hero-strip) .ngis-navbar .ngis-nav-search-wrap:focus-within,
.ngis-navbar-on-hero .ngis-nav-search-wrap:focus-within {
  background: transparent !important;
  background-color: transparent !important;
  border-color: rgba(255, 255, 255, 0.8) !important;
  box-shadow: 0 0 0 2px rgba(255, 255, 255, 0.20) !important;
}

body:has(.hero-body) .ngis-navbar .ngis-nav-search-kbd,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar .ngis-nav-search-kbd,
body:has(.hero-main:has(.hero-body)) .ngis-navbar .ngis-nav-search-kbd,
body:has(.hero:has(.hero-body)) .ngis-navbar .ngis-nav-search-kbd,
body:has(.hero-subpage-strip) .ngis-navbar .ngis-nav-search-kbd,
body:has(.hero-strip) .ngis-navbar .ngis-nav-search-kbd,
.ngis-navbar-on-hero .ngis-nav-search-kbd {
  background: transparent !important;
  background-color: transparent !important;
  border: 1px solid rgba(255, 255, 255, 0.3) !important;
  color: rgba(255, 255, 255, 0.85) !important;
}

body:has(.hero-body) .ngis-navbar .ngis-nav-search-input,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar .ngis-nav-search-input,
body:has(.hero-main:has(.hero-body)) .ngis-navbar .ngis-nav-search-input,
body:has(.hero:has(.hero-body)) .ngis-navbar .ngis-nav-search-input,
body:has(.hero-subpage-strip) .ngis-navbar .ngis-nav-search-input,
body:has(.hero-strip) .ngis-navbar .ngis-nav-search-input,
.ngis-navbar-on-hero .ngis-nav-search-input,
body:has(.hero-body) .ngis-navbar input[type="search"].ngis-nav-search-input,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar input[type="search"].ngis-nav-search-input,
body:has(.hero-main:has(.hero-body)) .ngis-navbar input[type="search"].ngis-nav-search-input,
body:has(.hero:has(.hero-body)) .ngis-navbar input[type="search"].ngis-nav-search-input,
body:has(.hero-subpage-strip) .ngis-navbar input[type="search"].ngis-nav-search-input,
body:has(.hero-strip) .ngis-navbar input[type="search"].ngis-nav-search-input,
.ngis-navbar-on-hero input[type="search"].ngis-nav-search-input {
  color: #FFFFFF !important;
}

body:has(.hero-body) .ngis-navbar .ngis-nav-search-input::placeholder,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar .ngis-nav-search-input::placeholder,
body:has(.hero-main:has(.hero-body)) .ngis-navbar .ngis-nav-search-input::placeholder,
body:has(.hero:has(.hero-body)) .ngis-navbar .ngis-nav-search-input::placeholder,
body:has(.hero-subpage-strip) .ngis-navbar .ngis-nav-search-input::placeholder,
body:has(.hero-strip) .ngis-navbar .ngis-nav-search-input::placeholder,
.ngis-navbar-on-hero .ngis-nav-search-input::placeholder,
body:has(.hero-body) .ngis-navbar input[type="search"].ngis-nav-search-input::placeholder,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar input[type="search"].ngis-nav-search-input::placeholder,
body:has(.hero-main:has(.hero-body)) .ngis-navbar input[type="search"].ngis-nav-search-input::placeholder,
body:has(.hero:has(.hero-body)) .ngis-navbar input[type="search"].ngis-nav-search-input::placeholder,
body:has(.hero-subpage-strip) .ngis-navbar input[type="search"].ngis-nav-search-input::placeholder,
body:has(.hero-strip) .ngis-navbar input[type="search"].ngis-nav-search-input::placeholder,
.ngis-navbar-on-hero input[type="search"].ngis-nav-search-input::placeholder {
  color: rgba(255, 255, 255, 0.78) !important;
}

body:has(.hero-body) .ngis-navbar .ngis-nav-search-icon,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar .ngis-nav-search-icon,
body:has(.hero-main:has(.hero-body)) .ngis-navbar .ngis-nav-search-icon,
body:has(.hero:has(.hero-body)) .ngis-navbar .ngis-nav-search-icon,
body:has(.hero-subpage-strip) .ngis-navbar .ngis-nav-search-icon,
body:has(.hero-strip) .ngis-navbar .ngis-nav-search-icon,
.ngis-navbar-on-hero .ngis-nav-search-icon {
  color: rgba(255, 255, 255, 0.88) !important;
}

body:has(.hero-body) .ngis-navbar .ngis-mobile-avatar-btn,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar .ngis-mobile-avatar-btn,
body:has(.hero-main:has(.hero-body)) .ngis-navbar .ngis-mobile-avatar-btn,
body:has(.hero:has(.hero-body)) .ngis-navbar .ngis-mobile-avatar-btn,
body:has(.hero-subpage-strip) .ngis-navbar .ngis-mobile-avatar-btn,
body:has(.hero-strip) .ngis-navbar .ngis-mobile-avatar-btn,
.ngis-navbar-on-hero .ngis-mobile-avatar-btn {
  border-color: rgba(255, 255, 255, 0.4) !important;
}

body:has(.hero-body) .ngis-navbar .ngis-nav-notif-dot,
body:has(#heroBanner:has(.hero-body)) .ngis-navbar .ngis-nav-notif-dot,
body:has(.hero-main:has(.hero-body)) .ngis-navbar .ngis-nav-notif-dot,
body:has(.hero:has(.hero-body)) .ngis-navbar .ngis-nav-notif-dot,
body:has(.hero-subpage-strip) .ngis-navbar .ngis-nav-notif-dot,
body:has(.hero-strip) .ngis-navbar .ngis-nav-notif-dot,
.ngis-navbar-on-hero .ngis-nav-notif-dot {
  border-color: #176B45 !important;
}"""

if target in content:
    new_content = content.replace(target, replacement, 1)
    with open('assets/css/navbar.css', 'w', encoding='utf-8') as f:
        f.write(new_content)
    print("SUCCESS: Updated navbar.css hero contrast rules!")
else:
    content_norm = content.replace('\r\n', '\n')
    target_norm = target.replace('\r\n', '\n')
    if target_norm in content_norm:
        new_content = content_norm.replace(target_norm, replacement.replace('\r\n', '\n'), 1)
        with open('assets/css/navbar.css', 'w', encoding='utf-8') as f:
            f.write(new_content)
        print("SUCCESS: Updated navbar.css with normalized newlines!")
    else:
        print("ERROR: Target not found in navbar.css!")
