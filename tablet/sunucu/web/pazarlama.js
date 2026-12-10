'use strict';

function campaignMoney(amount, currency) {
  return new Intl.NumberFormat('tr-TR', {style:'currency', currency}).format(amount / 100);
}

const campaignBriefFields = [
  ['hypothesis','Kampanya hipotezi',500], ['audience','Hedef kitle',250], ['goal','Amaç',700],
  ['opening','Seçilen açılış fikri',500], ['organic','Organik içerik önerisi',800],
  ['metric','Ölçülecek sonuç',120], ['target','Hedef değer ve dönem',130], ['channel','Mecra',180],
  ['production_cost','Üretim aracı / modeli ve tahmini maliyet (bilinmiyorsa belirt)',250],
  ['ad_reason','Reklam denemesi gerekçesi (isteğe bağlı)',500], ['ad_stop','Reklamı durdurma eşiği (isteğe bağlı)',500]
];

function campaignBriefSummary(brief) {
  const section = element('div');
  for (const [key,label] of campaignBriefFields) if (brief[key]) section.append(element('p', label + ' · ' + brief[key]));
  section.append(element('p', 'Reklam bütçe önerisi · ' + campaignMoney(brief.budget, brief.currency)),
    element('p', 'Plan onayı üretim, reklam başlatma veya yayın yetkisi vermez.'));
  return section;
}

function campaignBriefForm(campaign, previous, refresh) {
  const section = companyDetails('Pazarlama brifini hazırla');
  section.open = !previous;
  const controls = Object.fromEntries(campaignBriefFields.map(([key,,maxLength]) => [key,
    studioControl('textarea', {rows:2, maxLength, required:!key.startsWith('ad_'), value:previous?.[key] || ''})]));
  const budget = studioControl('input', {required:true, inputMode:'decimal', maxLength:18,
    value:String((previous?.budget || 0) / 100)});
  const currency = studioSelect(['TRY','USD','EUR'].map(value => [value,value]));
  currency.value = previous?.currency || 'TRY';
  const save = studioForm('Kampanya brifini kaydet', async () => {
    await api('/api/kampanya-brief', {campaign, budget:budget.value, currency:currency.value,
      ...Object.fromEntries(Object.entries(controls).map(([key,input]) => [key,input.value]))});
    await refresh();
  });
  save.form.append(...campaignBriefFields.map(([key,label]) => studioField(label,controls[key])),
    studioField('Reklam önerisi bütçe üst sınırı',budget), studioField('Bütçe para birimi',currency), save.action);
  section.append(save.form);
  return section;
}

function campaignResultForm(entry, refresh) {
  const section = companyDetails('Sonucu ve çıkarımı esere kaydet');
  const available = studioSelect([['no','Veri alınamıyor'],['yes','Kaynaklı ölçüm var']]);
  const value = studioControl('input', {maxLength:180});
  const url = studioControl('input', {type:'url', maxLength:2000});
  const observed = studioControl('input', {type:'date', required:true,
    value:new Intl.DateTimeFormat('sv-SE', {timeZone:'Europe/Istanbul'}).format(new Date())});
  const limitation = studioControl('textarea', {maxLength:700, required:true, rows:2});
  const lesson = studioControl('textarea', {maxLength:1000, required:true, rows:3});
  const update = () => { value.disabled = available.value !== 'yes'; value.required = url.required = available.value === 'yes';
    if (value.disabled) value.value = ''; limitation.required = available.value !== 'yes'; };
  available.addEventListener('change', update); update();
  let pending;
  const save = studioForm('Sonucu esere bağla', async () => {
    const body = {campaign:entry.id, available:available.value === 'yes', value:value.value, url:url.value,
      observed:observed.value, limitation:limitation.value, lesson:lesson.value};
    const fingerprint = JSON.stringify(body);
    if (pending?.fingerprint !== fingerprint) pending = {fingerprint, id:newRequestId()};
    await api('/api/kampanya-sonuc', {...body, request_id:pending.id});
    await refresh();
  });
  save.form.append(element('p', 'Hipotez · ' + (entry.opportunity.brief?.hypothesis || 'Brif bekleniyor')),
    element('p', 'Hedef · ' + entry.metric),
    element('p', 'İzleyicinin geçişe kadar kalma verisi mevcut YouTube raporundan alınmıyor. Kaynaklı ek ölçüm yoksa “Veri alınamıyor” seç.'),
    studioField('Ölçüm erişimi', available), studioField('Gerçekleşen değer',value), studioField('Ölçüm kaynağı',url),
    studioField('Ölçüm tarihi',observed), studioField('Veri sınırı veya alınamama nedeni',limitation),
    studioField('Sonraki denemeye taşınacak çıkarım',lesson), save.action);
  section.append(save.form);
  return section;
}

