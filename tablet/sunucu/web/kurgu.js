'use strict';

function kurguApprovedSources(jobs) {
  return jobs.filter(job => ['Onaylandı','Devredildi'].includes(job.state) && job.versions[0]?.asset &&
    /\.wav$/i.test(job.versions[0].asset_name || ''));
}

function kurguSourcePicker(jobs) {
  return studioSelect(jobs.map(job => [job.id, job.title + ' · v' + job.versions[0].version + ' · ' + job.versions[0].asset_name]));
}

async function kurguReadFile(control, json = false) {
  const file = control.files[0];
  if (!file) return null;
  if (file.size > 64000) throw new Error('Döküm/referans en çok 64 KB olabilir.');
  const text = await file.text();
  return json ? JSON.parse(text) : text;
}

function kurguSubtitleControls(work, jobs, refresh) {
  const section = companyDetails('KURGU-02 · Zamanlanmış altyazı');
  section.append(element('p', 'Doğruladığın döküm ses enerjisine hizalanır. Otomatik konuşma tanıma yapılmaz; kredi ve dış servis kullanılmaz. Her konuşma aralığı ayrı paragraf olmalı.'));
  const approved = kurguApprovedSources(jobs);
  if (!approved.length) { section.append(element('p', 'Önce bir WAV ses teslimini denetle ve onayla.')); return section; }
  const source = kurguSourcePicker(approved);
  const transcript = studioControl('textarea', {required:true, maxLength:6000, rows:4});
  const transcriptFile = studioControl('input', {type:'file', accept:'.txt'});
  const referenceFile = studioControl('input', {type:'file', accept:'.json'});
  let pending;
  const form = studioForm('Altyazıyı yerelde üret ve kaydet', async () => {
    const selected = approved.find(job => job.id === source.value);
    const payload = {work:work.id, source:{job:selected.id, version:selected.versions[0].version}, transcript:transcript.value,
      reference:await kurguReadFile(referenceFile,true)};
    const signature = JSON.stringify(payload);
    if (pending?.signature !== signature) pending = {signature,request_id:newRequestId()};
    const result = await api('/api/ajan-kurgu02', {...payload,request_id:pending.request_id});
    notify(result.report.status === 'Hazır' ? 'KURGU-02 kaydedildi; bağımsız değerlendirme bekliyor.' : result.report.error, result.report.status !== 'Hazır');
    await refresh();
  });
  transcriptFile.addEventListener('change', () => studioAction(form.action, async () => { transcript.value = await kurguReadFile(transcriptFile) || ''; }));
  form.form.append(studioField('Altyazı için onaylı WAV',source),studioField('Döküm TXT dosyası',transcriptFile),
    studioField('Doğrulanmış konuşma dökümü',transcript),studioField('Bağımsız zamanlı referans JSON (isteğe bağlı)',referenceFile),form.action);
  section.append(form.form);return section;
}

function kurguMediaResult(run) {
  const report = run.media_evidence;
  const panel = companyDetails(report.task + ' · Çıktılar ve teknik kanıt · ' + report.status);
  panel.append(element('p', report.limitations));
  if (report.error) panel.append(element('p', report.error));
  const summary = element('pre',run.output);summary.style.whiteSpace='pre-wrap';summary.style.overflowWrap='anywhere';panel.append(summary);
  for (const output of report.outputs) {
    panel.append(studioButton('İndir · ' + output.name, () => downloadWorkAsset(output.asset,output.name)));
    if (output.name.endsWith('.html')) panel.append(studioButton('Sesli kaba kurgu önizlemesini aç', async () => {
      await kurguPreview(report,panel);
    }));
  }
  const measurements = companyDetails('Kaynak sürümleri, okuma ve ölçüm günlüğü');
  const raw=element('pre',JSON.stringify(report,null,2));raw.style.whiteSpace='pre-wrap';raw.style.overflowWrap='anywhere';measurements.append(raw);panel.append(measurements);
  panel.append(studioButton(report.task + ' kanıtını JSON indir', () => downloadBlob(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}),report.task+'-'+run.id+'.json')));
  return panel;
}

