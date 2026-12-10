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
  section.append(element('p', 'Uzun bir WAV kaydından en çok 120 saniyelik giriş ve çıkış aralığı seçebilirsin.'));
  const approved = kurguApprovedSources(jobs);
  if (!approved.length) { section.append(element('p', 'Önce bir WAV ses teslimini denetle ve onayla.')); return section; }
  const source = kurguSourcePicker(approved);
  const clipJobs=jobs.filter(job=>job.source_clip&&job.room==='Kurgu');
  const clipJob=studioSelect([['','Tüm ses / bağımsız aralık'],...clipJobs.map(job=>[job.id,job.title+' · sabit ses aralığı'])]);
  const start=studioControl('input',{type:'number',step:'0.001',min:'0',placeholder:'0'}),end=studioControl('input',{type:'number',step:'0.001',min:'0',placeholder:'Kayıt sonu'});
  clipJob.addEventListener('change',()=>{const selected=clipJobs.find(job=>job.id===clipJob.value)?.source_clip;if(selected){source.value=selected.job;start.value=selected.start_ms/1000;end.value=selected.end_ms/1000;}});
  const transcript = studioControl('textarea', {required:true, maxLength:6000, rows:4});
  const transcriptFile = studioControl('input', {type:'file', accept:'.txt'});
  const referenceFile = studioControl('input', {type:'file', accept:'.json'});
  let pending;
  const form = studioForm('Altyazıyı yerelde üret ve kaydet', async () => {
    const selected = approved.find(job => job.id === source.value);
    const payload = {work:work.id, source:{job:selected.id, version:selected.versions[0].version}, transcript:transcript.value,
      reference:await kurguReadFile(referenceFile,true)};
    if(clipJob.value)payload.job=clipJob.value;
    if(start.value!=='')payload.start_ms=Math.round(Number(start.value)*1000);
    if(end.value!=='')payload.end_ms=Math.round(Number(end.value)*1000);
    const signature = JSON.stringify(payload);
    if (pending?.signature !== signature) pending = {signature,request_id:newRequestId()};
    const result = await api('/api/ajan-kurgu02', {...payload,request_id:pending.request_id});
    notify(result.report.status === 'Hazır' ? 'KURGU-02 kaydedildi; bağımsız değerlendirme bekliyor.' : result.report.error, result.report.status !== 'Hazır');
    await refresh();
  });
  transcriptFile.addEventListener('change', () => studioAction(form.action, async () => { transcript.value = await kurguReadFile(transcriptFile) || ''; }));
  form.form.append(studioField('Bağlı kurgu görevi (altyazı)',clipJob),studioField('Altyazı için onaylı WAV',source),studioField('Altyazı kaynak giriş (saniye)',start),studioField('Altyazı kaynak çıkış (saniye)',end),studioField('Döküm TXT dosyası',transcriptFile),
    studioField('Doğrulanmış konuşma dökümü',transcript),studioField('Bağımsız zamanlı referans JSON (isteğe bağlı)',referenceFile),form.action);
  section.append(form.form);return section;
}

function kurguMediaResult(run, work) {
  const report = run.media_evidence;
  const panel = companyDetails(report.task + ' · Çıktılar ve teknik kanıt · ' + report.status);
  panel.append(element('p', report.limitations));
  if (report.error) panel.append(element('p', report.error));
  const summary = element('pre',run.output);summary.style.whiteSpace='pre-wrap';summary.style.overflowWrap='anywhere';panel.append(summary);
  for (const output of report.outputs) {
    panel.append(studioButton('İndir · ' + output.name, () => downloadWorkAsset(output.asset,output.name)));
    if (output.name.endsWith('.html')) panel.append(studioButton('Sesli kaba kurgu önizlemesini aç', async () => {
      await kurguPreview(report,panel,run.id,work.id);
    }));
  }
  const measurements = companyDetails('Kaynak sürümleri, okuma ve ölçüm günlüğü');
  const raw=element('pre',JSON.stringify(report,null,2));raw.style.whiteSpace='pre-wrap';raw.style.overflowWrap='anywhere';measurements.append(raw);
  const dev=companyDetails('Diğer · teknik kanıt');
  dev.append(measurements,studioButton(report.task + ' kanıtını JSON indir', () => downloadBlob(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}),report.task+'-'+run.id+'.json')));
  panel.append(dev);
  return panel;
}