async function showCampaigns(draft = {}) {
  const [campaigns, library] = await Promise.all([api('/api/kampanya'), api('/api/eserler')]);
  const panel = studioSection('Kampanyalar');
  const works = library.works.filter(work => work.rooms.includes('marketing'));
  if (!works.length) {
    panel.append(element('p', 'Yeni bir eser oluştur veya mevcut eserin oda erişimine Reklam ve Pazarlama Odası’nı ekle.'),
      studioButton('Eserlere git', () => showWorks()));
    return;
  }

  const create = element('details');
  create.open = Boolean(draft.work) || !campaigns.entries.length;
  create.append(element('summary', 'Yeni kampanya planı'));
  const work = studioSelect(works.map(item => [item.id,item.title]));
  if (draft.work && works.some(item => item.id === draft.work)) work.value = draft.work;
  const area = studioSelect(campaigns.areas.map(value => [value,value]));
  const fields = [
    ['title','Kampanya adı',120,true], ['goal','Hedef',700,true],
    ['audience','Hedef kitle',250,false], ['channel','Mecra ve hesap',180,false],
    ['metric','Başarı ölçütü ve hedef değer',250,true], ['plan','Uygulama planı veya iş birliği mesajı',3000,false],
    ['partner','Potansiyel iş birliği ortağı',180,false], ['url','Kaynak veya ortak bağlantısı',2000,false]
  ];
  const inputs = Object.fromEntries(fields.map(([key,,maxLength,required]) => [key, studioControl(
    key === 'plan' || key === 'goal' ? 'textarea' : 'input', {maxLength,required,value:draft[key] || ''}
  )]));
  inputs.url.type = 'url';
  const currency = studioSelect([['TRY','TRY'], ['USD','USD'], ['EUR','EUR']]);
  const budget = studioControl('input', {inputMode:'decimal', value:'0', required:true, maxLength:18});
  const starts = studioControl('input', {type:'date'});
  const ends = studioControl('input', {type:'date'});
  const createForm = studioForm('Planı onaya sun', async () => {
    const values = Object.fromEntries(Object.entries(inputs).map(([key,input]) => [key,input.value]));
    await api('/api/kampanya', {...values, work:work.value, area:area.value, currency:currency.value,
      budget:budget.value, starts:starts.value, ends:ends.value});
    await showCampaigns();
  });
  createForm.form.append(studioField('Eser veya proje', work), studioField('Pazarlama alanı', area),
    ...fields.map(([key,label]) => studioField(label,inputs[key])), studioField('Para birimi', currency),
    studioField('Bütçe üst sınırı', budget), studioField('Başlangıç', starts), studioField('Bitiş', ends), createForm.action);
  create.append(createForm.form);
  panel.append(create);

  const list = element('div', '', 'studio-list');
  for (const entry of campaigns.entries) {
    if (draft.work && entry.work !== draft.work) continue;
    const card = element('article', '', 'studio-record');
    card.append(element('strong', entry.title),
      element('p', entry.work_title + ' · ' + entry.area + ' · ' + entry.status),
      element('p', 'Hedef · ' + entry.goal), element('p', 'Ölçüt · ' + entry.metric));
    if (entry.audience) card.append(element('p', 'Kitle · ' + entry.audience));
    if (entry.channel) card.append(element('p', 'Mecra · ' + entry.channel));
    if (entry.starts || entry.ends) card.append(element('p', [entry.starts,entry.ends].filter(Boolean).join(' → ')));
    if (entry.partner) card.append(element('p', 'İş birliği · ' + entry.partner));
    if (entry.url) card.append(studioLink('Kaynağı aç', entry.url));
    if (entry.plan) card.append(element('p', entry.plan));
    const manual = [];
    if (entry.opportunity) {
      card.append(studioButton('Kampanya ekip akışını aç', () => openOpportunityJob({work:entry.work,job:entry.opportunity.job}, library)));
      if (entry.opportunity.brief) card.append(campaignBriefSummary(entry.opportunity.brief));
      // M22: sonucu ve çıkarımı Meczup ölçümden yazar, sahip Bugün'de ya da sohbette onaylar; form yalnız Elle'de.
      if (entry.result_state) card.append(element('p', entry.result_state, 'studio-message'));
      if (!entry.learnings.length) manual.push(campaignResultForm(entry, () => showCampaigns({work:entry.work})));
      for (const item of entry.learnings) card.append(element('p', 'Esere bağlı çıkarım · ' + item.content.lesson),
        element('p', item.content.available ? 'Gerçekleşen · ' + item.content.value : 'Veri alınamadı · ' + item.content.limitation),
        element('p', item.content.observed + ' · ' + item.content.metric + ' · hedef ' + item.content.target));
    }
    const remaining = entry.budget - entry.spent;
    card.append(element('p', 'Bütçe ' + campaignMoney(entry.budget, entry.currency) + ' · Kayıtlı harcama ' +
      campaignMoney(entry.spent, entry.currency) + ' · ' + (remaining < 0 ? 'Aşım ' : 'Kalan ') +
      campaignMoney(Math.abs(remaining), entry.currency) + ' · Kayıtlı gelir ' + campaignMoney(entry.revenue, entry.currency), remaining < 0 ? 'studio-error' : 'studio-message'));
    const perform = async (action, data = {}) => {
      await api('/api/kampanya-karar', {id:entry.id, action,...data});
      await showCampaigns();
    };
    const actions = element('div', '', 'studio-row');
    if (entry.status === 'Onay bekliyor') {
      actions.append(studioButton('Kampanya planını onayla', () => perform('approve')),
        studioButton('Planı reddet', () => perform('reject')));
    }
    if (entry.status === 'Plan onaylandı') {
      const log = companyDetails('Harcama, gelir veya sonuç kaydet');
      const kind = studioSelect([['spend','Harcama'],['revenue','Gelir'],['result','Sonuç']]);
      const note = studioControl('textarea', {rows:2,required:true,maxLength:1000});
      const amount = studioControl('input', {inputMode:'decimal',maxLength:18,required:true});
      const amountField = studioField('Gerçekleşen tutar (' + entry.currency + ')', amount);
      kind.addEventListener('change', () => {
        amountField.hidden = kind.value === 'result';
        amount.required = kind.value !== 'result';
      });
      const record = studioForm('Kaydı ekle', () => perform(kind.value,{note:note.value,amount:amount.value}));
      record.form.append(studioField('Kayıt türü', kind), studioField('Açıklama veya ölçüm sonucu',note), amountField, record.action);
      log.append(record.form);
      manual.push(log);
      actions.append(studioButton('Kampanyayı kapat', () => perform('close')));
    }
    if (actions.children.length) card.append(actions);
    // M22: harcama/gelir sohbette söylenir ya da Meczup sonucu sorarken ister; elle kayıt tek kapalı kutuda.
    if (manual.length) card.append(elleSecenekler(...manual));
    const history = element('details');
    history.append(element('summary', 'Kampanya geçmişi'));
    for (const item of entry.events) {
      history.append(element('p', [studioDate(item.created),item.kind,
        item.amount ? campaignMoney(item.amount,entry.currency) : '',item.note].filter(Boolean).join(' · ')));
    }
    card.append(history);
    list.append(card);
  }
  panel.append(list);
}

byId('room-marketing').addEventListener('click', () => studioAction(byId('room-marketing'), () => showCampaigns()));
