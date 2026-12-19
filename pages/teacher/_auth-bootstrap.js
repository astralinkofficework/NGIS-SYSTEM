/**
 * Teacher Portal — Auth Bootstrap
 */
(function () {
  "use strict";

  function applyLocalTeacher(user) {
    const u = user || { firstName: "Dr. Sarah", lastName: "Jenkins", email: "sarah.jenkins@ngis.edu.kh" };
    window.NGIS_CURRENT_USER = window.NGIS_CURRENT_USER || u;
    document.querySelectorAll("[data-user='name']").forEach(el => {
      el.textContent = `${u.firstName || ""} ${u.lastName || ""}`.trim();
    });
    document.querySelectorAll("[data-user='email']").forEach(el => {
      el.textContent = u.email || "";
    });
  }

  document.addEventListener("DOMContentLoaded", async function () {
    let isDemoMode = false;
    try {
      isDemoMode = localStorage.getItem("ngis_demo_mode") === "1" ||
        (document.body && document.body.getAttribute("data-demo-mode") === "true");
    } catch (_) {}

    if (isDemoMode) {
      applyLocalTeacher(window.NGISAuth && NGISAuth.getUser());
      return;
    }

    try {
      const res = await NGISAuth.api("/api/teacher/me");
      const data = res.data;

      window.NGIS_CURRENT_TEACHER = data.teacher;
      window.NGIS_CURRENT_USER = data.user;

      if (data.user) {
        applyLocalTeacher(data.user);
      }

      console.log("[NGIS] Teacher portal hydrated", data.user?.firstName);
    } catch (err) {
      console.warn("[NGIS Demo] Using local demo session for teacher hydration:", err.message);
      applyLocalTeacher(window.NGISAuth && NGISAuth.getUser());
    }
  });
})();