async function kurguPreview(report,panel,sourceRun,workId) {
  const existing=panel.querySelector('.kurgu-preview');if(existing){existing.scrollIntoView();return;}
  const output=report.outputs.find(file=>file.name.endsWith('.wav'));
  const response=await fetch(queryPath('/api/eser-indir',{id:output.asset}),{headers:{Authorization:'Bearer '+token}});
  if(!response.ok)throw new Error('Kurgu sesi açılamadı.');
  const url=URL.createObjectURL(new Blob([await response.arrayBuffer()],{type:'audio/wav'}));
  const box=element('section','','kurgu-preview'),canvas=studioControl('canvas',{width:320,height:180});
  canvas.style.maxWidth='100%';const audio=studioControl('audio',{controls:true,src:url,preload:'metadata'});audio.style.maxWidth='100%';
  const note=element('p'),buttons=element('div'),ctx=canvas.getContext('2d');
  let captionOverlay=null;
  const draw=(position=audio.currentTime)=>{const ms=position*1000,s=report.segments.find(s=>s.output_in_ms<=ms&&ms<s.output_out_ms);
    canvas.dataset.speaker=s?s.speaker:'pause';ctx.fillStyle=s?({A:'#264653',B:'#49345b',C:'#496047'}[s.speaker]):'#1a222c';ctx.fillRect(0,0,320,180);
    ctx.fillStyle='#fff';ctx.font='22px sans-serif';ctx.fillText(s?'Konuşmacı '+s.speaker:'Planlı duraklama / bitiş',12,60);
    ctx.font='14px sans-serif';ctx.fillText(s?s.name.slice(0,35):'',12,92);ctx.fillText((ms/1000).toFixed(2)+' sn',12,125);
    note.textContent=s?s.reason:'Planlı duraklama / bitiş';
    if(captionOverlay)kurguCaptionFrame(ctx,canvas,position,captionOverlay);
  };
  for(const s of report.segments)buttons.append(studioButton(s.speaker+' · '+(s.output_in_ms/1000).toFixed(2)+' sn',async()=>{audio.currentTime=s.output_in_ms/1000;draw();await audio.play();}));
  audio.addEventListener('timeupdate',draw);audio.addEventListener('seeked',draw);
  box.append(element('p','320×180 konuşmacı kartları · sesli kaba kurgu'),canvas,audio,buttons,note);
  const exportPanel=companyDetails('KURGU-04 · Yerel WebM video denemesi · gerçek ses');
  exportPanel.append(element('p',
    'Kayıt yalnız bu cihazın WebView video kodlayıcısıyla gerçekleşir. 320×180 konuşmacı kartları + onaylı WAV kaba kurgu sesi birleştirilir. '+
    'KURGU-07 isteğe bağlı insan doğrulamalı SRT zamanlarını gerçek video karelerine yakabilir; metin/ses eşleşmesini ASR doğrulamaz. '+
    'MP4, anime, nihai film veya doğrulanmış senkron sonucu DEĞİLDİR. Dış servis, ücret, yayın ve otomatik eser teslimi YOK.'));
  const exportStatus=element('p','', 'studio-status');
  exportStatus.setAttribute('role','status');
  const downloads=element('div','','studio-record');
  let activeRecording=null;
  const captions=companyDetails('KURGU-07 · Gerçek videoya zaman kodlu altyazı işle · isteğe bağlı');
  captions.append(element('p','KURGU-02 yalnız seçtiğin tek WAV dosyasını zamanlar. '+
    'Üç konuşmacılı KURGU-03 kaba kurgusuna aktarılacak metnin zamanlarını bizzat sesin son sırasına göre düzenleyip dinleyerek kontrol et. '+
    'SRT sahte otomatik döküm değil; video karelerine kalıcı yazılır ve ayrı kaynak SHA-256 ile kaydedilir.'));
  const captionFile=studioControl('input',{type:'file',accept:'.srt'});
  const captionUse=studioControl('input',{type:'checkbox',checked:false});
  const captionConsent=studioControl('input',{type:'checkbox',checked:false});
  const captionStatus=element('p','Altyazı kullanılmayacak; mevcut sesli WebM üretimi aynen çalışır.');
  captionStatus.setAttribute('role','status');
  let validatedSrt=null;
  const clearCaptions=()=>{
    validatedSrt=null;
    captionOverlay=null;
    if(activeRecording)activeRecording.abort();
    captionStatus.textContent='SRT/metin veya tercih değişti. Altyazı kullanacaksan dosyayı yeniden kontrol et.';
    draw();
  };
  // M17-c5: SRT dosyası seçilip iki kutu işaretlenince süreler kendiliğinden denetlenir, ilk altyazı önizlenir (yerel).
  const checkCaptions=async()=>{
    const source=captionFile.files[0];
    const loaded=await kurguLoadHumanSrt(source,report.timeline.duration_ms);
    if(!box.isConnected)throw new Error('Önizleme penceresi kapandı.');
    validatedSrt={...loaded,file:source};
    captionOverlay=loaded.cues;
    draw((loaded.first_ms+Math.min(loaded.last_ms,loaded.first_ms+500))/2000);
    captionOverlay=null;
    captionStatus.textContent=loaded.cues.length+' SRT satırı, '+loaded.bytes+
      ' UTF-8 bayt · SHA-256 '+loaded.sha256+
      '. Yalnız zaman aralığı biçimi kontrol edildi; sesle gerçek uyumunu insan gözlemi doğrular.';
  };
  for(const input of [captionFile,captionUse,captionConsent])
    input.addEventListener('change',()=>{
      clearCaptions();
      if(!captionFile.files[0]||!captionUse.checked||!captionConsent.checked)return;
      captionStatus.textContent='SRT süreleri denetleniyor…';
      checkCaptions().catch(error=>{validatedSrt=null;captionStatus.textContent=error.message;});
    });
  captions.append(studioField('Son üç konuşmacılı kurgunun zamanlarına uyarladığım SRT',captionFile),
    studioField('Bu SRT metnini gerçek WebM görüntüsüne işle',captionUse),
    studioField('Metin ve zamanları son sesli kurguyu dinleyerek doğruladım',captionConsent),
    captionStatus);
  exportPanel.append(captions);
  if (!kurguWebmAvailable(canvas)) {
    exportPanel.append(element('p',
      'Bu WebView gerçek WebM video+ses kaydını desteklemiyor. Ses WAV/JSON çıktıları korunur; boş veya sahte video oluşturulmadı.'));
  } else {
    const cancelRecording=studioButton('Bu kayıt denemesini iptal et',()=>{
      if (activeRecording) activeRecording.abort();
    });
    cancelRecording.hidden=true;
    const makeVideo=studioButton('Yerelde gerçek WebM video kaydet · 320×180',async()=>{
      if(activeRecording)throw new Error('Önce çalışan kaydı tamamla veya iptal et.');
      const burned=captionUse.checked?validatedSrt:null;
      if(captionUse.checked&&
         (!burned||!captionConsent.checked||burned.file!==captionFile.files[0]))
        throw new Error('SRT dosyasını ve son sesli kurgu zamanlarını önce ayrı kontrol et.');
      audio.pause();
      const control=new AbortController();
      activeRecording=control;
      cancelRecording.hidden=false;
      downloads.replaceChildren();
      captionOverlay=burned?burned.cues:null;
      exportStatus.textContent=burned?
        'Kaynak WAV, konuşmacı kartları ve insan doğrulamalı SRT gerçek WebM karelerine işleniyor…':
        'Kaynak WAV ve konuşmacı kartları yerelde WebM dosyasına işleniyor…';
      try {
        const encoded=await kurguRecordLocalWebm(canvas,url,draw,(seconds,duration)=>{
          exportStatus.textContent='Yerel video kodlanıyor · '+seconds.toFixed(1)+
            (Number.isFinite(duration)?' / '+duration.toFixed(1):'')+' saniye.';
        },control.signal);
        if(control.signal.aborted || !box.isConnected)
          throw new Error('Kayıt penceresi kapandığından WebM dosyası saklanmadı.');
        const manifest={
          schema:1,kind:'kurgu03-local-webm-video',created_at:new Date().toISOString(),
          engine:'KURGU-04 · tarayıcıda yerel MediaRecorder',
          format:'WebM',mime:encoded.mimeType,
          dimensions:{width:canvas.width,height:canvas.height},
          video_fps_requested:24,frames_drawn:encoded.frames,
          bytes:encoded.bytes,has_video:encoded.has_video,has_audio:encoded.has_audio,
          audio_source:{asset:output.asset,name:output.name},
          source_approved_sha256:Object.fromEntries(
            Object.entries(report.sources||{}).map(([speaker,source])=>[speaker,source.sha256])),
          timeline_pcm_sha256:report.checks?.pcm_sha256||'',
          duration_ms:report.timeline?.duration_ms||null,
          captions:burned?{
            kind:'human-verified-final-mix-srt-burned',sha256:burned.sha256,
            bytes:burned.bytes,cue_count:burned.cues.length,
            first_ms:burned.first_ms,last_ms:burned.last_ms,
            final_mix_timing_confirmed:true,automatic_asr:false,
            alignment_verified_by_machine:false
          }:null,
          limitations:'320×180 konuşmacı kartları + kaynak WAV; isteğe bağlı gerçekten karelere yazılmış insan SRT. Ses/görüntü senkronu ve altyazı/konuşma eşleşmesi cihazda insan gözü/kulağıyla kontrol edilmeli. Kayıt otomatik esere eklenmedi; ayrı onayla kaynak izi doğrulanabilir. Henüz onaylanmadı veya yayımlanmadı.'
        };
        const archiveRequest={request_id:newRequestId()};
        const namedWebm=new File([encoded.blob],
          (burned?'KURGU-07-':'KURGU-04-')+sourceRun.slice(0,8)+
            (burned?'-altyazili-konusmaci-kartlari.webm':'-konusmaci-kartlari.webm'),
          {type:'video/webm'});
        const namedSrt=burned?new File([new TextEncoder().encode(burned.raw)],
          'KURGU-07-'+sourceRun.slice(0,8)+'-insan-dogrulanmis.srt',
          {type:'application/x-subrip'}):null;
        const archival=element('div','','studio-record');
        const archiveAction=studioButton('Bu gerçek WebM videoyu eserin taslaklarına kaydet',async()=>{
          if(!workId||!sourceRun)throw new Error('KURGU-03 eseri ve kaynak kaydı gerekli.');
          exportStatus.textContent='Gerçek WebM dosyası aynı esere yerel olarak aktarılıyor…';
          const uploaded=await uploadWorkAsset(workId,namedWebm);
          const captionUploaded=namedSrt?await uploadWorkAsset(workId,namedSrt):null;
          const payload={work:workId,source_run:sourceRun,asset:uploaded.id,
            request_id:archiveRequest.request_id,
            ...(captionUploaded?{caption_asset:captionUploaded.id,
              caption_sha256:burned.sha256,caption_confirmed:true}:{})};
          const verified=await api('/api/kurgu-webm-onizle',payload);
          const consent=studioControl('input',{type:'checkbox',checked:false});
          const approve=studioButton('Kaynak özetiyle esere bağlamayı ayrıca onayla',async()=>{
            if(!consent.checked)throw new Error('Kaynak ve dosya eşlemesini açıkça onayla.');
            const saved=await api('/api/kurgu-webm-bagla',
              {...payload,approval:verified.approval,confirmed:true});
            archival.replaceChildren(
              element('strong',saved.replayed?'Önceki kaynak kaydı bulundu':'Kaynak izi kaydedildi · taslak'),
              element('p','WebM dosyası '+saved.manifest.video.bytes+' bayt · SHA-256 '+saved.manifest.video.sha256),
              element('p',saved.manifest.caption?
                'Altyazı SRT kaynağı SHA-256 '+saved.manifest.caption.sha256+
                ' · '+saved.manifest.caption.cue_count+' zaman kodu · insan dinleme kontrolü bekliyor.':
                'Altyazı kullanılmadı.'),
              element('p','Bağımsız video/ses incelemesi bekleniyor. Bu yalnız bir taslak dosyasıdır.'),
              studioButton('Eserdeki WebM dosyasını indir',()=>
                downloadWorkAsset(saved.asset,saved.manifest.video.name)),
              (()=>{const dev=companyDetails('Diğer · teknik kanıt');dev.append(studioButton('Sunucuda doğrulanmış kaynak manifestini indir',()=>
                downloadBlob(new Blob([JSON.stringify(saved.manifest,null,2)],
                  {type:'application/json'}),'KURGU-05-kayit-kaniti.json')));return dev;})(),
              studioButton('Eserin dosyalarına git',()=>showWork(workId)));
            exportStatus.textContent='WebM yerel esere bağlandı. Oda teslimi, insan onayı veya yayın başlatılmadı.';
          });
          const cancel=studioButton('Yalnız dosyayı bırak; kaynak bağı kurma',()=>{
            archival.replaceChildren(element('p',
              'Yüklenmiş dosya eserin normal dosyaları arasında kaldı. Kaynak bağı ve onay oluşturulmadı.'));
          });
          archival.replaceChildren(
            element('strong','Dosya yüklendi; kaynak bağlantısını ayrıca onayla'),
            element('p',verified.video.name+' · '+verified.video.bytes+' bayt'),
            element('p','Sunucuda doğrulanan dosya SHA-256: '+verified.video.sha256),
            element('p','KURGU-03 ses kaynağı SHA-256: '+verified.source.wav.sha256),
            element('p','A/B/C onaylı sürüm ve dosya doğrulaması: '+Object.entries(verified.source.speakers)
              .map(([speaker,source])=>speaker+' v'+source.version).join(' · ')),
            element('p',verified.caption?
              'Ayrı SRT · '+verified.caption.cue_count+' konuşma aralığı · SHA-256 '+
              verified.caption.sha256+' · yalnız biçim ve kaynak doğrulandı.':
              'Bu videoda işlenmiş altyazı yok.'),
            element('p',verified.notice),
            studioField('Bu dosyanın yalnız taslak olarak esere bağlanmasını onaylıyorum',consent),
            approve,cancel);
          exportStatus.textContent='Yerel aktarım tamamlandı; kaynak bağı için açık onay bekleniyor.';
        });
        downloads.replaceChildren(
          studioButton('Gerçek WebM video dosyasını indir',()=>
            downloadBlob(encoded.blob,namedWebm.name)),
          (()=>{const dev=companyDetails('Diğer · teknik kanıt');dev.append(studioButton('Kaynak ve kodlama manifestini JSON indir',()=>
            downloadBlob(new Blob([JSON.stringify(manifest,null,2)],
              {type:'application/json'}),'KURGU-04-yerel-webm-kanit.json')));return dev;})(),
          archiveAction,archival,
          element('p','WebM hazır: '+(encoded.bytes/1024/1024).toFixed(2)+
            ' MB'+(burned?' · '+burned.cues.length+' gerçek kare üstü SRT altyazı':' · altyazısız')+
            '. Önce izle/dinle; yalnız indirmeyi veya ayrı onayla eser taslağına bağlamayı seçebilirsin.'));
        exportStatus.textContent='Video ve kaynak ses kodlandı; dosya henüz esere teslim edilmedi.';
      } finally {
        captionOverlay=null;
        activeRecording=null;
        cancelRecording.hidden=true;
        draw();
      }
    });
    exportPanel.append(makeVideo,cancelRecording);
  }
  const already=await api(queryPath('/api/kurgu-webm-arsiv',{work:workId}));
  const savedList=already.items.filter(entry=>entry.source_run===sourceRun);
  if(savedList.length){
    const past=companyDetails('Bu kurgudan esere bağlanan WebM taslakları · '+savedList.length);
    for(const saved of savedList){
      const dev=companyDetails('Diğer · teknik kanıt');
      dev.append(studioButton('Kayıt kanıtını JSON indir',()=>
        downloadBlob(new Blob([JSON.stringify(saved.manifest,null,2)],
          {type:'application/json'}),'KURGU-05-kayit-kaniti.json')));
      past.append(element('p',saved.created+' · '+saved.manifest.video.name+
        ' · '+saved.bytes+' bayt · insan incelemesi bekliyor'),
        studioButton('Kaydedilmiş WebM dosyasını indir',()=>
          downloadWorkAsset(saved.asset,saved.manifest.video.name)),
        dev);
    }
    exportPanel.append(past);
  }
  exportPanel.append(exportStatus,downloads);
  box.append(exportPanel);
  panel.append(box);draw();
  let cleaned=false;const dialog=byId('desk-dialog');
  const cleanup=()=>{if(cleaned)return;cleaned=true;
    if(activeRecording)activeRecording.abort();
    audio.pause();URL.revokeObjectURL(url);
    observer.disconnect();dialog.removeEventListener('close',cleanup);box.remove();};
  const observer=new MutationObserver(()=>{if(!box.isConnected)cleanup();});
  observer.observe(byId('desk-content'),{childList:true,subtree:true});
  dialog.addEventListener('close',cleanup,{once:true});
}

