import re

# 1. Update assets/css/interactions.css
with open('assets/css/interactions.css', 'r', encoding='utf-8') as f:
    css = f.read()

target_dialog = '''.ngis-dialog-backdrop--student {
  backdrop-filter: blur(2px);
  -webkit-backdrop-filter: blur(2px);
}'''

replacement_dialog = '''.ngis-dialog-backdrop--student {
  background: rgba(0, 0, 0, 0.12) !important;
  background-color: rgba(0, 0, 0, 0.12) !important;
  backdrop-filter: none !important;
  -webkit-backdrop-filter: none !important;
  filter: none !important;
}'''

if target_dialog in css:
    css = css.replace(target_dialog, replacement_dialog, 1)
    with open('assets/css/interactions.css', 'w', encoding='utf-8') as f:
        f.write(css)
    print("SUCCESS: Updated interactions.css")
else:
    print("WARNING: target_dialog not found in interactions.css")

# 2. Update pages/student/css/modal.css
with open('pages/student/css/modal.css', 'r', encoding='utf-8') as f:
    mcss = f.read()

target_modal_css = '''  background: rgba(15, 23, 42, 0.6);
  backdrop-filter: blur(8px);'''

replacement_modal_css = '''  background: rgba(0, 0, 0, 0.12);
  backdrop-filter: none;
  -webkit-backdrop-filter: none;
  filter: none;'''

if target_modal_css in mcss:
    mcss = mcss.replace(target_modal_css, replacement_modal_css, 1)
    with open('pages/student/css/modal.css', 'w', encoding='utf-8') as f:
        f.write(mcss)
    print("SUCCESS: Updated modal.css")
else:
    print("WARNING: target_modal_css not found in modal.css")

# 3. Update pages/student/css/profile-v2.css
with open('pages/student/css/profile-v2.css', 'r', encoding='utf-8') as f:
    pcss = f.read()

target_pf2 = '''  background: rgba(15, 23, 42, 0.65);
  backdrop-filter: blur(4px);
  -webkit-backdrop-filter: blur(4px);'''

replacement_pf2 = '''  background: rgba(0, 0, 0, 0.12);
  backdrop-filter: none;
  -webkit-backdrop-filter: none;
  filter: none;'''

if target_pf2 in pcss:
    pcss = pcss.replace(target_pf2, replacement_pf2, 1)
    with open('pages/student/css/profile-v2.css', 'w', encoding='utf-8') as f:
        f.write(pcss)
    print("SUCCESS: Updated profile-v2.css")
else:
    print("WARNING: target_pf2 not found in profile-v2.css")

# 4. Update assets/css/shared-components.css
with open('assets/css/shared-components.css', 'r', encoding='utf-8') as f:
    scss = f.read()

target_dept = '''  background-color: rgba(15, 23, 42, 0.45) !important;
  backdrop-filter: blur(4px) !important;
  -webkit-backdrop-filter: blur(4px) !important;'''

replacement_dept = '''  background-color: rgba(0, 0, 0, 0.12) !important;
  background: rgba(0, 0, 0, 0.12) !important;
  backdrop-filter: none !important;
  -webkit-backdrop-filter: none !important;
  filter: none !important;'''

if target_dept in scss:
    scss = scss.replace(target_dept, replacement_dept, 1)
    with open('assets/css/shared-components.css', 'w', encoding='utf-8') as f:
        f.write(scss)
    print("SUCCESS: Updated shared-components.css")
else:
    print("WARNING: target_dept not found in shared-components.css")

# 5. Update pages/student/student-services.html
with open('pages/student/student-services.html', 'r', encoding='utf-8') as f:
    srv_html = f.read()

srv_html = srv_html.replace(
    'bg-slate-900/40 backdrop-blur-xs transition-opacity',
    'bg-black/12 transition-opacity'
)
srv_html = srv_html.replace(
    'bg-[rgba(15,23,18,0.28)] backdrop-blur-[2px] transition-opacity',
    'bg-black/12 transition-opacity'
)
with open('pages/student/student-services.html', 'w', encoding='utf-8') as f:
    f.write(srv_html)
print("SUCCESS: Updated student-services.html")

# 6. Update pages/student/student-grades.html
with open('pages/student/student-grades.html', 'r', encoding='utf-8') as f:
    grd_html = f.read()

grd_html = grd_html.replace('bg-black/50 backdrop-blur-xs', 'bg-black/12')
with open('pages/student/student-grades.html', 'w', encoding='utf-8') as f:
    f.write(grd_html)
