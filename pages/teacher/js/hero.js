/* ══════════════════════════════════════
   HERO BANNER — Teacher Dashboard
   Builds and injects the hero section,
   wires up the profile dropdown.
   ══════════════════════════════════════ */

(function () {
  /* Shared Bootstrap-icon engine loader (idempotent) — hydrates the
     data-ngis-icon slots above with official Bootstrap Icons SVGs. */
  try {
    if (!window.__NGIS_ICON_ENGINE__) {
      window.__NGIS_ICON_ENGINE__ = true;
      if (!(window.NGIS && window.NGIS.icon) && !document.querySelector('script[src*="action-icons.js"]')) {
        var _root = (window.location.pathname || '').indexOf('/pages/') !== -1 ? '../../' : '';
        if (!document.querySelector('link[href*="action-icons.css"]')) {
          var _l = document.createElement('link');
          _l.rel = 'stylesheet';
          _l.href = _root + 'assets/css/action-icons.css?v=1.13.2';
          document.head.appendChild(_l);
        }
        var _s = document.createElement('script');
        _s.src = _root + 'assets/js/action-icons.js?v=1.13.2';
        _s.defer = true;
        document.head.appendChild(_s);
      }
    }
  } catch (e) { /* icons fall back to ligature glyphs */ }


  /* ── Teacher data ── */
  var TEACHER = {
    name:      'Dr. Sarah Jenkins',
    id:        'TCH-2026-088',
    dept:      'Mathematics & Science Department',
    classes:   'Grade 11-A, 10-C, 12-B',
    email:     'sarah.jenkins@ngis.edu.kh',
    room:      'Room 302 · Academic Wing B',
    joined:    'Aug 2019',
    roleTitle: 'Senior Faculty · Mathematics Lead',
    avatar:    'https://images.pexels.com/photos/3769021/pexels-photo-3769021.jpeg?auto=compress&cs=tinysrgb&w=160',
    avatarSm:  'https://images.pexels.com/photos/3769021/pexels-photo-3769021.jpeg?auto=compress&cs=tinysrgb&w=80',
  };

  /* ── Live date ── */
  var DAYS   = ['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'];
  var MONTHS = ['January','February','March','April','May','June',
                'July','August','September','October','November','December'];
  var now    = new Date();
  var dateStr = DAYS[now.getDay()] + ', ' + MONTHS[now.getMonth()] + ' ' + now.getDate() + ', ' + now.getFullYear();

  var C = window.HERO_CONFIG || {};

  var heroTitle = C.title || 'Welcome to your dashboard';
  var heroGreeting = C.greeting || C.subtitle || 'Hello, Dr. Sarah! Ready to inspire your students today?';
  var heroDate = C.date || dateStr;

  /* ── Build HTML ── */
  var html =
    '<div class="hero">' +

      '<!-- ── Tier 1: Main Header Bar ── -->' +
      '<div class="hero-topbar">' +

        '<!-- Left: Brand Logo Image -->' +
        '<a href="teacher.html" class="htb-brand-wrap" aria-label="New Gateway International School">' +
          '<img class="htb-brand-logo-img" src="../student/LOGO NGIS (2).png" alt="New Gateway International School" onerror="this.onerror=null;this.src=\'../../assets/images/logo.png\'">' +
        '</a>' +

        '<!-- Center: Global Search Capsule -->' +
        '<div class="htb-search-wrap" role="search">' +
          '<span class="mi htb-search-icon" data-ngis-icon="search" aria-hidden="true">search</span>' +
          '<input type="search" class="htb-search-input" id="htbSearchInput" placeholder="Search classes, students, tasks, curricula…" aria-label="Search classes, students, tasks, curricula">' +
          '<kbd class="htb-search-kbd">⌘ K</kbd>' +
        '</div>' +

        '<!-- Right: Controls & User Profile -->' +
        '<div class="htb-right-controls">' +
          '<a href="teacher-calendar.html" class="htb-ctrl-btn" id="htbCalBtn" title="Timetable & Calendar" aria-label="Calendar">' +
            '<span class="mi" data-ngis-icon="calendar_today" aria-hidden="true">calendar_today</span>' +
          '</a>' +
          '<a href="teacher-notifications.html" id="htbNotifBtn" class="htb-ctrl-btn" title="Notifications" aria-label="Notifications">' +
            '<span class="mi" data-ngis-icon="notifications" aria-hidden="true">notifications</span>' +
            '<span class="htb-ctrl-badge">3</span>' +
          '</a>' +
          '<a href="../shared/announcements.html?portal=teacher" class="htb-ctrl-btn" id="htbMsgBtn" title="Announcements & Communications" aria-label="Communications">' +
            '<span class="mi" data-ngis-icon="mail" aria-hidden="true">mail</span>' +
            '<span class="htb-ctrl-badge" style="background:#DC3545">8</span>' +
          '</a>' +

          '<div class="htb-ctrl-divider" aria-hidden="true"></div>' +

          '<div class="htb-profile-chip" id="htbProfile" role="button" tabindex="0" aria-label="Account menu" aria-haspopup="dialog" aria-expanded="false" aria-controls="htbDropdown">' +
            '<div class="htb-chip-avatar-wrap">' +
              '<img class="htb-chip-avatar" src="' + TEACHER.avatarSm + '" alt="' + TEACHER.name + '">' +
              '<span class="htb-online-pip" title="Active"></span>' +
            '</div>' +
            '<div class="htb-chip-text">' +
              '<div class="htb-chip-name-row">' +
                '<span class="htb-chip-name">' + TEACHER.name + '</span>' +
              '</div>' +
              '<span class="htb-chip-meta">Senior Faculty</span>' +
            '</div>' +
          '</div>' +

          '<button type="button" class="htb-hamburger hamburger-btn mobile-hamburger-btn" id="htbHamburger" data-action="toggle-sidebar" aria-label="Open menu" aria-expanded="false" title="Open navigation">' +
            '<span class="mi" data-ngis-icon="menu" aria-hidden="true">menu</span>' +
          '</button>' +
        '</div>' +

      '</div>' +

      '<div class="htb-dd-backdrop" id="htbBackdrop"></div>' +

    '</div>';

  /* ── Inject into placeholder ── */
  var placeholder = document.getElementById('heroBanner');
  if (placeholder) placeholder.outerHTML = html;

  /* ── Profile dropdown HTML ── */
  var ddHtml =
    '<div class="htb-dropdown" id="htbDropdown" role="dialog" aria-label="Account menu" aria-modal="false" aria-hidden="true" tabindex="-1">' +
      '<div class="htb-dd-header">' +
        '<img class="htb-dd-avatar" src="' + TEACHER.avatar + '" alt="' + TEACHER.name + '">' +
        '<div>' +
          '<div class="htb-dd-name">' + TEACHER.name + '</div>' +
          '<div class="htb-dd-id">Faculty ID: ' + TEACHER.id + '</div>' +
        '</div>' +
      '</div>' +
      '<div class="htb-dd-divider"></div>' +
      '<div class="htb-dd-info">' +
        '<div class="htb-dd-row"><span class="mi" data-ngis-icon="school" aria-hidden="true">school</span><span>' + TEACHER.dept + '</span></div>' +
        '<div class="htb-dd-row"><span class="mi" data-ngis-icon="class" aria-hidden="true">class</span><span>' + TEACHER.classes + '</span></div>' +
        '<div class="htb-dd-row"><span class="mi" data-ngis-icon="email" aria-hidden="true">email</span><span>' + TEACHER.email + '</span></div>' +
        '<div class="htb-dd-row"><span class="mi" data-ngis-icon="location_on" aria-hidden="true">location_on</span><span>' + TEACHER.room + '</span></div>' +
        '<div class="htb-dd-row"><span class="mi" data-ngis-icon="calendar_today" aria-hidden="true">calendar_today</span><span>Joined: ' + TEACHER.joined + '</span></div>' +
        '<div class="htb-dd-row"><span class="mi" data-ngis-icon="star" aria-hidden="true">star</span><span>' + TEACHER.roleTitle + '</span></div>' +
      '</div>' +
      '<div class="htb-dd-divider"></div>' +
      '<div class="htb-dd-actions">' +
        '<a href="teacher-profile.html" class="htb-dd-btn"><span class="mi" data-ngis-icon="manage_accounts" aria-hidden="true">manage_accounts</span>My Profile</a>' +
        '<a href="../../index.html" class="htb-dd-btn htb-dd-btn-danger"><span class="mi" data-ngis-icon="logout" aria-hidden="true">logout</span>Sign Out</a>' +
      '</div>' +
    '</div>';

  var ddEl = document.createElement('div');
  ddEl.innerHTML = ddHtml;
  var dropdown = ddEl.firstChild;
  document.body.appendChild(dropdown);

  /* ── Profile dropdown logic ── */
  function positionDropdown() {
    var profile = document.getElementById('htbProfile');
    if (!profile) return;
    var rect = profile.getBoundingClientRect();
    var pad = 12;
    var gap = window.innerWidth <= 600 ? 8 : 10;
    var naturalHeight = Math.min(dropdown.scrollHeight || 360, Math.max(0, window.innerHeight - pad * 2));
    var spaceBelow = window.innerHeight - rect.bottom - gap - pad;
    var spaceAbove = rect.top - gap - pad;
    var placeAbove = spaceBelow < Math.min(naturalHeight, 200) && spaceAbove > spaceBelow;
    var availableHeight = Math.max(0, Math.min(naturalHeight, placeAbove ? spaceAbove : spaceBelow));
    var top = placeAbove
      ? Math.max(pad, rect.top - gap - availableHeight)
      : Math.max(pad, Math.min(window.innerHeight - availableHeight - pad, rect.bottom + gap));
    dropdown.style.right = Math.max(pad, window.innerWidth - rect.right) + 'px';
    dropdown.style.left = 'auto';
    dropdown.style.top = Math.round(top) + 'px';
    dropdown.style.maxHeight = Math.round(availableHeight) + 'px';
    dropdown.style.overflowY = 'auto';
    dropdown.style.overscrollBehavior = 'contain';
  }

  function profileFocusables() {
    return Array.prototype.filter.call(dropdown.querySelectorAll('a[href], button:not([disabled]), input:not([disabled]):not([type="hidden"]), [tabindex]:not([tabindex="-1"])'), function (el) {
      if (el.closest('[hidden], [aria-hidden="true"]')) return false;
      var style = window.getComputedStyle(el);
      return style.display !== 'none' && style.visibility !== 'hidden' && el.getClientRects().length > 0;
    });
  }

  function syncProfileScrollLock() {
    if (!window.NGIS_SCROLL_LOCK) return;
    if (dropdown.classList.contains('open') && window.innerWidth <= 600) {
      window.NGIS_SCROLL_LOCK.acquire('teacher-hero-profile');
    } else {
      window.NGIS_SCROLL_LOCK.release('teacher-hero-profile');
    }
  }

  function openDD() {
    positionDropdown();
    dropdown.classList.add('open');
    dropdown.setAttribute('aria-hidden', 'false');
    dropdown.setAttribute('aria-modal', window.innerWidth <= 600 ? 'true' : 'false');
    var profileTrigger = document.getElementById('htbProfile');
    if (profileTrigger) profileTrigger.setAttribute('aria-expanded', 'true');
    var bd = document.getElementById('htbBackdrop');
    if (bd) bd.classList.add('open');
    syncProfileScrollLock();
    if (window.innerWidth <= 600) {
      var firstAction = profileFocusables()[0];
      if (firstAction) {
        try { firstAction.focus({ preventScroll: true }); } catch (e) { firstAction.focus(); }
      } else {
        try { dropdown.focus({ preventScroll: true }); } catch (e) { dropdown.focus(); }
      }
    }
  }

  function closeDD() {
    dropdown.classList.remove('open');
    dropdown.setAttribute('aria-hidden', 'true');
    dropdown.setAttribute('aria-modal', 'false');
    var profileTrigger = document.getElementById('htbProfile');
    if (profileTrigger) profileTrigger.setAttribute('aria-expanded', 'false');
    var bd = document.getElementById('htbBackdrop');
    if (bd) bd.classList.remove('open');
    syncProfileScrollLock();
  }

  document.addEventListener('DOMContentLoaded', function () {
    var profile = document.getElementById('htbProfile');
    var bd = document.getElementById('htbBackdrop');
    if (profile) {
      profile.addEventListener('click', function (e) {
        e.stopPropagation();
        if (dropdown.classList.contains('open')) closeDD();
        else openDD();
      });
      profile.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          if (dropdown.classList.contains('open')) {
            closeDD();
          } else {
            openDD();
            if (window.innerWidth > 600) {
              var firstAction = profileFocusables()[0];
              if (firstAction) firstAction.focus();
            }
          }
        }
      });
    }

    if (bd) bd.addEventListener('click', closeDD);

    document.addEventListener('click', function (e) {
      if (dropdown.classList.contains('open') && !dropdown.contains(e.target) && e.target !== profile) {
        closeDD();
      }
    });

    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && dropdown.classList.contains('open')) {
        var hadProfileFocus = Boolean(profile && (profile === document.activeElement || dropdown.contains(document.activeElement)));
        e.preventDefault();
        e.stopPropagation();
        closeDD();
        if (hadProfileFocus && profile) profile.focus();
        return;
      }
      if (e.key === 'Tab' && dropdown.classList.contains('open') && window.innerWidth <= 600) {
        var focusables = profileFocusables();
        if (!focusables.length) {
          e.preventDefault();
          dropdown.focus();
        } else {
          var first = focusables[0];
          var last = focusables[focusables.length - 1];
          if (!dropdown.contains(document.activeElement)) {
            e.preventDefault();
            (e.shiftKey ? last : first).focus();
          } else if (e.shiftKey && document.activeElement === first) {
            e.preventDefault();
            last.focus();
          } else if (!e.shiftKey && document.activeElement === last) {
            e.preventDefault();
            first.focus();
          }
        }
        return;
      }
    });

    window.addEventListener('resize', function () {
      if (!dropdown.classList.contains('open')) return;
      var wasModal = dropdown.getAttribute('aria-modal') === 'true';
      positionDropdown();
      dropdown.setAttribute('aria-modal', window.innerWidth <= 600 ? 'true' : 'false');
      syncProfileScrollLock();
      if (!wasModal && window.innerWidth <= 600 && !dropdown.contains(document.activeElement)) {
        var firstAction = profileFocusables()[0];
        if (firstAction) firstAction.focus();
      }
    });
    window.addEventListener('scroll', function () {
      if (dropdown.classList.contains('open')) positionDropdown();
    }, true);

    // Global Search focus shortcut ⌘K / Ctrl+K
    var searchInput = document.getElementById('htbSearchInput');
    window.addEventListener('keydown', function (e) {
      if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
        e.preventDefault();
        if (searchInput) {
          searchInput.focus();
          searchInput.select();
        }
      }
    });
  });

})();

