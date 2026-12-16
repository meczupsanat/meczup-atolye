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
  primaryNav.append(meczupLead,studioButton('Tüm eserler',()=>showWorks()));
  panel.append(primaryNav);

  // M13: "Sıradaki işlem" ve "Durum" kartları olayla (bir şey değişince) yerinde yenilenir; sayfanın geri kalanı
  // (açık bölümler, yazılan alanlar) yerinde kalır. Eski "Görünümü güncelle" düğmesi kalktı.
  const topCards=(hub,team,episode,episodeStatus)=>{
  // 1. Sıradaki işlem
  const next=element('article','','studio-record');next.append(element('h3','Sıradaki işlem'),element('p',hub.next.action));
  if(hub.next.job){const job=team.jobs.find(j=>j.id===hub.next.job);if(job){const card=companyJobCard(job,work,hub.files,refresh);card.open=true;next.append(card);}}

  // 2. Durum
  const statusCard=element('article','','studio-record');
  statusCard.append(element('h3','Durum'));
  const seriesLabel=hub.profile.series||episode.plan?.series||'';
  const roomsLabel=work.rooms.map(r=>roomNames[r]||r).join(', ');
  statusCard.append(element('p',[work.kind,seriesLabel].filter(Boolean).join(' · ')+(roomsLabel?' · Odalar: '+roomsLabel:'')));
  statusCard.append(element('p',episodeStatus?.message||(episode.plan?episode.plan.languages.join(' · ')+' · '+episode.plan.title:'Henüz bölüm planı kaydedilmedi.')));
  const costLine=episodeStatus?.cost
    ? ('Model kullanımı · '+(episodeStatus.cost.spent_micros/1000000)+' USD'
       +(episodeStatus.cost.budget_micros===null?' · eser bütçesi belirlenmedi':' / bütçe '+(episodeStatus.cost.budget_micros/1000000)+' USD'))
    : (hub.usage.length?hub.usage.map(u=>u.subject+' · tahmin '+(u.estimate||'bilinmiyor')+' · teyit '+(u.confirmed||'bekliyor')+' '+u.currency).join('\n'):'Bütçe: bu eserde teyitli kullanım kaydı yok.');
  statusCard.append(element('p',costLine,'sub'));
  return [next,statusCard];};
  let [next,statusCard]=topCards(hub,team,episode,episodeStatus);
  panel.append(next,statusCard);

  // 3. Dosyalar
  const files=companyDetails('Dosyalar, sürümler ve zaman kodlu notlar');files.open=true;
  const search=projectInput();search.setAttribute('aria-label','Dosya ara');search.placeholder='Dosya, kimlik veya teslim sürümü ara';files.append(search);
  const fileList=element('div');
  for(const file of hub.files) {
    const card=element('article','','studio-record');card.dataset.search=(file.name+' '+file.id+' '+JSON.stringify(file.versions)).toLocaleLowerCase('tr');
    card.append(element('strong',file.name),element('p',file.id+' · '+Math.ceil(file.size/1024)+' KB · '+file.read_status),
      element('p',(file.versions||[]).map(v=>'Teslim v'+v.version).join(' / ')));
    if(!file.url)card.append(projectDownload(file));else card.append(studioLink('Kaynağı aç',file.url));
    if(file.sha256)card.append(element('small','SHA-256 '+file.sha256));
    if(file.role||file.rights||file.notes) {
      card.append(element('p',['Bu eserde',file.role,file.rights,file.notes].filter(Boolean).join(' · ')));
    }
    for(const origin of file.package_origins||[]) {
      const source=companyDetails('Paket kaynağı · '+(origin.source_title||'Ekip ZIP’i'));
      source.append(element('p',[origin.role,origin.rights,origin.notes].filter(Boolean).join(' · ')),
        element('small','Paket SHA-256 '+origin.package_sha256+' · Dosya '+origin.source_asset));
      card.append(source);
    }
    fileList.append(card);
  }
  search.addEventListener('input',()=>{for(const card of fileList.children)card.hidden=!card.dataset.search.includes(search.value.toLocaleLowerCase('tr'));});files.append(fileList);
  const upload=studioControl('input',{type:'file',multiple:true});upload.setAttribute('aria-label','Toplu dosya seç');
  const status=element('p','Dosya başına en çok 256 MB. Döküm: 8 MB WAV; belge: 16 MB; yerel paket: 128 MB.');status.setAttribute('role','status');
  let controller;
  const add=studioButton('Seçili dosyaları ekle',async()=>{
    const selected=[...upload.files];if(!selected.length)throw new Error('Dosyaları seç.');
    controller=new AbortController();let done=0;
    for(const file of selected){status.textContent=(done+1)+'/'+selected.length+' · '+file.name+' yükleniyor';await uploadWorkAsset(id,file,controller.signal);done++;}
    status.textContent=done+' dosya kaydedildi.';await refresh();
  });
  files.append(upload,add,studioButton('Yüklemeyi iptal et',()=>{controller?.abort();status.textContent='Aktif yükleme iptal edildi. Önceki tamamlanan dosyalar korundu.';}),status);
  const local=hub.files.filter(f=>!f.url),options=local.map(f=>[f.id,f.name]);
  files.append(kurguArchiveReview(work,webmArchive.items,hub.comments));
  files.addEventListener('dragover',e=>e.preventDefault());files.addEventListener('drop',e=>{e.preventDefault();upload.files=e.dataTransfer.files;status.textContent=upload.files.length+' dosya seçildi.';});
  panel.append(files);

  // 4. M17 (sahip, 8 Aralık): eser tek sayfa, ayrı ekran doğuran düğme yığını yok; bir işe en çok 2 dokunuş.
  // Otomatik olanlar kendiliğinden yürür (zincirin durumu ve sonucu sohbete gelir, M26); kalan ayrıntı tek
  // kapalı "Elle seçenekler" altında. Sağlayıcı durumları eserle ilgili değil: Ayarlar'da.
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
    studioButton('Rutinler ve karar kutusu',()=>showStudioRoutines(id)),
    studioButton('Oda erişimini düzenle',()=>showWorks(work)),
    studioButton('Kampanyalar ve çıkarımlar',()=>showCampaigns({work:id})),
    studioButton('Üretim teklifleri',()=>showProduction(work)),
    studioButton('Oda ve ajan dosyaları',()=>showRoomFiles(work)),
    studioButton('Performans',()=>showWorkAnalysis(id)),
    studioButton('Muhasebe',()=>showWorkLedger(id))
  );
  other.append(moreGrid);
  // M13: "Diğer" bölümünün ağır içeriği (bölüm stüdyosu, üretim, belgeler, klasörler, gelişmiş araçlar) yalnız
  // açılınca kurulur; kapalıyken ne çizilir ne kendi istekleri/yenilemeleri çalışır.
  let otherFilled=false;
  const fillOther=()=>{if(otherFilled)return;otherFilled=true;
  const epNode=episodeStudio(work,hub,episode,refresh,episodeStatus);epNode.dataset.workTab='studio';
  other.append(epNode);
  if(typeof renderWorkAutomationCards==='function'){
    other.append(renderWorkAutomationCards(work,refresh));
  }
  const production=companyDetails('Üretim · ses, altyazı ve üç konuşmacılı kurgu');production.dataset.workTab='studio';
  if(work.rooms.includes('Kurgu'))production.append(kurguAudioControls(work,team.jobs,refresh),kurguSubtitleControls(work,team.jobs,refresh),kurguRoughcutControls(work,team.jobs,refresh,hub.files));
  else production.append(element('p','Kurgu üretimi için eser oda erişimini düzenle.'));
  if(work.rooms.includes('Müzisyen'))production.append(musicDraftControls(work));
  // Results remain the same evaluations, with read evidence and independent review.
  production.append(evaluationControls(work,team.evaluations||[],team.evaluation_models,refresh,team.jobs,false));
  other.append(production);
  if(work.rooms.includes('Redaktör')){const docSec=projectDocuments(work,hub,act,refresh);docSec.dataset.workTab='files';other.append(docSec);}
  const folderTree=companyDetails('3-Katmanlı Klasör Düzeni (Meczup Havuzu → Odalar → Ajan Klasörleri)');folderTree.dataset.workTab='folders';
  const folderHost=element('div','','studio-list');
  const loadFolderTree=async()=>{
    const tree=await api(queryPath('/api/atolye-klasorler',{work:id}));
    if(!folderHost.isConnected)return;
    folderHost.replaceChildren();
    const poolCount=tree.pool?.count??(tree.meczup_pool||[]).length;
    folderHost.append(element('p','1. Katman · Meczup Ortak Havuzu: '+poolCount+' dosya kaydı. Odalar ortak havuzdan çeker; her ajan kendi klasörünü (Kaynaklar / Taslaklar / Teslimler / Yöntemler) yönetir.'));
    for(const roomEntry of tree.rooms||[]){
      const rTitle=roomEntry.label||roomNames[roomEntry.room]||roomEntry.room;
      const rCard=companyDetails('2. Katman · '+rTitle+' ('+roomEntry.agents.length+' uzman ajan klasörü)');
      for(const ag of roomEntry.agents||[]){
        const counts=Object.entries(ag.counts||{}).map(([k,v])=>k+': '+v).join(' · ');
        rCard.append(element('p','3. Katman · '+ag.agent+' → '+counts));
      }
      folderHost.append(rCard);
    }
    folderHost.append(studioButton('Oda ve ajan dosyalarını ayrıntılı aç',()=>showRoomFiles(work)));
  };
  folderTree.addEventListener('toggle',()=>{if(folderTree.open&&!folderHost.children.length)loadFolderTree().catch(err=>notify(err.message,true));});
  folderTree.append(folderHost);
  other.append(folderTree);
  const fileAdvanced=companyDetails('Gelişmiş dosya araçları (zaman kodlu yorum, hak etiketi, karşılaştırma)');
  const comment=companyDetails('Zaman kodlu yorum → görev');
  projectForm(comment,'Yorumu kaydet',{
    asset:projectLabel(projectChoice(options),'Yorum dosyası'),at_ms:projectLabel(projectInput('0','number'),'Zaman kodu (ms)'),note:projectLabel(projectText(),'Yorum'),
    make_task:projectLabel(projectInput('','checkbox'),'Yorumu göreve çevir'),room:projectLabel(studioSelect(work.rooms.map(r=>[r,roomNames[r]])),'Sorumlu oda')
  },(values,request)=>act('comment',values,request));
  for(const note of hub.comments)comment.append(element('p',note.note+' · '+note.at_ms+' ms · '+note.digest));
  const labels=companyDetails('Dosya rolü ve kullanım hakkı');
  projectForm(labels,'Dosya bilgisini kaydet',{asset:projectLabel(projectChoice(options),'Sınıflandırılacak dosya'),role:projectLabel(studioSelect(['Kaynak','Taslak','Teslim','Altyazı','Kapak'].map(v=>[v,v])),'Dosya rolü'),rights:projectLabel(studioSelect(['Kontrol gerekiyor','Kendi eserim','İzinli','İzinli örnek'].map(v=>[v,v])),'Hak durumu'),note:projectLabel(projectText(),'Kaynak / konuşmacı izni / yapay medya açıklaması')},(v,r)=>act('label',v,r));
  const compare=companyDetails('İki metin dosyasını karşılaştır');
  projectForm(compare,'Sürüm farkını göster',{left:projectLabel(projectChoice(options),'Önceki metin'),right:projectLabel(projectChoice(options),'Yeni metin')},(v,r)=>act('compare',v,r));
  fileAdvanced.append(comment,labels,compare);
  other.append(fileAdvanced);
  const advanced=companyDetails('Gelişmiş / Manuel araçlar (ölçüm, paketleme, yedek, tercihler, döküm, sahne)');advanced.dataset.workTab='advanced';
  const measurements=companyDetails('Ölçülen yayın sonucu → sonraki deneme');
  if(!hub.measurements.length)measurements.append(element('p','Kayıtlı kanal ölçümü yok. Performans ekranından yetkili YouTube hesabını bağla veya kampanya sonucuna veri erişilemiyor notu ekle. Öneri, ölçülmüş veri sayılmaz.'));
  for(const measurement of hub.measurements){const card=companyDetails(measurement.title+' · '+measurement.start+'–'+measurement.end);card.append(projectJson(measurement.metrics));projectForm(card,'Bu ölçümden yeni deneme fırsatı aç',{reason:projectLabel(projectText(),'Verinin sınırı ve neden ilgili olduğu'),proposed:projectLabel(projectText(),'Hipotez / önerilen yeni deneme')},(v,r)=>act('measurement_opportunity',{...v,account:measurement.account,video:measurement.video,start:measurement.start,end:measurement.end},r));measurements.append(card);}
  // M17-c5: ajan teslimi tek dosyadır, paket gerekmez; sahibin eklediği dosyalarla paket kurmak onun seçimi.
  // Roller dosya türünden kendiliğinden dolar (ana çıktı, altyazı, kapak, kaynak ses).
  const bundle=companyDetails('Elle seçenekler · çok dosyalı teslim paketi');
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
  const profile=companyDetails('Eser, seri ve çalışma tercihleri');
  profile.append(element('p','Kaynak master, değişmesine izin verilen alanlar, vokal ve görsel kimlik, altyazı/dublaj tercihlerini burada belirtebilirsin. Tercihler yeni çalışma planına ve teslim kanıtına sürümüyle bağlanır. Değişiklik, önceki tercihle üretilen bağlı işi yeniden değerlendirmeyi gerektirir.'));
  projectForm(profile,'Eser bağlamını kaydet',{parent:projectLabel(projectChoice(list.works.filter(w=>w.id!==id).map(w=>[w.id,w.title]),'Üst eser yok'),'Üst eser / seri'),series:projectLabel(projectInput(hub.profile.series),'Seri adı'),kind:projectLabel(projectInput(hub.profile.kind||work.kind),'Üretim şablonu'),preferences:projectLabel(projectText(hub.profile.preferences),'Eser tercihleri (yetki vermez)')},(v,r)=>act('profile',v,r));
  advanced.append(measurements,bundle,projectPackaging(work,hub,act),projectArchive(work,local),profile);
  if(work.rooms.includes('Kurgu'))advanced.append(projectTranscription(work,local,act,hub.transcriptions,hub.sharing));
  if(work.rooms.includes('Kurgu')){
    const scenes=companyDetails('İz ve Gölge · kaynak sürümüne bağlı sahne kartı');
    projectForm(scenes,'Sahne kartını yerel dosyaya kaydet',{asset:projectLabel(projectChoice(options),'Sahne kaynak dosyası'),start_ms:projectLabel(projectInput('0','number'),'Sahne kaynak giriş (ms)'),end_ms:projectLabel(projectInput('3000','number'),'Sahne kaynak çıkış (ms)'),speaker:projectLabel(projectInput(),'Konuşmacı / bölüm'),reference:projectLabel(projectText(),'Görsel referans ve kaynak hakkı'),prompt:projectLabel(projectText(),'Gölge / figür / animasyon önerisi'),variant:projectLabel(projectInput(),'Varyant / önceki kart kimliği'),notes:projectLabel(projectText(),'Kesme ve ritim gerekçesi'),review:projectLabel(projectText(),'Anlaşılabilirlik, geçiş, kaynak ve görsel tutarlılık incelemesi')},(v,r)=>act('scene',v,r));advanced.append(scenes);
  }
  if(work.rooms.includes('finance')||work.rooms.includes('ledger'))advanced.append(studioButton('Finans ve belge denetimi',()=>showFinanceAudit(work,local)));
  other.append(advanced);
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
  const section=companyDetails('Meczup · metin, redaksiyon ve belge');const latest=hub.documents[0];
  section.append(studioButton('✍ Yazı Atölyesi (Şair & Redaktör) zincirini başlat',async()=>{
    const bodyText=latest?.body||work.title;
    await api('/api/hiyerarsi-islem',{
      action:'launch',work:work.id,route:'room',room:'Redaktör',
      title:work.title+' · Şiir ve Redaksiyon İncelemesi',
      instruction:'Bu eserin metnini Meczup Yaratıcı DNA ve vezin/imge/üslup ilkelerine göre Şair → Editör → Redaktör sırasıyla inceleyip Meczup denetiminde tek onay paketi olarak sun:\n\n'+String(bodyText).slice(0,2500),
      request_id:newRequestId()
    });
    notify('Yazı Atölyesi iç devir ve Meczup denetim zinciri başlatıldı.');
    if(typeof showPersonalStudio==='function')await showPersonalStudio(work.id);
  }));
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
  const section=companyDetails('Yayın / bölüm / uzak ekip paketi');const selected=projectFiles(hub.files);section.append(selected.box);
  projectForm(section,'Seçili dosyalardan yerel ZIP paketi oluştur',{
    title:projectLabel(projectInput(work.title),'Paket başlığı'),description:projectLabel(projectText(),'Açıklama / hipotez / sahne notları'),credits:projectLabel(projectText(),'Krediler / kaynakça / konuşmacılar'),rights:projectLabel(projectText(),'Kullanım hakkı / yapay ses ve görsel açıklaması'),platform:projectLabel(projectInput('Editör / elle yayın'),'Hedef platform'),country:projectLabel(projectInput('TR'),'Ülke'),timezone:projectLabel(projectInput('Europe/Istanbul'),'Saat dilimi'),
    job:projectLabel(projectChoice(hub.jobs.filter(j=>['Onaylandı','Devredildi'].includes(j.state)).map(j=>[j.id,j.title])),'Onaylı ana teslim (yayın paketi için)'),version:projectLabel(projectInput('1','number'),'Onaylı teslim sürümü')
  },(v,r)=>act('package',{...v,assets:selected.selected()},r));
  projectForm(section,'Ekip paketini içe aktar (onay yetkisi taşımaz)',{asset:projectLabel(projectChoice(hub.files.filter(f=>f.name.endsWith('.zip')).map(f=>[f.id,f.name])),'Yüklenmiş eser paketi ZIP')},(v,r)=>act('import_package',v,r));
  section.append(element('p','Bu ZIP yerel teslimdir. Dışarı gönderme, üretim harcaması ve yayın için ayrıca kullanıcı kararı gerekir. Önizleme, döküm, SRT/VTT ve çizelge dosyalarını seçebilirsin.'));
  return section;
}

