/* Teacher materials: real records, retained File objects, shared modal/motion/search. */
(function () {
  'use strict';
  const el = id => document.getElementById(id);
  const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const icon = name => `<span data-ngis-icon="${name}" data-icon-size="18" aria-hidden="true"></span>`;
  const labels = {pdf:'PDF', deck:'Presentation', doc:'Worksheet', video:'Video', image:'Image'};
  let records = [], files = [], editing = null, page = 1, busy = false, loaded = false;
  let renderRevision = 0, closing = false, opening = false;
  let paginator = null;
  let classSubjects = new Map();
  const reduced = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
  const pause = ms => new Promise(resolve => setTimeout(resolve, reduced() ? 0 : ms));
  const bytes = size => size == null ? '' : size < 1048576 ? `${(size / 1024).toFixed(1)} KB` : `${(size / 1048576).toFixed(1)} MB`;
  const hydrate = root => window.NGIS?.hydrate(root);

  function message(text, error = false) {
    el('lessonMessage').textContent = text;
    el('lessonMessage').classList.toggle('is-error', error);
  }
  async function api(path, options = {}) {
    // Let the browser set the multipart boundary. Never JSON-encode File objects.
    let response;
    try {
      response = await fetch(path, {...options, headers: {
        Authorization: `Bearer ${NGISAuth.getToken()}`, ...(options.headers || {})
      }});
    } catch (error) { throw new Error('Connection unavailable. Check your connection and retry.'); }
    let result;
    try { result = await response.json(); }
    catch (error) { throw new Error('The server could not complete this request. Retry in a moment.'); }
    if (!response.ok) throw new Error(result.error?.message || 'The request failed. Retry in a moment.');
    return result.data;
  }
  function actionButtons(record) {
    return `<div class="lesson-actions"><button type="button" class="action-icon-btn" data-edit="${record.id}" title="Edit lesson" aria-label="Edit lesson">${icon('edit')}</button><button type="button" class="action-icon-btn danger" data-delete="${record.id}" title="Delete lesson" aria-label="Delete lesson">${icon('delete')}</button></div>`;
  }
  function filtered() {
    const query = el('lessonSearch').value.trim().toLowerCase();
    return records.filter(r => (!query || [r.title, r.fileName, r.subject_name, ...(r.files || []).map(f => f.name)].join(' ').toLowerCase().includes(query)) &&
      (el('classFilter').value === 'all' || r.classId === el('classFilter').value) &&
      (el('formatFilter').value === 'all' || r.fileType === el('formatFilter').value));
  }
  function render() {
    const items = filtered();
    page = Math.min(page, Math.max(1, Math.ceil(items.length / 8)));
    const visible = items.slice((page - 1) * 8, page * 8);
    const formatIcon = t => t === 'video' ? 'video' : t === 'image' ? 'image' : t === 'deck' ? 'classes' : t === 'doc' ? 'documents' : 'file';
    const docCell = r => {
      const fmt = labels[r.fileType] || r.fileType || 'File';
      const metaParts = [fmt];
      if (r.fileName) metaParts.push(r.fileName);
      if (r.files?.length > 1) metaParts.push(`${r.files.length} files`);
      return `<div class="ngis-doc-cell"><span class="ngis-doc-icon">${icon(formatIcon(r.fileType))}</span><div class="ngis-doc-meta"><span class="ngis-doc-name" title="${esc(r.title)}">${esc(r.title)}</span><span class="ngis-doc-sub" title="${esc(metaParts.join(' · '))}">${esc(metaParts.join(' · '))}</span></div></div>`;
    };
    const isFiltered = Boolean(el('lessonSearch').value.trim() || el('classFilter').value !== 'all' || el('formatFilter').value !== 'all');
    const emptyMsg = isFiltered ? 'No matching records.' : 'No records found.';
    el('lessonsTbody').innerHTML = visible.map(r => `<tr data-lesson-id="${r.id}"><td data-mobile-role="primary" data-label="Document">${docCell(r)}</td><td data-label="Class">${esc(r.class_name)}</td><td class="col-subject" data-label="Subject">${esc(r.subject_name)}</td><td class="col-date ngis-col-date" data-label="Date">${esc(String(r.date || '').slice(0, 10) || '—')}</td><td class="col-views ngis-col-num" data-label="Views">${r.views == null ? '—' : Number(r.views)}</td><td class="ngis-col-actions table-actions" data-mobile-role="actions" data-label="Actions">${actionButtons(r)}</td></tr>`).join('') || `<tr><td colspan="6">${emptyMsg}</td></tr>`;
    hydrate(el('materialsTable'));
    if (paginator) paginator.update({totalItems:items.length, currentPage:page});
    else if (window.NGIS_PAGINATION) paginator = NGIS_PAGINATION.create({container:el('lessonsPaginationContainer'), totalItems:items.length, pageSize:8, currentPage:page, itemLabel:'materials', onPageChange:p => {page = p; render();}});
    el('kpiMaterialsCount').textContent = records.length;
    el('kpiCohortsCount').textContent = new Set(records.map(r => r.classId)).size;
    const verified = records.filter(r => r.views != null);
    el('kpiViewsCount').textContent = verified.length ? verified.reduce((sum, r) => sum + Number(r.views), 0) : '—';
    el('lessonSearchClear').hidden = !el('lessonSearch').value;
  }
  async function load() {
    loaded = false;
    el('reloadLessons').hidden = true;
    el('openUploadBtn').disabled = true;
    message('Loading lessons…');
    try {
      const [items, context] = await Promise.all([api('/api/lessons'), api('/api/lessons/context')]);
      records = items;
      classSubjects = new Map(context.classes.map(c => [c.id, c.subjects || context.subjects]));
      el('classFilter').innerHTML = '<option value="all">All Classes</option>' + context.classes.map(c => `<option value="${esc(c.id)}">${esc(c.name)}</option>`).join('');
      el('selectClassId').innerHTML = '<option value="">Choose class</option>' + context.classes.map(c => `<option value="${esc(c.id)}">${esc(c.name)}</option>`).join('');
      syncSubjects();
      loaded = true;
      const available = context.classes.some(c => (c.subjects || context.subjects).length);
      el('openUploadBtn').disabled = !available;
      message(available ? '' : 'No class or subject is assigned. Ask an administrator to update your teaching assignments.');
      render();
    } catch (error) { message(error.message + ' Use Reload Lessons to retry.', true); el('reloadLessons').hidden = false; }
  }
  function syncSubjects(selected = '') {
    const subjects = classSubjects.get(el('selectClassId').value) || [];
    el('selectSubjectId').innerHTML = '<option value="">Choose subject</option>' + subjects.map(s => `<option value="${esc(s)}">${esc(s)}</option>`).join('');
    el('selectSubjectId').value = selected;
  }
  function valid(file) {
    if (!/\.(pdf|docx?|pptx?|xlsx?|zip|mp4|mov|webm|png|jpe?g|gif|webp)$/i.test(file.name) || !file.size || file.size > 50 * 1024 * 1024) {
      el('lessonFormError').textContent = `“${file.name}” must be a supported file between 1 byte and 50MB. Choose another file.`;
      return false;
    }
    return true;
  }
  async function renderFiles() {
    const revision = ++renderRevision;
    const drop = el('dropzoneWrap'), list = el('attachedFilesList');
    list.inert = true;
    const hasFiles = files.length > 0;
    const changingMode = drop.classList.contains('is-collapsed') !== hasFiles;
    // Finish outgoing content before inserting its replacement.
    if (changingMode) {
      if (hasFiles) {
        drop.classList.add('is-collapsed');
        drop.inert = true;
      } else {
        list.classList.add('is-leaving');
      }
      await pause(250);
      if (revision !== renderRevision) return;
    } else if (list.children.length) {
      list.classList.add('is-leaving');
      await pause(250);
      if (revision !== renderRevision) return;
    }
    list.innerHTML = files.map((f, index) => `<div class="file-card"><div class="file-card-info">${icon('file')}<div><div class="file-card-name">${esc(f.name)}</div><small>${bytes(f.file?.size ?? f.size)}</small></div></div><div class="lesson-actions"><button type="button" data-replace="${index}" title="Replace file" aria-label="Replace ${esc(f.name)}">${icon('swapHorizontal')}</button><button type="button" data-remove="${index}" title="Remove file" aria-label="Remove ${esc(f.name)}">${icon('close')}</button></div></div>`).join('');
    list.classList.remove('is-leaving');
    list.inert = false;
    el('addFilesBtn').hidden = !hasFiles;
    el('uploadFileCount').textContent = hasFiles ? `${files.length} files` : '';
    if (!hasFiles) { drop.inert = false; drop.classList.remove('is-collapsed'); }
    hydrate(list);
  }
  function addFiles(selected) {
    el('lessonFormError').textContent = '';
    for (const file of selected) {
      if (files.length >= 20) { el('lessonFormError').textContent = 'Attach no more than 20 files.'; break; }
      if (valid(file) && !files.some(f => f.name === file.name && (f.file?.size ?? f.size) === file.size)) files.push({name:file.name, file});
    }
    renderFiles();
  }
  async function open(record = null) {
    if (!loaded || busy || opening || closing || NGIS_MODAL.current() === el('uploadModal')) return;
    opening = true;
    try {
      editing = record;
      el('uploadLessonForm').reset();
      el('lessonFormError').textContent = '';
      el('uploadModalTitle').textContent = record ? 'Edit Lesson' : 'Upload Lesson';
      el('uploadSubmitLabel').textContent = record ? 'Save Changes' : 'Upload Lesson';
      el('cancelLessonBtn').textContent = record ? 'Cancel Changes' : 'Cancel Upload';
      el('inputLessonTitle').value = record?.title || '';
      el('selectClassId').value = record?.classId || '';
      syncSubjects(record?.subjectId || '');
      if (record && !el('selectSubjectId').value) el('selectSubjectId').value = record.subject_name || '';
      const format = record?.fileType || 'pdf';
      document.querySelectorAll('[name=resource_format]').forEach(r => {r.checked = r.value === format;});
      files = (record?.files || []).map(f => ({...f}));
      // Legacy URL-only records cannot silently become fake uploaded files.
      if (record && !files.length) el('lessonFormError').textContent = 'This older lesson has no stored attachments. Attach files to save changes.';
      await renderFiles();
      NGIS_MODAL.open(el('uploadModal'), {persist:true, autoFocus:false, canClose:() => !busy});
    } finally {
      // Always release the opening guard so a transient failure (e.g. during
      // renderFiles or the modal enter animation) cannot permanently block
      // the Upload Lesson popup from opening again.
      opening = false;
    }
  }
  function close() {
    if (busy || closing || el('uploadModal').hidden) return;
    closing = true;
    files = [];
    editing = null;
    NGIS_MODAL.close(el('uploadModal'), true);
    setTimeout(() => {closing = false;}, reduced() ? 0 : 220);
  }
  async function submit(event) {
    event.preventDefault();
    if (busy || !el('uploadLessonForm').reportValidity()) return;
    if (!files.length) { el('lessonFormError').textContent = 'Attach at least one file.'; return; }
    const format = document.querySelector('[name=resource_format]:checked');
    if (!format) { el('lessonFormError').textContent = 'Choose a file type.'; return; }
    const data = new FormData();
    data.set('title', el('inputLessonTitle').value.trim());
    data.set('classId', el('selectClassId').value);
    data.set('subjectId', el('selectSubjectId').value);
    data.set('fileType', format.value);
    data.set('keepFiles', JSON.stringify(files.filter(f => f.id && !f.file).map(f => f.id)));
    files.filter(f => f.file).forEach(f => data.append('files', f.file));
    busy = true;
    el('uploadLessonForm').setAttribute('aria-busy', 'true');
    el('uploadModal').querySelectorAll('button, input, select').forEach(c => {c.disabled = true;});
    el('uploadSubmitLabel').textContent = 'Saving Lesson…';
    el('lessonFormError').textContent = '';
    try {
      const saved = await api('/api/lessons' + (editing ? `/${editing.id}` : ''), {method:editing ? 'PUT' : 'POST', body:data});
      records = [saved, ...records.filter(r => r.id !== saved.id)];
      busy = false;
      close();
      await pause(200);
      page = 1; render(); message('Lesson saved.');
    } catch (error) { el('lessonFormError').textContent = error.message; }
    finally {
      busy = false;
      el('uploadLessonForm').removeAttribute('aria-busy');
      el('uploadModal').querySelectorAll('button, input, select').forEach(c => {c.disabled = false;});
      el('uploadSubmitLabel').textContent = editing ? 'Save Changes' : 'Upload Lesson';
    }
  }
  async function remove(id) {
    const record = records.find(r => r.id === id);
    if (!record || busy) return;
    const confirmed = window.NGIS_UX ? await NGIS_UX.confirm({title:'Delete Lesson?', description:`Delete “${record.title}”? Students will lose access to its files.`, confirmLabel:'Delete Lesson', cancelLabel:'Keep Lesson', isDestructive:true, icon:'delete'}) : confirm('Delete this lesson and its files?');
    if (!confirmed) return;
    busy = true;
    const rows = [...document.querySelectorAll(`[data-lesson-id="${id}"]`)];
    rows.forEach(row => row.querySelectorAll('button').forEach(b => b.disabled = true));
    try {
      await api(`/api/lessons/${id}`, {method:'DELETE'});
      // Only animate removal once the server has confirmed deletion.
      await Promise.all(rows.map(row => window.NGIS_MOTION?.removeRecord ? NGIS_MOTION.removeRecord(row) : Promise.resolve()));
      records = records.filter(r => r.id !== id); render(); message('Lesson deleted.');
    } catch (error) { message(error.message, true); rows.forEach(row => row.querySelectorAll('button').forEach(b => b.disabled = false)); }
    finally { busy = false; }
  }
  window.openUploadModal = () => open();
  window.closeUploadModal = close;
  window.exportLessonsCSV = () => {
    const csv = [['Title','Class','Subject','File Type','Views'], ...filtered().map(r => [r.title,r.class_name,r.subject_name,labels[r.fileType],r.views ?? ''])].map(row => row.map(value => `"${String(value ?? '').replace(/^[=+@-]/, "'$&").replace(/"/g, '""')}"`).join(',')).join('\r\n');
    const url = URL.createObjectURL(new Blob([csv], {type:'text/csv;charset=utf-8'}));
    const link = document.createElement('a'); link.href = url; link.download = 'ngis-lessons.csv'; link.click(); URL.revokeObjectURL(url);
  };
  function init() {
    el('reloadLessons').addEventListener('click', load);
    ['lessonSearch','classFilter','formatFilter'].forEach(id => el(id).addEventListener(id === 'lessonSearch' ? 'input' : 'change', () => {page = 1; render();}));
    el('lessonSearchClear').addEventListener('click', () => {el('lessonSearch').value = ''; page = 1; render(); el('lessonSearch').focus();});
    el('resetFilters').addEventListener('click', () => {el('lessonSearch').value = ''; el('classFilter').value = 'all'; el('formatFilter').value = 'all'; page = 1; render();});
    el('uploadLessonForm').addEventListener('submit', submit);
    el('selectClassId').addEventListener('change', () => syncSubjects());
    el('lessonFileInput').addEventListener('change', event => {addFiles(event.target.files); event.target.value = '';});
    el('addFilesBtn').addEventListener('click', () => el('lessonFileInput').click());
    const drop = el('lessonDropzone');
    drop.addEventListener('click', () => el('lessonFileInput').click());
    drop.addEventListener('keydown', e => {if (e.key === 'Enter' || e.key === ' ') {e.preventDefault(); el('lessonFileInput').click();}});
    ['dragover','drop'].forEach(name => drop.addEventListener(name, e => {e.preventDefault(); if (name === 'drop') addFiles(e.dataTransfer.files);}));
    let replacement = -1;
    el('lessonReplaceInput').addEventListener('change', e => {
      const file = e.target.files[0];
      if (file && replacement >= 0 && valid(file)) {files[replacement] = {name:file.name, file}; renderFiles();}
      replacement = -1; e.target.value = '';
    });
    el('attachedFilesList').addEventListener('click', e => {
      const replace = e.target.closest('[data-replace]'), remove = e.target.closest('[data-remove]');
      if (replace) {replacement = Number(replace.dataset.replace); el('lessonReplaceInput').click();}
      if (remove) {files.splice(Number(remove.dataset.remove), 1); renderFiles();}
    });
    document.querySelector('.tp-table-card').addEventListener('click', e => {
      const edit = e.target.closest('[data-edit]'), del = e.target.closest('[data-delete]');
      if (edit) open(records.find(r => r.id === Number(edit.dataset.edit)));
      if (del) remove(Number(del.dataset.delete));
    });
    el('uploadModal').addEventListener('click', e => {if (e.target === el('uploadModal') || e.target.classList.contains('ngis-modal-scrim') || e.target.closest('[data-lesson-close]')) close();});
    load();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
