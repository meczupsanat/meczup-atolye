'use strict';
// GEL-005 personal Atölye: existing works and approved personal principles.
// Commercial onboarding, introductions and room recommendations DO NOT belong here.

function auditText(text) {
  return element('p', String(text || ''));
}

async function showGuide() {
  const data = await api('/api/rehber-durum');
  const panel = studioSection('Meczup’un Hafızası');
  const principlesBox = element('section', '', 'studio-list');
  const stats = data.summary;
  // Yol haritası 9: onaylı kararlar da sayılır, sıfır olanlar sıralanmaz.
  const known = [[stats.work_count, 'eser'], [stats.decision_count || 0, 'geçerli karar'], [stats.record_count, 'hafıza kaydı'],
    [stats.job_count, 'uzman işi'], [stats.task_count, 'Meczup görevi']].filter(([n]) => n).map(([n, label]) => n + ' ' + label);
  principlesBox.append(element('h3','Bildiklerim'),
    auditText(known.length ? known.join(' · ') : 'Bu cihazda henüz kayıt yok.'));
  const profile = data.current;
  principlesBox.append(element('h3','Çalışma ilkelerin' + (profile.version ? ' · sürüm ' + profile.version : '')));
  const mission = studioControl('textarea',{rows:3,maxLength:1200,value:profile.mission,
       placeholder:'Atölye ile ulaşmak istediğim esas sonuç'});
  const principles = studioControl('textarea',{rows:4,maxLength:1600,value:profile.principles,
       placeholder:'Sanatsal yaklaşımım, değiştirilmemesi gereken ilkeler'});
  const priorities = studioControl('textarea',{rows:3,maxLength:1200,value:profile.priorities,
       placeholder:'Şu anda hangi eserler ve işler öncelikli'});
  const boundaries = studioControl('textarea',{rows:3,maxLength:1200,value:profile.boundaries,
       placeholder:'Benden onay almadan yapmamasını istediğim işler'});
  const confirmed = studioControl('input',{type:'checkbox',required:true});
  const form=studioForm('Çalışma ilkelerimi yeni sürüm olarak kaydet',async()=>{
    if (!confirmed.checked) throw new Error('Kişisel ilkeleri kaydetmeyi onaylamalısın.');
    await api('/api/meczup-kisisel-profil',{request_id:newRequestId(),
      base_version:profile.version,mission:mission.value,principles:principles.value,
      priorities:priorities.value,boundaries:boundaries.value,confirmed:true});
    await showGuide();
  });
  form.form.append(studioField('Asıl amacım',mission),
    studioField('Sanatsal yaklaşımım ve karar ilkelerim',principles),
    studioField('Önceliklerim',priorities),
    studioField('Değişmemesi gereken sınırlar',boundaries),
    studioField('Bu metni ben onaylıyorum',confirmed),form.action);
  const emptyProfile = !profile.version && ![profile.mission, profile.principles, profile.priorities, profile.boundaries].some(v => String(v || '').trim());
  if (emptyProfile) {
    // Yol haritası 9: boş ilke formu ekranın ortasında durmaz; Meczup onaylı kararlarla çalışır, form isteğe bağlı.
    principlesBox.append(auditText(stats.decision_count
      ? 'Ayrı bir ilke metni yazmadın; Meczup onayladığın ' + stats.decision_count + ' kararla çalışıyor.'
      : 'Ayrı bir ilke metni yazmadın; Meczup kararlarını konuşmalardan öğrenip sana onaylatıyor.'));
    const elle = elleSecenekler(form.form);
    principlesBox.append(elle);
  } else {
    principlesBox.append(form.form);
  }
  // L20 (Ö28): bölümler sekmede; ilkeler son sekme.
  panel.append(renderMemorySection({untitled: true, extra: ['İlkeler', principlesBox]}));
}

// L20 (Ö30, soru 4): Atlas kendiliğinden dolar; Araştırmacı bulur, Meczup süzer. Elle kaynak ve fikir kartı "elle yap"ta.
async function showInspirationAtlas(selected = '') {
  const [found, library] = await Promise.all([api('/api/esin-taramasi'), api('/api/eserler')]);
  const panel = studioSection('Esin Atlası');
  if (!found.findings.length) panel.append(element('p','Henüz bulgu yok. Araştırmacı taradıkça Atölye’ye yarayacak araçlar, yöntemler ve fikirler burada birikir.','sub'));
  for (const item of found.findings) {
    const card = element('article','','studio-record');
    card.append(element('strong',item.title),
      element('p',[item.use,item.rooms.map(r=>roomNames[r]||r).join(', '),item.publisher].filter(Boolean).join(' · '),'sub'),
      element('p',item.note));
    if (item.deep) card.append(element('p',item.deep));
    card.append(studioLink('Kaynağı aç',item.url));
    panel.append(card);
  }
  const watched = companyDetails('İzlenen açık projeler · '+found.watched.length);
  for (const item of found.watched) {const row=element('p');row.append(studioLink(item.name,item.url),document.createTextNode(' · '+item.why));watched.append(row);}
  const host = element('div'), manual = elleSecenekler(host);
  panel.append(watched, manual);
  let drawn = false;
  const draw = async work => {drawn = true;host.replaceChildren();await inspirationManual(host,library,work,draw);};
  manual.addEventListener('toggle',()=>{if(manual.open&&!drawn)draw(selected).catch(error=>host.replaceChildren(element('p',error.message,'studio-error')));});
  if (selected) manual.open = true;
}

