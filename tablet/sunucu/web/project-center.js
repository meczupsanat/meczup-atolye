'use strict';

// Daily production uses the existing delivery, approval and local media controls.
function projectText(value, rows=3) { return studioControl('textarea',{value:value||'',rows}); }
function projectInput(value='',type='text') { return studioControl('input',{value,type}); }
function projectUX(event) {
  if(localStorage.getItem('meczup-ux-optin')!=='yes')return;
  const events=JSON.parse(localStorage.getItem('meczup-ux-events')||'[]');events.push({event,at:new Date().toISOString()});
  localStorage.setItem('meczup-ux-events',JSON.stringify(events.slice(-100)));
}
// M9 (İ2): ham JSON ekrana gelmez. Kayıt, bilinen alanlarıyla Türkçe satırlar olarak gösterilir; iç alanlar
// (kimlik, istek anahtarı, ham yük) gösterilmez. Gösterilecek bir şey yoksa boş döner.
const PROJECT_ALAN={title:'Başlık',name:'Ad',state:'Durum',status:'Durum',created:'Oluşturuldu',updated:'Güncellendi',
  due:'Son tarih',deadline:'Son tarih',model:'Model',note:'Not',reason:'Gerekçe',summary:'Özet',verdict:'Karar',
  version:'Sürüm',outputs:'Çıktılar',files:'Dosyalar',error:'Hata',message:'Mesaj',progress:'İlerleme',
  views:'İzlenme',likes:'Beğeni',comments:'Yorum',shares:'Paylaşım',watch_minutes:'İzlenme dakikası',
  subscribers:'Abone',impressions:'Gösterim',ctr:'Tıklanma oranı',language:'Dil',duration:'Süre',
  segments:'Bölüm sayısı',words:'Kelime',pages:'Sayfa',score:'Puan',label:'Ad',kind:'Tür',platform:'Platform',
  account:'Hesap',work:'Eser',room:'Oda',agent:'Ajan',start:'Başlangıç',end:'Bitiş',value:'Değer',total:'Toplam',
  count:'Sayı',source:'Kaynak',author:'Yazan',body:'Metin',text:'Metin',formats:'Biçimler',notes:'Notlar'};
function projectValue(value) {
  if(value===true)return 'Evet';if(value===false)return 'Hayır';
  if(Array.isArray(value))return value.map(v=>typeof v==='object'&&v?(v.title||v.name||v.label||''):projectValue(v)).filter(Boolean).join(', ')||(value.length?value.length+' kayıt':'');
  if(value&&typeof value==='object')return '';
  return value===null||value===undefined?'':String(value);
}
function projectJson(value) {
  const list=element('dl','','project-record');
  const rows=(object,prefix)=>{
    for(const [key,raw] of Object.entries(object||{})){
      const label=PROJECT_ALAN[key];if(!label)continue;
      if(raw&&typeof raw==='object'&&!Array.isArray(raw)){rows(raw,label+' · ');continue;}
      const shown=projectValue(raw);if(!shown)continue;
      list.append(element('dt',prefix+label),element('dd',shown));
    }
  };
  if(Array.isArray(value)){const shown=projectValue(value);if(shown)list.append(element('dd',shown));}
  else if(value&&typeof value==='object')rows(value,'');
  else if(projectValue(value))list.append(element('dd',projectValue(value)));
  return list.childElementCount?list:document.createTextNode('');
}
function projectChoice(items,empty='Seç') { return studioSelect([['',empty],...items]); }
function projectDownload(item) { return studioButton('İndir · '+item.name,()=>downloadWorkAsset(item.asset||item.id,item.name)); }
function projectFiles(files) {
  const box=element('fieldset');box.append(element('legend','Pakete / paylaşım kararına dahil dosyalar'));
  for(const file of files.filter(f=>!f.url)) {
    const input=studioControl('input',{type:'checkbox',value:file.id});
    box.append(studioField(file.name+' · '+(file.rights||'Hak kontrolü gerekiyor'),input));
  }
  return {box,selected:()=>[...box.querySelectorAll('input:checked')].map(n=>n.value)};
}
function projectForm(section,label,fields,handler) {
  let pending;
  const result=element('div');result.setAttribute('role','status');
  const form=studioForm(label,async()=>{
    const values=Object.fromEntries(Object.entries(fields).map(([key,field])=>[key,field.type==='checkbox'?field.checked:field.type==='number'?Number(field.value):field.value]));
    const signature=JSON.stringify(values);
    if(pending?.signature!==signature)pending={signature,id:newRequestId()};
    result.textContent='İşleniyor…';
    try {const response=await handler(values,pending.id);result.replaceChildren(element('p','Kaydedildi.'));
      for(const file of response.files||response.outputs||[])if(file.asset)result.append(projectDownload(file));
      if(response.asset)result.append(projectDownload(response));
      return response;
    } catch(error) {result.textContent='Tamamlanamadı. Girdiler korunuyor. '+error.message;throw error;}
  });
  for(const [key,field] of Object.entries(fields))form.form.append(studioField(field.dataset.label||key,field));
  form.form.append(form.action);section.append(form.form,result);return {form,result};
}
function projectLabel(control,label) {control.dataset.label=label;return control;}