print("SUCCESS: Updated student-grades.html")

# 7. Add Universal Student Portal Backdrop standard to assets/css/ui-cleanup.css
with open('assets/css/ui-cleanup.css', 'r', encoding='utf-8') as f:
    uicss = f.read()

universal_student_backdrop_css = '''
/* ==========================================================================
   STUDENT PORTAL UNIVERSAL MODAL BACKDROP STANDARD
   Clean, subtle, nearly transparent backdrop (rgba(0, 0, 0, 0.12)), no blur, no distortion.
   Original page remains fully crisp, visible, and visually consistent behind popups.
   ========================================================================== */
body.student-dashboard .modal-backdrop,
body.student-dashboard .modal-overlay,
body.student-dashboard .dialog-backdrop,
body.student-dashboard .ngis-dialog-backdrop,
body.student-dashboard [data-purpose*="modal-backdrop"],
body.student-dashboard .ngis-modal-backdrop,
body.student-dashboard .lf-modal-overlay,
body.student-dashboard .id-modal-overlay,
body.student-dashboard .pf2-modal-backdrop,
body.student-dashboard .ngis-dept-modal-backdrop,
body.student-dashboard .srv-modal-backdrop,
body.student-dashboard .oak-modal-overlay,
body.student-dashboard .oak-preview-modal-overlay,
body.student-dashboard [id*="Modal"].fixed.inset-0,
body.student-dashboard [id*="modal"].fixed.inset-0,
body.student-dashboard [id*="Backdrop"].fixed.inset-0,
body.student-dashboard [data-modal-backdrop],
body[data-role="student"] .modal-backdrop,
body[data-role="student"] .modal-overlay,
body[data-role="student"] .dialog-backdrop,
body[data-role="student"] .ngis-dialog-backdrop,
body[data-role="student"] [data-purpose*="modal-backdrop"],
body[data-role="student"] .ngis-modal-backdrop,
body[data-role="student"] .lf-modal-overlay,
body[data-role="student"] .id-modal-overlay,
body[data-role="student"] .pf2-modal-backdrop,
body[data-role="student"] .ngis-dept-modal-backdrop,
body[data-role="student"] .srv-modal-backdrop,
body[data-role="student"] .oak-modal-overlay,
body[data-role="student"] .oak-preview-modal-overlay,
body[data-role="student"] [id*="Modal"].fixed.inset-0,
body[data-role="student"] [id*="modal"].fixed.inset-0,
body[data-role="student"] [id*="Backdrop"].fixed.inset-0,
body[data-role="student"] [data-modal-backdrop],
body[data-portal="student"] .modal-backdrop,
body[data-portal="student"] .modal-overlay,
body[data-portal="student"] .dialog-backdrop,
body[data-portal="student"] .ngis-dialog-backdrop,
body[data-portal="student"] [data-purpose*="modal-backdrop"],
body[data-portal="student"] .ngis-modal-backdrop,
body[data-portal="student"] .lf-modal-overlay,
body[data-portal="student"] .id-modal-overlay,
body[data-portal="student"] .pf2-modal-backdrop,
body[data-portal="student"] .ngis-dept-modal-backdrop,
body[data-portal="student"] .srv-modal-backdrop,
body[data-portal="student"] .oak-modal-overlay,
body[data-portal="student"] .oak-preview-modal-overlay,
body[data-portal="student"] [id*="Modal"].fixed.inset-0,
body[data-portal="student"] [id*="modal"].fixed.inset-0,
body[data-portal="student"] [id*="Backdrop"].fixed.inset-0,
body[data-portal="student"] [data-modal-backdrop],
.ngis-dialog-backdrop--student,
#ngisUniversalDialogBackdrop.ngis-dialog-backdrop--student {
  background: rgba(0, 0, 0, 0.12) !important;
  background-color: rgba(0, 0, 0, 0.12) !important;
  backdrop-filter: none !important;
  -webkit-backdrop-filter: none !important;
  filter: none !important;
}

/* Ensure backdrop hover retains identical subtle opacity (no flash or darkening) */
body.student-dashboard .modal-backdrop:hover,
body.student-dashboard .modal-overlay:hover,
body.student-dashboard .lf-modal-overlay:hover,
body.student-dashboard .id-modal-overlay:hover,
body.student-dashboard .pf2-modal-backdrop:hover,
body.student-dashboard .ngis-dept-modal-backdrop:hover,
body.student-dashboard [id*="Modal"].fixed.inset-0:hover,
body[data-role="student"] .modal-backdrop:hover,
body[data-role="student"] .modal-overlay:hover,
body[data-role="student"] .lf-modal-overlay:hover,
body[data-role="student"] .id-modal-overlay:hover,
body[data-role="student"] .pf2-modal-backdrop:hover,
body[data-role="student"] .ngis-dept-modal-backdrop:hover,
body[data-role="student"] [id*="Modal"].fixed.inset-0:hover,
body[data-portal="student"] .modal-backdrop:hover,
body[data-portal="student"] .modal-overlay:hover,
body[data-portal="student"] .lf-modal-overlay:hover,
body[data-portal="student"] .id-modal-overlay:hover,
body[data-portal="student"] .pf2-modal-backdrop:hover,
body[data-portal="student"] .ngis-dept-modal-backdrop:hover,
body[data-portal="student"] [id*="Modal"].fixed.inset-0:hover,
.ngis-dialog-backdrop--student:hover,
#ngisUniversalDialogBackdrop.ngis-dialog-backdrop--student:hover {
  background: rgba(0, 0, 0, 0.12) !important;
  background-color: rgba(0, 0, 0, 0.12) !important;
  backdrop-filter: none !important;
  -webkit-backdrop-filter: none !important;
  filter: none !important;
}

/* Subtle dark theme modal overlay for Student Portal */
[data-theme="dark"] body.student-dashboard .modal-backdrop,
[data-theme="dark"] body.student-dashboard .modal-overlay,
[data-theme="dark"] body.student-dashboard .dialog-backdrop,
[data-theme="dark"] body.student-dashboard .ngis-dialog-backdrop,
[data-theme="dark"] body.student-dashboard .lf-modal-overlay,
[data-theme="dark"] body.student-dashboard .id-modal-overlay,
[data-theme="dark"] body.student-dashboard .pf2-modal-backdrop,
[data-theme="dark"] body.student-dashboard .ngis-dept-modal-backdrop,
[data-theme="dark"] body.student-dashboard [id*="Modal"].fixed.inset-0,
[data-theme="dark"] body[data-role="student"] .modal-backdrop,
[data-theme="dark"] body[data-role="student"] .modal-overlay,
[data-theme="dark"] body[data-role="student"] .dialog-backdrop,
[data-theme="dark"] body[data-role="student"] .ngis-dialog-backdrop,
[data-theme="dark"] body[data-role="student"] .lf-modal-overlay,
[data-theme="dark"] body[data-role="student"] .id-modal-overlay,
[data-theme="dark"] body[data-role="student"] .pf2-modal-backdrop,
[data-theme="dark"] body[data-role="student"] .ngis-dept-modal-backdrop,
[data-theme="dark"] body[data-role="student"] [id*="Modal"].fixed.inset-0,
[data-theme="dark"] body[data-portal="student"] .modal-backdrop,
[data-theme="dark"] body[data-portal="student"] .modal-overlay,
[data-theme="dark"] body[data-portal="student"] .dialog-backdrop,
[data-theme="dark"] body[data-portal="student"] .ngis-dialog-backdrop,
[data-theme="dark"] body[data-portal="student"] .lf-modal-overlay,
[data-theme="dark"] body[data-portal="student"] .id-modal-overlay,
[data-theme="dark"] body[data-portal="student"] .pf2-modal-backdrop,
[data-theme="dark"] body[data-portal="student"] .ngis-dept-modal-backdrop,
[data-theme="dark"] body[data-portal="student"] [id*="Modal"].fixed.inset-0,
[data-theme="dark"] .ngis-dialog-backdrop--student,
[data-theme="dark"] #ngisUniversalDialogBackdrop.ngis-dialog-backdrop--student {
  background: rgba(0, 0, 0, 0.35) !important;
  background-color: rgba(0, 0, 0, 0.35) !important;
  backdrop-filter: none !important;
  -webkit-backdrop-filter: none !important;
  filter: none !important;
}

/* Background scroll lock when modal is open without layout shifts */
body.modal-open,
body.ngis-modal-open,
html.modal-open,
html.ngis-modal-open {
  overflow: hidden !important;
  touch-action: none !important;
}
'''

if 'STUDENT PORTAL UNIVERSAL MODAL BACKDROP STANDARD' not in uicss:
    uicss += universal_student_backdrop_css
    with open('assets/css/ui-cleanup.css', 'w', encoding='utf-8') as f:
        f.write(uicss)
    print("SUCCESS: Appended universal backdrop CSS to ui-cleanup.css")
else:
    print("ALREADY PRESENT: universal backdrop CSS in ui-cleanup.css")