async function inspirationManual(panel, library, selected, reload) {
  const permitted = library.works.filter(w => {
    try {return JSON.parse(w.rooms).includes('Tasarı');} catch {return Array.isArray(w.rooms)&&w.rooms.includes('Tasarı');}
  });
  if (!permitted.length) {
    panel.append(auditText('Elle kaynak eklemek için Tasarı Odası açık bir eser gerekir.'));
    return;
  }
  // L6 (Ö30): son eser hazır seçili gelmez; seçilen → odak → tek eser, yoksa sahip seçer.
  const focus = window.activeFocusWork || '';
  const initial = permitted.some(w=>w.id===selected) ? selected
    : permitted.some(w=>w.id===focus) ? focus : permitted.length === 1 ? permitted[0].id : '';
  const picker = studioSelect([...(initial ? [] : [['', 'Hangi eser için? Seç']]), ...permitted.map(w=>[w.id,w.title])]);
  picker.value = initial;
  picker.addEventListener('change',()=>studioAction(picker,()=>reload(picker.value)));
  const work = picker.value;
  panel.append(studioField('Eser',picker));
  if (!work) return;
  const data = await api(queryPath('/api/esin-atlasi',{work}));

  // Existing public Crossref search is opt-in; the result is metadata, never
  // evidence that the article or full content was opened and checked.
  const discover=companyDetails('Akademik kaynak ara');
  const query=studioControl('input',{type:'search',maxLength:200,required:true,
    placeholder:'Yazar, eser, araştırma yöntemi veya anahtar kelime'});
  const matches=element('div','', 'studio-list');
  const searchForm=studioForm('Kaynaklarda ara (isteğe bağlı)',async()=>{
    const phrase=query.value.trim();
    if(!phrase) throw new Error('Önce aranacak konuyu yaz.');
    matches.replaceChildren(auditText('Kaynak künyeleri aranıyor…'));
    let result;
    try{result=await api('/api/acik-kaynak',{query:phrase})}
    catch(error){matches.replaceChildren(auditText('Araştırma şu anda tamamlanamadı: '+error.message));return}
    matches.replaceChildren();
    const entries=Array.isArray(result.items)?result.items.slice(0,8):[];
    if(!entries.length){matches.append(auditText('Bu aramada kaynak bulunamadı. Başka terim deneyebilirsin.'));return}
    for(const entry of entries){
      const title=String(entry.title || '').trim().slice(0,180);
      const link=String(entry.url || '').trim();
      if(!title || !/^https:\/\/doi\.org\/10\./i.test(link)) continue;
      const card=element('article','', 'studio-record');
      card.append(element('strong',title),auditText([entry.journal,entry.date].filter(Boolean).join(' · ')),
        studioLink('DOI kaydını aç',link),
        auditText('Yalnız bibliyografik kayıt bulundu; makale içeriği okunmadı.'));
      card.append(studioButton('Bu kaynağı Atlas’a kaydet',async()=>{
        const saved=await api('/api/esin-kaynak',{work,title,url:link,kind:'article',
          access_state:'link_only',evidence:''});
        if(saved.duplicate) notify('Bağlantı zaten kayıtlı; kopya oluşturulmadı.');
        else notify('Kaynağın bağlantısı kaydedildi; içerik incelenmiş sayılmaz.');
        await reload(work);
      }));
      matches.append(card);
    }
    if(!matches.children.length)matches.append(auditText('Doğrulanabilir DOI bağlantısı bulunamadı.'));
  });
  searchForm.form.append(studioField('Kaynak konusu',query),searchForm.action);
  discover.append(auditText('Arama yalnız verdiğin terimi kamuya açık Crossref hizmetine gönderir. '+
    'Özel eserler, oda kayıtları ve diğer Atölye dosyaları gönderilmez.'),
    searchForm.form,matches);
  const elle=element('div');elle.append(discover);

  const sourceTitle=studioControl('input',{maxLength:180,required:true});
  const url=studioControl('input',{type:'url',required:true,maxLength:1500,placeholder:'https://...'});
  const kind=studioSelect([['github','GitHub'],['youtube','YouTube'],['video','Video'],['article','Makale'],['social','Sosyal'],['documentation','Dokümantasyon'],['other','Diğer']]);
  const access=studioSelect([['link_only','Yalnız bağlantı'],['user_excerpt','Benim aktardığım metin'],['source_checked_by_user','Kendim okudum']]);
  const sourceEvidence=studioControl('textarea',{rows:3,maxLength:2000,placeholder:'Yalnız gerçekten gördüğün kesit; erişim yoksa boş bırak.'});
  const createSource=studioForm('Kaynağı kaydet',async()=>{
    const result=await api('/api/esin-kaynak',{work,title:sourceTitle.value,
      url:url.value,kind:kind.value,access_state:access.value,evidence:sourceEvidence.value});
    if (result.duplicate) notify('Bu kaynak zaten kayıtlı; kopya oluşturulmadı.');
    await reload(work);
  });
  createSource.form.append(studioField('Kaynak başlığı',sourceTitle),
    studioField('HTTPS kaynak bağlantısı',url),studioField('Tür',kind),
    studioField('Gerçekten neye erişildi?',access),
    studioField('Gördüğüm somut içerik/kanıt (erişilmediyse boş)',sourceEvidence),createSource.action);
  const sourceSection = companyDetails('Yeni kaynak kaydet');
  sourceSection.append(createSource.form);elle.append(sourceSection);
  const ideaSection=companyDetails('Kaynağın içinden bağımsız fikir çıkar');
  if (data.sources.length) {
    const pickSource=studioSelect(data.sources.map(s=>[s.id,s.title]));
    const locator=studioControl('input',{maxLength:250,placeholder:'Video 03:10, README 48. satır, bölüm...'});
    const observation=studioControl('textarea',{rows:3,maxLength:1800,required:true});
    const idea=studioControl('textarea',{rows:2,maxLength:450,required:true});
    const related=studioControl('input',{maxLength:100,required:true,placeholder:'Meczup / Tasarı / Kurgu / ...'});
    const risk=studioControl('textarea',{rows:2,maxLength:500,required:true});
    const experiment=studioControl('textarea',{rows:2,maxLength:700,required:true});
    const form=studioForm('Bağımsız esin kartını oluştur',async()=>{
      const result=await api('/api/esin-fikir',{work,source:pickSource.value,locator:locator.value,
        observation:observation.value,idea:idea.value,related_area:related.value,
        risk:risk.value,proposed_test:experiment.value});
      if (result.duplicate) notify('Aynı kaynak ve konumda bu fikir zaten kayıtlı.');
      if (result.similar_atoms?.length) notify('Benzer fikir bulundu; otomatik birleştirilmedi.');
      await reload(work);
    });
    form.form.append(studioField('Gerçek kaynak',pickSource),studioField('Konum/alıntı izi',locator),
      studioField('Kaynakta gördüğüm olgu',observation),studioField('Çıkarılan küçük fikir',idea),
      studioField('Atölye karşılığı / oda',related),studioField('Risk/masraf/uyumsuzluk',risk),
      studioField('Ölçülebilir küçük deney önerisi',experiment),form.action);
    ideaSection.append(form.form);
  } else ideaSection.append(auditText('Önce bir kaynak ekle.'));
  elle.append(ideaSection);
  panel.append(elle,element('h3','Kaynaklar ('+data.sources.length+')'));
  for (const source of data.sources) {
    const details=companyDetails(source.title);
    details.append(studioLink('Kaynağı aç',source.url),
      auditText(source.evidence || 'İçeriği inceleme kanıtı yok; yalnız bağlantı.'));
    panel.append(details);
  }
  panel.append(element('h3','Esin kartları ('+data.atoms.length+')'));
  for (const atom of data.atoms) {
    const card=companyDetails(atom.idea+' · '+atom.state);
    card.append(auditText('Kaynak: '+atom.source_title+' · '+(atom.locator || 'Konum belirtilmedi')),
      auditText('Olgu: '+atom.observation),auditText('Atölye: '+atom.related_area),
      auditText('Risk: '+atom.risk),auditText('Ölçülebilir deney: '+atom.proposed_test));
    const available={draft:[['reviewed','Kanıtı inceledim'],['experiment_proposed','Deney öner'],['rejected','Reddet']],
      reviewed:[['experiment_proposed','Deney öner'],['approved_for_experiment','Deneyi onayla'],['rejected','Reddet']],
      experiment_proposed:[['approved_for_experiment','Deneyi onayla'],['rejected','Reddet']]};
    const reasons=studioControl('textarea',{rows:2,maxLength:1300,placeholder:'Kaynak, karar gerekçesi ve ölçüm sınırı'});
    const confirmed=studioControl('input',{type:'checkbox'});
    if (available[atom.state]) {
      card.append(studioField('Karar gerekçesi',reasons),
        studioField('Bu araştırma kararı bana ait',confirmed));
      for (const [action,label] of available[atom.state]) card.append(studioButton(label,async()=>{
        if (!confirmed.checked) throw new Error('Kararı açıkça onaylamalısın.');
        await api('/api/esin-karar',{work,atom:atom.id,request_id:newRequestId(),
          action,evidence:reasons.value,confirmed:true});
        await reload(work);
      }));
    }
    card.append(studioButton('Tasarı Odası’na iş olarak ver',async()=>{
      await api('/api/hiyerarsi-islem',{
        action:'launch',work,route:'meczup',rooms:['Tasarı'],
        title:'Esin Tasarısı · '+String(atom.idea||'').slice(0,72),
        instruction:'Esin kaynağı ('+atom.source_title+') üzerinden şu fikri somut tasarı paketine dönüştür ve Meczup aracılığıyla onayıma sun:\nFikir: '+atom.idea+'\nOlgu: '+atom.observation+'\nDeney: '+atom.proposed_test+'\nRisk sınırı: '+atom.risk,
        request_id:newRequestId()
      });
      notify('Esin kartı Tasarı Odası → Meczup onay zincirine iletildi.');
      if(typeof showPersonalStudio==='function')await showPersonalStudio(work);
    }));
    panel.append(card);
  }
}

