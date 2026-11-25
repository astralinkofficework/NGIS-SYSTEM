with open('assets/css/design-system.css', 'r', encoding='utf-8') as f:
    content = f.read()

target = """.ngis-navbar.ngis-navbar-on-hero,
body:has(.hero-main) .ngis-navbar,
body:has(.hero-body) .ngis-navbar,
body:has(.hero-strip) .ngis-navbar,
body:has(.hero-subpage-strip) .ngis-navbar {
  background: #176B45 !important;
  background-color: #176B45 !important;
  border-bottom: none !important;
  box-shadow: none !important;
}"""

replacement = """.ngis-navbar,
.ngis-navbar.ngis-navbar-on-hero,
body:has(.hero-main) .ngis-navbar,
body:has(.hero-body) .ngis-navbar,
body:has(.hero-strip) .ngis-navbar,
body:has(.hero-subpage-strip) .ngis-navbar {
  background: transparent !important;
  background-color: transparent !important;
  border: none !important;
  border-bottom: none !important;
  box-shadow: none !important;
}"""

if target in content:
    new_content = content.replace(target, replacement, 1)
    with open('assets/css/design-system.css', 'w', encoding='utf-8') as f:
        f.write(new_content)
    print("SUCCESS: Updated design-system.css navbar background!")
else:
    content_norm = content.replace('\r\n', '\n')
    target_norm = target.replace('\r\n', '\n')
    if target_norm in content_norm:
        new_content = content_norm.replace(target_norm, replacement.replace('\r\n', '\n'), 1)
        with open('assets/css/design-system.css', 'w', encoding='utf-8') as f:
            f.write(new_content)
        print("SUCCESS: Updated design-system.css with normalized newlines!")
    else:
        print("ERROR: Target not found in design-system.css!")
