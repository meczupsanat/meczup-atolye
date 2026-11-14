'use strict';

function campaignMoney(amount, currency) {
  return new Intl.NumberFormat('tr-TR', {style:'currency', currency}).format(amount / 100);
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
      const log = element('details');
      log.append(element('summary','Harcama, gelir veya sonuç kaydet'));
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
      card.append(log);
      actions.append(studioButton('Kampanyayı kapat', () => perform('close')));
    }
    if (actions.children.length) card.append(actions);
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
