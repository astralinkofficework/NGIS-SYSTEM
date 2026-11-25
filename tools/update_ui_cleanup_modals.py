with open('assets/css/ui-cleanup.css', 'r', encoding='utf-8') as f:
    content = f.read()

target = """body[data-role="student"] .id-modal-overlay,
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
}"""

replacement = """body[data-role="student"] .id-modal-overlay,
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
  background: rgba(15, 23, 42, 0.48) !important;
  background-color: rgba(15, 23, 42, 0.48) !important;
  backdrop-filter: blur(8px) !important;
  -webkit-backdrop-filter: blur(8px) !important;
}

/* Ensure backdrop hover retains identical frosted blur (no flash or abrupt change) */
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
  background: rgba(15, 23, 42, 0.48) !important;
  background-color: rgba(15, 23, 42, 0.48) !important;
  backdrop-filter: blur(8px) !important;
  -webkit-backdrop-filter: blur(8px) !important;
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
  background: rgba(0, 0, 0, 0.68) !important;
  background-color: rgba(0, 0, 0, 0.68) !important;
  backdrop-filter: blur(10px) !important;
  -webkit-backdrop-filter: blur(10px) !important;
}

/* Fluid Deceleration Animation for Modals & Dialogs */
@keyframes ngisModalBackdropFadeIn {
  from {
    opacity: 0;
  }
  to {
    opacity: 1;
  }
}

@keyframes ngisModalCardPopIn {
  from {
    opacity: 0;
    transform: translateY(14px) scale(0.96);
  }
  to {
    opacity: 1;
    transform: translateY(0) scale(1);
  }
}

.modal-backdrop.open, .modal-backdrop.show,
.modal-overlay.open, .modal-overlay.show,
.lf-modal-overlay.open, .lf-modal-overlay.show,
.id-modal-overlay.open, .id-modal-overlay.show,
.stu-modal-overlay.open, .stu-modal-overlay.show,
.srv-modal-backdrop.open, .srv-modal-backdrop.show,
.ngis-dept-modal-backdrop.open, .ngis-dept-modal-backdrop.show,
.pf2-modal-backdrop:not([hidden]),
.ngis-dialog-backdrop.open, .ngis-dialog-backdrop.show {
  animation: ngisModalBackdropFadeIn 220ms cubic-bezier(0.16, 1, 0.3, 1) forwards !important;
}

.modal-overlay.open .modal, .modal-overlay.show .modal,
.modal-overlay.open .modal-box, .modal-overlay.show .modal-box,
.modal-backdrop.open .modal, .modal-backdrop.show .modal,
.lf-modal-overlay.open .lf-modal, .lf-modal-overlay.show .lf-modal,
.id-modal-overlay.open .id-modal, .id-modal-overlay.show .id-modal,
.pf2-modal-backdrop:not([hidden]) .pf2-modal-card,
.ngis-dialog-backdrop.open .ngis-dialog-card, .ngis-dialog-backdrop.show .ngis-dialog-card,
.srv-modal-backdrop.open .srv-modal-card, .srv-modal-backdrop.show .srv-modal-card,
.ngis-dept-modal-backdrop.open .ngis-dept-modal-dialog, .ngis-dept-modal-backdrop.show .ngis-dept-modal-dialog {
  animation: ngisModalCardPopIn 240ms cubic-bezier(0.16, 1, 0.3, 1) forwards !important;
}"""

if target in content:
    new_content = content.replace(target, replacement, 1)
    with open('assets/css/ui-cleanup.css', 'w', encoding='utf-8') as f:
        f.write(new_content)
    print("SUCCESS: Updated ui-cleanup.css modal rules!")
else:
    print("TARGET NOT FOUND! Normalizing newlines...")
    content_norm = content.replace('\r\n', '\n')
    target_norm = target.replace('\r\n', '\n')
    if target_norm in content_norm:
        new_content = content_norm.replace(target_norm, replacement.replace('\r\n', '\n'), 1)
        with open('assets/css/ui-cleanup.css', 'w', encoding='utf-8') as f:
            f.write(new_content)
        print("SUCCESS: Updated ui-cleanup.css with normalized newlines!")
    else:
        print("ERROR: Still not found!")
