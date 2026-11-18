'use strict';
// GEL-005: three owner-only views in the existing Meczup desk. No new agent/room.

function auditText(text) {
  return element('p', String(text || ''));
}
function auditTextArea(label, text = '', maxLength = 1200, rows = 3) {
  return studioField(label, studioControl('textarea', {value:text,rows,maxLength,required:true}));
}
function auditChosenRooms(available, checked = []) {
  const box = element('fieldset');
  box.append(element('legend','Desteklenen oda tercihleri (eserlerin erişimlerini değiştirmez)'));
  const checks = [];
  for (const room of available) {
    const check = studioControl('input',{type:'checkbox',value:room,checked:checked.includes(room)});
    checks.push(check);
    const label = element('label');
    label.append(check,document.createTextNode(' ' + (roomNames[room] || room)));
    box.append(label);
  }
  return {box, value:()=>checks.filter(c=>c.checked).map(c=>c.value)};
}

async function showGuide() {
  const data = await api('/api/rehber-durum');
  const panel = studioSection('Meczup · kişisel rehber');
  panel.append(auditText(data.notice));
  panel.append(element('h3','Onaylı kişisel tercih · sürüm ' + data.current.version),
    auditText(data.current.display_name || 'Görünen ad seçilmedi.'),
    auditText(data.current.goal || 'Henüz onaylı hedef yok.'),
    auditText('Önerilen oda düzeni: '+(data.current.rooms.join(', ') || 'Henüz seçilmedi.')));
  const name = studioControl('input',{maxLength:80,value:data.current.display_name,
                                    placeholder:'İsteğe bağlı görünen ad'});
  const goal = studioControl('textarea',{maxLength:1200,required:true,rows:4,
      value:data.current.goal,placeholder:'Hangi işi kolaylaştırmasını istersin? Yeni bir asistan kurulmuyor.'});
  const talk = companyDetails('Rehberle kısa, isteğe bağlı tanışma sohbeti');
  talk.open = !data.ready_for_draft;
  talk.append(auditText('Bu üç soruluk yerel/ücretsiz akıştır; gerçek model çağrısı yapmaz. Yanıtlar yalnız kendi cihazındaki Atölye veritabanında saklanır.'));
  for (const turn of data.turns || []) {
    talk.append(auditText('Meczup: '+turn.question),auditText('Sen: '+turn.answer));
  }
  if (data.next_question) {
    talk.append(auditText('Meczup: '+data.next_question));
    const answer=studioControl('textarea',{rows:3,required:true,maxLength:1200});
    const form=studioForm('Yanıtla · sonraki adıma geç',async()=>{
      await api('/api/rehber-sohbet',{request_id:newRequestId(),message:answer.value});
      await showGuide();
    });
    form.form.append(studioField('Yanıtım',answer),form.action);
    talk.append(form.form);
  }
  if (data.ready_for_draft) talk.append(studioButton('Bu konuşmadan oda taslağı öner',async()=>{
    await api('/api/rehber-taslak',{request_id:newRequestId(),base_version:data.current.version,
      display_name:name.value,from_conversation:true});
    await showGuide();
  }));
  panel.append(talk);
  const make = studioForm('İhtiyaçlarımdan oda taslağı öner',async()=>{
    await api('/api/rehber-taslak',{request_id:newRequestId(),base_version:data.current.version,
      display_name:name.value,goal:goal.value});
    await showGuide();
  });
  make.form.append(studioField('Nasıl hitap edilsin? (isteğe bağlı)',name),
                   studioField('Hedefim ve ihtiyaçlarım',goal),make.action);
  panel.append(make.form,element('h3','Taslaklar · yalnız açık onayla sürümlenir'));
  if (!data.proposals.length) panel.append(auditText('Taslak yok. Şu anki çalışma alanın değişmedi.'));
  for (const draft of data.proposals) {
    const section = companyDetails('Rehber taslağı · '+draft.state+' · '+draft.id.slice(0,8));
    section.append(auditText('Hedef: '+draft.goal),
      auditText('Temel sürüm: '+draft.base_version+' / etkin: '+data.current.version));
    const display = studioControl('input',{value:draft.display_name,maxLength:80});
    const selection = auditChosenRooms(data.available_rooms,draft.rooms);
    section.append(studioField('Görünen ad (onaydan önce düzenlenebilir)',display),selection.box);
    if (draft.state === 'draft') {
      const confirm = studioControl('input',{type:'checkbox'});
      section.append(studioField('Taslağın etki sınırını okudum ve kararı onaylıyorum',confirm));
      for (const [action,label] of [['approve','Bu oda tercihlerini onayla'],['defer','Sonraya bırak'],['reject','Reddet']]) {
        section.append(studioButton(label,async()=>{
          if (!confirm.checked) throw new Error('Kararı açıkça onaylamalısın.');
          await api('/api/rehber-karar',{id:draft.id,request_id:newRequestId(),
            action,confirmed:true,base_version:draft.base_version,
            display_name:display.value,rooms:selection.value()});
          await showGuide();
        }));
      }
    }
    panel.append(section);
  }
  panel.append(auditText('Bu işlem var olan eserleri, odaların gerçek erişimlerini veya Meczup görevlerini kendiliğinden değiştirmez.'));
}

