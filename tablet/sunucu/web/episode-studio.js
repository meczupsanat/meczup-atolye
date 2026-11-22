'use strict';

// One folded editor in the existing work window. No new top-level navigation.
function episodeStudio(work, hub, state, refresh, episodeStatus) {
  const section=companyDetails('Çok dilli bölüm · '+(state.ready?'paket hazırlanabilir':'hazırlık'));
  section.dataset.episode=work.id;
  const status=element('div');
  status.append(element('p',state.plan ? state.plan.languages.join(' · ')+' · '+state.plan.title : 'Kaynak master ve hedef dilleri belirle.'));
  for(const reason of state.blockers)status.append(element('p',reason,'studio-error'));
  status.append(element('small',state.notice));section.append(status);
  if(episodeStatus){
    const cost=episodeStatus.cost;const overview=companyDetails('Bölümün kısa durumu ve kaynakları');
    overview.append(element('p',episodeStatus.message),
      element('p','Model · gerçekleşen '+(cost.spent_micros/1000000)+' USD · ayrılmış '+(cost.held_micros/1000000)+' USD · henüz ayrılmamış üst tahmin '+(cost.planned_unreserved_micros/1000000)+' USD'),
      element('p',cost.budget_micros===null?'Eser model bütçesi belirlenmedi.':'Eser model bütçesi '+(cost.budget_micros/1000000)+' USD'),
      element('small',cost.notice));
    if(cost.unknown_amounts)overview.append(element('p',cost.unknown_amounts+' model kaydının tutarı bilinmiyor.','studio-error'));
    section.append(overview);
  }
  const editor=projectChoice([['plan','Kaynak ve dil planı'],['metadata','Başlık ve açıklama'],['subtitle','Altyazı dosyası'],
    ['social','Sosyal medya metni'],['translation','Çeviri metni'],['dub','Dublaj dosyası'],['cut','Platform kesiti'],
    ['thumbnail','Kapak'],['promotion','Tanıtım planı'],['glossary','Eser adı ve terim eşlemesi'],['review','Çıktıları incele'],['package','Bölüm paketi'],['diagnostics','Tanı ve geçici alan']],'Bir işlem seç');
  section.append(studioField('Bölümde düzenlenecek alan',editor));
  const body=element('div');section.append(body);
  const local=hub.files.filter(file=>!file.url);
  const filePicker=(selected='')=>{const node=projectChoice(local.map(file=>[file.id,file.name]));node.value=selected;return node;};
  const call=(action,values,request_id)=>api('/api/bolum-islem',{work:work.id,action,request_id:request_id||newRequestId(),...values});
  const save=async(action,values,id)=>{const result=await call(action,values,id);await refresh();return result;};
  const chooseLanguage=()=>studioSelect((state.plan?.languages||['tr','en']).map(tag=>[tag,tag]));
  const draw=()=>{
    body.replaceChildren();const kind=editor.value;const contract=state.plan;
    if(kind==='plan'){
      const c=contract||{};
      projectForm(body,'Bölüm planını kaydet',{
        title:projectLabel(projectInput(c.title||work.title),'Bölüm başlığı'),
        languages:projectLabel(projectInput((c.languages||['tr','en']).join(', ')),'Yayın dilleri (virgülle)'),
        source_language:projectLabel(projectInput(c.source_language||'tr'),'Kaynak dil'),
        master:projectLabel(filePicker(c.sources?.master?.asset),'Kaynak master'),
        transcript:projectLabel(filePicker(c.sources?.transcript?.asset),'Doğrulanmış kaynak metin (isteğe bağlı)'),
        timing:projectLabel(filePicker(c.sources?.timing?.asset),'Kaynak zamanlama SRT (isteğe bağlı)'),
        cover:projectLabel(filePicker(c.sources?.cover?.asset),'Kapak kaynağı (isteğe bağlı)'),
        dubbing_languages:projectLabel(projectInput((c.dubbing_languages||[]).join(', ')),'Dublaj istenen diller (isteğe bağlı)'),
        platforms:projectLabel(projectInput((c.platforms||['YouTube']).join(', ')),'Platformlar (YouTube, Instagram, TikTok, X)'),
        timezone:projectLabel(projectInput(c.timezone||'Europe/Istanbul'),'Saat dilimi'),
        series:projectLabel(projectInput(c.series),'Seri'),
        audience:projectLabel(projectText(c.audience),'Hedef izleyici / ülkeler'),
        brand_tone:projectLabel(projectText(c.brand_tone),'Kanalın anlatımı ve üslubu')
      },(values,id)=>save('plan',{...values,version:c.version||0,
        languages:values.languages.split(',').map(s=>s.trim()).filter(Boolean),
        platforms:values.platforms.split(',').map(s=>s.trim()).filter(Boolean),
        dubbing_languages:values.dubbing_languages.split(',').map(s=>s.trim()).filter(Boolean),
        sources:Object.fromEntries(['master','transcript','timing','cover'].filter(key=>values[key]).map(key=>[key,values[key]])),
        glossary:c.glossary||[]},id));return;
    }
    if(!kind)return;
    if(kind==='diagnostics'){
      body.append(element('p','Yerel araçlar ve geçici aktarım alanı okunuyor…'));
      api('/api/atolye-tani').then(report=>{
        if(!body.isConnected||editor.value!==kind)return;
        body.replaceChildren(element('p',report.application.version+' · '+report.application.id),element('p',report.notice));
        for(const tool of report.tools)body.append(element('p',tool.tool+' · '+(tool.present?(tool.version||'kurulu'):'bu cihazda yok')));
        body.append(studioButton('Tanı dosyasını indir',async()=>{const saved=await api('/api/tani-islem',{work:work.id,action:'export',request_id:newRequestId()});await downloadWorkAsset(saved.asset,saved.name);}));
        const choices=[];
        for(const file of report.temporary_files){const box=studioControl('input',{type:'checkbox',disabled:!file.eligible});
          body.append(studioField(file.id.slice(0,8)+' · '+file.bytes+' bayt · '+file.reason,box));choices.push({box,file});}
        if(choices.some(row=>row.file.eligible))body.append(studioButton('Seçili geçici dosyaları temizle',async()=>{
          await api('/api/tani-islem',{work:work.id,action:'clean',request_id:newRequestId(),confirmed:true,
            files:choices.filter(row=>row.box.checked).map(row=>({id:row.file.id,proof:row.file.proof}))});draw();
        }));
      }).catch(error=>{body.replaceChildren(element('p',error.message,'studio-error'));});return;
    }
    if(!contract){body.append(element('p','Önce kaynak ve dil planını kaydet.'));return;}
    if(kind==='glossary'){
      for(const row of contract.glossary)body.append(element('p',row.source+' → '+row.target+' · '+row.language));
      projectForm(body,'Terim eşlemesini kaydet',{
        source:projectLabel(projectInput(),'Kaynak ad / terim'),target:projectLabel(projectInput(),'Hedef dilde karşılığı'),
        language:projectLabel(chooseLanguage(),'Terimin hedef dili')
      },(values,id)=>save('plan',{...contract,sources:Object.fromEntries(Object.entries(contract.sources).map(([role,row])=>[role,row.asset])),
        glossary:[...contract.glossary.filter(row=>!(row.language===values.language&&row.source===values.source)),values]},id));return;
    }
    if(kind==='review'){
      for(const item of state.artifacts){
        const row=companyDetails(item.slot+' · v'+item.version+' · '+({approved:'incelendi',stale:'güncel değil',review_required:'inceleme bekliyor'}[item.state]));
        row.append(element('p',item.content.title||item.content.body||item.content.file?.name||''));
        for(const reason of item.reasons)row.append(element('p',reason,'studio-error'));
        if(item.content.description)row.append(element('p',item.content.description));
        if(item.content.file)row.append(projectDownload(item.content.file));
        if(!item.stale)projectForm(row,'İnceleme kararını kaydet',{
          reviewer:projectLabel(projectInput(),'İnceleyen'),
          verdict:projectLabel(studioSelect([['approved','Uygun'],['changes_requested','Düzeltme gerekli']]),'Dil / dosya kararı'),
          note:projectLabel(projectText(),'Anlam, şiirsel ton, özel adlar, okunabilirlik ve zamanlama incelemesi')
        },(values,id)=>save('review',{...values,artifact:item.id},id));
        body.append(row);
      }return;
    }
    if(kind==='package'){
      const result=element('div');body.append(result);
      body.append(studioButton('Dil paketini birlikte önizle',async()=>{
        const preview=await call('preview',{});result.replaceChildren();
        for(const reason of preview.blockers||[])result.append(element('p',reason,'studio-error'));
        if(!preview.ready)return;
        result.append(element('p',preview.notice),element('p',preview.bundle.plan.languages.join(' · ')+' · '+preview.bundle.artifacts.length+' incelenmiş çıktı'));
        for(const item of preview.bundle.artifacts)result.append(element('p',item.slot+' · v'+item.version));
        result.append(studioButton('Bu yerel bölüm paketini sabitle',async()=>{
          await call('approve',{preview:preview.id,approval:preview.approval,confirmed:true});await refresh();
        }));
      }));
      for(const pack of state.packages)body.append(studioButton('Yerel paketi indir · '+pack.approved,async()=>{
        const saved=await call('export',{package:pack.id});await downloadWorkAsset(saved.asset,saved.name);
      }));return;
    }
    const tag=chooseLanguage();const platform=projectChoice(contract.platforms.map(value=>[value,value]),'Tüm platformlar için ortak');
    body.append(studioField('Çıktının dili',tag),studioField('Çıktının platformu',platform));
    const formArea=element('div');body.append(formArea);
    const renderVariant=()=>{
      formArea.replaceChildren();const old=state.artifacts.find(row=>row.slot===[kind,tag.value,platform.value].join(':'));
      const c=old?.content||{};const fields={};
      if(kind==='metadata'){
        fields.title=projectLabel(projectInput(c.title),'Hedef dilde başlık');
        fields.description=projectLabel(projectText(c.description,5),'Hedef dilde açıklama');
        fields.cover_text=projectLabel(projectInput(c.cover_text),'Kapak metni (isteğe bağlı)');
      }else if(['social','translation','promotion'].includes(kind))fields.body=projectLabel(projectText(c.body,6),'Hedef dilde metin');
      else fields.asset=projectLabel(filePicker(c.file?.asset),'Bu dilin çıktı dosyası');
      if(kind==='dub'){
        fields.voice_source=projectLabel(projectText(c.voice_source),'Sesin kaynağı / konuşmacı');
        fields.voice_permission=projectLabel(projectText(c.voice_permission),'Ses kullanım izni');
        fields.performance=projectLabel(studioSelect([['spoken','Konuşma dublajı'],['sung','Çevrilmiş şarkı icrası']]),'İcra türü');
        if(c.performance)fields.performance.value=c.performance;
      }
      projectForm(formArea,'Dil çıktısını kaydet',fields,(values,id)=>save('artifact',{
        ...values,kind,language:tag.value,platform:platform.value,version:old?.version||0},id));
    };
    tag.onchange=renderVariant;platform.onchange=renderVariant;renderVariant();
  };
  editor.onchange=draw;return section;
}
