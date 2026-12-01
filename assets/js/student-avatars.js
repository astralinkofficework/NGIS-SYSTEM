/**
 * ============================================================================
 * NGIS ERP — Shared Student Avatar Map (canonical, reusable)
 * ----------------------------------------------------------------------------
 * Single source of truth for student profile portraits + initials fallbacks,
 * extracted from teacher-roster.html so every portal surface (reports table,
 * roster, notebooks, incident reports, …) renders the SAME round student
 * picture for the same student.
 *
 * Usage:
 *   <script src="<root>/assets/js/student-avatars.js"></script>
 *   NGIS_STUDENT_AVATARS.html('2026-STD-0142', 'Nrinphouneta Hok')      // 36px
 *   NGIS_STUDENT_AVATARS.html(id, name, { size: 40, classes: '...' })
 *
 * Rendering rules (AGENTS.md): round (fully rounded) profile picture; students
 * without a portrait fall back to a round initials avatar on the NGIS soft
 * green surface; broken portrait URLs gracefully degrade to initials via
 * onerror. Never show student IDs as text where a photo is required.
 * ============================================================================
 */
(function (window) {
  "use strict";

  var META = {
    "2026-STD-0142": { avatarUrl: "/assets/images/students/2026-STD-0142.svg", initials: "NH" },
    "2026-STD-0144": { avatarUrl: "/assets/images/students/2026-STD-0144.svg", initials: "SC" },
    "2026-STD-0145": { avatarUrl: "/assets/images/students/2026-STD-0145.svg", initials: "VH" },
    "2026-STD-0148": { avatarUrl: "/assets/images/students/2026-STD-0148.svg", initials: "KR" },
    "2026-STD-0151": { avatarUrl: "/assets/images/students/2026-STD-0151.svg", initials: "SV" },
    "2026-STD-0155": { avatarUrl: "/assets/images/students/2026-STD-0155.svg", initials: "HP" },
    "2026-STD-0160": { avatarUrl: "/assets/images/students/2026-STD-0160.svg", initials: "EJ" },
    "2026-STD-0162": { avatarUrl: "/assets/images/students/2026-STD-0162.svg", initials: "KJ" },
    "2026-STD-0168": { avatarUrl: "/assets/images/students/2026-STD-0168.svg", initials: "LC" },
    "2026-STD-0171": { avatarUrl: "/assets/images/students/2026-STD-0171.svg", initials: "VM" },
    "2026-STD-0174": { avatarUrl: "/assets/images/students/2026-STD-0174.svg", initials: "DP" },
    "2026-STD-0177": { avatarUrl: "/assets/images/students/2026-STD-0177.svg", initials: "BS" },
    "2026-STD-0182": { avatarUrl: "/assets/images/students/2026-STD-0182.svg", initials: "KS" },
    "2026-STD-0185": { avatarUrl: "/assets/images/students/2026-STD-0185.svg", initials: "NP" },
    "2026-STD-0189": { avatarUrl: "/assets/images/students/2026-STD-0189.svg", initials: "RK" },
    "2026-STD-0193": { avatarUrl: "/assets/images/students/2026-STD-0193.svg", initials: "TB" },
    "2026-STD-0199": { avatarUrl: "/assets/images/students/2026-STD-0199.svg", initials: "SO" }
  };

  function initialsFor(id, name) {
    if (META[id] && META[id].initials) return META[id].initials;
    var parts = String(name || "").trim().split(/\s+/).filter(Boolean);
    if (!parts.length) return "S";
    if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
    return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
  }

  /**
   * Round student profile picture (or initials fallback) as HTML.
   * @param {string} studentId
   * @param {string} name
   * @param {object} [opts] { size: 36, classes: '' }
   */
  function html(studentId, name, opts) {
    opts = opts || {};
    var size = opts.size || 36;
    var meta = META[studentId] || {};
    var round = "rounded-full object-cover";
    var wrapper =
      '<div class="inline-flex items-center justify-center overflow-hidden rounded-full border border-[#E1E9E3] bg-[#E8F3ED] text-[#176B45] font-medium shrink-0 ' +
      (opts.classes || "") + '" style="width:' + size + "px;height:" + size + 'px" aria-hidden="true">';
    var fallback =
      '<span style="font-size:' + Math.max(10, Math.round(size * 0.32)) + 'px">' +
      initialsFor(studentId, name) + "</span></div>";

    if (meta.avatarUrl) {
      return (
        '<img class="' + round + ' shrink-0 ' + (opts.classes || "") +
        '" style="width:' + size + "px;height:" + size + 'px" src="' + meta.avatarUrl +
        '" alt="' + String(name || "").replace(/"/g, "&quot;") +
        '" onerror="this.outerHTML=' +
        JSON.stringify(wrapper + fallback).replace(/"/g, "&quot;") +
        '">'
      );
    }
    return wrapper + fallback;
  }

  window.NGIS_STUDENT_AVATARS = {
    META: META,
    initialsFor: initialsFor,
    html: html
  };
})(window);