async function showInspirationAtlas(selected = '') {
  const library = await api('/api/eserler');
  const permitted = library.works.filter(w => {
    try {return JSON.parse(w.rooms).includes('Tasarı');} catch {return Array.isArray(w.rooms)&&w.rooms.includes('Tasarı');}
  });
  const panel = studioSection('Tasarı · Esin Atlası');
  if (!permitted.length) {
    panel.append(auditText('Önce Eserler üzerinden Tasarı odası açık bir Araştırma eseri oluştur.'),
      studioButton('Eserler',()=>showWorks()));
    return;
  }
  const picker = studioSelect(permitted.map(w=>[w.id,w.title]));
  picker.value = permitted.some(w=>w.id===selected) ? selected : permitted[0].id;
  picker.addEventListener('change',()=>studioAction(picker,()=>showInspirationAtlas(picker.value)));
  const work = picker.value;
  const data = await api(queryPath('/api/esin-atlasi',{work}));
  panel.append(studioField('Araştırma eseri / Tasarı kapsamı',picker),auditText(data.policy));
  const sourceTitle=studioControl('input',{maxLength:180,required:true});
  const url=studioControl('input',{type:'url',required:true,maxLength:1500,placeholder:'https://...'});
  const kind=studioSelect([['github','GitHub'],['youtube','YouTube'],['video','Video'],['article','Makale'],['social','Sosyal'],['documentation','Dokümantasyon'],['other','Diğer']]);
  const access=studioSelect([['link_only','Yalnız bağlantı; içerik görülmedi'],['user_excerpt','Benim aktardığım içerik'],['source_checked_by_user','Ben inceledim; gözlemim kaydedilecek']]);
  const sourceEvidence=studioControl('textarea',{rows:3,maxLength:2000,placeholder:'Yalnız gerçekten gördüğün kesit; erişim yoksa boş bırak.'});
  const createSource=studioForm('Kaynağı kaydet',async()=>{
    const result=await api('/api/esin-kaynak',{work,title:sourceTitle.value,
      url:url.value,kind:kind.value,access_state:access.value,evidence:sourceEvidence.value});
    if (result.duplicate) notify('Bu kaynak zaten kayıtlı; kopya oluşturulmadı.');
    await showInspirationAtlas(work);
  });
  createSource.form.append(studioField('Kaynak başlığı',sourceTitle),
    studioField('HTTPS kaynak bağlantısı',url),studioField('Tür',kind),
    studioField('Gerçekten neye erişildi?',access),
    studioField('Gördüğüm somut içerik/kanıt (erişilmediyse boş)',sourceEvidence),createSource.action);
  const sourceSection = companyDetails('Yeni kaynak kaydet');
  sourceSection.append(createSource.form);panel.append(sourceSection);
  const ideaSection=companyDetails('Kaynağın içinden bağımsız fikir çıkar');
  if (data.sources.length) {
    const pickSource=studioSelect(data.sources.map(s=>[s.id,s.title+' · '+s.access_state]));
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
      await showInspirationAtlas(work);
    });
    form.form.append(studioField('Gerçek kaynak',pickSource),studioField('Konum/alıntı izi',locator),
      studioField('Kaynakta gördüğüm olgu',observation),studioField('Çıkarılan küçük fikir',idea),
      studioField('Atölye karşılığı / oda',related),studioField('Risk/masraf/uyumsuzluk',risk),
      studioField('Ölçülebilir küçük deney önerisi',experiment),form.action);
    ideaSection.append(form.form);
  } else ideaSection.append(auditText('Önce bir kaynak ekle.'));
  panel.append(ideaSection,element('h3','Kaynaklar ('+data.sources.length+')'));
  for (const source of data.sources) {
    const details=companyDetails(source.title+' · '+source.access_state);
    details.append(studioLink('Kaynağı aç',source.url),
      auditText(source.evidence || 'İçeriği inceleme kanıtı yok; yalnız bağlantı.'),
      auditText('Kaynak id: '+source.id));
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
        await showInspirationAtlas(work);
      }));
    }
    panel.append(card);
  }
  panel.append(auditText('Deney onayı kendiliğinden kod yazmaz, para harcamaz veya eser yayımlamaz.'));
}

