/* Development-only controls. Never loaded by a production portal page. */
(function(window,document){
  'use strict';
  document.addEventListener('DOMContentLoaded',function(){
    const design=window.NGIS_UPLOAD_DESIGN;if(!design)return;
    const mount=document.getElementById('snapshotMount');let snapshot;
    function show(state){
      if(snapshot)snapshot.element.remove();
      snapshot=design.card({snapshot:true,state,progress:68,filename:document.getElementById('longFilename').checked?'Academic_Report_Grade_12_Semester_One_2026_English_Department_Final_Reviewed_Copy.pdf':'Academic_Report.pdf'});
      snapshot.element.classList.add('uf-design-snapshot');mount.appendChild(snapshot.element);
      document.querySelectorAll('button[data-state]').forEach(button=>{const selected=button.dataset.state===state;button.classList.toggle('is-selected',selected);button.setAttribute('aria-pressed',String(selected));});
    }
    const icons={success:'upload',error:'warning',multiple:'documents',partial:'documents',slow:'clock',unknown:'refresh',retry:'refresh'};
    Object.keys(design.scenarios).forEach(key=>{
      const scenario=design.scenarios[key],button=document.createElement('button');button.type='button';button.className='lab-scenario';button.dataset.demo=key;
      button.innerHTML='<span data-ngis-icon="'+icons[key]+'" aria-hidden="true"></span><span class="lab-scenario-label"></span><span class="lab-scenario-duration"></span>';
      button.querySelector('.lab-scenario-label').textContent=scenario.label;button.querySelector('.lab-scenario-duration').textContent=scenario.duration/1000+' sec';
      button.addEventListener('click',()=>{document.getElementById('demoStatus').textContent='Demo running';design.demo(key,{longFilename:document.getElementById('longFilename').checked,onComplete:()=>{document.getElementById('demoStatus').textContent='Ready to preview';}});});
      document.getElementById('scenarioList').appendChild(button);
    });
    document.querySelectorAll('button[data-state]').forEach(button=>button.addEventListener('click',()=>show(button.dataset.state)));
    document.getElementById('longFilename').addEventListener('change',()=>show('uploading'));
    document.getElementById('portalContext').addEventListener('change',event=>{document.getElementById('contextLabel').textContent=event.target.value+' Portal · same component across every portal';});
    show('uploading');if(window.NGIS)(window.NGIS.hydrateIcons||window.NGIS.hydrate)(document);
  });
})(window,document);
