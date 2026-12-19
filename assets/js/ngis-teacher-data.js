/* ============================================================================
   NGIS-SYSTEM — Teacher Portal Silent Refresh & Data Lifecycle Engine

   Implements the Teacher Portal Stabilization spec §9:
     - initial load shows skeletons, never partial data as final
     - background refresh keeps valid content, filters, tabs, page and scroll
     - in-flight requests are deduplicated, abortable and response-ordered
     - caches are keyed by authenticated user + academic scope and dropped on
       account/logout changes
     - failed background refresh preserves the last valid data (no fake zeros)
     - triggers: page entry, visibility, connection recovery, manual only
       (no aggressive polling)

   The module is inert outside the Teacher Portal. Pages opt in through
   NGIS_DATA.registerLoader({ scope, load, onSuccess, onError }) and by using
   NGIS_DATA.fetch(...) instead of the bare global fetch.
   ============================================================================ */
(function (window, document) {
  'use strict';

  if (window.NGIS_DATA && window.NGIS_DATA._initialized) return;

  var nativeFetch = window.fetch ? window.fetch.bind(window) : null;
  var CACHE_TTL_MS = 30000;
  var MIN_BACKGROUND_GAP_MS = 5000;
  var VISIBILITY_GAP_MS = 30000;

  var state = {
    pageToken: 0,
    inflight: new Map(),
    aborts: new Map(),
    cache: new Map(),
    loaders: new Map(),
    bound: false,
    refreshBound: false,
    userKey: '',
    hiddenAt: 0
  };

  function isTeacherPortal() {
    var b = document.body;
    if (!b) return /teacher/i.test(window.location.pathname || '');
    return b.getAttribute('data-portal') === 'teacher' || b.getAttribute('data-role') === 'teacher';
  }

  function token() {
    try {
      return (window.NGISAuth && window.NGISAuth.getToken && window.NGISAuth.getToken()) ||
        (window.getToken && window.getToken()) ||
        localStorage.getItem('ngis_token') || '';
    } catch (e) { return ''; }
  }

  function currentUserKey() {
    try {
      var u = (window.NGISAuth && window.NGISAuth.getUser && window.NGISAuth.getUser()) || null;
      var raw = (u && (u.id || u.email || u.username)) ||
        localStorage.getItem('ngis_user_id') || localStorage.getItem('ngis_username') || token();
      return String(raw || 'anonymous');
    } catch (e) { return 'anonymous'; }
  }

  function currentScopeKey() {
    try {
      var p = new URLSearchParams(window.location.search);
      return p.get('classId') || p.get('class') || p.get('id') || 'global';
    } catch (e) { return 'global'; }
  }

  function keyFor(path, opts) {
    return [String(opts && opts.method || 'GET').toUpperCase(), String(path),
      currentUserKey(), currentScopeKey()].join('|');
  }

  function staleError() {
    var e = new Error('Request superseded by a newer page or request.');
    e.ngisStale = true;
    return e;
  }

  function snapshotResponse(res) {
    var headers = {};
    try { res.headers.forEach(function (v, k) { headers[k] = v; }); } catch (e) {}
    return res.clone().text().then(function (body) {
      return { body: body, status: res.status, statusText: res.statusText, headers: headers };
    });
  }

  function restoreResponse(snapshot) {
    return new window.Response(snapshot.body, {
      status: snapshot.status,
      statusText: snapshot.statusText,
      headers: snapshot.headers
    });
  }

  function isCacheable(path, opts) {
    var method = String((opts && opts.method) || 'GET').toUpperCase();
    return method === 'GET' && opts && opts.cache !== false && opts.force !== true &&
      String(path).indexOf('/api/') === 0;
  }

  /**
   * Drop-in replacement for window.fetch on Teacher Portal pages.
   * Returns a real Response, so existing `await res.json()` code is unchanged.
   */
  function dataFetch(path, opts) {
    opts = opts || {};
    if (!nativeFetch) return Promise.reject(new Error('Fetch is unavailable.'));

    var key = keyFor(path, opts);
    var pageToken = state.pageToken;

    if (isCacheable(path, opts)) {
      var hit = state.cache.get(key);
      if (hit && (Date.now() - hit.at) < CACHE_TTL_MS) {
        return Promise.resolve(restoreResponse(hit.snapshot));
      }
    }

    if (state.inflight.has(key) && opts.force !== true) {
      return state.inflight.get(key);
    }

    var controller = new AbortController();
    var forwarded = opts.signal;
    if (forwarded) {
      if (forwarded.aborted) controller.abort();
      else forwarded.addEventListener('abort', function () { controller.abort(); }, { once: true });
    }

    state.aborts.set(key, controller);
    var init = Object.assign({}, opts, { signal: controller.signal });
    delete init.force;

    var promise = nativeFetch(path, init).then(function (res) {
      if (pageToken !== state.pageToken) throw staleError();
      if (isCacheable(path, opts) && res.ok) {
        snapshotResponse(res).then(function (snapshot) {
          if (pageToken === state.pageToken) {
            state.cache.set(key, { at: Date.now(), snapshot: snapshot });
          }
        }).catch(function () { /* caching is best effort */ });
      }
      return res;
    }).catch(function (err) {
      if (err && err.ngisStale) throw err;
      if (pageToken !== state.pageToken) throw staleError();
      throw err;
    }).then(function (res) {
      state.inflight.delete(key);
      state.aborts.delete(key);
      return res;
    }, function (err) {
      state.inflight.delete(key);
      state.aborts.delete(key);
      throw err;
    });

    state.inflight.set(key, promise);
    return promise;
  }

  function registerLoader(opts) {
    if (!opts || !opts.scope || typeof opts.load !== 'function') return;
    state.loaders.set(opts.scope, {
      scope: opts.scope,
      load: opts.load,
      onSuccess: opts.onSuccess,
      onError: opts.onError,
      running: false,
      seq: 0,
      lastSuccess: 0
    });
  }

  function runLoader(scope, mode, source) {
    var loader = state.loaders.get(scope);
    if (!loader || loader.running) return Promise.resolve({ skipped: true });
    loader.running = true;
    var seq = ++loader.seq;
    var pageToken = state.pageToken;
    var isBackground = mode === 'background';

    return Promise.resolve()
      .then(function () { return loader.load({ mode: mode, source: source || 'api' }); })
      .then(function (result) {
        if (seq !== loader.seq || pageToken !== state.pageToken) return { stale: true };
        loader.lastSuccess = Date.now();
        if (isBackground && typeof loader.onSuccess === 'function') {
          loader.onSuccess(result, { mode: mode, source: source });
        }
        return result || {};
      })
      .catch(function (err) {
        if (seq !== loader.seq || pageToken !== state.pageToken || (err && err.ngisStale)) {
          return { stale: true };
        }
        // Background failure keeps the last valid content and reports quietly.
        if (isBackground && typeof loader.onError === 'function') {
          loader.onError(err, { mode: mode, source: source });
        }
        return { error: err };
      })
      .then(function (outcome) {
        loader.running = false;
        return outcome;
      });
  }

  function refreshAll(source) {
    if (!isTeacherPortal()) return Promise.resolve({ skipped: true });
    var jobs = [];
    state.loaders.forEach(function (loader, scope) {
      if (source !== 'manual' && loader.lastSuccess &&
          (Date.now() - loader.lastSuccess) < MIN_BACKGROUND_GAP_MS) return;
      jobs.push(runLoader(scope, 'background', source));
    });
    if (!jobs.length) return Promise.resolve({ refreshed: 0 });
    return Promise.all(jobs).then(function (outcomes) {
      return {
        refreshed: outcomes.filter(function (o) { return o && !o.stale && !o.error && !o.skipped; }).length,
        failed: outcomes.filter(function (o) { return o && o.error; }).length,
        outcomes: outcomes
      };
    });
  }

  function invalidateInFlight() {
    state.pageToken++;
    state.inflight.forEach(function (_promise, key) {
      // Promise state cannot be cancelled after creation; the token check in
      // dataFetch() discards the response. Abort the underlying request too.
      var entry = state.aborts && state.aborts.get(key);
      if (entry && !entry.signal.aborted) entry.abort();
    });
    state.inflight.clear();
    state.aborts.clear();
    state.loaders.clear();
    state.cache.clear();
  }

  function clearCache() {
    state.cache.clear();
  }

  function bindTriggers() {
    if (state.bound) return;
    state.bound = true;

    document.addEventListener('visibilitychange', function () {
      if (document.hidden) {
        state.hiddenAt = Date.now();
        return;
      }
      var away = state.hiddenAt ? Date.now() - state.hiddenAt : 0;
      state.hiddenAt = 0;
      if (away >= VISIBILITY_GAP_MS) refreshAll('visibility');
    });

    window.addEventListener('online', function () { refreshAll('online'); });

    document.addEventListener('ngis:before-navigate', invalidateInFlight);
    window.addEventListener('pagehide', invalidateInFlight);

    // Account switching / logout must never reuse another user's cached data.
    document.addEventListener('ngis:auth-changed', function () {
      state.userKey = currentUserKey();
      clearCache();
    });
    window.addEventListener('storage', function (e) {
      if (e && /token|user|auth/i.test(e.key || '')) clearCache();
    });
  }

  function bindManualRefresh() {
    if (state.refreshBound || !isTeacherPortal()) return;
    var api = window.NGIS_REFRESH;
    if (!api || typeof api.register !== 'function') return;
    state.refreshBound = true;

    var previous = typeof api.getRegistered === 'function' ? api.getRegistered() : null;
    api.register({
      scope: 'teacher-data',
      category: previous && previous.category ? previous.category : 'A',
      canRefresh: function () {
        return !previous || typeof previous.canRefresh !== 'function' || previous.canRefresh() !== false;
      },
      onRefresh: function (ctx) {
        var own = refreshAll('manual');
        if (previous && typeof previous.onRefresh === 'function') {
          return Promise.all([own, Promise.resolve().then(function () { return previous.onRefresh(ctx); })])
            .then(function (results) {
              var a = results[0] || {}, b = results[1] || {};
              return {
                added: (Number(a.added) || 0) + (Number(b.added) || 0),
                updated: (Number(a.updated) || 0) + (Number(b.updated) || 0),
                removed: (Number(a.removed) || 0) + (Number(b.removed) || 0)
              };
            });
        }
        return own.then(function (a) {
          var outcomes = (a && a.outcomes) || [];
          var totals = { added: 0, updated: 0, removed: 0 };
          outcomes.forEach(function (o) {
            if (!o) return;
            totals.added += Number(o.added) || 0;
            totals.updated += Number(o.updated) || 0;
            totals.removed += Number(o.removed) || 0;
          });
          return totals;
        });
      }
    });
  }

  var NGIS_DATA = {
    _initialized: true,
    version: '1.0',
    fetch: dataFetch,
    registerLoader: registerLoader,
    runLoader: runLoader,
    refreshAll: refreshAll,
    invalidateInFlight: invalidateInFlight,
    clearCache: clearCache,
    isStale: function (err) { return Boolean(err && err.ngisStale); },
    state: function () {
      return {
        pageToken: state.pageToken,
        inflight: state.inflight.size,
        loaders: state.loaders.size,
        cache: state.cache.size,
        userKey: currentUserKey(),
        scopeKey: currentScopeKey()
      };
    }
  };

  window.NGIS_DATA = NGIS_DATA;
  if (!window.NGIS) window.NGIS = {};
  window.NGIS.data = NGIS_DATA;

  function boot() {
    bindTriggers();
    bindManualRefresh();
    try {
      document.dispatchEvent(new window.CustomEvent('ngis:data-ready'));
    } catch (e) {}
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})(window, document);