async function showDevelopmentAudit() {
  const data=await api('/api/gelisim-kayitlari');
  const panel=studioSection('Meczup · gelişim ve eksik işler');
  panel.append(auditText('Bu liste 18 Kasım tarihli kullanıcı dökümü ve mevcut proje kararlarından kaynaklanır. Canlı GitHub veya cihaz durumu otomatik senkronize edilmez.'));
  panel.append(auditText('Durum dağılımı: '+Object.entries(data.summary).map(([k,v])=>k+' '+v).join(' · ')));
  for (const warning of data.warnings) panel.append(auditText('⚠ '+warning));
  const priority=studioSelect([['all','Bütün öncelikler'],['P0','P0'],['P1','P1'],['P2','P2'],['P3','P3']]);
  panel.append(studioField('Önceliğe göre listele',priority));
  const container=element('div');
  panel.append(container);
  const draw=()=>{
    container.replaceChildren();
    for (const item of data.items.filter(x=>priority.value==='all'||x.priority===priority.value)) {
      const card=companyDetails(item.priority+' · '+item.id+' · '+item.title);
      card.append(auditText('Alan: '+item.category+' · kod/kanıt durumu: '+item.state),
        auditText('Sıradaki kanıt: '+item.acceptance),auditText('Kaynak: '+item.reference));
      const text=studioControl('textarea',{rows:2,maxLength:1500,required:true});
      const kind=studioSelect([['comment','İnceleme notu'],['blocker','Engel'],['candidate_evidence','Kanıt adayı (doğrulanmış sonuç değil)'],['review_request','Codex inceleme talebi']]);
      const ref=studioControl('input',{maxLength:1000,placeholder:'PR, dosya, test veya cihaz referansı'});
      const form=studioForm('Geliştirme izine not ekle',async()=>{
        await api('/api/gelisim-notu',{item:item.id,request_id:newRequestId(),
          kind:kind.value,note:text.value,reference:ref.value});
        await showDevelopmentAudit();
      });
      form.form.append(studioField('Not türü',kind),studioField('Gerekçe/engel/sonraki işlem',text),
        studioField('Kanıt bağlantısı (isteğe bağlı)',ref),form.action);
      const related=data.notes.filter(n=>n.item===item.id).slice(0,6);
      related.forEach(n=>card.append(auditText(n.kind+' · '+n.note+
        (n.reference?' · '+n.reference:''))));
      card.append(form.form);container.append(card);
    }
  };
  priority.addEventListener('change',draw);draw();
}

byId('open-guide').addEventListener('click',()=>studioAction(byId('open-guide'),showGuide));
byId('open-atlas').addEventListener('click',()=>studioAction(byId('open-atlas'),()=>showInspirationAtlas()));
byId('open-development').addEventListener('click',()=>studioAction(byId('open-development'),showDevelopmentAudit));