function projectArchive(work,files) {
  const section=companyDetails('Özel yedek · doğrula ve başka cihaza taşı');
  projectForm(section,'Özel çalışma yedeğini indir',{password:projectLabel(projectInput('','password'),'Şifreleme parolası (isteğe bağlı, en az 10 karakter)')},v=>api('/api/arsiv-islem',{action:'export',...v}));
  const asset=projectChoice(files.filter(f=>/\.(zip|meczup)$/i.test(f.name)).map(f=>[f.id,f.name]));const password=projectInput('','password');
  projectForm(section,'Yüklenmiş yedeği deneme doğrulamasından geçir',{asset:projectLabel(asset,'Yedek arşivi'),password:projectLabel(password,'Şifreli yedek parolası')},v=>api('/api/arsiv-islem',{action:'verify',work:work.id,...v}));
  section.append(studioButton('Doğrulanmış ZIP’i geçici indirmeye aç',async()=>{const file=await api('/api/arsiv-islem',{action:'unlock',work:work.id,asset:asset.value,password:password.value});await downloadWorkAsset(file.asset,file.name);}),
    element('p','İndirme bağlantısı 10 dakika geçerlidir. Parolayı ayrıca sakla. Yeni cihazda boş hedefe Ayarlar / Android yedek geri yükleme veya masaüstü yedekle.py içe-aktar yolunu kullan. Geri yüklemede otomatik dış işler durur. Şifresi çözülmüş ZIP’i işlem sonunda güvenli biçimde kaldır.'));
  return section;
}