// M3b-5b: kanalın son 28 günü; bölüm açılınca kendiliğinden okunur (salt okuma, 0 token). ADR-063: Yönetim'den buraya geldi.
function youtubeSummary(account) {
  const analytics = companyDetails('YouTube performansı · son 28 gün');
  const report = element('div');
  let loaded = false;
  analytics.addEventListener('toggle', () => {
    if (!analytics.open || loaded) return;
    loaded = true;
    report.replaceChildren(element('p', 'YouTube okunuyor…', 'sub'));
    api('/api/youtube-analiz', {account:account.id}).then(result => {
      const metrics = result.metrics;
      report.replaceChildren(element('p', result.account.title + ' · ' + result.start + ' – ' + result.end));
      report.append(element('p', metrics ?
        metrics.views + ' görüntülenme · ' + metrics.estimatedMinutesWatched + ' dakika izlenme · ' +
        metrics.subscribersGained + ' kazanılan, ' + metrics.subscribersLost + ' kaybedilen abone' :
        'YouTube bu aralık için veri döndürmedi.'));
    }, error => { loaded = false; report.replaceChildren(element('p', error.message, 'studio-error')); });
  });
  analytics.append(report);
  return analytics;
}

async function showDevelopmentAudit() {
  const data = await api('/api/gelisim-durumu');
  const panel = studioSection('Atölye gelişimi');
  panel.append(element('p', data.weekly_line, 'sub'));
  const items = Array.isArray(data.items) ? data.items : [];
  const ladder = companyDetails('Hafif modele inen işler' + (items.length ? ' · ' + items.length : ''));
  if (!items.length) {
    ladder.append(element('p',
      'Onayladığın tekrarlı işler biriktikçe oda denetimi ve mekanik işler kendiliğinden daha hafif modele iner.',
      'sub'));
  } else {
    for (const item of items) {
      const bits = [item.how];
      if (item.calls) bits.push(item.calls + ' adım');
      if (item.approval_pct !== null && item.approval_pct !== undefined) bits.push('%' + item.approval_pct + ' onay');
      if (item.local_calls) bits.push(item.local_calls + ' modelsiz');
      const row = element('article', '', 'studio-record');
      row.append(element('strong', item.label), element('p', bits.join(' · '), 'sub'));
      ladder.append(row);
    }
  }
  for (const notice of data.notices || []) {
    ladder.append(element('p', notice.label + ' · ' + notice.text, 'sub'));
  }
  if (data.youtube) panel.append(youtubeSummary(data.youtube));
  panel.append(ladder);
  if (typeof renderScorecardSection === 'function') panel.append(renderScorecardSection());
  if (typeof renderNextRoundSection === 'function') panel.append(renderNextRoundSection());
  if (typeof renderErrorLogSection === 'function') panel.append(renderErrorLogSection());
  if (typeof renderAcceptanceSection === 'function') panel.append(renderAcceptanceSection());  // ADR-063: Yönetim kalktı; rapor ve hata taslakları burada
}

byId('open-guide').addEventListener('click',()=>studioAction(byId('open-guide'),showGuide));
byId('open-atlas').addEventListener('click',()=>studioAction(byId('open-atlas'),()=>showInspirationAtlas()));
byId('open-development').addEventListener('click',()=>studioAction(byId('open-development'),showDevelopmentAudit));