async function showProjectCenter(id, keepOtherOpen=false) {
  projectUX('eser-merkezi-açıldı');
  const [hub,list,team,webmArchive,episode,episodeStatus]=await Promise.all([api(queryPath('/api/proje-merkez',{work:id})),api('/api/eserler'),api(queryPath('/api/ekip',{work:id})),api(queryPath('/api/kurgu-webm-arsiv',{work:id})),api(queryPath('/api/bolum-paketi',{work:id})),api(queryPath('/api/bolum-durum',{work:id}))]);
  const work={...list.works.find(w=>w.id===id),companyRooms:list.rooms,reviewModels:team.evaluation_models};
  const panel=studioSection(work.title+' · Eser merkezi');panel.dataset.project=id;
  const refresh=async()=>{const top=byId('desk-content').scrollTop;const otherOpen=Boolean(panel.querySelector('details[data-work-other]')?.open);await showProjectCenter(id,otherOpen);byId('desk-content').scrollTop=top;};
  const act=(action,values,request_id)=>api('/api/proje-islem',{work:id,action,...values,request_id:request_id||newRequestId()});
  const primaryNav=element('div','','work-nav-primary');
  const meczupLead=studioButton('Meczup’la bu eseri yönet',async()=>{
    if(deskDialog.open)deskDialog.close();
    await showMeczupChat(work.title+' ('+work.kind+') eseri için sıradaki adımları, ilgili odaları ve ajanları birlikte planlayalım.');
  });
  meczupLead.classList.replace('quiet','primary');
  primaryNav.append(meczupLead);  // "← Eserler" pencerenin başında zaten var
  panel.append(primaryNav);

  // M13: "Sıradaki işlem" ve "Durum" kartları olayla (bir şey değişince) yerinde yenilenir; sayfanın geri kalanı
  // (açık bölümler, yazılan alanlar) yerinde kalır. Eski "Görünümü güncelle" düğmesi kalktı.
  const topCards=(hub,team,episode,episodeStatus)=>{
  // L20 (Ö36): tek "sıradaki" cümlesi; ham iş kartı, iç istem ve devir zinciri burada görünmez, karar kendi ekranında.
  const next=element('article','','studio-record');next.append(element('h3','Sıradaki işlem'));
  const waiting=hub.next.job&&team.jobs.find(j=>j.id===hub.next.job);
  next.append(element('p',waiting?hub.next.action+': '+waiting.title:hub.next.action));
  if(waiting)next.append(studioButton(waiting.state==='Onay bekliyor'?'Sonucu incele':'İşi aç',()=>showCompany(work,hub.files,waiting.id)));

  // 2. Durum
  const statusCard=element('article','','studio-record');
  const seriesLabel=hub.profile.series||episode.plan?.series||'';
  const count=states=>team.jobs.filter(j=>states.includes(j.state)).length;
  const running=count(['Açık','Çalışıyor','Düzeltme istendi']),deciding=count(['Onay bekliyor']);
  const spent=(episodeStatus?.cost?.spent_micros||0)/1000000;
  statusCard.append(element('h3','Durum'),
    element('p',[work.kind,seriesLabel,work.rooms.map(r=>roomNames[r]||r).join(', ')].filter(Boolean).join(' · ')),
    element('p',[running?running+' iş yürüyor':'',deciding?deciding+' iş onayını bekliyor':''].filter(Boolean).join(' · ')||'Yürüyen iş yok.'));
  if(spent)statusCard.append(element('p','Model harcaması '+spent.toLocaleString(ekranYereli(),{maximumFractionDigits:2})+' $','sub'));
  return [next,statusCard];};
  let [next,statusCard]=topCards(hub,team,episode,episodeStatus);
  panel.append(next,statusCard);

  // 3. Dosyalar
  const files=companyDetails('Dosyalar');files.open=true;
  const search=projectInput();search.setAttribute('aria-label','Dosya ara');search.placeholder='Dosya adı ara';
  const fileList=element('div');
  // Atölye'nin iç dosyaları (ajan taslağı, oda denetimi, çalışma kaydı) sahibin dosyalarıyla karışmaz.
  const visible=hub.files.filter(file=>!file.internal);
  files.append(...(visible.length>4?[search]:[]),fileList);
  if(!visible.length)fileList.append(element('p','Henüz dosya yok. Aşağıdan ekle ya da Meczup’la sohbete bırak.','sub'));
  for(const file of visible) {
    const card=element('article','','studio-record');card.dataset.search=file.name.toLocaleLowerCase('tr');
    const size=file.size>1048576?(file.size/1048576).toLocaleString(ekranYereli(),{maximumFractionDigits:1})+' MB':Math.ceil(file.size/1024)+' KB';
    const versions=(file.versions||[]).map(v=>'teslim v'+v.version).join(', ');
    card.append(element('strong',file.name),element('p',[file.url?'':size,versions,file.role,file.rights,file.notes].filter(Boolean).join(' · '),'sub'));
    if(file.error)card.append(element('p',file.error,'studio-error'));
    card.append(file.url?studioLink('Kaynağı aç',file.url):projectDownload(file));
    fileList.append(card);
  }
  search.addEventListener('input',()=>{for(const card of fileList.children)card.hidden=!card.dataset.search.includes(search.value.toLocaleLowerCase('tr'));});
  const upload=studioControl('input',{type:'file',multiple:true});upload.setAttribute('aria-label','Toplu dosya seç');
  const status=element('p','Dosya başına en çok 256 MB.');status.setAttribute('role','status');
  let controller;
  const cancel=studioButton('Yüklemeyi iptal et',()=>{controller?.abort();status.textContent='Yükleme iptal edildi. Tamamlanan dosyalar duruyor.';});
  cancel.hidden=true;
  // L20: dosyayı seçmek eklemeye yeter; ayrı "ekle" düğmesi yok.
  const add=async()=>{
    const selected=[...upload.files];if(!selected.length)return;
    controller=new AbortController();cancel.hidden=false;let done=0;
    try{for(const file of selected){status.textContent=(done+1)+'/'+selected.length+' · '+file.name+' yükleniyor';await uploadWorkAsset(id,file,controller.signal);done++;}}
    finally{cancel.hidden=true;}
    status.textContent=done+' dosya kaydedildi.';await refresh();
  };
  upload.addEventListener('change',()=>add().catch(error=>notify(error.message,true)));
  files.append(upload,cancel,status);
  const local=hub.files.filter(f=>!f.url),options=local.map(f=>[f.id,f.name]);
  files.addEventListener('dragover',e=>e.preventDefault());files.addEventListener('drop',e=>{e.preventDefault();upload.files=e.dataTransfer.files;add().catch(error=>notify(error.message,true));});
  panel.append(files);

  // 4. M17 (sahip, 8 Aralık): eser tek sayfa, ayrı ekran doğuran düğme yığını yok; bir işe en çok 2 dokunuş.
  // Otomatik olanlar kendiliğinden yürür (zincirin durumu ve sonucu sohbete gelir, M26); kalan ayrıntı tek
  // kapalı "Elle seçenekler" altında. Bağlantılar ve dosya biçimleri eserle ilgili değil: Ayarlar'da.
  const recent=element('section','','work-recent');recent.dataset.workRecent='true';
  recent.append(element('h3','Son işler'));
  const jobs=[...team.jobs].sort((x,y)=>String(y.updated||y.created||'').localeCompare(String(x.updated||x.created||''))).slice(0,4);
  if(!jobs.length)recent.append(element('p','Bu eserde henüz iş yok.','sub'));
  for(const job of jobs)recent.append(element('p',job.title+' · '+(roomNames[job.room]||job.room)+' · '+job.state));
  panel.append(recent);
  const other=elleSecenekler();other.dataset.workOther='true';other.open=Boolean(keepOtherOpen);
  const moreGrid=element('div','','work-more-grid');
  moreGrid.append(
    studioButton('Ekip akışı',()=>showCompany(work,hub.files)),
    studioButton('Oda erişimini düzenle',()=>showWorks(work)),
    studioButton('Üretim teklifleri',()=>showProduction(work)),
    studioButton('Oda ve ajan dosyaları',()=>showRoomFiles(work))
  );
  other.append(moreGrid);
  // M13: "Diğer" bölümünün ağır içeriği (bölüm stüdyosu, üretim, belgeler, klasörler, gelişmiş araçlar) yalnız
  // açılınca kurulur; kapalıyken ne çizilir ne kendi istekleri/yenilemeleri çalışır.
  let otherFilled=false;
  const fillOther=()=>{if(otherFilled)return;otherFilled=true;
  // Bölüm stüdyosu yalnız video işinde ya da bölüm planı varsa; kitap metni kartı yalnız kitapta.
  if(episode.plan||!['Kitap','Şarkı','Araştırma'].includes(work.kind)){const epNode=episodeStudio(work,hub,episode,refresh,episodeStatus);epNode.dataset.workTab='studio';other.append(epNode);}
  if(typeof renderWorkAutomationCards==='function'){
    other.append(renderWorkAutomationCards(work,refresh));
  }
  const production=companyDetails('Ses, altyazı ve kurgu');production.dataset.workTab='studio';
  if(work.rooms.includes('Kurgu'))production.append(kurguAudioControls(work,team.jobs,refresh),kurguSubtitleControls(work,team.jobs,refresh),kurguRoughcutControls(work,team.jobs,refresh,hub.files));
  else production.append(element('p','Kurgu üretimi için eser oda erişimini düzenle.'));
  if(work.rooms.includes('Müzisyen'))production.append(musicDraftControls(work));
  if(webmArchive.items?.length)production.append(kurguArchiveReview(work,webmArchive.items,hub.comments));
  // Results remain the same evaluations, with read evidence and independent review.
  production.append(evaluationControls(work,team.evaluations||[],team.evaluation_models,refresh,team.jobs,false));
  other.append(production);
  if(work.rooms.includes('Redaktör')){const docSec=projectDocuments(work,hub,act,refresh);docSec.dataset.workTab='files';other.append(docSec);}
  const fileAdvanced=companyDetails('Dosya notu, hak bilgisi ve karşılaştırma');
  const comment=companyDetails('Dosyanın bir anına not yaz');
  projectForm(comment,'Yorumu kaydet',{
    asset:projectLabel(projectChoice(options),'Yorum dosyası'),at_ms:projectLabel(projectInput('0','number'),'Kaçıncı saniye'),note:projectLabel(projectText(),'Yorum'),
    make_task:projectLabel(projectInput('','checkbox'),'Yorumu göreve çevir'),room:projectLabel(studioSelect(work.rooms.map(r=>[r,roomNames[r]])),'Sorumlu oda')
  },(values,request)=>act('comment',{...values,at_ms:Math.round(values.at_ms*1000)},request));
  for(const note of hub.comments)comment.append(element('p',note.note+' · '+(note.at_ms/1000)+'. saniye'));
  const labels=companyDetails('Dosya rolü ve kullanım hakkı');
  projectForm(labels,'Dosya bilgisini kaydet',{asset:projectLabel(projectChoice(options),'Sınıflandırılacak dosya'),role:projectLabel(studioSelect(['Kaynak','Taslak','Teslim','Altyazı','Kapak'].map(v=>[v,v])),'Dosya rolü'),rights:projectLabel(studioSelect(['Kontrol gerekiyor','Kendi eserim','İzinli','İzinli örnek'].map(v=>[v,v])),'Hak durumu'),note:projectLabel(projectText(),'Kaynak / konuşmacı izni / yapay medya açıklaması')},(v,r)=>act('label',v,r));
  const compare=companyDetails('İki metin dosyasını karşılaştır');
  projectForm(compare,'Sürüm farkını göster',{left:projectLabel(projectChoice(options),'Önceki metin'),right:projectLabel(projectChoice(options),'Yeni metin')},(v,r)=>act('compare',v,r));
  fileAdvanced.append(comment,labels,compare);
  other.append(fileAdvanced);
  const measurements=companyDetails('Yayın sonucundan yeni deneme');
  if(!hub.measurements.length)measurements.append(element('p','Kayıtlı kanal ölçümü yok. Performans ekranından yetkili YouTube hesabını bağla veya kampanya sonucuna veri erişilemiyor notu ekle. Öneri, ölçülmüş veri sayılmaz.'));
  for(const measurement of hub.measurements){const card=companyDetails(measurement.title+' · '+measurement.start+'–'+measurement.end);card.append(projectJson(measurement.metrics));projectForm(card,'Bu ölçümden yeni deneme fırsatı aç',{reason:projectLabel(projectText(),'Verinin sınırı ve neden ilgili olduğu'),proposed:projectLabel(projectText(),'Hipotez / önerilen yeni deneme')},(v,r)=>act('measurement_opportunity',{...v,account:measurement.account,video:measurement.video,start:measurement.start,end:measurement.end},r));measurements.append(card);}
  // M17-c5: ajan teslimi tek dosyadır, paket gerekmez; sahibin eklediği dosyalarla paket kurmak onun seçimi.
  // Roller dosya türünden kendiliğinden dolar (ana çıktı, altyazı, kapak, kaynak ses).
  const bundle=companyDetails('Çok dosyalı teslim paketi');
  const pending=team.jobs.filter(j=>j.state==='Onay bekliyor'&&j.versions[0]);
  const bundleJob=projectChoice(pending.map(j=>[j.id,j.title+' · v'+j.versions[0].version]));const selections=projectFiles(local);
  const bundleRoles=new Map(),bundleRights=new Map();
  const mainAssets=new Set(pending.map(j=>j.versions[0].asset).filter(Boolean));
  const guessRole=file=>mainAssets.has(file.id)?'Ana çıktı':/\.(srt|vtt)$/i.test(file.name)?'Altyazı':/\.(png|jpe?g|webp|gif)$/i.test(file.name)?'Kapak':/\.(wav|mp3|m4a|aac|ogg|flac)$/i.test(file.name)?'Kaynak':'Ek';
  for(const file of local){const role=studioSelect(['Ek','Ana çıktı','Kaynak','Altyazı','Kapak'].map(v=>[v,v]));role.value=guessRole(file);const right=studioSelect(['Kontrol gerekiyor','Kendi eserim','İzinli','İzinli örnek'].map(v=>[v,v]));bundleRoles.set(file.id,role);bundleRights.set(file.id,right);selections.box.append(studioField(file.name+' · rol',role),studioField(file.name+' · hak',right));}
  bundle.append(studioField('Paketlenecek bekleyen teslim',bundleJob),selections.box,studioButton('Teslim paketini kaydet',async()=>{
    const job=pending.find(j=>j.id===bundleJob.value);if(!job)throw new Error('Güncel bekleyen teslimi seç.');
    await act('bundle',{job:job.id,version:job.versions[0].version,files:selections.selected().map(asset=>({asset,role:bundleRoles.get(asset).value,rights:bundleRights.get(asset).value}))});
    notify('Paket kaydedildi; eski telefon incelemesi geçersiz. Güncel incelemeyi aç.');
  }));
  const profile=companyDetails('Seri ve çalışma tercihleri');
  profile.append(element('p','Ana dosya, değişmesine izin verilen alanlar, vokal ve görsel kimlik, altyazı/dublaj tercihlerini burada belirtebilirsin. Tercihler yeni çalışma planına ve teslim kaydına sürümüyle bağlanır. Değişiklik, önceki tercihle üretilen bağlı işi yeniden değerlendirmeyi gerektirir.'));
  projectForm(profile,'Eser bağlamını kaydet',{parent:projectLabel(projectChoice(list.works.filter(w=>w.id!==id).map(w=>[w.id,w.title]),'Üst eser yok'),'Üst eser / seri'),series:projectLabel(projectInput(hub.profile.series),'Seri adı'),kind:projectLabel(projectInput(hub.profile.kind||work.kind),'Üretim şablonu'),preferences:projectLabel(projectText(hub.profile.preferences),'Eser tercihleri (yetki vermez)')},(v,r)=>act('profile',v,r));
  if(hub.measurements.length)other.append(measurements);
  if(pending.length)other.append(bundle);
  other.append(projectPackaging(work,hub,act),profile);
  if(work.rooms.includes('Kurgu'))other.append(projectTranscription(work,local,act,hub.transcriptions,hub.sharing));
  if(work.rooms.includes('Kurgu')){
    const scenes=companyDetails('Sahne kartı');
    projectForm(scenes,'Sahne kartını yerel dosyaya kaydet',{asset:projectLabel(projectChoice(options),'Sahne kaynak dosyası'),start_ms:projectLabel(projectInput('0','number'),'Sahne kaynak giriş (ms)'),end_ms:projectLabel(projectInput('3000','number'),'Sahne kaynak çıkış (ms)'),speaker:projectLabel(projectInput(),'Konuşmacı / bölüm'),reference:projectLabel(projectText(),'Görsel referans ve kaynak hakkı'),prompt:projectLabel(projectText(),'Gölge / figür / animasyon önerisi'),variant:projectLabel(projectInput(),'Varyant / önceki kart kimliği'),notes:projectLabel(projectText(),'Kesme ve ritim gerekçesi'),review:projectLabel(projectText(),'Anlaşılabilirlik, geçiş, kaynak ve görsel tutarlılık incelemesi')},(v,r)=>act('scene',v,r));other.append(scenes);
  }
  if(work.rooms.includes('finance')||work.rooms.includes('ledger'))other.append(studioButton('Finans ve belge denetimi',()=>showFinanceAudit(work,local)));
  };
  if(other.open)fillOther();else other.addEventListener('toggle',()=>{if(other.open)fillOther();});
  panel.append(other);
  degisinceCalistir(async()=>{
    const [h,t,e,es]=await Promise.all([api(queryPath('/api/proje-merkez',{work:id})),api(queryPath('/api/ekip',{work:id})),
      api(queryPath('/api/bolum-paketi',{work:id})),api(queryPath('/api/bolum-durum',{work:id}))]);
    if(!panel.isConnected||next.contains(document.activeElement))return;
    const [n2,s2]=topCards(h,t,e,es);next.replaceWith(n2);statusCard.replaceWith(s2);next=n2;statusCard=s2;
  },{dugum:panel,enAz:4000});
}

