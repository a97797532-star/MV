/* REAL-IAD 5-view GUI: front-end simulator only. No AI inference is performed. */
(() => {
  'use strict';
  const CAMERAS = ['C1','C2','C3','C4','C5'];
  const DEFAULT_URL = 'http://192.168.20.164:8000';
  const SCENE = './assets/inspection-cell-still.png';
  const $ = (s) => document.querySelector(s);
  const $$ = (s) => [...document.querySelectorAll(s)];
  const state = {
    page: 'intro', view: 2, scenario: 'ng', busy: false, introBusy: false,
    completed: 0, result: null, scores: null, uploads: {}, urls: [],
    history: readHistory(), serverStatus: 'unknown', endpoints: [],
  };
  function readHistory() {
    try { const d=JSON.parse(localStorage.getItem('real_iad_demo_history_v1')||'[]'); return Array.isArray(d)?d.slice(0,30):[]; }
    catch{return []}
  }
  function saveHistory(){try{localStorage.setItem('real_iad_demo_history_v1',JSON.stringify(state.history.slice(0,30)))}catch{}}
  const esc = (s) => String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  function formatTime(){return new Date().toLocaleTimeString('ko-KR',{hour12:false})}
  function tickClock(){if($('#clock')) $('#clock').textContent=formatTime()}
  function setPage(page) {
    state.page=page;
    $('#intro').classList.toggle('hidden',page!=='intro');
    $('#workspace').classList.toggle('hidden',page==='intro');
    if(page==='intro') return;
    for(const btn of $$('.nav-button')) btn.classList.toggle('active',btn.dataset.page===page);
    for(const el of $$('.page')) el.classList.toggle('active',el.id===`page-${page}`);
    $('#breadcrumb-page').textContent=({inspect:'AI INSPECTION STUDIO',history:'INSPECTION RECORDS',system:'API CONNECTIVITY'})[page]||page;
    if(page==='history') renderHistory();
  }
  function setIntroProgress(progress) {
    $('#intro-progress').style.width=`${progress}%`;
    $('#intro-progress-number').textContent=String(Math.round(progress)).padStart(2,'0');
    const n=Math.min(5,Math.floor(progress/20));
    const captions=['READY / CALIBRATING','CAMERA INPUT INITIALIZED','MULTI-VIEW ACQUISITION','FEATURE RECONSTRUCTION','INSPECTION SYNCHRONIZED','SEQUENCE COMPLETE'];
    $('#scene-bottomline').innerHTML=`${captions[n]} <span>${String(n).padStart(2,'0')} / 05</span>`;
    $$('.camera-sequence span').forEach((el,i)=>{el.classList.toggle('done',i<n);el.classList.toggle('active',i===n&&n<5)});
    $$('.cam-pip').forEach((el,i)=>el.classList.toggle('active',i===n&&n<5));
    $('#scanner-scene').classList.toggle('scanning',progress>2&&progress<98);
  }
  function startIntro() {
    if(state.introBusy) return;
    state.introBusy=true; $('#intro-start').disabled=true;
    $('#intro-start').textContent='● INSPECTION INITIALIZING…';
    const started=performance.now(), duration=6500;
    let timer=setInterval(()=>{
      const progress=Math.min(100,100*(performance.now()-started)/duration);
      setIntroProgress(progress);
      if(progress>=100){clearInterval(timer);state.introBusy=false;$('#intro-start').disabled=false;$('#intro-start').innerHTML='<span class="play-arrow">▶</span> 5시점 검사 시퀀스 체험';setPage('inspect');runSimulation();}
    },85);
  }
  function stopIntroToInspect(){state.introBusy=false;setPage('inspect')}
  function syntheticScores(){ return state.scenario==='ng'?[.061,.087,.913,.104,.072]:[.061,.087,.134,.104,.072] }
  function cameraData(index){
    const score=state.scores ? state.scores[index] : null;
    const measured=score!==null && index<state.completed;
    return {score,measured,ng: measured&&score>=.60,ok:measured&&score<.60};
  }
  function renderCameraStrip(){
    const container=$('#camera-strip');container.innerHTML='';
    CAMERAS.forEach((cam,i)=>{
      const d=cameraData(i), card=document.createElement('button');
      card.type='button'; card.className='view-card'+(i===state.view?' selected':'');card.setAttribute('aria-label',`${cam} 시점 선택`);card.setAttribute('aria-pressed',String(i===state.view));
      const preview=document.createElement('div');preview.className='thumb';
      const im=document.createElement('img');im.alt=`${cam} ${state.uploads[cam]?'사용자 업로드 이미지':'연출용 공통 이미지'}`;im.src=state.uploads[cam]?.url||SCENE;
      // Visual variation is a crop effect only, not a claim of true multi-angle acquisition.
      if(!state.uploads[cam])im.style.objectPosition=["45% 57%","50% 62%","50% 52%","55% 61%","53% 48%"][i];
      preview.appendChild(im);
      const demo=document.createElement('span');demo.className='demo-icon';demo.textContent=state.uploads[cam]?'USER IMG':'DEMO';preview.appendChild(demo);
      const meta=document.createElement('div');meta.className='view-meta';const name=document.createElement('strong');name.textContent=cam;const stat=document.createElement('span');stat.className=d.ng?'ng':d.ok?'ok':'';stat.textContent=d.ng?'NG':d.ok?'OK':state.busy&&i===state.completed?'SCAN':'—';meta.append(name,stat);
      card.append(preview,meta);card.addEventListener('click',()=>chooseView(i));container.appendChild(card);
    });
  }
  function renderScores(){
    const el=$('#score-grid');el.innerHTML='';
    CAMERAS.forEach((cam,i)=>{
      const d=cameraData(i), card=document.createElement('div');card.className='score-card'+(i===state.view?' selected':'');
      const value=d.measured?d.score.toFixed(3):'—';
      card.innerHTML=`<div class="score-header"><span>${cam}</span><em class="${d.ng?'ng':d.ok?'ok':''}">${d.ng?'NG':d.ok?'OK':'—'}</em></div><div class="score-value ${d.ng?'ng':''}">${value}</div><div class="score-track"><div class="${d.ng?'ng':''}" style="width:${d.measured?Math.min(100,d.score*100):0}%"></div></div>`;
      el.appendChild(card);
    });
  }
  function chooseView(i){state.view=i;renderViews();}
  function renderViews(){
    const cam=CAMERAS[state.view];const uploaded=state.uploads[cam];
    renderCameraStrip();renderScores();
    $('#selected-camera-label').textContent=`CURRENT VIEW / ${cam}`;
    $('#current-view').textContent=cam;
    $('#selected-score').textContent=cameraData(state.view).measured?state.scores[state.view].toFixed(3):'—';
    const src=uploaded?.url||SCENE;
    for(const id of ['analysis-image','heatmap-image','detect-image']) $("#"+id).src=src;
    $('#origin-tag').textContent=uploaded?'USER UPLOAD':'DEMO SAMPLE';
    $('#upload-warning').classList.toggle('hidden',!uploaded);
    // Critically, never display synthetic heatmaps/detections on user-uploaded images.
    const demoOverlay=Boolean(!uploaded&&state.result&&state.scenario==='ng'&&state.view===2);
    $('#heatmap-overlay').classList.toggle('show',demoOverlay);
    $('#defect-box').classList.toggle('show',demoOverlay);
    $('#heatmap-stage').classList.toggle('mapped',!uploaded);
    $('#remove-view').disabled=!uploaded;
  }
  function renderSummary(){
    const done=state.completed;
    $$('#scan-steps span').forEach((el,i)=>{const d=cameraData(i);el.classList.toggle('done',d.measured&&!d.ng);el.classList.toggle('ng',d.ng)});
    $('#scan-progress').style.width=`${done*20}%`;
    $('#scan-progress-caption').textContent=state.busy?`SCANNING CHANNEL ${Math.min(5,done+1)} / 5`:state.result?'DEMO INSPECTION COMPLETE':'READY / AWAITING DEMO';
    const banner=$('#result-state'),out=state.result;
    banner.className='result-state '+(out?out.toLowerCase():'ready');
    $('#result-icon').textContent=out==='NG'?'✕':out==='OK'?'✓':'◎';
    $('#result-label').textContent=out==='NG'?'NG / 이상 감지':out==='OK'?'OK / 정상':'검사 대기';
    $('#result-subtitle').textContent=out?'시뮬레이션 결과 · 실제 AI 판정 아님':state.busy?'5시점 모의 검사 진행 중':'모의 검사를 실행하세요';
    $('#max-score').textContent=out?Math.max(...state.scores).toFixed(3):'—';
    $('#defect-count').textContent=out?(out==='NG'?'1건 · 모의':'0건 · 모의'):'—';
    $('#run-demo').disabled=state.busy;
    $('#restart-demo').disabled=state.busy;
    $('#run-demo').textContent=state.busy?'● 시뮬레이션 진행 중':'▶ 검사 시뮬레이션';
    $('#scenario').disabled=state.busy;
  }
  function renderAll(){renderViews();renderSummary()}
  let scanTimer=null;
  function runSimulation(){
    if(state.busy) return;
    state.busy=true;state.result=null;state.scores=syntheticScores();state.completed=0;state.view=2;
    renderAll();
    // It is a deterministic UI demonstration. No backend or model is contacted.
    scanTimer=setInterval(()=>{
      state.completed=Math.min(5,state.completed+1);
      renderAll();
      if(state.completed===5){
        clearInterval(scanTimer);scanTimer=null;state.busy=false;
        state.result=Math.max(...state.scores)>=.6?'NG':'OK';
        state.view=state.result==='NG'?2:0;
        const now=new Date();
        state.history.unshift({id:`D-${now.getTime()}`,timestamp:now.toLocaleString('ko-KR'),result:state.result,max:Math.max(...state.scores).toFixed(3),scenario:state.scenario});
        state.history=state.history.slice(0,30);saveHistory();
        renderAll();
      }
    },480);
  }
  function resetDemo(){
    if(scanTimer){clearInterval(scanTimer);scanTimer=null;}
    state.busy=false;state.completed=0;state.result=null;state.scores=null;state.view=2;renderAll();
  }
  function addUpload(file){
    if(!file||!file.type.startsWith('image/')){alert('이미지 파일을 선택하세요.');return;}
    if(file.size>20*1024*1024){alert('이미지 파일은 20MB 이하만 허용됩니다.');return;}
    const cam=CAMERAS[state.view];if(state.uploads[cam])URL.revokeObjectURL(state.uploads[cam].url);
    state.uploads[cam]={name:file.name,url:URL.createObjectURL(file)};
    resetDemo();
  }
  function removeUpload(){const cam=CAMERAS[state.view];if(state.uploads[cam]){URL.revokeObjectURL(state.uploads[cam].url);delete state.uploads[cam];renderAll();}}
  function renderHistory(){
    const el=$('#history-list');el.innerHTML='';
    if(!state.history.length){el.innerHTML='<div class="empty-state">기록된 모의 검사가 없습니다.<br/>AI 검사 스튜디오에서 시뮬레이션을 실행해 보세요.</div>';return;}
    state.history.forEach(row=>{
      const item=document.createElement('div');item.className='history-row';
      item.innerHTML=`<span>${esc(row.id)}</span><strong class="hist-${esc(row.result.toLowerCase())}">${esc(row.result)}</strong><span>최대 점수 ${esc(row.max)}</span><span>${esc(row.timestamp)}</span><em>SIMULATION</em>`;
      el.appendChild(item);
    });
  }
  async function checkServer(){
    if(state.serverStatus==='checking')return;
    const addr=$('#backend-url').value.trim().replace(/\/+$/,'');
    try{const target=new URL(addr);if(!['http:','https:'].includes(target.protocol))throw new Error('http 또는 https 주소를 입력하세요.');}
    catch(e){$('#connection-output').textContent='주소 확인 필요: '+e.message;return;}
    state.serverStatus='checking';$('#check-server').disabled=true;$('#check-server').textContent='연결 확인 중…';
    $('#connection-output').textContent='실제 FastAPI OpenAPI 스키마 요청 중…';
    const origin=location.protocol==='file:'?addr+'/openapi.json':addr===DEFAULT_URL?'/backend/openapi.json':addr+'/openapi.json';
    const start=performance.now();
    try{
      const ctrl=new AbortController();const timeout=setTimeout(()=>ctrl.abort(),7500);
      let response;
      try{response=await fetch(origin,{signal:ctrl.signal,cache:'no-store'});}finally{clearTimeout(timeout)}
      if(!response.ok)throw new Error(`HTTP ${response.status}`);
      const spec=await response.json();if(!spec.openapi||typeof spec.paths!=='object')throw new Error('OpenAPI 형식이 아닙니다.');
      state.endpoints=Object.entries(spec.paths).flatMap(([path,methods])=>Object.keys(methods).filter(m=>['get','post','put','patch','delete'].includes(m)).map(method=>({method,path})));
      const ms=Math.round(performance.now()-start);
      state.serverStatus='connected';$('#connection-output').textContent=`FastAPI 응답 확인: ${spec.info?.title||'API'} · ${state.endpoints.length}개 엔드포인트 · ${ms}ms`;
      $('#server-mini').textContent='● API 연결 확인';
      $('#server-mini').style.color='#7ce0b2';
      $('#server-status-badge').textContent='연결 확인';$('#server-status-badge').className='unknown-badge ok';
      renderEndpoints();
    }catch(error){
      state.serverStatus='error';state.endpoints=[];
      $('#server-mini').textContent='● API 연결 실패';$('#server-mini').style.color='#f09098';
      $('#server-status-badge').textContent='연결 실패';$('#server-status-badge').className='unknown-badge error';
      $('#connection-output').textContent=`연결 실패: ${error.message}. 서버 주소, 실행 여부, 포트, Vite 프록시 및 CORS를 확인하세요.`;
      renderEndpoints();
    }finally{$('#check-server').disabled=false;$('#check-server').textContent='연결 테스트'}
  }
  function renderEndpoints(){const el=$('#endpoint-list');el.innerHTML='';if(!state.endpoints.length){el.textContent='조회 가능한 엔드포인트가 없습니다.';return}
    state.endpoints.forEach(({method,path})=>{const r=document.createElement('div');r.className='api-row';const a=document.createElement('strong');a.textContent=method.toUpperCase();const b=document.createElement('span');b.textContent=path;r.append(a,b);el.appendChild(r)});
  }
  $('#intro-start').addEventListener('click',startIntro);
  $('#intro-skip').addEventListener('click',stopIntroToInspect);
  $('#back-intro').addEventListener('click',()=>{if(state.busy)resetDemo();setIntroProgress(0);setPage('intro')});
  for(const nav of $$('.nav-button'))nav.addEventListener('click',()=>setPage(nav.dataset.page));
  $('#run-demo').addEventListener('click',runSimulation);
  $('#restart-demo').addEventListener('click',resetDemo);
  $('#scenario').addEventListener('change',e=>{state.scenario=e.target.value;resetDemo()});
  $('#upload-view').addEventListener('click',()=>$('#file-input').click());
  $('#file-input').addEventListener('change',e=>{const f=e.target.files?.[0];if(f)addUpload(f);e.target.value=''});
  $('#remove-view').addEventListener('click',removeUpload);
  $('#clear-history').addEventListener('click',()=>{state.history=[];saveHistory();renderHistory()});
  $('#check-server').addEventListener('click',checkServer);
  window.addEventListener('beforeunload',()=>Object.values(state.uploads).forEach(e=>URL.revokeObjectURL(e.url)));
  tickClock();setInterval(tickClock,1000);renderAll();setIntroProgress(0);
  // A documented test-only hook: UI smoke tests can inspect, but do not depend on this in production.
  window.__REAL_IAD_DEMO__={getState:()=>({page:state.page,completed:state.completed,result:state.result,view:CAMERAS[state.view],history:state.history.length,serverStatus:state.serverStatus}),startDemo:()=>{setPage('inspect');runSimulation();}};
})();
