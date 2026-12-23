/* ============================================================================
   Teacher roster mobile student cards (shared renderer).
   One source of truth for the <= 1023px layout: the card reuses the canonical
   table row markup via data-ngis-mobile="roster-card" so duplication can never
   drift again (AGENTS.md — no per-page card forks).
   ============================================================================ */
(function () {
  "use strict";

  function initials(name) {
    if (!name) return "ST";
    const parts = String(name).trim().split(/\s+/);
    if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
    return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
  }

  function escapeHtml(value) {
    return String(value == null ? "" : value)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }

  function fmtGpa(value) {
    if (value === null || value === undefined || value === "" || !Number.isFinite(Number(value))) return "—";
    return Number(value).toFixed(2);
  }

  function statusLabel(status) {
    return status === "on-leave" || status === "leave" ? "On Leave" : "Active";
  }

  /**
   * Renders one roster student card. Node names are never included: the quick
   * view is driven by the opaque internal id, never by a school-facing Student ID.
   */
  function rosterCardHtml(student, opts) {
    const o = opts || {};
    const name = student.name || "Enrolled Student";
    const classes = typeof o.classesHtml === "function" ? o.classesHtml(student) : "";
    const initialsText = escapeHtml(initials(name));
    const email = o.email ? escapeHtml(o.email) : "";
    const active = student.status !== "on-leave" && student.status !== "leave";
    const tone = (student.avatarTone === "dark") ? "is-dark" : (student.avatarTone === "green" ? "is-brand" : "");
    const statusClass = active ? "status-success" : "status-pending";
    const gpa = fmtGpa(student.gpa);
    const id = escapeHtml(String(student.id));
    const gpaLabel = gpa === "—" ? "— / 4.00" : gpa + " / 4.00";

    return `
      <li class="roster-mobile-card" data-ngis-mobile="roster-card" data-student-id="${id}">
        <div class="roster-mobile-card__top">
          <div class="roster-mobile-card__identity">
            <span class="ngis-id-avatar ${tone}" aria-hidden="true">${initialsText}</span>
            <span class="roster-mobile-card__who">
              <span class="roster-mobile-card__name" data-ngis-mobile-label="Student">${escapeHtml(name)}</span>
              ${email ? `<span class="roster-mobile-card__email">${email}</span>` : ""}
            </span>
          </div>
          <span class="status-badge ${statusClass}" role="status">${statusLabel(student.status)}</span>
        </div>
        <div class="roster-mobile-card__meta">
          <span class="roster-mobile-card__classes" data-ngis-mobile-label="Class">${classes}</span>
          <span class="roster-mobile-card__gpa">
            <span class="roster-mobile-card__gpa-label">GPA</span>
            <span class="roster-mobile-card__gpa-value" data-ngis-mobile-label="GPA">${gpa}</span>
          </span>
        </div>
        <div class="roster-mobile-card__actions">
          <button type="button" class="btn btn-secondary roster-mobile-card__btn" data-ngis-mobile-action="profile">
            <span data-ngis-icon="view" data-icon-size="16" aria-hidden="true"></span>
            <span>View Profile</span>
          </button>
        </div>
      </li>`;
  }

  window.NGIS_ROSTER_CARDS = {
    initials: initials,
    escapeHtml: escapeHtml,
    fmtGpa: fmtGpa,
    statusLabel: statusLabel,
    rosterCardHtml: rosterCardHtml
  };
})();