function projectDocuments(work,hub,act,refresh) {
  const section=companyDetails('Metin ve belge');const latest=hub.documents[0];
  projectForm(section,'Yeni metin sürümünü kaydet',{title:projectLabel(projectInput(latest?.title||work.title),'Metin başlığı'),body:projectLabel(projectText(latest?.body,10),'Düzenlenebilir metin'),author:projectLabel(projectInput('Yazar'),'Bu sürümü hazırlayan')},(v,r)=>act('document',{...v,version:latest?.version||0},r));
  const importing=companyDetails('TXT / DOCX / PDF içe aktar');let importRequest;
  const form=projectForm(importing,'Seçili alanı oku ve sürüm oluştur',{
    asset:projectLabel(projectChoice(hub.files.filter(f=>/\.(txt|md|docx|pdf)$/i.test(f.name)).map(f=>[f.id,f.name])),'İçe alınacak belge'),
    title:projectLabel(projectInput(work.title),'İçe alınan metin başlığı'),author:projectLabel(projectInput('Yazar'),'Hazırlayan'),page_start:projectLabel(projectInput('1','number'),'PDF ilk sayfa'),page_end:projectLabel(projectInput('1','number'),'PDF son sayfa')
  },async(v,r)=>{importRequest=r;
    // M13: "Okuma ilerlemesini göster" yerine okuma sürerken ilerleme kendiliğinden görünür.
    const watch=setInterval(async()=>{if(!importing.isConnected){clearInterval(watch);return;}
      try{const p=await api(queryPath('/api/proje-durum',{work:work.id,id:r}));
        if(p.phase&&importing.isConnected)form.result.replaceChildren(element('p',p.phase+' · %'+(p.percent||0)));
        if(!p.phase||p.phase!=='Okunuyor')clearInterval(watch);}catch{clearInterval(watch);}},1500);
    return act('import_document',{...v,version:latest?.version||0},r);});
  importing.append(studioButton('Belge okumasını iptal et',()=>api('/api/proje-islem',{work:work.id,action:'cancel_document',request_id:importRequest})));
  section.append(importing);
  if(latest)projectForm(section,'Redaksiyonu ayrıca onayla',{reviewer:projectLabel(projectInput(),'Bağımsız inceleyici'),note:projectLabel(projectText(),'Üslup / edebî kalite incelemesi'),rights:projectLabel(projectText(),'Alıntı kaynağı ve hak incelemesi')},(v,r)=>act('document',{...v,version:latest.version,approve:true},r));
  // M13: "Metin geçmişini yeniden aç" yerine bölüm açıkken metin geçmişi olayla yerinde yenilenir.
  const history=element('div');
  const drawHistory=docs=>{history.replaceChildren();for(const doc of docs){const item=companyDetails('Metin v'+doc.version+' · '+doc.state);item.append(element('p',doc.author+' · '+doc.created),projectJson(doc.source),element('pre',doc.body));for(const file of doc.files)item.append(projectDownload(file));if(doc.review)item.append(projectJson(JSON.parse(doc.review)));history.append(item);}};
  drawHistory(hub.documents);section.append(history);
  degisinceCalistir(async()=>{if(!section.open)return;const fresh=await api(queryPath('/api/proje-merkez',{work:work.id}));
    if(history.isConnected&&!history.contains(document.activeElement))drawHistory(fresh.documents);},{dugum:section,enAz:4000});
  return section;
}

