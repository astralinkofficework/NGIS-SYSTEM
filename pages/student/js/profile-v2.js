/* ══════════════════════════════════════════════════════════════
   NGIS Student Profile v2 — Tabs, Avatar Management & Activity Logs
   Modern, responsive, production-ready.
   ══════════════════════════════════════════════════════════════ */
(function () {
  'use strict';

  function profileFetch(url, options) {
    var token = window.NGISAuth && NGISAuth.getToken ? NGISAuth.getToken() : localStorage.getItem('ngis_token');
    options = Object.assign({}, options || {});
    options.headers = Object.assign({}, options.headers || {}, {Authorization: 'Bearer ' + (token || '')});
    return window.fetch(url, options);
  }

  var ACTIVE_STUDENT_ID = '';
  var TABS = [
    { key: 'personal', tab: 'pf2TabPersonal', pane: 'pf2PanePersonal' },
    { key: 'activity', tab: 'pf2TabActivity', pane: 'pf2PaneActivity' }
  ];

  /* ══════════ Tab Switching ══════════ */
  window.pf2SwitchTab = function (key) {
    TABS.forEach(function (t) {
      var active = t.key === key;
      var tab = document.getElementById(t.tab);
      var pane = document.getElementById(t.pane);
      if (tab) {
        tab.classList.toggle('active', active);
        tab.setAttribute('aria-selected', active ? 'true' : 'false');
      }
      if (pane) {
        pane.hidden = !active;
      }
    });

    if (key === 'activity' && !activityState.initialized) {
      loadActivityLogs(true);
    }
  };

  /* ══════════ Toast Notifications ══════════ */
  window.pf2Toast = function (msg, kind) {
    if (window.toast) {
      window.toast(msg, kind || 'info');
    } else {
      var existing = document.getElementById('pf2GlobalToast');
      if (existing) existing.remove();
      var t = document.createElement('div');
      t.id = 'pf2GlobalToast';
      t.className = 'pf2-toast ' + (kind || 'info');
      t.style.cssText = 'position:fixed;bottom:24px;right:24px;z-index:99999;padding:10px 18px;border-radius:10px;background:#176B45;color:#fff;font-size:13px;box-shadow:0 10px 25px rgba(0,0,0,.2);display:flex;align-items:center;gap:8px;transition:opacity .2s;font-family:inherit;';
      if (kind === 'error') t.style.background = '#DC2626';
      t.textContent = msg;
      document.body.appendChild(t);
      setTimeout(function () {
        t.style.opacity = '0';
        setTimeout(function () { t.remove(); }, 300);
      }, 3500);
    }
  };

  /* ══════════ Synchronize Avatar Across Surfaces ══════════ */
  function syncGlobalAvatar(avatarUrl) {
    if (!avatarUrl) return;

    // 1. Local profile card
    var pfAvatar = document.getElementById('pf2Avatar');
    if (pfAvatar) pfAvatar.src = avatarUrl;

    // 2. Topbar desktop chip
    var navAvatars = document.querySelectorAll('#ngisNavProfileChip img, .ngis-profile-avatar, .ngis-mobile-avatar-img, #ngisMobileProfileBtn img, .ngis-account-header-avatar, #htbProfile img, .htb-avatar-img');
    navAvatars.forEach(function (img) {
      img.src = avatarUrl;
    });

    // 3. LocalStorage user
    try {
      var raw = localStorage.getItem('ngis_user');
      var u = raw ? JSON.parse(raw) : {};
      u.avatar = avatarUrl;
      localStorage.setItem('ngis_user', JSON.stringify(u));
      window.dispatchEvent(new CustomEvent('ngis:user-updated', { detail: u }));
      window.dispatchEvent(new CustomEvent('ngis:avatar-changed', { detail: { avatarUrl: avatarUrl } }));
    } catch (e) {
      console.warn('Could not update localStorage user avatar:', e);
    }
  }

  /* ══════════ User Hydration ══════════ */
  function hydrateUser() {
    var u = null;
    try { u = window.NGISAuth && NGISAuth.getUser && NGISAuth.getUser(); } catch (e) {}

    // Fetch live profile from backend
    var token = window.NGISAuth && NGISAuth.getToken ? NGISAuth.getToken() : localStorage.getItem('ngis_token');
    var authHeaders = {Authorization: 'Bearer ' + (token || '')};
    profileFetch('/api/auth/me', {headers: authHeaders, cache: 'no-store'})
      .then(function (r) { if (!r.ok) throw new Error('Sign in to view your profile.'); return r.json(); })
      .then(function (res) {
        var actor = res.data || {};
        if (actor.role !== 'student' || !actor.id) throw new Error('A student session is required.');
        ACTIVE_STUDENT_ID = actor.id;
        return profileFetch('/api/student/profile?student_id=' + encodeURIComponent(ACTIVE_STUDENT_ID), {headers: authHeaders, cache: 'no-store'});
      })
      .then(function (r) { return r.json(); })
      .then(function (res) {
        if (res && res.success && res.student) {
          var s = res.student;
          if (s.name) {
            var nameEl = document.getElementById('pf2Name');
            if (nameEl) nameEl.textContent = s.name;
            var parts = s.name.split(' ');
            var first = document.getElementById('pf2First');
            var last = document.getElementById('pf2Last');
            if (first && !first.value) first.value = parts[0] || '';
            if (last && !last.value) last.value = parts.slice(1).join(' ') || '';
          }
          if (s.id) {
            ACTIVE_STUDENT_ID = s.id;
            var idEl = document.getElementById('pf2StudentId');
            if (idEl) idEl.hidden = true;
          }
          if (s.email) {
            var mailEl = document.getElementById('pf2Mail');
            var sideMail = document.getElementById('pf2Email');
            if (mailEl) mailEl.value = s.email;
            if (sideMail) sideMail.textContent = s.email;
          }
          if (s.phone) {
            var phoneEl = document.getElementById('pf2Phone');
            if (phoneEl) phoneEl.value = s.phone;
          }
          if (s.address) {
            var addrEl = document.getElementById('pf2Address');
            if (addrEl) addrEl.value = s.address;
          }
          if (s.dob) {
            var dobEl = document.getElementById('pf2Dob');
            if (dobEl) dobEl.value = s.dob;
          }
          if (s.gender) {
            var genEl = document.getElementById('pf2Gender');
            if (genEl) {
              if (s.gender === 'F' || s.gender === 'Female') genEl.value = 'Female';
              else if (s.gender === 'M' || s.gender === 'Male') genEl.value = 'Male';
            }
          }
          if (s.avatar) {
            syncGlobalAvatar(s.avatar);
          }
        }
      })
      .catch(function (err) {
        console.warn('Profile fetch fallback to local session:', err);
      });

    // Populate fallback from local auth session
    if (u) {
      var full = [u.firstName, u.lastName].filter(Boolean).join(' ');
      if (full) {
        var nameEl = document.getElementById('pf2Name');
        if (nameEl) nameEl.textContent = full;
      }
      if (u.avatar) {
        syncGlobalAvatar(u.avatar);
      }
    }
  }

  /* ══════════ Personal Information Form Submit ══════════ */
  function initPersonalForm() {
    var form = document.getElementById('pf2PersonalForm');
    if (!form) return;

    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var first = document.getElementById('pf2First');
      var last = document.getElementById('pf2Last');
      var phone = document.getElementById('pf2Phone');
      var addr = document.getElementById('pf2Address');
      var dob = document.getElementById('pf2Dob');
      var gender = document.getElementById('pf2Gender');

      var payload = {
        firstName: first ? first.value.trim() : '',
        lastName: last ? last.value.trim() : '',
        phone: phone ? phone.value.trim() : '',
        address: addr ? addr.value.trim() : '',
        dob: dob ? dob.value : '',
        gender: gender ? gender.value : ''
      };

      var btn = form.querySelector('button[type="submit"]');
      if (btn) btn.disabled = true;

      profileFetch('/api/student/profile?student_id=' + encodeURIComponent(ACTIVE_STUDENT_ID), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      })
        .then(function (r) { return r.json(); })
        .then(function (res) {
          if (btn) btn.disabled = false;
          if (res && res.success) {
            pf2Toast('Personal profile information saved successfully', 'success');
            var full = [payload.firstName, payload.lastName].filter(Boolean).join(' ');
            if (full) {
              var nameEl = document.getElementById('pf2Name');
              if (nameEl) nameEl.textContent = full;
              try {
                var u = JSON.parse(localStorage.getItem('ngis_user') || '{}');
                u.firstName = payload.firstName;
                u.lastName = payload.lastName;
                u.name = full;
                localStorage.setItem('ngis_user', JSON.stringify(u));
              } catch (err) {}
            }
            if (activityState.initialized) {
              loadActivityLogs(true);
            }
          } else {
            pf2Toast(res.error || 'Failed to save changes', 'error');
          }
        })
        .catch(function (err) {
          if (btn) btn.disabled = false;
          pf2Toast('Error saving profile changes', 'error');
        });
    });
  }

  /* ══════════ Profile Picture Crop & Upload Logic ══════════ */
  var cropState = {
    img: null,
    scale: 1,
    minScale: 1,
    maxScale: 3,
    posX: 0,
    posY: 0,
    isDragging: false,
    startX: 0,
    startY: 0
  };

  function initAvatarManagement() {
    var editBtn = document.getElementById('pf2EditAvatarBtn');
    var avatarEl = document.getElementById('pf2Avatar');
    var fileInput = document.getElementById('pf2AvatarInput');
    var modal = document.getElementById('pf2AvatarModal');
    var modalClose = document.getElementById('pf2ModalClose');
    var cancelBtn = document.getElementById('pf2CancelCropBtn');
    var saveBtn = document.getElementById('pf2SaveCropBtn');
    var removeBtn = document.getElementById('pf2RemoveAvatarBtn');
    var zoomSlider = document.getElementById('pf2CropZoom');
    var canvas = document.getElementById('pf2CropCanvas');
    var feedback = document.getElementById('pf2CropFeedback');

    if (!editBtn || !fileInput || !modal || !canvas) return;

    // Trigger file selection
    function openFilePicker() {
      fileInput.click();
    }
    editBtn.addEventListener('click', openFilePicker);
    if (avatarEl) {
      avatarEl.style.cursor = 'pointer';
      avatarEl.addEventListener('click', openFilePicker);
    }

    // Modal Close
    function closeModal() {
      modal.hidden = true;
      fileInput.value = '';
      if (feedback) {
        feedback.style.display = 'none';
        feedback.textContent = '';
      }
    }
    if (modalClose) modalClose.addEventListener('click', closeModal);
    if (cancelBtn) cancelBtn.addEventListener('click', closeModal);

    // Close on backdrop click
    modal.addEventListener('click', function (e) {
      if (e.target === modal) closeModal();
    });

    // File selected handler
    fileInput.addEventListener('change', function (e) {
      var file = e.target.files && e.target.files[0];
      if (!file) return;

      // Validate format
      var validTypes = ['image/jpeg', 'image/png', 'image/webp'];
      if (!validTypes.includes(file.type)) {
        pf2Toast('Unsupported format. Please select a JPG, PNG, or WebP image.', 'error');
        fileInput.value = '';
        return;
      }

      // Validate size: 5MB
      if (file.size > 5 * 1024 * 1024) {
        pf2Toast('File too large. Maximum image size is 5MB.', 'error');
        fileInput.value = '';
        return;
      }

      var reader = new FileReader();
      reader.onload = function (evt) {
        var img = new Image();
        img.onload = function () {
          cropState.img = img;
          setupCropCanvas();
          modal.hidden = false;
        };
        img.onerror = function () {
          pf2Toast('Failed to load selected image.', 'error');
        };
        img.src = evt.target.result;
      };
      reader.readAsDataURL(file);
    });

    // Setup canvas viewport
    function setupCropCanvas() {
      var w = canvas.width;
      var h = canvas.height;
      var imgW = cropState.img.naturalWidth || cropState.img.width;
      var imgH = cropState.img.naturalHeight || cropState.img.height;

      // Calculate initial cover scale
      var scaleX = w / imgW;
      var scaleY = h / imgH;
      cropState.minScale = Math.max(scaleX, scaleY);
      cropState.scale = cropState.minScale;
      cropState.posX = (w - imgW * cropState.scale) / 2;
      cropState.posY = (h - imgH * cropState.scale) / 2;

      if (zoomSlider) {
        zoomSlider.min = '1';
        zoomSlider.max = '3';
        zoomSlider.value = '1';
      }

      drawCropCanvas();
    }

    function drawCropCanvas() {
      if (!cropState.img) return;
      var ctx = canvas.getContext('2d');
      var w = canvas.width;
      var h = canvas.height;

      ctx.clearRect(0, 0, w, h);

      // Clamp position so image always covers canvas
      var curW = (cropState.img.naturalWidth || cropState.img.width) * cropState.scale;
      var curH = (cropState.img.naturalHeight || cropState.img.height) * cropState.scale;

      var minX = w - curW;
      var minY = h - curH;

      if (curW >= w) {
        cropState.posX = Math.min(0, Math.max(minX, cropState.posX));
      } else {
        cropState.posX = (w - curW) / 2;
      }

      if (curH >= h) {
        cropState.posY = Math.min(0, Math.max(minY, cropState.posY));
      } else {
        cropState.posY = (h - curH) / 2;
      }

      ctx.drawImage(cropState.img, cropState.posX, cropState.posY, curW, curH);
    }

    // Zoom slider
    if (zoomSlider) {
      zoomSlider.addEventListener('input', function () {
        var factor = parseFloat(this.value);
        var oldScale = cropState.scale;
        cropState.scale = cropState.minScale * factor;

        // Zoom from center
        var cx = canvas.width / 2;
        var cy = canvas.height / 2;
        cropState.posX = cx - ((cx - cropState.posX) * (cropState.scale / oldScale));
        cropState.posY = cy - ((cy - cropState.posY) * (cropState.scale / oldScale));

        drawCropCanvas();
      });
    }

    // Canvas Dragging
    var viewport = document.getElementById('pf2CropViewport') || canvas;
    function onPointerDown(e) {
      cropState.isDragging = true;
      var clientX = e.touches ? e.touches[0].clientX : e.clientX;
      var clientY = e.touches ? e.touches[0].clientY : e.clientY;
      cropState.startX = clientX - cropState.posX;
      cropState.startY = clientY - cropState.posY;
    }
    function onPointerMove(e) {
      if (!cropState.isDragging) return;
      var clientX = e.touches ? e.touches[0].clientX : e.clientX;
      var clientY = e.touches ? e.touches[0].clientY : e.clientY;
      cropState.posX = clientX - cropState.startX;
      cropState.posY = clientY - cropState.startY;
      drawCropCanvas();
    }
    function onPointerUp() {
      cropState.isDragging = false;
    }

    viewport.addEventListener('mousedown', onPointerDown);
    window.addEventListener('mousemove', onPointerMove);
    window.addEventListener('mouseup', onPointerUp);

    viewport.addEventListener('touchstart', onPointerDown, { passive: true });
    window.addEventListener('touchmove', onPointerMove, { passive: true });
    window.addEventListener('touchend', onPointerUp);

    // Save Picture Clicked
    if (saveBtn) {
      saveBtn.addEventListener('click', function () {
        if (!cropState.img) return;

        saveBtn.disabled = true;
        saveBtn.innerHTML = '<span class="pf2-spinner"></span> Saving...';

        // Render circular crop to 256x256 export canvas
        var outCanvas = document.createElement('canvas');
        outCanvas.width = 256;
        outCanvas.height = 256;
        var outCtx = outCanvas.getContext('2d');

        // Circular clip mask
        outCtx.beginPath();
        outCtx.arc(128, 128, 128, 0, Math.PI * 2);
        outCtx.closePath();
        outCtx.clip();

        // Draw image relative to crop canvas scale ratio
        var ratio = 256 / canvas.width;
        var curW = (cropState.img.naturalWidth || cropState.img.width) * cropState.scale * ratio;
        var curH = (cropState.img.naturalHeight || cropState.img.height) * cropState.scale * ratio;
        var drawX = cropState.posX * ratio;
        var drawY = cropState.posY * ratio;

        outCtx.drawImage(cropState.img, drawX, drawY, curW, curH);

        var dataUrl = outCanvas.toDataURL('image/png', 0.92);

        profileFetch('/api/student/profile/avatar?student_id=' + encodeURIComponent(ACTIVE_STUDENT_ID), {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ avatarBase64: dataUrl })
        })
          .then(function (r) { return r.json(); })
          .then(function (res) {
            saveBtn.disabled = false;
            saveBtn.innerHTML = '<span data-ngis-icon="check"></span> Save Picture';
            if (window.NGIS && NGIS.hydrateIcons) NGIS.hydrateIcons(saveBtn);

            if (res && res.success) {
              syncGlobalAvatar(res.avatarUrl);
              closeModal();
              pf2Toast('Profile picture updated successfully', 'success');
              if (activityState.initialized) {
                loadActivityLogs(true);
              }
            } else {
              pf2Toast(res.error || 'Failed to update picture', 'error');
            }
          })
          .catch(function (err) {
            saveBtn.disabled = false;
            saveBtn.innerHTML = '<span data-ngis-icon="check"></span> Save Picture';
            if (window.NGIS && NGIS.hydrateIcons) NGIS.hydrateIcons(saveBtn);
            pf2Toast('Error saving profile picture', 'error');
          });
      });
    }

    // Remove Photo Clicked
    if (removeBtn) {
      removeBtn.addEventListener('click', function () {
        if (!confirm('Are you sure you want to remove your profile picture and restore the default school avatar?')) {
          return;
        }

        removeBtn.disabled = true;

        profileFetch('/api/student/profile/avatar?student_id=' + encodeURIComponent(ACTIVE_STUDENT_ID), {
          method: 'DELETE'
        })
          .then(function (r) { return r.json(); })
          .then(function (res) {
            removeBtn.disabled = false;
            if (res && res.success) {
              syncGlobalAvatar(res.avatarUrl);
              closeModal();
              pf2Toast('Profile picture reset to default avatar', 'success');
              if (activityState.initialized) {
                loadActivityLogs(true);
              }
            } else {
              pf2Toast(res.error || 'Failed to reset picture', 'error');
            }
          })
          .catch(function (err) {
            removeBtn.disabled = false;
            pf2Toast('Error resetting profile picture', 'error');
          });
      });
    }
  }

  /* ══════════ Activity Logs Logic ══════════ */
  var activityState = {
    initialized: false,
    offset: 0,
    limit: 8,
    total: 0,
    isLoading: false,
    date: '',
    category: 'all'
  };

  function formatDisplayDate(dateStr, timeStr) {
    if (!dateStr) return '';
    try {
      var d = new Date(dateStr + (timeStr ? 'T' + timeStr + ':00Z' : ''));
      var months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
      return d.getUTCDate() + ' ' + months[d.getUTCMonth()] + ' ' + d.getUTCFullYear() + (timeStr ? ' · ' + timeStr : '');
    } catch (e) {
      return dateStr + (timeStr ? ' ' + timeStr : '');
    }
  }

  function renderTimelineItem(item) {
    var iconName = item.icon || 'info';
    var formattedTime = formatDisplayDate(item.date, item.time);

    var tagsHtml = '';
    if (item.extra) {
      if (item.extra.subject) {
        tagsHtml += '<span class="pf2-timeline-tag">' + item.extra.subject + '</span>';
      }
      if (item.extra.fileSize) {
        tagsHtml += '<span class="pf2-timeline-tag">' + item.extra.fileSize + '</span>';
      }
      if (item.extra.device) {
        tagsHtml += '<span class="pf2-timeline-tag">' + item.extra.device + '</span>';
      }
      if (item.extra.category) {
        tagsHtml += '<span class="pf2-timeline-tag">' + item.extra.category + '</span>';
      }
    }

    var html =
      '<div class="pf2-timeline-item" data-id="' + item.id + '">' +
        '<div class="pf2-timeline-dot" aria-hidden="true">' +
          '<span data-ngis-icon="' + iconName + '"></span>' +
        '</div>' +
        '<div class="pf2-timeline-card">' +
          '<div class="pf2-timeline-head">' +
            '<h4 class="pf2-timeline-title">' + item.title + '</h4>' +
            '<span class="pf2-timeline-time">' + formattedTime + '</span>' +
          '</div>' +
          '<p class="pf2-timeline-desc">' + (item.details || '') + '</p>' +
          (tagsHtml ? '<div class="pf2-timeline-tags">' + tagsHtml + '</div>' : '') +
        '</div>' +
      '</div>';

    return html;
  }

  function loadActivityLogs(reset) {
    if (activityState.isLoading) return;
    activityState.isLoading = true;

    if (reset) {
      activityState.offset = 0;
    }

    var timeline = document.getElementById('pf2ActivityTimeline');
    var emptyEl = document.getElementById('pf2ActivityEmpty');
    var loadMoreWrap = document.getElementById('pf2ActivityLoadMoreWrap');
    var loadMoreBtn = document.getElementById('pf2ActivityLoadMore');
    var dateInput = document.getElementById('pf2ActivityDate');
    var catSelect = document.getElementById('pf2ActivityCategory');

    activityState.date = dateInput ? dateInput.value : '';
    activityState.category = catSelect ? catSelect.value : 'all';

    var url = '/api/student/profile/activity-logs?student_id=' + encodeURIComponent(ACTIVE_STUDENT_ID) +
              '&offset=' + activityState.offset +
              '&limit=' + activityState.limit;

    if (activityState.date) url += '&date=' + encodeURIComponent(activityState.date);
    if (activityState.category && activityState.category !== 'all') url += '&category=' + encodeURIComponent(activityState.category);

    if (reset && timeline) {
      timeline.innerHTML = '<div style="padding:20px;text-align:center;color:var(--muted);font-size:12px;">Loading student activities...</div>';
    }

    profileFetch(url)
      .then(function (r) { return r.json(); })
      .then(function (res) {
        activityState.isLoading = false;
        activityState.initialized = true;

        if (!res || !res.success) {
          if (timeline && reset) {
            timeline.innerHTML = '<div style="padding:20px;text-align:center;color:#DC2626;font-size:12px;">Failed to load activity logs.</div>';
          }
          return;
        }

        activityState.total = res.total || 0;
        var logs = res.logs || [];

        if (reset) {
          if (timeline) timeline.innerHTML = '';
        }

        if (logs.length === 0 && activityState.offset === 0) {
          if (emptyEl) emptyEl.style.display = 'block';
          if (loadMoreWrap) loadMoreWrap.style.display = 'none';
        } else {
          if (emptyEl) emptyEl.style.display = 'none';
          if (timeline) {
            var itemsHtml = logs.map(renderTimelineItem).join('');
            if (reset) {
              timeline.innerHTML = itemsHtml;
            } else {
              timeline.insertAdjacentHTML('beforeend', itemsHtml);
            }
            if (window.NGIS && NGIS.hydrateIcons) NGIS.hydrateIcons(timeline);
          }

          var hasMore = (activityState.offset + logs.length) < activityState.total;
          if (loadMoreWrap) loadMoreWrap.style.display = hasMore ? 'block' : 'none';
        }
      })
      .catch(function (err) {
        activityState.isLoading = false;
        console.error('Error fetching activity logs:', err);
        if (timeline && reset) {
          timeline.innerHTML = '<div style="padding:20px;text-align:center;color:#DC2626;font-size:12px;">Unable to fetch activity logs.</div>';
        }
      });
  }

  function initActivityLogs() {
    var dateInput = document.getElementById('pf2ActivityDate');
    var catSelect = document.getElementById('pf2ActivityCategory');
    var refreshBtn = document.getElementById('pf2ActivityRefresh');
    var resetBtn = document.getElementById('pf2ActivityResetFilters');
    var loadMoreBtn = document.getElementById('pf2ActivityLoadMore');

    if (dateInput) {
      dateInput.addEventListener('change', function () { loadActivityLogs(true); });
    }
    if (catSelect) {
      catSelect.addEventListener('change', function () { loadActivityLogs(true); });
    }
    if (refreshBtn) {
      refreshBtn.addEventListener('click', function () { loadActivityLogs(true); });
    }
    if (resetBtn) {
      resetBtn.addEventListener('click', function () {
        if (dateInput) dateInput.value = '';
        if (catSelect) catSelect.value = 'all';
        loadActivityLogs(true);
      });
    }
    if (loadMoreBtn) {
      loadMoreBtn.addEventListener('click', function () {
        activityState.offset += activityState.limit;
        loadActivityLogs(false);
      });
    }
  }

  /* ══════════ Initialize on DOMReady ══════════ */
  function init() {
    hydrateUser();
    initPersonalForm();
    initAvatarManagement();
    initActivityLogs();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
