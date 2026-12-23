/* ============================================================================
   Teacher Roster — mobile card list (thin adapter over the canonical table).
   The table remains the single source of data/state; at <= 1023px the same
   filtered rows are projected into the list beneath it. Nothing is duplicated
   per-page and the two views can never disagree (AGENTS.md compact table rules).
   ============================================================================ */
(function () {
  "use strict";

  const WRAPPER_ID = "rosterMobileList";

  function signature(items) {
    return items.map(function (s) {
      return String(s.id) + ":" + (s.gpa == null ? "n" : s.gpa) + ":" + (s.status || "") + ":" + (s.name || "");
    }).join("|");
  }

  function render() {
    const list = document.getElementById(WRAPPER_ID);
    if (!list) return;
    const rows = list.__ngisRows || [];
    if (rows.length === 0) {
      if (list.innerHTML !== "") list.innerHTML = "";
      return;
    }
    const signatureText = signature(rows);
    if (signatureText === list.__ngisSignature) return;
    list.__ngisSignature = signatureText;
    list.innerHTML = rows.map(function (s) {
      return window.NGIS_ROSTER_CARDS.rosterCardHtml(s, {
        email: s.email || "",
        classesHtml: s.__rosterClassesHtml || ""
      });
    }).join("");
    if (list.__ngisAfterRender) list.__ngisAfterRender();
  }

  /* Rows must carry __rosterClassesHtml (the NGISStudentClasses markup) before
     commit() so the card shows the same class data as the desktop table. */
  window.NGIS_ROSTER_MOBILE = {
    render: render,
    commit: function (items, classesHtmlFn) {
      const list = document.getElementById(WRAPPER_ID);
      if (!list) return;
      const classes = classesHtmlFn || null;
      list.__ngisRows = items.map(function (s) {
        const clone = Object.assign({}, s);
        clone.__rosterClassesHtml = classes ? classes(s) : "";
        return clone;
      });
      list.__ngisSignature = "";
      render();
    }
  };

  document.addEventListener("ngis:page-destroy", function () {
    const list = document.getElementById(WRAPPER_ID);
    if (list) { list.__ngisRows = []; list.innerHTML = ""; }
  });
})();