function projectPackaging(work,hub,act) {
  const section=companyDetails('Dosyaları paketle');const selected=projectFiles(hub.files);section.append(selected.box);
  projectForm(section,'Seçili dosyalardan yerel ZIP paketi oluştur',{
    title:projectLabel(projectInput(work.title),'Paket başlığı'),description:projectLabel(projectText(),'Açıklama / hipotez / sahne notları'),credits:projectLabel(projectText(),'Krediler / kaynakça / konuşmacılar'),rights:projectLabel(projectText(),'Kullanım hakkı / yapay ses ve görsel açıklaması'),platform:projectLabel(projectInput('Editör / elle yayın'),'Hedef platform'),country:projectLabel(projectInput('TR'),'Ülke'),timezone:projectLabel(projectInput('Europe/Istanbul'),'Saat dilimi'),
    job:projectLabel(projectChoice(hub.jobs.filter(j=>['Onaylandı','Devredildi'].includes(j.state)).map(j=>[j.id,j.title])),'Onaylı ana teslim (yayın paketi için)'),version:projectLabel(projectInput('1','number'),'Onaylı teslim sürümü')
  },(v,r)=>act('package',{...v,assets:selected.selected()},r));
  projectForm(section,'Ekip paketini içe aktar (onay yetkisi taşımaz)',{asset:projectLabel(projectChoice(hub.files.filter(f=>f.name.endsWith('.zip')).map(f=>[f.id,f.name])),'Yüklenmiş eser paketi ZIP')},(v,r)=>act('import_package',v,r));
  section.append(element('p','Paket yalnız bu cihazda hazırlanır; kimseye gönderilmez.'));
  return section;
}