function kurguRoughcutControls(work, jobs, refresh, workFiles = []) {
  const section=companyDetails('KURGU-03 · Üç konuşmacılı kaba kurgu');
  section.append(element('p','Tek başına Meczup kaydından (1 kişi) çok konuşmacılı sohbetlere (1–4 kişi) kadar PCM WAV kaydını seç. Enerji/konuşma zarfından konuşma sırası çıkarılır ve uzun sessizlikler otomatik kırpılır.'));
  const approved=kurguApprovedSources(jobs);
  const localWavs=(workFiles||[]).filter(f=>!f.url&&/\.wav$/i.test(f.name||''));
  const quickPool=[
    ...approved.map(job=>({key:'job:'+job.id,label:'Onaylı · '+job.title+' ('+job.versions[0].asset_name+')',ref:{job:job.id,version:job.versions[0].version},assetId:job.versions[0].asset})),
    ...localWavs.filter(f=>!approved.some(j=>j.versions[0].asset===f.id)).map(f=>({key:'asset:'+f.id,label:'Eser dosyası · '+f.name,ref:{asset:f.id},assetId:f.id}))
  ];
  if(quickPool.length>=1){
    const autoBox=companyDetails('⚡ Hızlı otomatik kurgu + boşluk kesme (1–4 konuşmacı · JSON gerekmez)');
    autoBox.append(element('p','Tek başına Meczup (1 konuşmacı) veya birden çok konuşmacı seç; Atölye konuşma dışı uzun sessizlikleri kırpar ve gerçek WAV kurgusunu üretir.'));
    const maxSpeakers=Math.min(4,quickPool.length);
    const defaultCount=quickPool.length>=3?3:quickPool.length;
    const countSel=studioSelect(Array.from({length:maxSpeakers},(_,i)=>{
      const n=i+1;
      return [String(n),n===1?'1 konuşmacı (Tek başına Meczup)':n+' konuşmacı ('+['A','B','C','D'].slice(0,n).join(' / ')+')'];
    }));
    countSel.value=String(defaultCount);
    const speakerLabels=['A','B','C','D'];
    const pickHost=element('div');
    let autoPicks={};
    const drawPickers=()=>{
      const count=Number(countSel.value)||1;
      pickHost.replaceChildren();
      autoPicks={};
      speakerLabels.slice(0,count).forEach((sp,idx)=>{
        const sel=studioSelect(quickPool.map(item=>[item.key,item.label]));
        sel.value=quickPool[idx]?.key||quickPool[0].key;
        autoPicks[sp]=sel;
        const lbl=count===1?'Meczup / Ana konuşmacı WAV kaynağı':'Konuşmacı '+sp+' WAV kaynağı';
        pickHost.append(studioField(lbl,sel));
      });
    };
    countSel.addEventListener('change',drawPickers);
    drawPickers();
    const trimBox=studioControl('input',{type:'checkbox',checked:true});
    autoBox.append(
      studioField('Konuşmacı sayısı',countSel),
      pickHost,
      studioField('Konuşma dışı uzun sessizlikleri otomatik kırp (boşluk kes)',trimBox),
      studioButton('Otomatik kurguyu üret ve sessizlikleri kırp',async()=>{
        const count=Number(countSel.value)||1;
        const activeSpeakers=speakerLabels.slice(0,count);
        const chosen=activeSpeakers.map(sp=>{
          const hit=quickPool.find(x=>x.key===autoPicks[sp].value);
          if(!hit)throw new Error('Konuşmacı '+sp+' için WAV kaynağı seç.');
          return {speaker:count===1?'Meczup':sp,hit};
        });
        if(new Set(chosen.map(c=>c.hit.assetId)).size<count)throw new Error('Her konuşmacı için farklı bir WAV dosyası seç.');
        const sources=chosen.map(c=>({speaker:c.speaker,...c.hit.ref}));
        const result=await api('/api/ajan-kurgu03',{work:work.id,sources,auto_plan:true,trim_silences:trimBox.checked,request_id:newRequestId()});
        notify(result.report.status==='Hazır'?'Otomatik KURGU-03 ve sessizlik kırpma kaydedildi.':result.report.error,result.report.status!=='Hazır');
        await refresh();
      })
    );
    section.append(autoBox);
  }
  if(approved.length<3){section.append(element('p','Klasik üç konuşmacılı JSON planı için üç ayrı onaylı WAV teslimi gerekir; tek veya ikili kayıtlar için yukarıdaki Hızlı Otomatik Kurgu aracını kullanabilirsin.','sub'));return section;}
  const pickers={};
  for(const speaker of ['A','B','C']){const select=kurguSourcePicker(approved);select.insertBefore(new Option('Önce planı yükle / kaynak seç',''),select.firstChild);select.value='';select.required=true;pickers[speaker]=select;}
  const planFile=studioControl('input',{type:'file',accept:'.json',required:true});let pending;
  const preflight=element('div','','studio-record');let selectedPlan;
  const check=()=>{
    const messages=[],ids=[];
    for(const [speaker,picker] of Object.entries(pickers)){
      const expected=selectedPlan?.source_sha256?.[speaker],match=approved.find(job=>job.id===picker.value);
      if(match)ids.push(match.versions[0].asset);
      if(!expected)messages.push(speaker+': planın kaynak özeti eksik.');
      else if(!match)messages.push(speaker+': beklenen onaylı dosya seçilmedi · SHA-256 '+expected);
      else if(match.versions[0].digest!==expected)messages.push(speaker+': seçilen dosya beklenen kaynakla uyuşmuyor · '+match.versions[0].asset_name);
    }
    if(new Set(ids).size!==ids.length)messages.push('Aynı dosya iki konuşmacıya atanamaz.');
    preflight.replaceChildren(...(messages.length?messages:['A/B/C kaynakları plan özetleriyle eşleşiyor.']).map(text=>element('p',text)));
    return messages;
  };
  planFile.addEventListener('change',()=>studioAction(form.action,async()=>{
    selectedPlan=await kurguReadFile(planFile,true);
    for(const [speaker,picker] of Object.entries(pickers)){
      const matches=approved.filter(job=>job.versions[0].digest===selectedPlan?.source_sha256?.[speaker]);
      picker.value=matches.length===1?matches[0].id:'';
    }check();
  }));
  for(const picker of Object.values(pickers))picker.addEventListener('change',check);
  const form=studioForm('Üç konuşmacılı kurguyu üret ve kaydet',async()=>{
    selectedPlan=await kurguReadFile(planFile,true);const messages=check();if(messages.length)throw new Error(messages.join(' '));
    const sources=Object.entries(pickers).map(([speaker,picker])=>{const selected=approved.find(job=>job.id===picker.value);return {speaker,job:selected.id,version:selected.versions[0].version};});
    const payload={work:work.id,sources,plan:await kurguReadFile(planFile,true)},signature=JSON.stringify(payload);
    if(pending?.signature!==signature)pending={signature,request_id:newRequestId()};
    const result=await api('/api/ajan-kurgu03',{...payload,request_id:pending.request_id});
    notify(result.report.status==='Hazır'?'KURGU-03 kaydedildi; bağımsız değerlendirme bekliyor.':result.report.error,result.report.status!=='Hazır');await refresh();
  });
  for(const [speaker,picker] of Object.entries(pickers))form.form.append(studioField('Konuşmacı '+speaker+' onaylı WAV',picker));
  form.form.append(studioField('Kaba kurgu planı JSON',planFile),preflight,form.action);section.append(form.form);return section;
}
