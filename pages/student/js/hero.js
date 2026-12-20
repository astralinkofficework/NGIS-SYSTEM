/* ══════════════════════════════════════
   HERO BANNER — Student Dashboard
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


  /* ── Student data ── */
  var STUDENT = {
    name:      'Nrinphouneta Hok',
    id:        '2026-STD-0142',
    grade:     'Grade 10',
    stream:    'Grade 10 — Science Stream',
    class:     'Class 10A',
    email:     'nrinphouneta@ngis.edu.kh',
    enrolled:  'Sep 2024',
    gpa:       '3.87 / 4.00',
    avatar:    'https://images.pexels.com/photos/3785079/pexels-photo-3785079.jpeg?auto=compress&cs=tinysrgb&w=160',
    avatarSm:  'https://images.pexels.com/photos/3785079/pexels-photo-3785079.jpeg?auto=compress&cs=tinysrgb&w=80',
  };

  try {
    var _storedUser = localStorage.getItem('ngis_user');
    if (_storedUser) {
      var _parsed = JSON.parse(_storedUser);
      if (_parsed && _parsed.avatar) {
        STUDENT.avatar = _parsed.avatar;
        STUDENT.avatarSm = _parsed.avatar;
      }
    }
  } catch (e) {}

  var notifLink     = 'student-notifications.html';

  /* ── Live date ── */
  var DAYS   = ['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'];
  var MONTHS = ['January','February','March','April','May','June',
                'July','August','September','October','November','December'];
  var now    = new Date();
  var dateStr = DAYS[now.getDay()] + ', ' + MONTHS[now.getMonth()] + ' ' + now.getDate() + ', ' + now.getFullYear();
  var firstName = STUDENT.name.split(' ')[0];

  /* ── Page title & subtitle resolution ── */
  var C = window.HERO_CONFIG || {};

  var pageTitles = {
    'student.html': {
      title: 'Welcome to your dashboard',
      greeting: 'Hello, ' + firstName + '! Ready to learn today?'
    },
    'student-notebook.html': {
      title: 'Student Notebook',
      greeting: 'Your personal space to create, organize, and manage your academic work.'
    },
    'student-grades.html': {
      title: 'Academic Performance & Report Cards',
      greeting: ''
    },
    'student-assignments.html': {
      title: 'Assignments & Coursework',
      greeting: 'Track upcoming homework, submitted problem sets, lab reports, and teacher reviews'
    },
    'student-exams.html': {
      title: 'Examinations & Assessments',
      greeting: 'Official exam schedule, hall allocations, seat assignments, and results'
    },
    'student-timetable.html': {
      title: 'Weekly Class Timetable',
      greeting: 'Academic schedule, course periods, classroom locations, and instructors'
    },
    'student-calendar.html': {
      title: 'Academic & Campus Calendar',
      greeting: 'Scheduled school events, examination windows, campus activities, and holidays'
    },
    'student-announcements.html': {
      title: 'Official Announcements & Circulars',
      greeting: 'School notifications, campus news, academic bulletins, and alerts'
    },
    'student-services.html': {
      title: 'Student Services Hub',
      greeting: 'Official document requests, student support, counseling, and campus facilities'
    },
    'student-notifications.html': {
      title: 'Notifications & Communications',
      greeting: 'Campus alerts, instructor communications, and activity notifications'
    },
    'student-profile.html': {
      title: 'Student Profile & Academic Standing',
      greeting: 'Personal information, enrollment credentials, program stream, and records'
    },
    'student-lost-found.html': {
      title: 'Campus Lost & Found Hub',
      greeting: 'Report lost personal items, browse discovered campus articles, and claim belongings'
    }
  };

  var currFile = (window.location.pathname.split('/').pop() || 'student.html').toLowerCase();
  var dashboardHeader = document.body.dataset.ngisNavbar === 'page';
  var headerAvatar = dashboardHeader ? '../../assets/images/dashboard-student-portrait.jpg' : STUDENT.avatarSm;
  var defaultInfo = pageTitles[currFile] || {
    title: C.title || 'Student Portal',
    greeting: C.greeting || C.subtitle || ('Hello, ' + firstName + '! Ready to learn today?')
  };

  var heroTitle = C.title || defaultInfo.title;
  var heroDate = C.date || dateStr;

  /* ── Safeguard: Forbidden hero pages ── */
  var NO_HERO_BODY_PAGES = ['student-assignments.html', 'student-timetable.html', 'lessons.html', 'student-calendar.html', 'student-profile.html', 'student-notifications.html'];
  if (!C.showHeroStrip && (C.showHeroBody === false || NO_HERO_BODY_PAGES.indexOf(currFile) !== -1)) {
    var ph = document.getElementById('heroBanner');
    if (ph) ph.remove();
    return;
  }

  /* ── Build HTML ── */
  var shouldShowHeroBody = C.showHeroBody !== false;
  var html =
    '<div id="heroBanner" class="hero hero-main' + (shouldShowHeroBody ? '' : ' hero-subpage-strip') + (dashboardHeader ? ' student-dashboard-hero' : '') + '">' +

      '<!-- ── Tier 1: Main Header Bar ── -->' +
      '<div class="hero-topbar">' +

        '<!-- Left: Brand Logo Image -->' +
        '<a href="student.html" class="htb-brand-wrap" aria-label="New Gateway International School">' +
          '<img class="htb-brand-logo-img" src="LOGO NGIS (2).png" alt="New Gateway International School" onerror="this.onerror=null;this.src=\'../../assets/images/logo.png\'">' +
        '</a>' +

        '<!-- Center: Global Search Capsule -->' +
        '<div class="htb-search-wrap" role="search">' +
          '<span class="mi htb-search-icon" data-ngis-icon="search" aria-hidden="true">search</span>' +
          '<input type="search" class="htb-search-input" id="htbSearchInput" placeholder="Search courses, syllabi, tutors, grades…" aria-label="Search courses, syllabi, tutors, grades">' +
          '<kbd class="htb-search-kbd">⌘ K</kbd>' +
        '</div>' +

        '<!-- Right: Controls & User Profile -->' +
        '<div class="htb-right-controls">' +
          '<a href="student-calendar.html" class="htb-ctrl-btn" id="htbCalBtn" title="Calendar" aria-label="Calendar">' +
            '<span class="mi" data-ngis-icon="calendar">calendar_today</span>' +
          '</a>' +

          '<button type="button" id="htbNotifBtn" class="htb-ctrl-btn" title="Notifications" aria-label="Notifications">' +
            '<span class="mi" data-ngis-icon="notifications">notifications</span>' +
            '<span class="htb-ctrl-badge">3</span>' +
          '</button>' +

          '<button type="button" id="htbMailBtn" class="htb-ctrl-btn" title="Messages" aria-label="Messages">' +
            '<span class="mi" data-ngis-icon="mail">mail</span>' +
            '<span class="htb-ctrl-badge">11</span>' +
          '</button>' +

          '<div class="htb-ctrl-divider" aria-hidden="true"></div>' +

          '<div class="htb-profile-chip" id="htbProfile" role="button" tabindex="0" aria-label="Account menu" aria-haspopup="dialog" aria-expanded="false" aria-controls="htbDropdown">' +
            '<div class="htb-chip-avatar-wrap">' +
              '<img class="htb-chip-avatar" src="' + (STUDENT.avatarSm || '../../assets/images/dashboard-student-portrait.jpg') + '" alt="' + STUDENT.name + '">' +
              '<span class="htb-chip-pip" aria-label="Online"></span>' +
            '</div>' +
            '<div class="htb-chip-text">' +
              '<div class="htb-chip-name-row">' +
                '<span class="htb-chip-name">' + STUDENT.name + '</span>' +
              '</div>' +
              '<span class="htb-chip-meta">Grade 10</span>' +
            '</div>' +
          '</div>' +

          '<button type="button" class="htb-hamburger hamburger-btn mobile-hamburger-btn" id="htbHamburger" data-action="toggle-sidebar" aria-label="Open menu" aria-expanded="false" title="Open navigation" data-sidebar-bound="true">' +
            '<span class="mi" data-ngis-icon="menu" aria-hidden="true">menu</span>' +
          '</button>' +
        '</div>' +

      '</div>' +

      '<div class="htb-dd-backdrop" id="htbBackdrop"></div>' +

      (shouldShowHeroBody ?
      '<div class="hero-body">' +
        '<div class="hero-text">' +
          (currFile !== 'student.html' && C.isDashboard !== true && C.showBack !== false ?
            '<div class="ngis-mobile-back-wrap in-hero" data-ngis-mobile-back="hero">' +
              '<button type="button" class="ngis-mobile-back-btn" data-action="ngis-back" aria-label="Go back">' +
                '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><line x1="19" y1="12" x2="5" y2="12"/><polyline points="12 19 5 12 12 5"/></svg>' +
                '<span>Back</span>' +
              '</button>' +
            '</div>' : '') +
          '<div class="hero-date">' + heroDate + '</div>' +
          '<h1 class="hero-title">' + heroTitle + '</h1>' +
        '</div>' +
      '</div>' :
      '<div class="hero-strip" aria-hidden="true"></div>') +

    '</div>';

  /* ── Inject into placeholder ── */
  var placeholder = document.getElementById('heroBanner');
  if (placeholder) placeholder.outerHTML = html;

  /* ── Profile dropdown HTML ── */
  var ddHtml =
    '<div class="htb-dropdown" id="htbDropdown" role="dialog" aria-label="Account menu" aria-modal="false" aria-hidden="true" tabindex="-1">' +
      '<div class="htb-dd-header">' +
        '<img class="htb-dd-avatar" src="' + STUDENT.avatar + '" alt="' + STUDENT.name + '">' +
        '<div>' +
          '<div class="htb-dd-name">' + STUDENT.name + '</div>' +
          '<div class="htb-dd-id" data-ngis-student-classes="self">Main class not assigned</div>' +
        '</div>' +
      '</div>' +
      '<div class="htb-dd-divider"></div>' +
      '<div class="htb-dd-info">' +
        '<div class="htb-dd-row"><span class="mi" data-ngis-icon="email" aria-hidden="true">email</span><span>' + STUDENT.email + '</span></div>' +
        '<div class="htb-dd-row"><span class="mi" data-ngis-icon="calendar_today" aria-hidden="true">calendar_today</span><span>Enrolled: ' + STUDENT.enrolled + '</span></div>' +
        '<div class="htb-dd-row"><span class="mi" data-ngis-icon="emoji_events" aria-hidden="true">emoji_events</span><span>GPA: ' + STUDENT.gpa + '</span></div>' +
      '</div>' +
      '<div class="htb-dd-divider"></div>' +
      '<div class="htb-dd-actions">' +
        '<a href="student-profile.html" class="htb-dd-btn"><span class="mi" data-ngis-icon="manage_accounts" aria-hidden="true">manage_accounts</span>My Profile</a>' +
        '<a href="/" class="htb-dd-btn htb-dd-btn-danger"><span class="mi" data-ngis-icon="logout" aria-hidden="true">logout</span>Sign Out</a>' +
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
      window.NGIS_SCROLL_LOCK.acquire('student-hero-profile');
    } else {
      window.NGIS_SCROLL_LOCK.release('student-hero-profile');
    }
  }

  function closePanels() {
    if (notifPanel) notifPanel.classList.remove('open');
    var nb = document.getElementById('htbNotifBtn');
    if (nb) nb.classList.remove('active');
  }

  function openDD() {
    closePanels();
    positionDropdown();
    dropdown.classList.add('open');
    dropdown.setAttribute('aria-hidden', 'false');
    dropdown.setAttribute('aria-modal', window.innerWidth <= 600 ? 'true' : 'false');
    var profileTrigger = document.getElementById('htbProfile');
    if (profileTrigger) profileTrigger.setAttribute('aria-expanded', 'true');
    var arr = document.getElementById('htbParr');
    if (arr) arr.classList.add('open');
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
    var arr = document.getElementById('htbParr');
    if (arr) arr.classList.remove('open');
    var bd = document.getElementById('htbBackdrop');
    if (bd) bd.classList.remove('open');
    syncProfileScrollLock();
  }

  var profileTrigger = document.getElementById('htbProfile');
  if (profileTrigger) {
    profileTrigger.addEventListener('keydown', function (e) {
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

  document.addEventListener('click', function (e) {
    var profile = document.getElementById('htbProfile');
    if (profile && profile.contains(e.target)) {
      e.stopPropagation();
      dropdown.classList.contains('open') ? closeDD() : openDD();
      return;
    }
    var bd = document.getElementById('htbBackdrop');
    if ((bd && bd.contains(e.target)) || !dropdown.contains(e.target)) closeDD();
  });

  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && dropdown.classList.contains('open')) {
      var profileTrigger = document.getElementById('htbProfile');
      var hadProfileFocus = Boolean(profileTrigger && (profileTrigger === document.activeElement || dropdown.contains(document.activeElement)));
      e.preventDefault();
      e.stopPropagation();
      closeDD();
      closePanels();
      if (hadProfileFocus && profileTrigger) profileTrigger.focus();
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
    if ((e.metaKey || e.ctrlKey) && (e.key === 'k' || e.key === 'K')) {
      e.preventDefault();
      var sInp = document.getElementById('htbSearchInput');
      if (sInp) sInp.focus();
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
  window.addEventListener('scroll', function () { if (dropdown.classList.contains('open')) positionDropdown(); }, true);

  /* ── Hamburger ── */
  var hamburger = document.getElementById('htbHamburger');
  if (hamburger) {
    hamburger.addEventListener('click', function (e) {
      e.preventDefault();
      e.stopPropagation();
      e.stopImmediatePropagation();
      if (typeof window.toggleSidebar === 'function') {
        window.toggleSidebar();
        return;
      }
      var sidebar = document.getElementById('sidebar');
      var scrim   = document.getElementById('scrim');
      if (!sidebar) return;
      var isOpen = sidebar.classList.contains('open');
      if (isOpen) {
        sidebar.classList.remove('open');
        if (scrim) scrim.classList.remove('show');
        hamburger.setAttribute('aria-expanded', 'false');
      } else {
        sidebar.classList.add('open');
        if (scrim) scrim.classList.add('show');
        hamburger.setAttribute('aria-expanded', 'true');
      }
    });
  }

  /* ══════════════════════════════════════
     NOTIFICATION & MAIL DROPDOWNS
     ══════════════════════════════════════ */

  /* ── Notification dropdown ── */
  var notifData = [
    { icon: 'assignment', color: '#2563eb', bg: '#eff6ff', title: 'Physics Essay Draft posted',    meta: 'Mr. Sophea · 12m ago',   unread: true  },
    { icon: 'grade',      color: '#16a34a', bg: '#f0fdf4', title: 'Chemistry graded: 88%',          meta: 'Ms. Kiry · 2h ago',      unread: true  },
    { icon: 'campaign',   color: '#2455D6', bg: 'rgba(36,85,214,0.1)', title: 'Science Fair registration open', meta: 'School · Yesterday', unread: false }
  ];

  var notifItemsHtml = '';
  for (var n = 0; n < notifData.length; n++) {
    var nd = notifData[n];
    notifItemsHtml +=
      '<a href="' + notifLink + '" class="hpd-item">' +
        '<div class="hpd-notif-ico" style="background:' + nd.bg + '">' +
          '<span class="mi" style="color:' + nd.color + '">' + nd.icon + '</span>' +
        '</div>' +
        '<div class="hpd-notif-body">' +
          '<div class="hpd-notif-title">' + nd.title + '</div>' +
          '<div class="hpd-notif-meta">' + nd.meta + '</div>' +
        '</div>' +
        (nd.unread ? '<div class="hpd-unread-dot"></div>' : '') +
      '</a>';
  }

  var notifPanelEl = document.createElement('div');
  notifPanelEl.innerHTML =
    '<div class="hpd" id="htbNotifPanel">' +
      '<div class="hpd-head">' +
        '<span class="hpd-head-title">Notifications</span>' +
        '<button type="button" class="hpd-head-action" id="htbMarkAllRead">Mark all read</button>' +
      '</div>' +
      '<div class="hpd-list">' +
        notifItemsHtml +
      '</div>' +
      '<div class="hpd-footer">' +
        '<a href="' + notifLink + '" class="hpd-footer-btn">' +
          '<span class="mi" data-ngis-icon="notifications" aria-hidden="true">notifications</span>View all' +
        '</a>' +
      '</div>' +
    '</div>';
  var notifPanel = notifPanelEl.firstChild;
  document.body.appendChild(notifPanel);

  /* Wire Mark all read */
  var markAllBtn = notifPanel.querySelector('#htbMarkAllRead');
  if (markAllBtn) {
    markAllBtn.addEventListener('click', function (e) {
      e.preventDefault();
      e.stopPropagation();
      var dots = notifPanel.querySelectorAll('.hpd-unread-dot');
      dots.forEach(function (dot) { dot.style.display = 'none'; });
      var nb = document.getElementById('htbNotifBtn');
      if (nb) {
        var badge = nb.querySelector('.htb-ctrl-badge');
        if (badge) badge.style.display = 'none';
      }
      markAllBtn.textContent = 'All read';
      markAllBtn.style.opacity = '0.6';
      markAllBtn.style.cursor = 'default';
      markAllBtn.disabled = true;
    });
  }

  /* Wire individual item click dismiss dot */
  var notifItems = notifPanel.querySelectorAll('.hpd-item');
  notifItems.forEach(function (item) {
    item.addEventListener('click', function () {
      var dot = item.querySelector('.hpd-unread-dot');
      if (dot && dot.style.display !== 'none') {
        dot.style.display = 'none';
        var nb = document.getElementById('htbNotifBtn');
        if (nb) {
          var badge = nb.querySelector('.htb-ctrl-badge');
          if (badge) {
            var count = parseInt(badge.textContent, 10) || 0;
            if (count > 1) {
              badge.textContent = count - 1;
            } else {
              badge.style.display = 'none';
            }
          }
        }
      }
    });
  });

  /* ── Notif button ── */
  var notifBtn = document.getElementById('htbNotifBtn');
  if (notifBtn) {
    notifBtn.addEventListener('click', function (e) {
      e.stopPropagation();
      var wasOpen = notifPanel.classList.contains('open');
      closePanels();
      closeDD();
      if (!wasOpen) {
        posBelow(notifBtn, notifPanel);
        notifPanel.classList.add('open');
        notifBtn.classList.add('active');
      }
    });
  }

  /* ── Mail / Messages button ── */
  var mailBtn = document.getElementById('htbMailBtn');
  if (mailBtn) {
    mailBtn.addEventListener('click', function (e) {
      e.stopPropagation();
      window.location.href = notifLink;
    });
  }

  /* ── Close panels on outside click ── */
  document.addEventListener('click', function (e) {
    var nb = document.getElementById('htbNotifBtn');
    if (notifPanel && notifPanel.classList.contains('open')) {
      if (!notifPanel.contains(e.target) && !(nb && nb.contains(e.target))) {
        notifPanel.classList.remove('open');
        if (nb) nb.classList.remove('active');
      }
    }
  });

  /* ── Reposition on scroll/resize ── */
  function reposOpen() {
    var nb = document.getElementById('htbNotifBtn');
    if (nb && notifPanel && notifPanel.classList.contains('open')) posBelow(nb, notifPanel);
  }
  window.addEventListener('resize', reposOpen);
  window.addEventListener('scroll', reposOpen, true);

})();