function projectTranscription(work,files,act,history=[],sharingHistory=[]) {
  const section=companyDetails('Sesi yazıya dök');
  const asset=projectChoice(files.filter(f=>/\.wav$/i.test(f.name)).map(f=>[f.id,f.name]));const model=projectInput('');model.placeholder='Boş bırak: güncel Flash modeli';
  let sharing,sharedAsset,preview,request=newRequestId();const output=element('div');
  section.append(element('p','Ücretsiz yol: yukarıdaki yerel altyazıda doğrulanmış dökümü kullan. Bu adaptör yalnız seçilen WAV’ı Google’a gönderir. Ses maliyeti bilinmiyor.'));
  section.append(studioField('Paylaşılacak WAV (en çok 8 MB)',asset),studioField('Google hesabında erişilebilen ses modeli',model));
  // M3b-5b: paylaşım onayı + önizle + onay kutusu + başlat dört adımdı; aynı işin tek kararı. Kapsam ve maliyet
  // düğmenin üstünde yazılı; tek dokunuş 1 saatlik paylaşımı açar, imzalı önizlemeyi alır ve çağrıyı başlatır.
  // Sunucudaki kilitler aynen (paylaşım kaydı, imzalı önizleme, confirmed). Paylaşım aşağıdan geri alınır.
  section.append(element('p','Tek dokunuşla: yalnız seçilen WAV 1 saatliğine Google’a açılır, 1 model çağrısı yapılır. Hafıza ve öteki dosyalar gitmez. Üst sınır, Atölye’nin bildiği model fiyatıyla çağrıdan önce ayrılır.','sub'));
  section.append(studioButton('Bu WAV’ı Google’a gönder ve dökümü başlat (1 çağrı)',async()=>{
      if(!asset.value)throw new Error('Önce gönderilecek WAV’ı seç.');
      if(!sharing||sharedAsset!==asset.value){if(sharedAsset&&sharedAsset!==asset.value)request=newRequestId();sharing=await act('share',{assets:[asset.value],purpose:'Döküm',hours:1,confirmed:true});sharedAsset=asset.value;}
      preview=await api('/api/dokum-onizle',{work:work.id,asset:asset.value,model:model.value,sharing:sharing.id,request_id:request,language:'Türkçe'});
      const response=await api('/api/dokum-calistir',{...preview,confirmed:true,asset:asset.value,model:model.value,sharing:sharing.id});
      output.replaceChildren(element('p','Döküm tamamlandı · 1 model çağrısı · '+preview.cost_note,'sub'),projectJson(response));for(const f of response.outputs)output.append(projectDownload(f));}),
    studioButton('Paylaşım kararını iptal et',async()=>{if(sharing)await act('share',{revoke:sharing.id});sharing=null;output.textContent='Paylaşım kararı iptal edildi.';}),output);
  // M17-c4: yarıda kalan döküm diske indiyse işçi döngüsünde kendiliğinden kaydedilir; elle kurtarma düğmesi yok.
  for(const entry of history){const card=companyDetails('Kayıtlı döküm · '+entry.state);card.append(element('p',entry.model+' · '+entry.created+' · '+entry.error),(entry.state!=='Tamamlandı'&&entry.state!=='Çalışıyor'?element('p','Diske inmiş sonuç kendiliğinden kaydedilir; yeni çağrı yapılmaz.','studio-message'):''));if(entry.result)for(const file of JSON.parse(entry.result).outputs||[])card.append(projectDownload(file));section.append(card);}
  for(const entry of sharingHistory.filter(item=>!item.revoked)){const card=element('p',entry.purpose+' · '+entry.expires);card.append(studioButton('Bu paylaşım kararını iptal et',async()=>{await act('share',{revoke:entry.id});card.remove();}));section.append(card);}
  return section;
}