function projectTranscription(work,files,act,history=[],sharingHistory=[]) {
  const section=companyDetails('İsteğe bağlı Türkçe otomatik döküm');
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
  const [data,works]=await Promise.all([api('/api/rutinler'),api('/api/eserler')]);const panel=studioSection('Rutinler, kaynaklar ve karar kutusu');
  if(savedMsg){const s=element('p',savedMsg);s.setAttribute('role','status');panel.append(s);}
  const change=v=>api('/api/rutin-islem',v);
  const saveAndRefresh=async v=>{const res=await change(v);setTimeout(()=>{if(panel.isConnected)showStudioRoutines(work,'Kaydedildi.').catch(()=>{});},0);return res;};
  panel.append(element('p',data.service+(data.muted?' · Sessiz saat: sesli/dış bildirim yok.':'')));
  // M6: kaynak başına "Kaynak olayı" kartı (Okundu / Bir saat ertele) yerine tek satır; Meczup okur, işine yarayanı söyler.
  if(data.sources_line)panel.append(element('p',data.sources_line,'sub'));
  const settings=companyDetails('Çalışma temposu ve mahremiyet');
  const check=v=>{const n=projectInput('','checkbox');n.checked=Boolean(v);return n;};
  projectForm(settings,'Rutin tercihlerini kaydet',{
    enabled:projectLabel(check(data.settings.enabled),'Atölye açıkken yerel rutinleri çalıştır'),daily:projectLabel(check(data.settings.daily),'Günlük özet'),weekly:projectLabel(check(data.settings.weekly),'Haftalık iş yükü'),
    hide_private:projectLabel(check(data.settings.hide_private),'Kişisel önizlemeyi gizle'),quiet_start:projectLabel(projectInput(String(data.settings.quiet_start),'number'),'Sessiz saat başlangıcı'),quiet_end:projectLabel(projectInput(String(data.settings.quiet_end),'number'),'Sessiz saat bitişi'),offset_minutes:projectLabel(projectInput(String(data.settings.offset_minutes),'number'),'UTC farkı dakika (Türkiye 180)'),focus_start:projectLabel(projectInput(String(data.settings.focus_start),'number'),'Odak başlangıcı'),focus_end:projectLabel(projectInput(String(data.settings.focus_end),'number'),'Odak bitişi')
  },v=>saveAndRefresh({action:'settings',...v}));panel.append(settings);
  const feed=companyDetails('RSS / Atom kaynağı ekle');
  projectForm(feed,'Kaynağı kaydet',{
    name:projectLabel(projectInput(),'Kaynak adı'),url:projectLabel(projectInput('','url'),'HTTPS RSS / Atom adresi'),kind:projectLabel(studioSelect(['Resmi veri','Eğilim','Kendi kanal ölçümü','Topluluk sinyali','Editör önerisi','Takvim'].map(v=>[v,v])),'Kaynağın gerçekten verdiği sinyal'),region:projectLabel(projectInput('TR'),'Bölge'),enabled:projectLabel(check(false),'Periyodik taramaya izin ver')
  },v=>saveAndRefresh({action:'feed',...v}));panel.append(feed);
  const manual=companyDetails('Bağlantı / takvim olayını elle kaydet');
  projectForm(manual,'Olayı inceleme kutusuna al',{title:projectLabel(projectInput(),'Olay başlığı'),url:projectLabel(projectInput('','url'),'Kaynak bağlantısı'),published:projectLabel(projectInput('','date'),'Kaynak / etkinlik tarihi'),kind:projectLabel(studioSelect(['Editör önerisi','Takvim','Resmi veri','Topluluk sinyali'].map(v=>[v,v])),'Sinyal türü'),body:projectLabel(projectText(),'Kanıt, koşullar ve eksik bilgiler')},v=>saveAndRefresh({action:'manual_event',...v}));panel.append(manual);
  // M6: kaynağı elle tarama düğmesi kalktı. Kaynak, rutinler açıkken yarım saatte bir kendiliğinden taranır; kartta durum yazar.
  const feedState=feed=>!data.settings.enabled?'Rutinler kapalı: taranmıyor (yukarıda “Atölye açıkken yerel rutinleri çalıştır”)':!feed.enabled?'Periyodik taramaya kapalı':'Yarım saatte bir kendiliğinden taranıyor';
  for(const feed of data.feeds){const card=element('article','','studio-record');card.append(element('strong',feed.name+' · '+feed.kind),element('p',feedState(feed)+' · son başarılı tarama: '+(feed.last_success?studioDate(feed.last_success):'yok')+' · '+(feed.error||'hata yok')),studioLink('Kaynak',feed.url));panel.append(card);}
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
  panel.append(studioButton('Fırsatları göreve / kampanyaya çevir',()=>showOpportunities()));
  const reminder=companyDetails('Kişisel / eser hatırlatması');
  projectForm(reminder,'Yerel hatırlatmayı kaydet',{work:projectLabel(workPicker(),'Eser (kişisel için boş)'),when:projectLabel(projectInput('','datetime-local'),'Kontrol zamanı'),note:projectLabel(projectText(),'Hatırlatma')},(v,r)=>saveAndRefresh({action:'enqueue',kind:'deadline',dedupe:'reminder:'+r,work:v.work,when:new Date(v.when).toISOString(),payload:{title:'Hatırlatma',note:v.note}}));panel.append(reminder);
  const noticeLabels={deadline:'Son başvuru hatırlatması',daily_summary:'Günlük özet',weekly_plan:'Haftalık plan',delivery_notice:'Teslim haberi',file_check:'Dosya denetimi',reminder:'Hatırlatma'};
  for(const notice of data.notices){const card=element('article','','studio-record');card.append(element('strong',noticeLabels[notice.kind]||notice.kind),element('p',data.settings.hide_private?'Özel önizleme gizli; ilgili eserden incele.':notice.title+' · '+notice.body));if(notice.work)card.append(studioButton('İlgili eseri ve kararı aç',()=>showWork(notice.work)));card.append(studioButton('Okundu',async()=>{await change({action:'notice',id:notice.id,read:true});card.remove();}),studioButton('Bir saat ertele',async()=>{await change({action:'notice',id:notice.id,snooze_until:new Date(Date.now()+3600000).toISOString()});card.remove();}));panel.append(card);}
  if(data.jobs.length){
    const jobsBox=companyDetails('Diğer · yerel kuyruk ('+data.jobs.length+')');
    for(const job of data.jobs){const card=companyDetails(job.kind+' · '+job.state);card.append(element('p','Deneme '+job.attempt+'/'+job.max_attempts+' · sonraki '+job.next_run+' · '+job.owner),projectJson({...JSON.parse(job.payload||'{}'),error:job.error}));for(const [command,label] of [['pause','Duraklat'],['resume','Devam et'],['cancel','İptal et'],['retry','Güvenli adımı yeniden dene']])card.append(studioButton(label,async()=>{await change({action:'job',id:job.id,command});await showStudioRoutines(work);}));jobsBox.append(card);}
    panel.append(jobsBox);
  }
}

