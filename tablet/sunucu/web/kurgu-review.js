'use strict';
// GEL-018 KURGU-06: watch the REAL locally archived WebM, then voluntarily
// write existing SHA-bound timecoded comments / explicitly assign to Kurgu.
// Playback or notes NEVER approve a company delivery or publish a video.

function kurguArchiveReview(work, savedItems, history) {
  const section=companyDetails('KURGU-06 · Gerçek WebM videolarını izle ve zaman kodlu düzeltme yaz');
  section.append(element('p','Yalnız daha önce aynı esere kaydedilmiş gerçek KURGU-04 WebM taslakları. '+
    'Video ana cihazda açılır; önce video ve üç WAV kaynağının SHA-256 bütünlüğü doğrulanır. '+
    'Kayıt izlemek veya yorum yazmak, insan kabulü, teslim onayı ya da yayın değildir.'));
  if(!work.rooms.includes('Kurgu')){
    section.append(element('p','Bu eserde Kurgu odası erişimi kapalı. Eserin oda yetkisini düzenle.'));
    return section;
  }
  if(!savedItems.length){
    section.append(element('p','Henüz kaynak kaydı tamamlanmış WebM yok. KURGU-03 önizlemesinden gerçek WebM üret ve ayrıca esere bağla.'));
    return section;
  }
  let active=null;
  const tidy=()=>{
    if(!active)return;
    const old=active;active=null;old.cleanup();
  };
  for(const item of savedItems) {
    const original=item.manifest?.video;
    const card=companyDetails((original?.name||'WebM taslağı')+' · '+studioDate(item.created));
    card.open=savedItems.length===1; // One saved video is directly accessible; larger lists remain compact.
    const comments=history.filter(row=>row.asset===item.asset);
    card.append(element('p','Kaynak KURGU-03 · '+item.source_run+
      ' · SHA-256 '+item.digest+' · '+item.bytes+' bayt'),
      element('p',item.manifest?.caption?
        'KURGU-07 · İnsan tarafından zamanlanmış, gerçek video karelerine yazılan SRT · '+
        item.manifest.caption.cue_count+' satır · SRT SHA-256 '+item.manifest.caption.sha256+
        ' · doğru kelime-ses uyumu hâlâ insan denetimidir.':
        'Bu WebM kaynak kaydında gömülü SRT altyazı yok.'),
      element('p',comments.length+' zaman kodlu gözlem · eser yayını veya oda teslimi değil'),
      studioButton('Kaydedilmiş WebM dosyasını indir',()=>
        downloadWorkAsset(item.asset,original?.name||'kayit.webm')));
    const player=element('div','','studio-record');
    card.append(studioButton('Kaydedilmiş gerçek WebM’yi aç ve izle',async()=>{
      tidy();
      const integrity=await api(queryPath('/api/kurgu-webm-kontrol',
        {work:work.id,asset:item.asset}));
      if(!integrity.can_review||integrity.video.sha256!==item.digest)
        throw new Error('Arşivlenmiş videonun kaynak izi güncel değil.');
      const response=await fetch(queryPath('/api/eser-indir',{id:item.asset}),
        {headers:{Authorization:'Bearer '+token},cache:'no-store'});
      if(!response.ok)throw new Error('Kaydedilen video dosyası yerelde açılamadı.');
      const blob=await response.blob();
      if(blob.size!==integrity.video.bytes)
        throw new Error('WebM aktarımı eksik; videonun tamamı doğrulanamadı.');
      const url=URL.createObjectURL(blob);
      const video=studioControl('video',{controls:true,preload:'metadata'});
      video.playsInline=true;
      video.style.maxWidth='100%';video.style.width='min(100%,640px)';
      video.setAttribute('aria-label','KURGU-06 kaydedilmiş WebM inceleme oynatıcısı');
      video.src=url;
      const frame=element('div','','studio-record');
      const status=element('p','', 'studio-status');status.setAttribute('role','status');
      const timestamp=element('p','Zaman 0,000 sn · gerçek oynatma bekleniyor');
      const note=studioControl('textarea',{required:true,maxLength:1600,rows:3});
      const opinion=studioSelect([
        ['Gözlem','İnceleme notu'],
        ['Düzeltme gerekli','Düzeltme gerekli'],
        ['Taslakta kullanılabilir','Taslakta kullanılabilir · teslim onayı değildir']
      ]);
      opinion.value='Gözlem';
      const openRoom=studioControl('input',{type:'checkbox',checked:false});
      const savedNotes=companyDetails('Bu dosyaya bağlı eski notlar · '+comments.length);
      savedNotes.open=comments.length>0;
      for(const remark of comments){
        const itemCard=element('article','','studio-record');
        const time=Math.max(0,remark.at_ms||0);
        itemCard.append(element('p',remark.note+' · '+(time/1000).toFixed(3)+' sn'),
          element('small','Kaynak SHA-256 '+remark.digest+
            (remark.digest===integrity.video.sha256?' · aynı dosya':' · ESKİ SÜRÜM')));
        if(remark.digest===integrity.video.sha256)
          itemCard.append(studioButton('Bu yoruma atla',()=>{video.currentTime=time/1000;}));
        if(remark.job)itemCard.append(element('p','Kurgu işi · '+remark.job));
        savedNotes.append(itemCard);
      }
      let reviewedPlayback=false,pending=null;
      const updateTime=()=>{
        const t=video.currentTime;
        if(Number.isFinite(t))timestamp.textContent='Oynatılan zaman: '+t.toFixed(3)+' sn';
      };
      video.addEventListener('timeupdate',updateTime);
      video.addEventListener('seeked',updateTime);
      video.addEventListener('playing',()=>{reviewedPlayback=true;
        status.textContent='Video oynatılıyor. Yalnız gördüğün/duyduğun kesit için yorum kaydedebilirsin.';});
      video.addEventListener('loadedmetadata',()=>{
        status.textContent='Oynatıcı hazır: '+video.videoWidth+'×'+video.videoHeight+
          ' görüntü. İçeriği izle/dinle; bu teknik bilgi tam kalite onayı değildir.';
      });
      video.addEventListener('error',()=>{
        status.textContent='Bu WebView gerçek WebM/Opus oynatamıyor veya dosya bozuk. '+ 
          'İndirerek başka oynatıcıda kontrol et; oynatılmayan videoya izledim notu yazma.';
      });
      const submit=studioForm('İzlediğim zaman koduna gözlem kaydet',async()=>{
        if(!reviewedPlayback||video.error)
          throw new Error('Önce bu cihazdaki gerçek videoyu oynatıp dinle.');
        const at_ms=Math.round(video.currentTime*1000);
        if(!Number.isSafeInteger(at_ms)||at_ms<0||at_ms>integrity.source.duration_ms)
          throw new Error('Zaman kodu bu kurgunun kaynak süresini aşıyor.');
        const description=note.value.trim();
        if(!description)throw new Error('Gözlem veya düzeltme notu yaz.');
        const content=opinion.value+' · '+description;
        const make_task=openRoom.checked;
        const input={work:work.id,action:'comment',asset:item.asset,at_ms,
          note:content,make_task,room:'Kurgu'};
        const fingerprint=JSON.stringify(input);
        if(pending?.fingerprint!==fingerprint)
          pending={fingerprint,id:newRequestId()};
        const result=await api('/api/proje-islem',{...input,request_id:pending.id});
        if(result.source_sha256!==integrity.video.sha256)
          throw new Error('Kaydedilmiş notun kaynak SHA-256 izi uyuşmuyor.');
        status.textContent=result.job?'Zaman kodlu düzeltme Kurgu odasına iş olarak aktarıldı.':
          'Zaman kodlu gözlemin esere kaydedildi; yeni iş oluşturulmadı.';
        const observation=element('p',content+' · '+(at_ms/1000).toFixed(3)+' sn · '+result.source_sha256);
        savedNotes.append(observation);savedNotes.open=true;
        if(result.job)savedNotes.append(studioButton('Oluşan Kurgu görevini aç',()=>
          showCompany(work,[],result.job)));
        note.value='';openRoom.checked=false;pending=null;
      });
      submit.form.append(studioField('Gözlem türü',opinion),
        studioField('Yalnız izlediğim kesite ait not',note),
        studioField('Ayrıca Kurgu odasına düzeltme görevi aç (varsayılan kapalı)',openRoom),
        submit.action);
      const close=studioButton('Oynatıcıyı kapat',()=>tidy());
      const unsupported=(typeof video.canPlayType==='function' &&
        !video.canPlayType('video/webm'));
      if(unsupported)status.textContent='Bu cihaz WebM oynatım desteği bildirmiyor; gerçek açılış denemesi yapabilirsin.';
      frame.append(video,timestamp,status,submit.form,savedNotes,close,
        element('p','Yalnız açıkça seçersen oda görevi oluşur. Not dosyanın SHA-256 özüne bağlanır; '+
          'otomatik ajana üretim, teslim onayı veya platform yayını gerçekleşmez.'));
      player.replaceChildren(frame);
      let cleaned=false;
      const dialog=byId('desk-dialog');
      let observer;
      const cleanup=()=>{
        if(cleaned)return;cleaned=true;
        video.pause();video.removeAttribute('src');video.load();
        URL.revokeObjectURL(url);
        observer?.disconnect();dialog.removeEventListener('close',cleanup);
        if(frame.isConnected)frame.remove();
      };
      observer=new MutationObserver(()=>{if(!frame.isConnected)cleanup();});
      observer.observe(byId('desk-content'),{childList:true,subtree:true});
      dialog.addEventListener('close',cleanup);
      active={cleanup};
      // User must explicitly press play. No autoplay, media capture or upload.
    }),player);
    section.append(card);
  }
  return section;
}