async function showStudioRoutines(work='',savedMsg='') {
  const [data,works]=await Promise.all([api('/api/rutinler'),api('/api/eserler')]);const panel=studioSection('Rutinler');
  if(savedMsg){const s=element('p',savedMsg);s.setAttribute('role','status');panel.append(s);}
  const change=v=>api('/api/rutin-islem',v);
  const saveAndRefresh=async v=>{const res=await change(v);setTimeout(()=>{if(panel.isConnected)showStudioRoutines(work,'Kaydedildi.').catch(()=>{});},0);return res;};
  // L20 (Ö27): önce kendiliğinden yapılanlar (ne, ne zaman, en son ne zaman); formlar tek "elle yap"ın arkasında.
  panel.append(element('p',data.service+(data.muted?' Sessiz saatte bildirim gelmez.':''),'sub'));
  const routines=element('ul','','rutin-listesi');
  for(const row of data.routines||[]){const item=element('li');item.append(element('strong',row.name),
    element('span',[row.room,row.when,row.last?'son '+studioDate(row.last):'henüz çalışmadı'].filter(Boolean).join(' · '),'sub'));routines.append(item);}
  panel.append(routines);
  for(const feed of data.feeds)routines.append((()=>{const item=element('li');item.append(element('strong',feed.name),
    element('span',(!data.settings.enabled?'Rutinler kapalı: taranmıyor':!feed.enabled?'taranmıyor':'yarım saatte bir')+(feed.last_success?' · son '+studioDate(feed.last_success):'')+(feed.error?' · '+feed.error:''),'sub'));return item;})());
  // M6: kaynak başına "Kaynak olayı" kartı (Okundu / Bir saat ertele) yerine tek satır; Meczup okur, işine yarayanı söyler.
  if(data.sources_line)panel.append(element('p',data.sources_line,'sub'));
  const settings=companyDetails('Bildirim ve sessiz saat');
  const check=v=>{const n=projectInput('','checkbox');n.checked=Boolean(v);return n;};
  projectForm(settings,'Kaydet',{
    enabled:projectLabel(check(data.settings.enabled),'Hatırlatma ve özetler çalışsın'),daily:projectLabel(check(data.settings.daily),'Günlük özet'),weekly:projectLabel(check(data.settings.weekly),'Haftalık iş yükü'),
    hide_private:projectLabel(check(data.settings.hide_private),'Bildirimde içeriği gizle'),quiet_start:projectLabel(projectInput(String(data.settings.quiet_start),'number'),'Sessiz saat başlangıcı'),quiet_end:projectLabel(projectInput(String(data.settings.quiet_end),'number'),'Sessiz saat bitişi')
  },v=>saveAndRefresh({action:'settings',offset_minutes:-new Date().getTimezoneOffset(),focus_start:data.settings.focus_start,focus_end:data.settings.focus_end,...v}));
  const manual=companyDetails('Kaynak ya da etkinlik ekle');
  projectForm(manual,'Ekle',{title:projectLabel(projectInput(),'Olay başlığı'),url:projectLabel(projectInput('','url'),'Kaynak bağlantısı'),published:projectLabel(projectInput('','date'),'Tarihi'),kind:projectLabel(studioSelect(['Editör önerisi','Takvim','Resmi veri','Topluluk sinyali'].map(v=>[v,v])),'Tür'),body:projectLabel(projectText(),'Not')},v=>saveAndRefresh({action:'manual_event',...v}));
  const workPicker=()=>{const field=projectChoice(works.works.map(w=>[w.id,w.title]));field.value=work;return field;};
  // M25: üstte Meczup'un "işine yarar" dedikleri, tek dokunuş "Fırsata bağla"; diğerleri kapalı "Diğer kaynaklar (N)" altında.
  // L11 (Ö20): kart tek haber; başlık, yayıncı, Türkçe tarih ve bulan odalar. "Fırsata bağla" Meczup'un işine yarar
  // dediklerinde ve sahibin kendi getirdiği kaynakta; taramanın getirdiği öteki kaynaklarda form yok.
  const renderEventCard=event=>{
    const card=companyDetails(event.title);
    const meta=[event.publisher,event.published_label,(event.rooms||[]).join(', ')].filter(Boolean).join(' · ');
    if(meta)card.append(element('p',meta,'sub'));
    if(event.meczup_note)card.append(element('p','Meczup okuması: '+event.meczup_note,'sub'));
    if(event.body)card.append(element('p',event.body));
    card.append(studioLink('Kaynağı aç',event.url));
    if(event.opportunity)card.append(element('p','Fırsata bağlandı.','sub'));
    else if(event.useful||event.own){
      const picker=workPicker();
      card.append(studioField('İlgili eser',picker),studioButton('Fırsata bağla',async()=>{
        if(!picker.value)throw new Error('Önce ilgili eseri seç.');
        await change({action:'opportunity',id:event.id,work:picker.value});
        await showStudioRoutines(work,'Kaydedildi.');
      }));
    }
    return card;
  };
  const usefulEvents=data.events.filter(e=>e.useful),otherEvents=data.events.filter(e=>!e.useful);
  for(const event of usefulEvents)panel.append(renderEventCard(event));
  if(otherEvents.length){const otherBox=companyDetails('Diğer kaynaklar ('+otherEvents.length+')');for(const event of otherEvents)otherBox.append(renderEventCard(event));panel.append(otherBox);}
  const reminder=companyDetails('Hatırlatma kur');
  projectForm(reminder,'Hatırlat',{work:projectLabel(workPicker(),'Eser (kişisel için boş)'),when:projectLabel(projectInput('','datetime-local'),'Kontrol zamanı'),note:projectLabel(projectText(),'Hatırlatma')},(v,r)=>saveAndRefresh({action:'enqueue',kind:'deadline',dedupe:'reminder:'+r,work:v.work,when:new Date(v.when).toISOString(),payload:{title:'Hatırlatma',note:v.note}}));
  const noticeLabels={deadline:'Son başvuru hatırlatması',daily_summary:'Günlük özet',weekly_plan:'Haftalık plan',delivery_notice:'Teslim haberi',file_check:'Dosya denetimi',reminder:'Hatırlatma'};
  for(const notice of data.notices){const card=element('article','','studio-record');card.append(element('strong',noticeLabels[notice.kind]||notice.kind),element('p',data.settings.hide_private?'Özel önizleme gizli; ilgili eserden incele.':notice.title+' · '+notice.body));if(notice.work)card.append(studioButton('İlgili eseri ve kararı aç',()=>showWork(notice.work)));card.append(studioButton('Okundu',async()=>{await change({action:'notice',id:notice.id,read:true});card.remove();}),studioButton('Bir saat ertele',async()=>{await change({action:'notice',id:notice.id,snooze_until:new Date(Date.now()+3600000).toISOString()});card.remove();}));panel.append(card);}
  const jobsBox=companyDetails('Zamanlanmış işler ('+data.jobs.length+')');
  for(const job of data.jobs){const card=element('article','','studio-record');
    card.append(element('strong',(noticeLabels[job.kind]||job.kind)+' · '+job.state),element('p',[job.next_run?studioDate(job.next_run):'',job.error].filter(Boolean).join(' · '),'sub'));
    if(!['Tamamlandı','İptal edildi'].includes(job.state))for(const [command,label] of [['pause','Duraklat'],['resume','Devam et'],['cancel','İptal et'],['retry','Yeniden dene']])card.append(studioButton(label,async()=>{await change({action:'job',id:job.id,command});await showStudioRoutines(work);}));
    jobsBox.append(card);}
  panel.append(elleSecenekler(settings,manual,reminder,...(data.jobs.length?[jobsBox]:[])));
}

