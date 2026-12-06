/* Shared upload feedback. Observes real file requests; never replays a mutation. */
(function (window, document) {
  'use strict';
  if (window.NGIS_UPLOAD) return;
  const operations = new Map(), ignored = new WeakSet();
  let root, adapter, sequence = 0, timer, transitionVersion = 0;
  const motion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const filesIn = body => {
    if (typeof body === 'string' && /avatarBase64|image|photo/.test(body)) {
      try {
        const payload = JSON.parse(body);
        return ['avatarBase64', 'image', 'photo'].filter(key =>
          /^data:image\/(png|jpeg|webp);base64,/.test(payload[key] || '')
        ).map(key => ({name:key === 'image' ? 'Cover image' : 'Profile picture',size:0}));
      } catch (_) { return []; }
    }
    if (!(body instanceof window.FormData)) return [];
    return Array.from(body.values()).filter(value => value instanceof window.Blob && (value.name || value.size));
  };
  function ensure() {
    if (root && root.isConnected) return;
    root = document.createElement('div');
    root.className = 'ngis-upload-feedback';
    root.setAttribute('role', 'dialog');
    root.setAttribute('aria-modal', 'true');
    root.setAttribute('aria-labelledby', 'ngis-upload-title');
    root.innerHTML = '<section class="ngis-upload-card" tabindex="-1"><div class="ngis-upload-content" aria-live="polite" aria-atomic="true"><span class="ngis-upload-icon" aria-hidden="true"></span><h2 id="ngis-upload-title"></h2><p class="ngis-upload-detail"></p><div class="ngis-upload-progress" role="progressbar" aria-label="File upload"><span></span></div><p class="ngis-upload-error" role="alert"></p><div class="ngis-upload-actions"></div></div></section>';
    document.body.appendChild(root);
    if (window.NGIS_MODAL) adapter = window.NGIS_MODAL.adopt(root, {box:root.firstElementChild, disableEsc:true, autoFocus:false});
    else if (window.NGIS_SCROLL_LOCK) window.NGIS_SCROLL_LOCK.acquire('upload-feedback');
    if (root.firstElementChild.focus) root.firstElementChild.focus({preventScroll:true});
  }
  function close() {
    transitionVersion++;
    clearTimeout(timer);
    if (!root) return;
    root.remove(); root = null;
    if (adapter) { adapter.release(); adapter = null; }
    if (window.NGIS_SCROLL_LOCK) window.NGIS_SCROLL_LOCK.release('upload-feedback');
  }
  function button(label, handler) {
    const el = document.createElement('button'); el.type = 'button'; el.textContent = label;
    el.addEventListener('click', handler); return el;
  }
  function render() {
    clearTimeout(timer);
    if (!operations.size) { close(); return; }
    ensure();
    const pending = Array.from(operations.values()).filter(op => op.state === 'uploading');
    const errors = Array.from(operations.values()).filter(op => op.state === 'error');
    const op = pending[0] || errors[0] || Array.from(operations.values()).pop();
    const version = ++transitionVersion;
    const content = root.querySelector('.ngis-upload-content');
    const previous = root.dataset.state;
    function paint() {
      root.dataset.state = op.state;
      root.setAttribute('aria-busy', String(op.state === 'uploading'));
      const icon = root.querySelector('.ngis-upload-icon');
      icon.innerHTML = '<span data-ngis-icon="' + ({uploading:'upload',success:'checkCircle',error:'warning'}[op.state]) + '"></span>';
      const hydrate = window.NGIS && (window.NGIS.hydrateIcons || window.NGIS.hydrate);
      if (typeof hydrate === 'function') hydrate(icon);
      root.querySelector('h2').textContent = {uploading:op.files.length > 1 ? 'Uploading files...' : 'Uploading file...',success:'Upload successful',error:'Upload failed'}[op.state];
      const size = op.files.reduce((sum, f) => sum + (f.size || 0), 0);
      root.querySelector('.ngis-upload-detail').textContent = pending.length > 1 ? pending.length + ' uploads in progress' :
        (op.files.length === 1 ? op.files[0].name : op.files.length + ' files') + (size ? ' · ' + (size / 1048576).toFixed(1) + ' MB' : '');
      const progress = root.querySelector('.ngis-upload-progress');
      progress.hidden = op.state !== 'uploading';
      const measurable = Number.isFinite(op.percent) && op.percent < 100;
      progress.classList.toggle('is-indeterminate', !measurable);
      if (measurable) { progress.setAttribute('aria-valuenow', String(Math.round(op.percent))); progress.firstElementChild.style.width = op.percent + '%'; }
      else { progress.removeAttribute('aria-valuenow'); progress.firstElementChild.style.width = ''; }
      root.querySelector('.ngis-upload-error').textContent = op.message || '';
      const actions = root.querySelector('.ngis-upload-actions'); actions.replaceChildren();
      if (op.state === 'error') {
        if (op.retry) actions.appendChild(button('Try Again', () => { operations.delete(op.id); render(); op.retry(); }));
        actions.appendChild(button('Return to Form', () => { operations.delete(op.id); render(); if (op.onReturn) op.onReturn(); }));
      }
      if (op.state === 'uploading' && op.cancel) actions.appendChild(button('Cancel Upload', op.cancel));
      if (!pending.length && !errors.length) timer = setTimeout(() => { operations.clear(); close(); }, motion() ? 350 : 800);
    }
    if (content && content.animate && !motion() && previous && previous !== op.state) {
      content.getAnimations().forEach(animation => animation.cancel());
      content.animate([{opacity:1},{opacity:0}], {duration:120,fill:'forwards'}).finished.then(() => {
        if (!root || version !== transitionVersion) return;
        paint();
        content.animate([{opacity:0,transform:'translateY(8px)'},{opacity:1,transform:'translateY(0)'}],
          {duration:180,fill:'forwards'}).finished.catch(() => {});
      }).catch(() => {});
    } else {
      if (content && content.getAnimations) content.getAnimations().forEach(animation => animation.cancel());
      paint();
    }
  }

  function begin(options) {
    options = options || {};
    const op = {id:++sequence, files:Array.from(options.files || []), state:'uploading', cancel:options.cancel, retry:options.retry, onReturn:options.onReturn};
    operations.set(op.id, op); render();
    let done = false;
    return {
      progress(percent) { if (!done) { op.percent = Math.max(0, Math.min(100, percent)); render(); } },
      setCancel(cancel) { if (!done) { op.cancel = cancel; render(); } },
      success() { if (!done) { done = true; op.state = 'success'; render(); } },
      error(message) { if (!done) { done = true; op.state = 'error'; op.message = safeMessage(message); render(); } },
      close() { done = true; operations.delete(op.id); render(); }
    };
  }
  function safeMessage(message) {
    // Never print arbitrary server exception text or internal paths in a dialog.
    const value = String(message || '');
    if (/file.*(large|size|limit)|exceed.*MB/i.test(value)) return 'This file exceeds the upload limit. Choose a smaller file.';
    if (/format|file type|unsupported|invalid file/i.test(value)) return 'This file type is not supported. Choose a supported file.';
    if (/permission|authorized|forbidden|session|sign in/i.test(value)) return 'Your session cannot upload this file. Sign in again or contact the school.';
    if (/duplicate|already exists|conflict/i.test(value)) return 'A file or record already exists. Review it before choosing a replacement.';
    return 'The upload could not be confirmed. Check your connection and the saved record before trying again.';
  }
  function failed(data) {
    return data && (data.success === false || data.ok === false || data.error ||
      Number(data.failed || data.failedFiles || 0) > 0 || (Array.isArray(data.errors) && data.errors.length));
  }
  function errorDetail(data) {
    return data && (data.message || (typeof data.error === 'string' ? data.error : data.error && data.error.message));
  }
  const originalFetch = window.fetch;
  if (originalFetch) window.fetch = function (input, options) {
    const body = options && options.body, files = filesIn(body);
    if (!files.length || (typeof body === 'object' && ignored.has(body))) return originalFetch.apply(this, arguments);
    const task = begin({files});
    let request;
    try { request = originalFetch.apply(this, arguments); }
    catch (error) { task.error(); throw error; }
    return request.then(async response => {
      let data;
      try { data = await response.clone().json(); } catch (_) { /* non-JSON responses cannot certify a write */ }
      if (response.ok && response.status !== 202 && data && !failed(data)) task.success();
      else task.error(errorDetail(data));
      return response;
    }, error => { if (error && error.name === 'AbortError') task.close(); else task.error(); throw error; });
  };
  if (window.XMLHttpRequest) {
    const proto = window.XMLHttpRequest.prototype, send = proto.send;
    proto.send = function (body) {
      const files = filesIn(body);
      if (!files.length || ignored.has(body)) return send.apply(this, arguments);
      const task = begin({files});
      const update = event => { if (event.lengthComputable) task.progress(event.loaded / event.total * 100); };
      const finish = () => {
        this.upload.removeEventListener('progress', update);
        let data;
        try { data = this.responseType === 'json' ? this.response : JSON.parse(this.responseText); } catch (_) {}
        if (this.status >= 200 && this.status < 300 && this.status !== 202 && data && !failed(data)) task.success();
        else if (this.status === 0 && this.__ngisUploadAborted) task.close();
        else task.error(errorDetail(data));
      };
      this.__ngisUploadAborted = false;
      this.addEventListener('abort', () => { this.__ngisUploadAborted = true; task.close(); }, {once:true});
      this.upload.addEventListener('progress', update);
      this.addEventListener('loadend', finish, {once:true});
      try { return send.apply(this, arguments); } catch (error) { task.error(); throw error; }
    };
  }
  window.NGIS_UPLOAD = {begin, ignore(body) { ignored.add(body); return body; }, filesIn};
  document.addEventListener('ngis:page-destroy', () => { operations.clear(); close(); });
})(window, document);