async function kurguPreview(report,panel) {
  const existing=panel.querySelector('.kurgu-preview');if(existing){existing.scrollIntoView();return;}
  const output=report.outputs.find(file=>file.name.endsWith('.wav'));
  const response=await fetch(queryPath('/api/eser-indir',{id:output.asset}),{headers:{Authorization:'Bearer '+token}});
  if(!response.ok)throw new Error('Kurgu sesi açılamadı.');
  const url=URL.createObjectURL(new Blob([await response.arrayBuffer()],{type:'audio/wav'}));
  const box=element('section','','kurgu-preview'),canvas=studioControl('canvas',{width:320,height:180});
  canvas.style.maxWidth='100%';const audio=studioControl('audio',{controls:true,src:url,preload:'metadata'});audio.style.maxWidth='100%';
  const note=element('p'),buttons=element('div'),ctx=canvas.getContext('2d');
  const draw=()=>{const ms=audio.currentTime*1000,s=report.segments.find(s=>s.output_in_ms<=ms&&ms<s.output_out_ms);
    canvas.dataset.speaker=s?s.speaker:'pause';ctx.fillStyle=s?({A:'#264653',B:'#49345b',C:'#496047'}[s.speaker]):'#1a222c';ctx.fillRect(0,0,320,180);
    ctx.fillStyle='#fff';ctx.font='22px sans-serif';ctx.fillText(s?'Konuşmacı '+s.speaker:'Planlı duraklama / bitiş',12,60);
    ctx.font='14px sans-serif';ctx.fillText(s?s.name.slice(0,35):'',12,92);ctx.fillText((ms/1000).toFixed(2)+' sn',12,125);
    note.textContent=s?s.reason:'Planlı duraklama / bitiş';};
  for(const s of report.segments)buttons.append(studioButton(s.speaker+' · '+(s.output_in_ms/1000).toFixed(2)+' sn',async()=>{audio.currentTime=s.output_in_ms/1000;draw();await audio.play();}));
  audio.addEventListener('timeupdate',draw);audio.addEventListener('seeked',draw);
  box.append(element('p','320×180 konuşmacı kartları · sesli kaba kurgu'),canvas,audio,buttons,note);panel.append(box);draw();
  let cleaned=false;const dialog=byId('desk-dialog');
  const cleanup=()=>{if(cleaned)return;cleaned=true;audio.pause();URL.revokeObjectURL(url);observer.disconnect();dialog.removeEventListener('close',cleanup);box.remove();};
  const observer=new MutationObserver(()=>{if(!box.isConnected)cleanup();});
  observer.observe(byId('desk-content'),{childList:true,subtree:true});
  dialog.addEventListener('close',cleanup,{once:true});
}

function kurguRoughcutControls(work, jobs, refresh) {
  const section=companyDetails('KURGU-03 · Üç konuşmacılı kaba kurgu');
  section.append(element('p','Üç onaylı PCM WAV kaydını A/B/C ile eşleştir. Kurgu planı dosya özetlerini ve bağımsız kaynak eşleme satırlarını taşır. Gerçek ses kesitleri ve konuşmacı kartlı önizleme üretilir; video görüntüsü veya otomatik konuşmacı tanıma yoktur.'));
  const approved=kurguApprovedSources(jobs);
  if(approved.length<3){section.append(element('p','Üç ayrı WAV ses teslimini denetle ve onayla.'));return section;}
  const pickers={};
  for(const [index,speaker] of ['A','B','C'].entries()){const select=kurguSourcePicker(approved);select.selectedIndex=index;pickers[speaker]=select;}
  const planFile=studioControl('input',{type:'file',accept:'.json',required:true});let pending;
  const form=studioForm('Üç konuşmacılı kurguyu üret ve kaydet',async()=>{
    const sources=Object.entries(pickers).map(([speaker,picker])=>{const selected=approved.find(job=>job.id===picker.value);return {speaker,job:selected.id,version:selected.versions[0].version};});
    const payload={work:work.id,sources,plan:await kurguReadFile(planFile,true)},signature=JSON.stringify(payload);
    if(pending?.signature!==signature)pending={signature,request_id:newRequestId()};
    const result=await api('/api/ajan-kurgu03',{...payload,request_id:pending.request_id});
    notify(result.report.status==='Hazır'?'KURGU-03 kaydedildi; bağımsız değerlendirme bekliyor.':result.report.error,result.report.status!=='Hazır');await refresh();
  });
  for(const [speaker,picker] of Object.entries(pickers))form.form.append(studioField('Konuşmacı '+speaker+' onaylı WAV',picker));
  form.form.append(studioField('Kaba kurgu planı JSON',planFile),form.action);section.append(form.form);return section;
}