// L19 (Ö58): sağlayıcı durumları elle doldurulmaz; Atölye bağlantıların durumunu Bağlantılar'da kendisi gösterir.
// Burada yalnız dosya biçimleri ve isteğe bağlı yerel kullanım ölçümü kaldı.
async function showFileFormats() {
  const data=await api('/api/yetenekler');const panel=studioSection('Dosya biçimleri');
  for(const [kind,note] of Object.entries(data.formats))panel.append(element('p',kind+' · '+note));
  panel.append(element('p','Android: yerel sunuculu uygulama. Windows/macOS/Linux: başlangıç betikleri. iOS ve diğer tarayıcılar: çalışan Atölye’ye eşleştirilmiş telefon ekranı.','sub'));
  const telemetry=projectInput('','checkbox');telemetry.checked=localStorage.getItem('meczup-ux-optin')==='yes';telemetry.addEventListener('change',()=>localStorage.setItem('meczup-ux-optin',telemetry.checked?'yes':'no'));
  panel.append(studioField('İsteğe bağlı yerel kullanım ölçümü (yalnız bu tarayıcıda, eser metni içermez)',telemetry),element('p',JSON.parse(localStorage.getItem('meczup-ux-events')||'[]').length+' yerel kullanım olayı kayıtlı.','sub'),studioButton('Yerel kullanım ölçümünü sil',()=>localStorage.removeItem('meczup-ux-events')));
}

