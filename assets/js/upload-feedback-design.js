/* Frontend review candidate. No requests, storage, File objects or live hooks.
   Only the isolated preview page loads this file. */
(function (window, document) {
  'use strict';
  if (window.NGIS_UPLOAD_DESIGN) return;
  const ease = 'cubic-bezier(.22,1,.36,1)';
  const timing = Object.freeze({entrance:350,exit:250,resultEntrance:400,check:600,successHold:1800,close:300,normal:6000,slow:11000});
  const scenarios = Object.freeze({
    success:{label:'Test Successful Upload',duration:timing.normal},
    error:{label:'Test Failed Upload',duration:timing.normal,fail:true},
    multiple:{label:'Test Multiple Files',duration:timing.normal,count:12},
    partial:{label:'Test Multiple-file Failure',duration:timing.normal,count:12,fail:true,failed:2},
    slow:{label:'Test Slow Upload',duration:timing.slow},
    unknown:{label:'Test Unknown Progress',duration:timing.normal,unknown:true},
    retry:{label:'Test Retry Recovery',duration:timing.normal,fail:true}
  });
  let active = null;
  const reduced = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  function animate(el, frames, duration) {
    if (reduced() || !el.animate) return Promise.resolve();
    return el.animate(frames,{duration,easing:ease,fill:'both'}).finished.catch(() => {});
  }
  function symbol(state) {
    if (state === 'success') return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path class="uf-design-check" d="m5 12 4 4L19 6"/></svg>';
    if (state === 'error') return '<span data-ngis-icon="warning"></span>';
    return '<span data-ngis-icon="upload"></span>';
  }
  function formatBytes(bytes) { return (Math.max(0,bytes) / 1048576).toFixed(1) + ' MB'; }
  function card(options) {
    options = options || {};
    const el = document.createElement('section');
    el.className = 'uf-design-card'; el.tabIndex = -1;
    el.innerHTML = '<div class="uf-design-content"><div class="uf-design-art" aria-hidden="true"><svg class="uf-design-ring" viewBox="0 0 88 88"><circle class="uf-design-track" cx="44" cy="44" r="40"/><circle class="uf-design-arc" cx="44" cy="44" r="40"/></svg><span class="uf-design-symbol"></span></div><h2 aria-live="polite" aria-atomic="true"></h2><p class="uf-design-file"></p><div class="uf-design-meter"><div class="uf-design-bar" role="progressbar" aria-label="Upload progress" aria-valuemin="0" aria-valuemax="100"><span></span></div><div class="uf-design-meta"><span class="uf-design-bytes"></span><span class="uf-design-percent"></span></div></div><p class="uf-design-message"></p><div class="uf-design-actions"></div></div>';
    const content = el.querySelector('.uf-design-content');
    let state = '', value = Object.assign({state:'uploading',filename:'Academic_Report.pdf',fileCount:1,totalBytes:4404019,progress:0},options);
    function action(label,callback,primary) {
      const btn = document.createElement('button'); btn.type='button';btn.textContent=label;
      if (primary) btn.className='uf-design-primary';
      btn.addEventListener('click',callback);return btn;
    }
    function progress() {
      const unknown = value.progress == null;
      const pct = unknown ? 0 : Math.max(0,Math.min(100,value.progress));
      el.classList.toggle('is-indeterminate',unknown);
      const bar = el.querySelector('.uf-design-bar');
      if (unknown) bar.removeAttribute('aria-valuenow'); else bar.setAttribute('aria-valuenow',String(Math.round(pct)));
      bar.firstElementChild.style.width = unknown ? '' : pct + '%';
      el.querySelector('.uf-design-arc').style.strokeDashoffset = String(251.327*(1-pct/100));
      el.querySelector('.uf-design-percent').textContent = unknown ? '' : Math.round(pct) + '%';
      el.querySelector('.uf-design-bytes').textContent = unknown ? 'Upload in progress' : formatBytes(value.totalBytes*pct/100) + ' of ' + formatBytes(value.totalBytes);
      if (value.state==='uploading' && value.fileCount>1) el.querySelector('.uf-design-file').textContent = unknown ? value.fileCount + ' files' : Math.min(value.fileCount,Math.floor(pct/100*value.fileCount)) + ' of ' + value.fileCount + ' files';
    }
    function paint(next) {
      value=Object.assign(value,next); const changed=state!==value.state;state=value.state;
      el.dataset.state=state;el.setAttribute('aria-busy',String(state==='uploading'));
      const icon=el.querySelector('.uf-design-symbol');
      if(changed){icon.innerHTML=symbol(state);if(window.NGIS)(window.NGIS.hydrateIcons||window.NGIS.hydrate)(icon);}
      const ring=el.querySelector('.uf-design-ring');
      if(state==='uploading')ring.removeAttribute('hidden');else ring.setAttribute('hidden','');
      el.querySelector('h2').textContent=value.title || (state==='uploading'?(value.fileCount>1?'Uploading files...':'Uploading file...'):state==='success'?(value.fileCount>1?value.fileCount+' files uploaded':'Upload successful'):'Upload failed');
      el.querySelector('.uf-design-file').textContent=value.fileCount>1 ? value.fileCount+' files' : value.filename;
      el.querySelector('.uf-design-meter').hidden=state!=='uploading';
      const message=el.querySelector('.uf-design-message');
      message.textContent=state==='error'?(value.message||'Check your connection and try again.'):'';message.hidden=!message.textContent;
      const actions=el.querySelector('.uf-design-actions');actions.replaceChildren();
      if(!value.snapshot){
        if(state==='error') {actions.appendChild(action('Cancel Upload',value.onCancel));if(value.onRetry)actions.appendChild(action('Try Again',value.onRetry,true));}
        else if(state==='uploading'&&value.onCancel) actions.appendChild(action('Cancel Preview',value.onCancel));
      }
      actions.hidden=!actions.children.length;
      progress();
    }
    paint(value);
    return {element:el,content,paint,progress(next){value.progress=next;progress();},value:()=>Object.assign({},value)};
  }
  function open(options) {
    options=options||{};
    if(active)active.dispose();
    const returnFocus=document.activeElement;
    const root=document.createElement('div');root.className='uf-design-overlay';root.setAttribute('role','dialog');root.setAttribute('aria-modal','true');root.setAttribute('aria-label','Upload preview');
    const view=card(options);root.appendChild(view.element);document.body.appendChild(root);
    if(view.element.getBoundingClientRect&&view.element.style.setProperty)view.element.style.setProperty('--uf-design-stable-height',view.element.getBoundingClientRect().height+'px');
    const adapter=window.NGIS_MODAL ? window.NGIS_MODAL.adopt(root,{box:view.element,disableEsc:true,autoFocus:false}) : null;
    if(!adapter&&window.NGIS_SCROLL_LOCK)window.NGIS_SCROLL_LOCK.acquire('upload-design');
    let closed=false,version=0,frame=null,hold=null;
    function cancelActivity(){if(frame!==null)window.cancelAnimationFrame(frame);frame=null;if(hold!==null)window.clearTimeout(hold);hold=null;}
    function dispose(){if(closed)return;closed=true;version++;cancelActivity();root.remove();if(adapter)adapter.release();else if(window.NGIS_SCROLL_LOCK)window.NGIS_SCROLL_LOCK.release('upload-design');if(active===handle)active=null;}
    async function close(){if(closed)return;const own=++version;cancelActivity();await animate(root,[{opacity:1},{opacity:0}],timing.close);if(own!==version||closed)return;dispose();if(options.onComplete)options.onComplete();if(returnFocus&&returnFocus.isConnected&&returnFocus.focus)returnFocus.focus({preventScroll:true});}
    async function state(next) {
      if(closed)return false;
      const own=++version;
      cancelActivity();
      view.element.querySelectorAll('button').forEach(button=>{button.disabled=true;});
      await animate(view.content,[{opacity:1,transform:'translateY(0)'},{opacity:0,transform:'translateY(-12px)'}],timing.exit);
      if(closed||own!==version)return false;
      view.paint(next);
      await animate(view.content,[{opacity:0,transform:'translateY(12px)'},{opacity:1,transform:'translateY(0)'}],timing.resultEntrance);
      if(closed||own!==version)return false;
      if(next.state==='success')hold=window.setTimeout(close,timing.successHold);
      return true;
    }
    const handle={state,close,dispose,progress:value=>{if(!closed)view.progress(value);},run(scenario){
      if(closed)return;cancelActivity();const runVersion=++version;const config=typeof scenario==='string'?scenarios[scenario]:scenario;
      if(!config)return;
      view.paint({state:'uploading',title:'',message:'',progress:config.unknown?null:0});
      const start=window.performance.now();
      function step(now){if(closed||runVersion!==version)return;const fraction=Math.max(0,Math.min(1,(now-start)/config.duration));
        const pct=(1-Math.pow(1-fraction,1.4))*(config.fail?68:100);
        if(!config.unknown)view.progress(pct);
        if(fraction<1)frame=window.requestAnimationFrame(step);
        else {frame=null;state({state:config.fail?'error':'success',message:config.failed?config.failed+' files could not be uploaded. Try the remaining files again.':''});}
      }
      frame=window.requestAnimationFrame(step);
    }};
    active=handle;view.element.focus({preventScroll:true});
    animate(root,[{opacity:0},{opacity:1}],timing.entrance);
    return handle;
  }
  function demo(name,options){
    options=options||{};const config=scenarios[name]||scenarios.success;let handle;
    const filename=options.longFilename?'Academic_Report_Grade_12_Semester_One_2026_English_Department_Final_Reviewed_Copy.pdf':options.filename||'Academic_Report.pdf';
    const settings={filename,fileCount:config.count||1,totalBytes:config.count?25165824:4404019,progress:config.unknown?null:0,onCancel:()=>handle.close(),onRetry:()=>{handle.state({state:'uploading',message:'',progress:0}).then(changed=>{if(changed)handle.run(Object.assign({},config,{fail:false,failed:0}));});},onComplete:options.onComplete};
    handle=open(settings);handle.run(config);return handle;
  }
  window.NGIS_UPLOAD_DESIGN={card,open,demo,scenarios,timing,cancel:()=>{if(active)active.dispose();}};
  document.addEventListener('ngis:page-destroy',()=>{if(active)active.dispose();});
})(window,document);
