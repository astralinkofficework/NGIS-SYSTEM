/* ============================================================
   NGIS Undo Notification System — shared reversible-action
   controller (Telegram-inspired toast with 5s countdown).

   Usage:
     var handle = NGISUndo.begin({
       title: 'Grade saved',
       description: 'Undo to edit again. Sophea Chan',
       durationMs: 5000,
       onUndo: function () { return fetch(undoUrl, …); },  // return a Promise
       onExpire: function () { return fetch(finalizeUrl, …); } // optional
     });

   - Stacks multiple independent operations safely.
   - The countdown is informational: the backend must finalize/expire
     the operation server-side (never rely on this timer alone).
   - Exposed as window.NGISUndo.begin / .activeCount.
   ============================================================ */
(function (window, document) {
  'use strict';

  var stack = null;
  var seq = 0;

  function ensureStack() {
    if (stack && document.body.contains(stack)) return stack;
    stack = document.createElement('div');
    stack.id = 'ngisUndoStack';
    document.body.appendChild(stack);
    return stack;
  }

  function prefersReducedMotion() {
    return window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  }

  function begin(opts) {
    opts = opts || {};
    var durationMs = typeof opts.durationMs === 'number' ? opts.durationMs : 5000;
    var id = 'ngis-undo-' + (++seq);
    var host = ensureStack();

    var toast = document.createElement('div');
    toast.className = 'ngis-undo-toast';
    toast.setAttribute('role', 'status');
    toast.setAttribute('aria-live', 'polite');
    toast.dataset.opId = id;
    toast.innerHTML =
      '<div class="ngis-undo-main">' +
        '<div class="ngis-undo-ring" aria-hidden="true">' +
          '<svg viewBox="0 0 34 34">' +
            '<circle class="ngis-undo-ring-track" cx="17" cy="17" r="14"></circle>' +
            '<circle class="ngis-undo-ring-bar" cx="17" cy="17" r="14" stroke-dasharray="87.96" stroke-dashoffset="0"></circle>' +
          '</svg>' +
          '<span class="ngis-undo-count">' + Math.ceil(durationMs / 1000) + '</span>' +
        '</div>' +
        '<div class="ngis-undo-text">' +
          '<div class="ngis-undo-title">' +
            '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="vertical-align:-2px;margin-right:5px;color:#7ED9A4"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>' +
            '<span class="ngis-undo-title-text"></span>' +
          '</div>' +
          '<div class="ngis-undo-desc"></div>' +
          '<div class="ngis-undo-error"></div>' +
        '</div>' +
        '<button type="button" class="ngis-undo-btn"></button>' +
      '</div>' +
      '<div class="ngis-undo-progress"><div class="ngis-undo-progress-bar"></div></div>';

    toast.querySelector('.ngis-undo-title-text').textContent = opts.title || 'Action completed';
    toast.querySelector('.ngis-undo-desc').textContent = opts.description || '';
    var undoBtn = toast.querySelector('.ngis-undo-btn');
    undoBtn.textContent = opts.undoLabel || 'Undo';
    undoBtn.setAttribute('aria-label', 'Undo: ' + (opts.title || 'action'));

    host.appendChild(toast);
    requestAnimationFrame(function () {
      requestAnimationFrame(function () { toast.classList.add('ngis-undo-in'); });
    });

    // ── Thin progress line: continuous linear countdown ──
    var bar = toast.querySelector('.ngis-undo-progress-bar');
    if (prefersReducedMotion()) {
      bar.style.width = '0%';
    } else {
      requestAnimationFrame(function () {
        bar.style.transition = 'width ' + durationMs + 'ms linear';
        bar.style.width = '0%';
      });
    }

    // ── Circular countdown ring + number ──
    var CIRC = 2 * Math.PI * 14;
    var ringBar = toast.querySelector('.ngis-undo-ring-bar');
    var countEl = toast.querySelector('.ngis-undo-count');
    var startedAt = Date.now();
    if (!prefersReducedMotion()) {
      ringBar.style.transition = 'stroke-dashoffset ' + durationMs + 'ms linear';
      requestAnimationFrame(function () { ringBar.style.strokeDashoffset = String(CIRC); });
    } else {
      ringBar.style.strokeDashoffset = String(CIRC);
    }
    var ticker = setInterval(function () {
      var remaining = Math.max(0, durationMs - (Date.now() - startedAt));
      countEl.textContent = Math.max(1, Math.ceil(remaining / 1000));
      if (remaining <= 0) clearInterval(ticker);
    }, 250);

    var settled = false;

    function dismiss(afterMs) {
      setTimeout(function () {
        toast.classList.add('ngis-undo-out');
        setTimeout(function () {
          if (toast.parentNode) toast.parentNode.removeChild(toast);
          if (typeof opts.onDismiss === 'function') opts.onDismiss();
        }, 210);
      }, afterMs || 0);
    }

    function settleError(msg) {
      toast.classList.add('ngis-undo-has-error');
      toast.querySelector('.ngis-undo-error').textContent = msg;
      undoBtn.disabled = true;
      dismiss(2600);
    }

    // ── Undo click ──
    undoBtn.addEventListener('click', function () {
      if (settled) return;
      if (typeof opts.onUndo !== 'function') { settled = true; dismiss(0); return; }
      undoBtn.disabled = true;
      undoBtn.textContent = 'Restoring…';
      toast.setAttribute('aria-busy', 'true');
      Promise.resolve()
        .then(function () { return opts.onUndo(); })
        .then(function () {
          settled = true;
          clearInterval(ticker);
          if (typeof opts.onUndoSuccess === 'function') opts.onUndoSuccess();
          dismiss(0);
        })
        .catch(function (err) {
          var msg = (err && err.message) ? err.message : 'Could not undo. Try again or edit via the Graded filter.';
          settleError(msg);
          if (typeof opts.onUndoError === 'function') opts.onUndoError(err);
        });
    });

    // ── Countdown expiry ──
    setTimeout(function () {
      if (settled) return;
      settled = true;
      clearInterval(ticker);
      dismiss(0);
      if (typeof opts.onExpire === 'function') {
        Promise.resolve()
          .then(function () { return opts.onExpire(); })
          .catch(function (err) {
            if (window.toast) {
              window.toast('Changes could not be finalized on the server. They will be processed automatically.', 'warning');
            }
            if (typeof opts.onExpireError === 'function') opts.onExpireError(err);
          });
      }
    }, durationMs);

    return {
      id: id,
      dismiss: function (force) { if (!settled || force) { settled = true; clearInterval(ticker); dismiss(0); } },
      get isSettled() { return settled; }
    };
  }

  window.NGISUndo = {
    begin: begin,
    activeCount: function () {
      return stack ? stack.querySelectorAll('.ngis-undo-toast:not(.ngis-undo-out)').length : 0;
    }
  };
})(window, document);
