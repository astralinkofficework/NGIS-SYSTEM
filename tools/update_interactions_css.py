with open(r'assets/css/interactions.css', 'r', encoding='utf-8') as f:
    css = f.read()

target = '/* Universal Tooltips Decommissioned & Suppressed */'

student_dialog_css = '''/* ==========================================================================
   Student Portal Confirmation Dialog (Streamlined, Clean & Responsive)
   ========================================================================== */
.ngis-dialog-backdrop--student {
  backdrop-filter: blur(2px);
  -webkit-backdrop-filter: blur(2px);
}

.ngis-dialog-card--student {
  max-width: 440px;
  border-radius: 14px;
  border: 1px solid #E1E9E3;
  padding: 22px 24px;
  box-shadow: 0 16px 32px -8px rgba(15, 23, 42, 0.12), 0 4px 10px -2px rgba(15, 23, 42, 0.04);
  gap: 14px;
  max-height: calc(100dvh - 32px);
  overflow-y: auto;
}

.ngis-dialog-header--student {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.ngis-dialog-title--student {
  font-size: 17px;
  font-weight: 500;
  color: #29352E;
  margin: 0;
  line-height: 1.35;
  letter-spacing: -0.01em;
}

.ngis-dialog-body--student {
  display: flex;
  flex-direction: column;
  gap: 0;
}

.ngis-dialog-desc--student {
  font-size: 13.5px;
  font-weight: 400;
  color: #64746A;
  line-height: 1.5;
  margin: 0;
}

.ngis-dialog-footer--student {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 10px;
  padding-top: 4px;
}

.ngis-dialog-cancel-btn--student {
  height: 38px;
  padding: 0 16px;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 500;
  background-color: #ffffff;
  border: 1px solid #E1E9E3;
  color: #29352E;
  cursor: pointer;
  transition: background-color 0.15s ease, border-color 0.15s ease, color 0.15s ease;
}

.ngis-dialog-cancel-btn--student:hover {
  background-color: #F7F9F7;
  border-color: #CBD5E1;
  color: #1E2922;
}

.ngis-dialog-confirm-btn--student {
  height: 38px;
  padding: 0 18px;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition: background-color 0.15s ease, border-color 0.15s ease;
}

.ngis-dialog-confirm-btn--student.ngis-btn-danger {
  background-color: #DC2626;
  border: 1px solid #DC2626;
  color: #ffffff;
}

.ngis-dialog-confirm-btn--student.ngis-btn-danger:hover {
  background-color: #B91C1C;
  border-color: #B91C1C;
}

.ngis-dialog-confirm-btn--student.ngis-btn-primary {
  background-color: #0F5132;
  border: 1px solid #0F5132;
  color: #ffffff;
}

.ngis-dialog-confirm-btn--student.ngis-btn-primary:hover {
  background-color: #0A3D25;
  border-color: #0A3D25;
}

/* Responsive Overrides for Student Portal Confirmation Dialog */
@media (max-width: 640px) {
  .ngis-dialog-backdrop.ngis-dialog-backdrop--student {
    align-items: center !important;
    justify-content: center !important;
    padding: 16px !important;
  }

  .ngis-dialog-card.ngis-dialog-card--student {
    width: calc(100% - 32px) !important;
    max-width: 440px !important;
    border-radius: 14px !important;
    border-bottom: 1px solid #E1E9E3 !important;
    padding: 18px 18px max(18px, env(safe-area-inset-bottom, 18px)) 18px !important;
    transform: scale(0.97) translateY(0) !important;
    max-height: calc(100dvh - 32px) !important;
    overflow-y: auto !important;
  }

  .ngis-dialog-backdrop.ngis-dialog-backdrop--student.is-visible .ngis-dialog-card--student {
    transform: scale(1) translateY(0) !important;
    opacity: 1 !important;
  }

  .ngis-dialog-backdrop.ngis-dialog-backdrop--student.is-exiting .ngis-dialog-card--student {
    transform: scale(0.97) translateY(0) !important;
    opacity: 0 !important;
  }

  .ngis-dialog-footer.ngis-dialog-footer--student {
    flex-direction: column-reverse !important;
    gap: 8px !important;
    width: 100% !important;
  }

  .ngis-dialog-cancel-btn--student,
  .ngis-dialog-confirm-btn--student {
    width: 100% !important;
    height: 42px !important;
    border-radius: 8px !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
  }
}

/* Dark Theme Support for Student Portal Dialog */
[data-theme="dark"] .ngis-dialog-card--student {
  background-color: #0f172a;
  border-color: #1e293b !important;
  box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.5);
}

[data-theme="dark"] .ngis-dialog-title--student {
  color: #f8fafc;
}

[data-theme="dark"] .ngis-dialog-desc--student {
  color: #94a3b8;
}

[data-theme="dark"] .ngis-dialog-cancel-btn--student {
  background-color: #1e293b;
  border-color: #334155;
  color: #e2e8f0;
}

[data-theme="dark"] .ngis-dialog-cancel-btn--student:hover {
  background-color: #334155;
  border-color: #475569;
  color: #ffffff;
}

'''

if target in css:
    new_css = css.replace(target, student_dialog_css + '\n' + target, 1)
    with open(r'assets/css/interactions.css', 'w', encoding='utf-8') as f:
        f.write(new_css)
    print("SUCCESS: Injected student dialog css into interactions.css")
else:
    print("Target not found in interactions.css")