async function showProviderCapabilities() {
  const data=await api('/api/yetenekler');const panel=studioSection('Sağlayıcılar, hesap durumu ve biçimler');
  for(const p of data.providers){const card=companyDetails(p.provider+' · '+p.live_state);card.append(element('p',p.technical_state+' · '+p.method),element('p',p.note),studioLink('Resmî bağlantı / kapsam',p.source));projectForm(card,'Hesap doğrulama kaydını güncelle',{state:projectLabel(studioSelect(['Testte doğrulandı','Gerçek hesapta doğrulandı','Kullanıcı işlemi gerekiyor','Sağlayıcı erişimi yok'].map(v=>[v,v])),'Kullanıcının doğruladığı durum'),note:projectLabel(projectText(),'Doğrulama tarihi, izin, kota ve kanıt')},v=>api('/api/saglayici-kontrol',{provider:p.provider,...v}));panel.append(card);}
  panel.append(projectJson(data.formats),element('p','Android: yerel sunuculu APK. Windows/macOS/Linux: Python başlangıç betikleri. iOS ve diğer tarayıcılar: çalışan Atölye’ye eşleştirilmiş telefon paneli; yerel iOS paketi yok. HarmonyOS: bu cihazda Android APK desteği ayrıca doğrulanır.'));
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
    const routinesBtn=studioButton('Rutinler ve kaynaklar',()=>{if(details)details.open=false;showStudioRoutines();});
    const providersBtn=studioButton('Sağlayıcı durumları',()=>{if(details)details.open=false;showProviderCapabilities();});
    routinesBtn.id='open-routines';
    providersBtn.id='open-providers';
    menu.append(routinesBtn);
    // M17: sağlayıcılar ve biçimler eserle ilgili değil, Ayarlar'da (eser ekranındaki "Diğer"den taşındı).
    const settingsHome=byId('open-management');
    if(settingsHome)settingsHome.after(providersBtn);else menu.append(providersBtn);
  }
});