async function showFinanceAudit(work,files) {
  const [data,routines]=await Promise.all([api(queryPath('/api/finans-denetim',{work:work.id})),api('/api/rutinler')]);const panel=studioSection('Finans ve belge denetimi · '+work.title);
  const act=(action,v,r)=>api('/api/finans-islem',{work:work.id,action,...v,request_id:r});panel.append(studioButton('Esere dön',()=>showWork(work.id)),element('p',data.live_execution));
  if(work.rooms.includes('finance')){
    const section=companyDetails('Resmî olay → kaynaklı değerlendirme');
    projectForm(section,'Değerlendirmeyi ve bildirimi kaydet',{event:projectLabel(projectChoice(routines.events.filter(e=>e.kind==='Resmi veri').map(e=>[e.id,e.title+' · '+e.published])),'Resmî kaynak olayı'),affected:projectLabel(projectText(),'Etkilenen varlık / izleme listesi'),analysis:projectLabel(projectText(),'Gerekçeli değerlendirme'),counter:projectLabel(projectText(),'Karşı senaryo'),fresh_until:projectLabel(projectInput(new Date(Date.now()+86400000).toISOString()),'Güncellik sonu (saat dilimli)')},(v,r)=>act('assessment',v,r));panel.append(section);
    const strategy=companyDetails('Strateji sürümü ve maliyetli tarihsel sınama');const current=data.strategies[0]?.version||0;
    projectForm(strategy,'Yeni strateji sürümünü kaydet',{title:projectLabel(projectInput(),'Strateji adı'),fast:projectLabel(projectInput('5','number'),'Hızlı pencere'),slow:projectLabel(projectInput('20','number'),'Yavaş pencere'),commission_bps:projectLabel(projectInput('10','number'),'Komisyon (baz puan)'),slippage_bps:projectLabel(projectInput('10','number'),'Kayma (baz puan)'),counter:projectLabel(projectText(),'Karşı tez'),invalidates:projectLabel(projectText(),'Geçersizlik / risk koşulu')},(v,r)=>act('strategy',{...v,version:current},r));
    projectForm(strategy,'CSV üzerinde dönem dışı sınamayı çalıştır',{asset:projectLabel(projectChoice(files.filter(f=>f.name.endsWith('.csv')).map(f=>[f.id,f.name])),'Tarihli fiyat CSV'),version:projectLabel(studioSelect(data.strategies.map(s=>[String(s.version),'v'+s.version+' · '+s.title])),'Kayıtlı strateji sürümü')},(v,r)=>act('backtest',{...v,version:Number(v.version),holdout:true},r));panel.append(strategy);
  }
  if(work.rooms.includes('ledger')){
    const expense=companyDetails('Belge / gider eşleştirme');projectForm(expense,'Belgeyi kaydet veya tekrar önerisini göster',{asset:projectLabel(projectChoice(files.map(f=>[f.id,f.name])),'Fatura / fiş dosyası'),currency:projectLabel(studioSelect(['TRY','USD','EUR'].map(v=>[v,v])),'Para birimi'),amount:projectLabel(projectInput(),'Tutar'),counterparty:projectLabel(projectInput(),'Karşı taraf'),subject:projectLabel(projectInput(),'Eser / kampanya / üretim'),note:projectLabel(projectText(),'Ödeme / tahsilat / mutabakat notu')},(v,r)=>act('expense',v,r));panel.append(expense);
    const usage=companyDetails('Tahmin / kota / teyitli kullanım');projectForm(usage,'Kullanım kaydını sakla',Object.fromEntries([['subject','Araç / teklif / kampanya'],['unit','Birim veya abonelik kotası'],['estimate','Tahmin (bilinmiyorsa boş)'],['reserved','Rezerve tutar'],['provider_report','Sağlayıcı bildirimi'],['confirmed','Teyitli harcama'],['currency','Para birimi / kredi'],['source','Kaynak / tarih / kur ve hesap yöntemi']].map(([key,label])=>[key,projectLabel(projectInput(),label)])),(v,r)=>act('usage',v,r));panel.append(usage);
  }
  const financeLabels={assessments:'Kaynaklı Değerlendirmeler',strategies:'Strateji Sürümleri',backtests:'Tarihsel Sınamalar',documents:'Muhasebe Belgeleri ve Kullanım',markets:'Piyasa Verileri'};
  for(const key of ['assessments','strategies','backtests','documents','markets']){const details=companyDetails(financeLabels[key]||key);details.append(projectJson(data[key]));panel.append(details);}
}

document.addEventListener('DOMContentLoaded',()=>{
  if(isPhone)return;
  const menu=document.querySelector('#desk-dock .secondary-tools-menu');
  const details=document.querySelector('#desk-dock .secondary-tools');
  if(menu){
    const routinesBtn=studioButton('Rutinler',()=>{if(details)details.open=false;showStudioRoutines();});
    const providersBtn=studioButton('Dosya biçimleri',()=>{if(details)details.open=false;showFileFormats();});
    routinesBtn.id='open-routines';
    providersBtn.id='open-formats';
    menu.append(routinesBtn);
    // M17: sağlayıcılar ve biçimler eserle ilgili değil, Ayarlar'da (eser ekranındaki "Diğer"den taşındı).
    const settingsHome=byId('open-management');
    if(settingsHome)settingsHome.after(providersBtn);else menu.append(providersBtn);
  }
});
