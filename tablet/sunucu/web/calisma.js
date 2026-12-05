'use strict';

const roomNames = Object.fromEntries(Object.entries(rooms).map(([key, room]) => [key, room.name]));
const stampLabel = new Intl.DateTimeFormat('tr-TR', {dateStyle:'medium', timeStyle:'short'});

function studioControl(tag, properties = {}) {
  return Object.assign(element(tag), properties);
}

function studioField(label, control) {
  control.setAttribute("aria-label", label);
  const field = element('label');
  field.append(element('span', label), control);
  return field;
}

function studioSelect(options) {
  const select = element('select');
  for (const [value, label] of options) select.add(new Option(label, value));
  return select;
}

function fillGeminiPicker(select, models, pricedModels, previous) {
  const options = Object.entries(models).map(([key, model]) => {
    const priced = pricedModels.includes(model);
    const option = new Option(priced ? model : model + ' · tarife kayıtlı değil', key);
    option.disabled = !priced;
    return option;
  });
  const selected = options.find(option => !option.disabled && (option.value === previous || option.text === previous))
    || options.find(option => !option.disabled);
  const empty = new Option('Kullanılabilir tarifeli model yok', '');
  empty.disabled = true;
  select.replaceChildren(...(selected ? options : [empty, ...options]));
  select.value = selected?.value || '';
}

function studioButton(label, handler) {
  const control = button(label, () => studioAction(control, handler));
  control.className = 'quiet';
  return control;
}

// S25-a (6k): eser çıkarılamayınca tek satır soru — "son eser · başka eser · yeni eser / araştırma".
// done({work}) ya da done({work_choice:'last'|'new'}) ile çağrılır; sessizce bir esere bağlanmaz.
function workChoiceLine(choice, done, className = 'chat-select-ask work-choice') {
  const line = element('div', '', className);
  line.setAttribute('role', 'group');
  line.setAttribute('aria-label', 'Hangi eser için?');
  line.append(element('span', 'Hangi eser için?'));
  const works = (choice && choice.works) || [];
  const last = choice && choice.last;
  if (last) line.append(studioButton('Son eser (' + last.title + ')', () => done({work:last.id})));
  const others = works.filter(work => !last || work.id !== last.id);
  if (others.length) {
    const picker = studioSelect(others.map(work => [work.id, work.title]));
    picker.setAttribute('aria-label', 'Başka eser');
    if (window.activeFocusWork && others.some(work => work.id === window.activeFocusWork)) picker.value = window.activeFocusWork;
    line.append(picker, studioButton('Başka eser · Başlat', () => done({work:picker.value})));
  }
  line.append(studioButton('Yeni eser / araştırma', () => done({work_choice:'new'})));
  return line;
}

async function studioAction(control, handler) {
  control.disabled = true;
  try { await handler(); }
  catch (error) { notify(error.message, true); }
  finally { control.disabled = control.dataset.keepDisabled === 'true'; }
}

function studioForm(label, submit) {
  const form = element('form');
  const action = studioControl('button', {type:'submit', textContent:label, className:'primary'});
  form.addEventListener('submit', event => {
    event.preventDefault();
    studioAction(action, submit);
  });
  return {form, action};
}

const studioPanelStack = [];
let studioDialogCleanupBound = false;

function studioSection(title, style = 'wide') {
  if (!studioDialogCleanupBound && typeof deskDialog !== 'undefined' && deskDialog) {
    studioDialogCleanupBound = true;
    deskDialog.addEventListener('close', () => { studioPanelStack.length = 0; });
  }
  for (const railId of ['open-today', 'open-settings']) {
    const toggle = byId(railId);
    if (toggle && toggle.getAttribute('aria-expanded') === 'true') toggle.click();
  }
  const host = byId('desk-content');
  const existing = host.querySelector('.studio-panel');
  if (existing) {
    const prevTitle = existing.dataset.panelTitle || '';
    existing.remove();
    if (prevTitle && prevTitle !== title) {
      studioPanelStack.push({node: existing, title: prevTitle});
      if (studioPanelStack.length > 8) studioPanelStack.shift();
    }
  }
  const panel = element('section', '', 'panel studio-panel');
  panel.dataset.dialogStyle = style;
  panel.dataset.panelTitle = title;
  if (studioPanelStack.length) {
    const prevEntry = studioPanelStack[studioPanelStack.length - 1];
    const backBtn = studioButton('← ' + prevEntry.title, () => {
      const popped = studioPanelStack.pop();
      if (!popped) return;
      panel.remove();
      host.append(popped.node);
      openDesk(popped.node, popped.title);
    });
    backBtn.classList.add('studio-back-btn');
    panel.append(backBtn);
  }
  panel.append(element('h2', title));
  host.append(panel);
  openDesk(panel, title);
  return panel;
}

function queryPath(path, params) {
  return path + '?' + new URLSearchParams(params);
}

function studioLink(label, url) {
  const parsed = new URL(url);
  if (parsed.protocol !== 'https:') return element('span', label);
  const link = element('a', label);
  link.href = parsed.href;
  link.rel = 'noreferrer noopener';
  return link;
}

function studioDate(value) {
  return stampLabel.format(new Date(value));
}

async function showWorks(edit = null) {
  const data = await api('/api/eserler');
  const panel = studioSection('Eserler');
  const create = element('details');
  create.open = Boolean(edit) || data.works.length === 0;
  create.append(element('summary', edit ? 'Eser ve oda erişimini düzenle' : 'Yeni eser'));
  const {form, action} = studioForm(edit ? 'Eseri güncelle' : 'Eseri oluştur', async () => {
    const id = await api('/api/eser', {
      id:edit?.id || '', title: title.value, kind: kind.value,
      rooms: [...checks.querySelectorAll('input:checked')].map(control => control.value)
    });
    await showWork(id.id);
  });
  const defaultRoomsByKind = {
    'Şarkı': ['Müzisyen', 'Kurgu', 'Tasarı', 'social', 'marketing', 'analysis'],
    'Video': ['Kurgu', 'Müzisyen', 'Tasarı', 'social', 'marketing', 'analysis'],
    'Kitap': ['Redaktör', 'Tasarı', 'Kurgu', 'marketing', 'social', 'analysis'],
    'Araştırma': ['Tasarı', 'analysis', 'finance', 'Redaktör'],
    'Diğer': ['Tasarı', 'Redaktör', 'Kurgu', 'analysis', 'social']
  };
  const title = studioControl('input', {required:true, maxLength:110, value:edit?.title || ''});
  const kind = studioSelect(['Kitap', 'Şarkı', 'Video', 'Araştırma', 'Diğer'].map(value => [value, value]));
  if (edit) kind.value = edit.kind;
  const fieldset = element('fieldset');
  const checks = element('div', '', 'studio-checks');
  const initialRooms = edit ? edit.rooms : (defaultRoomsByKind[kind.value] || Object.keys(data.rooms));
  let customRooms = Boolean(edit);
  for (const key of Object.keys(data.rooms)) {
    const check = studioControl('input', {type:'checkbox', value:key, checked:Boolean(initialRooms.includes(key))});
    check.addEventListener('change', () => { customRooms = true; });
    const label = element('label');
    label.append(check, document.createTextNode(roomNames[key]));
    checks.append(label);
  }
  if (!edit) {
    kind.addEventListener('change', () => {
      if (customRooms) return;
      const preset = defaultRoomsByKind[kind.value] || Object.keys(data.rooms);
      for (const box of checks.querySelectorAll('input[type=checkbox]')) {
        box.checked = preset.includes(box.value);
      }
    });
  }
  fieldset.append(element('legend', 'Erişecek odalar (türe göre otomatik seçilir)'), checks);
  form.append(studioField('Eser adı', title), studioField('Tür', kind), fieldset, action);
  create.append(form);
  panel.append(create);
  const search = studioControl('input', {type:'search', placeholder:'Eser ara'});
  search.setAttribute('aria-label','Eser ara');
  panel.append(search);
  // S12 (f): eserler kart olarak — tür, durum, sıradaki adım, küçük görsel.
  const list = element('div', '', 'studio-list work-cards');
  for (const work of data.works) list.append(workCard(work, (data.cards || {})[work.id] || {}));
  panel.append(list);
  search.addEventListener('input',()=>{for(const item of list.children)item.hidden=!item.textContent.toLocaleLowerCase('tr').includes(search.value.toLocaleLowerCase('tr'));});
}

const workKindSymbols = {'Kitap':'❧', 'Şarkı':'♫', 'Video':'▶', 'Araştırma':'◎', 'Diğer':'◇'};
const workThumbs = new Map();
async function workThumb(asset) {
  if (!workThumbs.has(asset)) workThumbs.set(asset, fetch(queryPath('/api/eser-indir', {id:asset}),
    {headers:{Authorization:'Bearer ' + token}}).then(r => r.ok ? r.blob() : null)
    .then(blob => blob ? URL.createObjectURL(blob) : null).catch(() => null));
  return workThumbs.get(asset);
}

function workCard(work, card) {
  const item = element('article', '', 'studio-record work-card tone-' + (card.tone || 'idle'));
  const open = button('', () => studioAction(open, () => showWork(work.id)));
  open.className = 'work-card-open';
  open.setAttribute('aria-label', work.title);  // erişilebilir ad = eser adı (testler ve ekran okuyucu)
  const cover = element('span', workKindSymbols[work.kind] || '◇', 'work-card-cover');
  cover.setAttribute('aria-hidden', 'true');
  if (card.thumb) workThumb(card.thumb).then(url => {
    if (!url) return;
    const img = element('img');
    img.alt = ''; img.src = url; img.loading = 'lazy';
    cover.replaceChildren(img);
  });
  const text = element('span', '', 'work-card-text');
  text.append(element('strong', work.title, 'work-card-title'),
    element('span', [work.kind, card.series].filter(Boolean).join(' · '), 'work-card-kind'),
    element('span', card.status || 'Sakin', 'work-card-status'),
    element('span', card.next ? 'Sıradaki: ' + card.next : '', 'work-card-next'));
  const meta = text.querySelector('.work-card-kind');
  meta.id = 'work-card-' + work.id;
  open.setAttribute('aria-describedby', meta.id);
  open.append(cover, text);
  item.append(open);
  return item;
}

const workUploadRequests = new WeakMap();
async function uploadWorkAsset(work, file, signal) {
  if (!file || !file.size || file.size > 256 * 1024 * 1024) {
    throw new Error('Boyutu 1 bayt ile 256 MB arasında olan bir dosya seç.');
  }
  let requests=workUploadRequests.get(file);if(!requests){requests=new Map();workUploadRequests.set(file,requests);}
  if(!requests.has(work))requests.set(work,newRequestId());
  const response = await fetch(queryPath('/api/eser-dosya', {work, name:file.name,request_id:requests.get(work)}), {
    method:'POST', headers:{Authorization:'Bearer ' + token, 'Content-Type':'application/octet-stream'}, body:file, signal
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error);
  return result;
}

async function showWork(id) {
  return showProjectCenter(id);
}

async function showWorkLegacy(id) {
  const data = await api('/api/eserler');
  const work = data.works.find(item => item.id === id);
  if (!work) throw new Error('Eser bulunamadı.');
  const {assets} = await api(queryPath('/api/eser', {work:id}));
  const music = await api(queryPath('/api/muzik-istek', {work:id}));
  const panel = studioSection(work.title);
  for (const request of music.items.filter(item => item.state !== 'Önizlendi')) {
    panel.append(musicRequestCard(request, () => showWork(id)));
  }
  panel.append(studioButton('Tüm eserler', () => showWorks()), studioButton('Oda erişimini düzenle', () => showWorks(work)),
    studioButton('Ekip akışı', () => showCompany(work, assets)),
    studioButton('Kampanyalar ve çıkarımlar', () => showCampaigns({work:work.id})),
    studioButton('Üretim teklifleri', () => showProduction(work)),
    studioButton('Oda ve ajan dosyaları', () => showRoomFiles(work)),
    studioButton('Performans', () => showWorkAnalysis(work.id)),
    studioButton('Muhasebe', () => showWorkLedger(work.id)),
    element('p', work.kind + ' · ' + work.rooms.map(room => roomNames[room]).join(', ')));
  const files = element('div', '', 'studio-list');
  for (const asset of assets) {
    const item = element('article', '', 'studio-record');
    item.append(asset.url ? studioLink(asset.name, asset.url) : element('strong', asset.name),
      element('p', asset.url ? 'Bağlantı' : Math.max(1, Math.ceil(asset.size / 1024)) + ' KB · Yerel dosya'));
    if (!asset.url) item.append(studioButton('İndir', () => downloadWorkAsset(asset.id, asset.name)));
    files.append(item);
  }
  const file = studioControl('input', {type:'file', required:true});
  const upload = studioForm('Dosyayı ekle', async () => {
    const picked = file.files[0];
    await uploadWorkAsset(id, picked);
    await showWork(id);
  });
  upload.form.append(studioField('Cihazdan dosya seç', file), upload.action);
  const name = studioControl('input', {required:true, maxLength:200});
  const url = studioControl('input', {type:'url', required:true, maxLength:2000, placeholder:'https://…'});
  const attach = studioForm('Bağlantıyı ekle', async () => {
    await api('/api/eser-baglanti', {work:id, name:name.value, url:url.value});
    await showWork(id);
  });
  attach.form.append(studioField('Bağlantı adı', name), studioField('HTTPS adresi', url), attach.action);
  const actions = element('div', '', 'studio-row');
  for (const room of work.rooms) actions.append(studioButton(roomNames[room], () => showConversation(room, '', id)));
  panel.append(element('h3', 'Dosyalar ve bağlantılar'), files, upload.form, attach.form);
  if (work.rooms.includes('Müzisyen')) panel.append(musicDraftControls(work));
  panel.append(element('h3', 'Oda sohbetleri'), actions);
}

function memoryEntry(item) {
  const card = element('article', '', 'studio-record');
  card.dataset.old = String(Boolean(item.old));
  card.append(element('strong', (item.old ? 'Önceki kayıt · ' : '') + item.kind),
    element('p', item.note), element('small', studioDate(item.created)));
  if (item.url) {
    const source = element('p');
    source.append(studioLink('Kaynağı aç', item.url));
    card.append(source);
  }
  return card;
}

const chatDrafts = new Map();
const instructionSelections = new Map();
function instructionStorageKey(key) { return 'meczup-instruction-parts-v1:' + key; }
function loadInstructionParts(key) {
  if (instructionSelections.has(key)) return instructionSelections.get(key);
  let parts = [];
  try {
    const saved = JSON.parse(localStorage.getItem(instructionStorageKey(key)) || '[]');
    if (Array.isArray(saved)) parts = saved.filter(item => item && typeof item.id === 'string' &&
      typeof item.speaker === 'string' && typeof item.text === 'string' && item.text.length <= 4000).slice(0, 100);
  } catch {}
  instructionSelections.set(key, parts);
  return parts;
}
function saveInstructionParts(key, parts) {
  instructionSelections.set(key, parts);
  try { localStorage.setItem(instructionStorageKey(key), JSON.stringify(parts)); }
  catch { notify('Talimat seçimleri cihazda saklanamadı.', true); }
}
function selectedInstructionText(sourceNode, fallback) {
  const selection = window.getSelection();
  if (!selection || selection.isCollapsed) return fallback;
  // Never capture text from a different message, reply or action menu.
  if (!sourceNode.contains(selection.anchorNode) || !sourceNode.contains(selection.focusNode)) return fallback;
  const text = selection.toString().trim();
  return text && fallback.includes(text) ? text : fallback;
}

const ruleScopeNames = {task:'Bu görev',work:'Bu eser',agent:'Ajan geneli'};
const ruleTopicNames = {subtitles:'Altyazı',opening:'Açılış',delivery:'Teslim',general:'Çalışma biçimi'};

function specializationSummary(items) {
  const section = companyDetails('Kullanılan iş tanımı, kurallar ve kaynaklar');
  for (const item of items || []) {
    section.append(element('strong', item.agent), element('p', item.precedence || 'Görev > eser > ajan'));
    if (item.method) section.append(element('p', 'Onaylı iş tanımı v' + item.method.version), element('p', item.method.note));
    else section.append(element('p', 'Onaylı iş tanımı eklenmedi.'));
    for (const rule of item.effective_rules || []) section.append(element('p',
      (ruleScopeNames[rule.scope] || rule.scope) + ' · ' + (ruleTopicNames[rule.topic] || rule.topic) + ' · ' + rule.note + ' · kayıt ' + rule.id));
    for (const conflict of item.conflicts || []) section.append(element('p', 'Tercih farkı · ' + ruleTopicNames[conflict.topic] + ' · ' +
      ruleScopeNames[conflict.scope] + ' kapsamı öncelikli. ' + conflict.records.map(rule => ruleScopeNames[rule.scope] + ': ' + rule.note).join(' / ')));
    for (const file of item.files || []) section.append(element('p', 'Dosya · ' + file.name + ' · ' + file.id + ' · SHA-256 ' + file.sha256));
    for (const input of item.inputs || []) section.append(element('p', 'Onaylı girdi · ' + input.name + ' · v' + input.version +
      (input.start == null ? '' : ' · ' + input.start + '–' + input.end + ' saniye') + ' · ' + input.asset));
    const detail = companyDetails('Bağlam kaynaklarını ve eski kayıt kimliklerini gör');
    detail.append(element('pre', JSON.stringify(item,null,2), 'studio-preview'));
    section.append(detail);
  }
  if (!items?.length) section.append(element('p', 'Bu çalışmaya ajan iş tanımı veya kural bağlamı eklenmedi.'));
  return section;
}

function specializationApproval(item, kind, refresh) {
  const section = companyDetails((kind === 'method' ? 'İş tanımı' : 'Kural') + ' değişikliği · onay bekliyor');
  section.open = true;
  const current = kind === 'method' ? item.current?.note || 'İlk sürüm' : item.current || 'İlk kayıt';
  section.append(element('p', 'Mevcut metin'), element('pre', current), element('p', 'Önerilen metin'),
    element('pre', kind === 'method' ? JSON.stringify(item.proposed,null,2) : item.note));
  if (kind === 'rule') section.append(element('p', 'Kapsam · ' + ruleScopeNames[item.scope] + ' · ' + ruleTopicNames[item.topic]));
  if (item.stale) {
    section.append(element('p','Bu öneriden sonra güncel kayıt değişti. Yukarıdaki yeni metni esas alarak yeni öneri hazırla.'));
    return section;
  }
  const confirmed = studioControl('input', {type:'checkbox', required:true});
  const approve = studioForm('Değişikliği onayla', async () => {
    await api('/api/ajan-uzmanlasma-onay', {id:item.id, kind, confirmed:confirmed.checked});
    await refresh();
  });
  approve.form.append(studioField('Mevcut ve önerilen metni gördüm; bu kapsamda geçerli olmasını onaylıyorum',confirmed),approve.action);
  section.append(approve.form);
  return section;
}

async function showAgentSpecialization(work, agent = 'Video Kurgucusu', job = '', feedback = '') {
  const scope = {work:work.id, room:'Kurgu', agent, job};
  const state = await api(queryPath('/api/ajan-uzmanlasma',scope));
  const panel = studioSection('Ajanla iş görüşmesi · ' + agent);
  const refresh = () => showAgentSpecialization(work,agent,job);
  panel.append(studioButton('Sohbete dön', () => showConversation('Kurgu',agent,work.id)),
    element('p', 'İş tanımı ve ajan geneli kurallar bu ajanın diğer eserlerine de uygulanabilir. Öneriler onaylanmadan etkinleşmez. Görev ve eser kuralları ilgili kayıtta kalır.'));
  panel.append(specializationSummary([state]));
  const interview = companyDetails('İş tanımını hazırla veya düzenle');
  const defaults = {
    jobs:'Kısa klip, altyazı ve anlatı videosu hazırlığı.',
    inputs:'Seçilmiş onaylı eser dosyası/sürümü, zaman aralığı ve görev brifi. Ses/video incelenmediyse bunu belirt.',
    outputs:'Kurgu planı, SRT/VTT altyazı taslağı ve denetlenebilir teslim notu. Gerçek medya çıktısı ayrıca eklenir.',
    ask_when:'Girdi eksikse, tercihler çatışıyorsa, maliyet bilinmiyorsa veya harcama/yayın kararı gerekiyorsa kullanıcıya sor.',
    checks:'Zaman kodu, okunaklılık, kaynak sürümü, beklenen biçim ve kabul koşullarını kontrol et.'
  };
  const fields = [['jobs','Hangi işleri yapacak?',600],['inputs','Hangi girdileri kullanacak?',500],
    ['outputs','Ne teslim edecek?',500],['ask_when','Ne zaman karar bekleyecek?',500],['checks','Teslimi nasıl kontrol edeceğiz?',700]];
  const inputs = Object.fromEntries(fields.map(([key,,maxLength]) => [key,
    studioControl('textarea',{required:true,rows:2,maxLength,value:state.interview[key] || defaults[key]})]));
  const propose = studioForm('İş tanımını onaya sun', async () => {
    await api('/api/ajan-uzmanlasma-oner',{...scope,kind:'method',
      ...Object.fromEntries(Object.entries(inputs).map(([key,input]) => [key,input.value]))});
    await refresh();
  });
  propose.form.append(...fields.map(([key,label])=>studioField(label,inputs[key])),propose.action);
  interview.append(propose.form);panel.append(interview);
  for (const item of state.method_proposals) panel.append(specializationApproval(item,'method',refresh));
  const correction = companyDetails('Düzeltmeden kural öner');
  correction.open = Boolean(feedback);
  const source = studioControl('textarea',{required:true,rows:3,maxLength:2500,value:feedback});
  const note = studioControl('textarea',{required:true,rows:3,maxLength:1800,value:feedback.slice(0,1800)});
  const level = studioSelect([...(job ? [['task','Bu görev']] : []),['work','Bu eser'],['agent','Ajanın sonraki işleri']]);
  const topic = studioSelect(Object.entries(state.topics));
  const save = studioForm('Kural önerisini hazırla',async()=>{
    await api('/api/ajan-uzmanlasma-oner',{...scope,kind:'rule',scope:level.value,topic:topic.value,
      feedback:source.value,note:note.value});
    await refresh();
  });
  save.form.append(studioField('Kullanıcının düzeltmesi / gerekçesi',source),studioField('Kural konusu',topic),
    studioField('Geçerli olacağı kapsam',level),studioField('Yeniden kullanılacak önerilen kural',note),save.action);
  correction.append(save.form);panel.append(correction);
  for (const rule of state.rules) panel.append(element('p','Etkin · '+ruleScopeNames[rule.scope]+' · '+ruleTopicNames[rule.topic]+' · '+rule.note));
  for (const item of state.rule_proposals) panel.append(specializationApproval(item,'rule',refresh));
}

async function showAgentSkills(work, room, agent, job = null, draftFrom = '') {
  const scope = {work:work.id, room, agent};
  const data = await api(queryPath('/api/ajan-becerileri', scope));
  const panel = studioSection('Ajan becerileri · ' + agent);
  panel.append(studioButton('Sohbete dön', () => showConversation(room, agent, work.id, job)),
    element('p', 'Beceriler, yalnız seçili eser ve ajana ilişkin onaylı çalışma talimatlarıdır. Yeni araç, ağ bağlantısı, ödeme veya yayın yetkisi vermez. Onaydan sonra sohbet gönderiminde ayrıca seçmen gerekir.'));
  if (!data.skills.length) panel.append(element('p', 'Bu ajan için onaylanmış beceri henüz bulunmuyor.'));
  for (const skill of data.skills) {
    const details = companyDetails(skill.name + ' · v' + skill.version + (skill.enabled ? ' · izinli' : ' · izin kapalı'));
    details.open = true;
    details.append(element('p', skill.description),
      element('p', 'Sadece talimat · araç çalıştırma yok · SHA-256 ' + skill.sha256),
      element('p', 'Kapsam: ' + work.title + ' / ' + room + ' / ' + agent),
      element('pre', skill.instructions, 'studio-preview'));
    if (skill.stale) details.append(element('p','Beceri paketi değişti; eski izin kullanılamaz. Yeni içeriği tekrar incele.'));
    const confirmed = studioControl('input',{type:'checkbox',required:true});
    const changed = studioForm(skill.enabled ? 'Bu eser için izni kapat' : 'Bu eser için izin ver',async()=>{
      await api('/api/ajan-beceri-karar', {...scope,skill_id:skill.id,
        sha256:skill.sha256,enabled:!skill.enabled,confirmed:confirmed.checked});
      await showAgentSkills(work,room,agent,job);
    });
    changed.form.append(studioField('İçeriği ve kullanım sınırını okudum',confirmed),changed.action);
    details.append(changed.form);
    panel.append(details);
  }
  const create = companyDetails('Bu ajana yeni beceri öner');
  create.open = Boolean(draftFrom);
  create.append(element('p', 'Yalnız çalışma yöntemi / talimat eklenir. Harici komut, kod, bağlantı veya ücretli işlem otomatik kurulmaz.'));
  const slug = studioControl('input',{required:true, maxLength:35,
    placeholder:'orn. kaynak-karsilastir'});
  const skillName = studioControl('input',{required:true,maxLength:100});
  const skillDescription = studioControl('textarea',{required:true,rows:2,maxLength:280});
  const skillInstructions = studioControl('textarea',{required:true,rows:8,maxLength:4000,
    value:draftFrom.slice(0,4000),
    placeholder:'Ne zaman kullanılacak? Girdiler? Adımlar? Kontrol ve teslim koşulları? Ne yapmamalı?'});
  const request = studioForm('Yeni beceriyi onaya sun',async()=>{
    await api('/api/ajan-beceri-oner',{...scope,skill_id:'ozel-'+slug.value.trim(),
      name:skillName.value,description:skillDescription.value,
      instructions:skillInstructions.value});
    await showAgentSkills(work,room,agent,job);
  });
  request.form.append(studioField('Beceri kısa kimliği · ozel- ön eki eklenir',slug),
    studioField('Beceri adı',skillName),studioField('Kısa açıklama',skillDescription),
    studioField('Yöntem, adımlar ve kabul koşulları',skillInstructions),request.action);
  create.append(request.form);panel.append(create);
  for (const draft of data.proposals || []) {
    const section = companyDetails('Onay bekleyen beceri önerisi · ' + draft.name + ' (' + draft.skill + ')');
    section.open = true;
    section.append(element('p','Ajan: ' + agent + ' · Eser: ' + work.title),
      element('p','Mevcut sürümün talimatı'),
      element('pre',draft.current?.instructions || 'Bu yeni bir beceri.','studio-preview'),
      element('p','Önerilen talimat'),
      element('pre',draft.instructions,'studio-preview'));
    if (draft.stale) section.append(element('p','Eski sürüm değişmiş. Bu taslağı onaylamak yerine yeni öneri hazırlamalısın.'));
    else {
      const okay = studioControl('input',{type:'checkbox',required:true});
      const approve = studioForm('Beceriyi onayla ve bu eserde etkinleştir', async()=>{
        await api('/api/ajan-beceri-onay',{id:draft.id,confirmed:okay.checked});
        await showAgentSkills(work,room,agent,job);
      });
      approve.form.append(studioField('Önerilen metni ve izin sınırını onaylıyorum',okay),approve.action);
      section.append(approve.form);
    }
    panel.append(section);
  }
  const history = companyDetails('Beceri kararları geçmişi');
  for (const item of data.history) history.append(element('p',
    studioDate(item.created) + ' · ' + item.skill + ' · ' + (item.enabled ? 'İzin verildi' : 'İzin kapatıldı') +
    ' · SHA-256 ' + item.sha256.slice(0,16)));
  if (!data.history.length) history.append(element('p','Henüz beceri kararı yok.'));
  panel.append(history);
}

async function showConversation(room, agent = '', selectedWork = '', job = null, seed = '', refresh = false) {
  const data = await api('/api/eserler');
  const title = agent || roomNames[room];
  const works = data.works.filter(work => work.rooms.includes(room));
  const project = studioSelect([['', 'Genel Atölye (esersiz sohbet)'], ...works.map(work => [work.id, work.title])]);
  const scopeKey = JSON.stringify([room, agent]);
  if (selectedWork && works.some(work => work.id === selectedWork)) project.value = selectedWork;
  else {
    let picked = '';
    try {
      const recent = localStorage.getItem('meczup-chat-work-' + scopeKey);
      if (recent && works.some(work => work.id === recent)) picked = recent;
    } catch {}
    project.value = picked || (works[0]?.id || '');
  }
  const scope = {work:project.value, room, agent};
  if (job && scope.work) scope.job = job.id;
  const draftKey = JSON.stringify([room, agent, scope.work, scope.job || '']);
  const windowKey = 'room:' + draftKey;
  if (!refresh && chatWorkspace.find(windowKey, seed)) return;
  const panel = chatWorkspace.begin(windowKey, title, false, !refresh);
  let state, assets, skillCatalog;
  try {
    [state, {assets}, skillCatalog] = await Promise.all([
    api(queryPath('/api/sohbet', scope)),
    scope.work ? api(queryPath('/api/eser', {work:scope.work})) : Promise.resolve({assets:[]}),
    (agent && scope.work) ? api(queryPath('/api/ajan-becerileri',scope)) : Promise.resolve({skills:[]})
  ]);
  } catch (error) {
    if (panel.isConnected) panel.append(element('p', error.message, 'studio-error'),
      studioButton('Sohbeti yeniden yükle', () => showConversation(room, agent, scope.work, job, seed, true)));
    return;
  }
  if (!panel.isConnected) return;
  try { localStorage.setItem('meczup-chat-work-' + scopeKey, scope.work); } catch {}
  project.addEventListener('change', () => studioAction(project, () => showConversation(room, agent, project.value)));
  const heading = panel.querySelector('h2');
  const activeWork = works.find(work => work.id === scope.work);
  const subtitle = element('p', job?.title || activeWork?.title || 'Genel Atölye · esersiz sohbet', 'chat-subtitle');
  const settings = element('details', '', 'chat-menu');
  const settingsLabel = element('summary', '⋯');
  settingsLabel.setAttribute('aria-label', 'Sohbet ayarları ve araçları');
  const settingsBody = element('div', '', 'chat-menu-body');
  if (scope.work && room === 'Kurgu' && agent) settingsBody.append(studioButton('Ajan iş tanımı ve kurallar', () =>
    showAgentSpecialization(activeWork, agent, job?.id || '')));
  if (scope.work && agent) settingsBody.append(studioButton('Ajanın beceri kataloğu ve izinleri', () =>
    showAgentSkills(activeWork, room, agent, job)));
  settings.append(settingsLabel, settingsBody);
  const assignDirect = studioButton('Görev ver', () => {
    if (agent && typeof agentTaskRole === 'function') {
      setTaskTarget(agentTaskRole(agent), agent);
    } else {
      setTaskTarget('');
      taskRoom = room;
      byId('target-agent').hidden = false;
      byId('target-agent-name').textContent = roomNames[room] + ' · oda ajanı seçecek';
      void refreshTaskSkills();
    }
    if (scope.work) byId('task-work').value = scope.work;
    showComposer(true);
    byId('title')?.focus();
  });
  const header = element('header', '', 'chat-header');
  const identity = element('div');
  identity.append(heading, subtitle);
  header.append(identity, assignDirect, settings);

  const transcript = element('div', '', 'studio-transcript chat-transcript');
  transcript.setAttribute('role', 'log');
  transcript.setAttribute('aria-label', 'Sohbet geçmişi');
  transcript.tabIndex = 0;
  const memory = element('details');
  memory.append(element('summary', 'Eser ve oda hafızası'));
  const memoForm = element('div');
  memory.append(memoForm);
  const writeMemory = (item = null, source = '', suggested = '', chosenKind = '') => {
    memory.open = true;
    memoForm.replaceChildren();
    // S23: new decisions are scoped decisions; "Karar" stays only to show/version old notes.
    const kind = studioSelect([...(item?.kind === 'Karar' ? ['Karar'] : []), 'Açık soru', 'Deneme', 'Kaynak', 'Yöntem',
      ...(agent ? ['Ajan notu'] : [])].map(value => [value, value]));
    const note = studioControl('textarea', {required:true, rows:3, maxLength:3000});
    const url = studioControl('input', {type:'url', maxLength:2000});
    if (item) {
      kind.value = item.kind;
      kind.disabled = true;
      note.value = item.note;
      url.value = item.url || '';
    } else if (chosenKind) kind.value = chosenKind;
    if (suggested) note.value = suggested.slice(0, 3000);
    const {form, action} = studioForm('Kaydı onayla', async () => {
      await api('/api/hafiza', {...scope, kind:kind.value, note:note.value, url:url.value,
        supersedes:item?.id || '', source});
      if (chatWorkspace.has(windowKey)) await showConversation(room, agent, scope.work, job, '', true);
    });
    form.append(studioField('Kayıt türü', kind), studioField('Not ve gerekçe', note),
      studioField('Kaynak bağlantısı', url), action);
    memoForm.append(form);
    note.focus();
  };
  const writeDecision = async (suggested = '') => {
    memory.open = true;
    const ctx = {work:scope.work, workTitle:currentWorkObj()?.title || '', room, note:suggested};
    const done = async () => {
      memoForm.replaceChildren();
      if (chatWorkspace.has(windowKey)) await showConversation(room, agent, scope.work, job, '', true);
    };
    // S23: a reply is saved as a scoped decision in one tap; an empty draft needs the owner's words.
    if (suggested.trim()) await memoryQuickDecision(memoForm, ctx, done);
    else memoForm.replaceChildren(memoryDecisionDraft(ctx, done));
  };
  memory.append(studioButton('Yeni hafıza kaydı', () => writeMemory()), studioButton('Karar olarak kaydet', () => writeDecision()));
  const history = element('div', '', 'studio-list');
  for (const item of state.memory) {
    const card = memoryEntry(item);
    if (item.moved_decision) card.append(element('p', 'Kapsamlı karara taşındı · Hafıza panelinde', 'sub memory-moved'));
    else if (!item.old && !item.managed_scope) card.append(studioButton('Yeni sürüm kaydet', () => writeMemory(item)));
    history.append(card);
  }
  if (!state.memory.length) history.append(element('p', 'Henüz hafıza kaydı yok.'));
  memory.append(history);

  const selectionKey = draftKey;
  const selectedParts = loadInstructionParts(selectionKey);
  // Server is authoritative after first successful load; local cache is an offline fallback.
  const conversationKey = [room || '', agent || '', job?.id || ''].join(':').slice(0, 128) || 'meczup';
  let snippetRevision = 0;
  let snippetSave = Promise.resolve();
  let snippetLoaded = false;
  let serverVersion = null;
  let pendingSnapshot = null;
  let syncBlocked = false;
  const sendSnippetSnapshot = snapshot => {
    pendingSnapshot = snapshot;
    snippetSave = snippetSave.then(async () => {
      if (syncBlocked || serverVersion === null) return;
      const latest = pendingSnapshot;
      if (!latest) return;
      const saved = await api('/api/talimat-parcalari', {
        work:scope.work, conversation:conversationKey,
        parts:latest, expected_version:serverVersion
      });
      serverVersion = saved.version;
      if (pendingSnapshot === latest) pendingSnapshot = null;
    }).catch(error => {
      syncBlocked = true;
      notify('Talimat seçimi sunucuyla eşitlenemedi; yerel kopya korundu. Yeniden açıp kontrol et: ' + error.message, true);
    });
  };
  const persistSnippets = () => {
    ++snippetRevision;
    const snapshot = selectedParts.map(part => ({...part}));
    pendingSnapshot = snapshot;
    if (snippetLoaded) sendSnippetSnapshot(snapshot);
  };
  if (scope.work) {
    api(queryPath('/api/talimat-parcalari', {work:scope.work, conversation:conversationKey}))
      .then(result => {
        serverVersion = result.version;
        if (!snippetRevision && Array.isArray(result.parts)) {
          selectedParts.splice(0, selectedParts.length, ...result.parts);
          saveInstructionParts(selectionKey, selectedParts);
          updateSelectionStatus();
        }
        snippetLoaded = true;
        if (pendingSnapshot) sendSnippetSnapshot(pendingSnapshot);
      }).catch(() => {
        snippetLoaded = true;
        syncBlocked = true;
        notify('Talimat parçaları için yerel kayıt kullanılıyor; sunucuya gönderilmedi.', true);
      });
  } else {
    snippetLoaded = true;
    syncBlocked = true;
  }
  // Mesajdan talimata (chatTools): parçalar altınla işaretlenir ve oda sohbetinde sunucuda saklanmaya devam eder.
  const roomConversation = state.conversation_key || '';
  let applyingSaved = false;
  const refreshRoom = () => showConversation(room, agent, scope.work, job, '', true);
  const tools = chatTools.conversation({
    convert: async (items, extra = {}) => {
      let result;
      try {
        result = await api('/api/hiyerarsi-islem', {action:'chat_convert', conversation:roomConversation, items,
          text:extra.text || '', work:extra.work || '', work_choice:extra.work_choice || '',
          focus:window.activeFocusWork || ''});
      } catch (error) {
        if (error.data?.work_choice || (/hangi esere/.test(error.message) && works.length)) {
          tools.askWork(error.data?.work_choice || works, picked => tools.convert(items, {...extra, ...picked}));
          throw new Error('Talimatın hangi esere ait olduğunu seç.');
        }
        throw error;
      }
      notify(result.message);
      selectedParts.length = 0;
      saveInstructionParts(selectionKey, selectedParts);
      persistSnippets();
      if (chatWorkspace.has(windowKey)) await refreshRoom();
    },
    compile: items => api('/api/hiyerarsi-islem', {action:'chat_compile', conversation:roomConversation, items}),
    onPartsChange: parts => {
      if (applyingSaved) return;
      const speakerOf = part => part.side === 'message' ? 'Sen' : (agent || roomNames[room] || 'Oda');
      selectedParts.splice(0, selectedParts.length, ...parts.map(part => ({id:part.turn, speaker:speakerOf(part), text:part.text})));
      saveInstructionParts(selectionKey, selectedParts);
      persistSnippets();
    }
  });
  const updateSelectionStatus = () => {
    applyingSaved = true;
    try {
      tools.setParts(selectedParts.map(part => ({turn:part.id, side:part.speaker === 'Sen' ? 'message' : 'answer', text:part.text})));
    } finally { applyingSaved = false; }
  };
  const draftInstruction = text => {
    setTaskTarget(agent ? agentTaskRole(agent) : '', agent);
    if (!agent) {
      taskRoom = room;
      byId('target-agent').hidden = false;
      byId('target-agent-name').textContent = roomNames[room] + ' · oda ajanı seçecek';
    }
    byId('task-work').value = scope.work;
    byId('title').value = text.split('\n')[0].slice(0,90);
    byId('brief').value = text.slice(0,4000);
    byId('task-context-preview').hidden = true;
    showComposer(true);
  };
  const currentWorkObj = () => works.find(work => work.id === scope.work) || null;
  for (const turn of state.turns) {
    const card = element('article', '', 'chat-turn');
    const question = element('p', turn.message, 'chat-question');
    question.setAttribute('aria-label', 'Sen');
    card.append(question, tools.message(question, {turn:turn.id, side:'message', text:turn.message, speaker:'Sen'}, question));
    turn.replies.forEach((reply, index) => {
      const answer = element('div', '', 'chat-answer');
      if (!agent) answer.append(element('strong', reply.agent));
      const replyText = element('p', reply.text);
      answer.append(replyText, tools.message(replyText, {turn:turn.id, side:'answer', key:turn.id + '|a|' + index,
        text:reply.text, speaker:reply.agent || 'Ajan'}, answer));
      card.append(answer);
    });
    const launch = state.launches?.[turn.id];
    if (launch) card.append(meczupLaunchCard(turn.id, launch, works, refreshRoom));
    if (turn.references_used.length) {
      const references = element('details');
      references.append(element('summary', 'Kullanılan kayıtlar'));
      turn.references_used.forEach((item, i) => {
        references.append(element('strong', '[' + (i + 1) + ']'), memoryEntry(item));
      });
      card.append(references);
    }
    if (turn.contexts?.length) card.append(specializationSummary(turn.contexts));
    if (turn.skills?.length) {
      const used = companyDetails('Bu konuşmada kullanılan onaylı beceriler');
      turn.skills.forEach(skill => used.append(element('p',
        skill.name + ' · v' + skill.version + ' · SHA-256 ' + skill.sha256.slice(0,16))));
      card.append(used);
    }
    const menu = element('details', '', 'chat-turn-menu');
    const menuLabel = element('summary', '⋯');
    menuLabel.setAttribute('aria-label', 'Yanıt seçenekleri');
    const actions = element('div', '', 'studio-row');
    if (room === 'Kurgu' && agent && currentWorkObj()) actions.append(studioButton('Düzeltmeyi kurala dönüştür', () =>
      showAgentSpecialization(currentWorkObj(), agent, job?.id || '', turn.message)));
    if (agent && currentWorkObj()) actions.append(studioButton('Yanıttan beceri taslağı çıkar', () =>
      showAgentSkills(currentWorkObj(), room, agent, job,
        turn.replies.map(reply => reply.text).join('\n\n'))));
    actions.append(studioButton('Karar olarak kaydet', () => {
      settings.open = true;
      writeDecision(turn.replies.map(reply => reply.text).join('\n\n'));
    }));
    if (room === 'social' || room === 'marketing') actions.append(studioButton('Yayın taslağına al', () => showPublication({
      work:scope.work, title:currentWorkObj()?.title || 'Genel Atölye', body:turn.replies.map(reply => reply.text).join('\n').slice(0, 4000)
    })));
    if (room === 'marketing') actions.append(studioButton('Kampanya taslağına al', () => showCampaigns({
      work:scope.work, title:currentWorkObj()?.title || 'Genel Atölye',
      goal:turn.message.slice(0,700), plan:turn.replies.map(reply => reply.text).join('\n').slice(0,3000)
    })));
    actions.append(studioButton('Yanıtı ajan klasörüne kaydet', async () => {
      const name = studioControl('input', {required:true, maxLength:100, value:turn.message.slice(0,100)});
      const category = studioSelect([['Taslaklar','Taslak'], ['Yöntemler','Yöntem adayı']]);
      const save = studioForm('Dosyayı kaydet', async () => {
        await api('/api/oda-yanit-kaydet', {...scope, turn:turn.id, name:name.value, category:category.value});
        notify('Yanıt ajan klasörüne kaydedildi.');
        save.action.disabled = true;
        save.form.replaceChildren(element('p', 'Dosya kaydedildi.'));
      });
      save.form.append(studioField('Dosya adı', name), studioField('Kayıt türü', category), save.action);
      actions.replaceChildren(save.form);
      name.focus();
    }));
    if (currentWorkObj()) actions.append(studioButton('Üretim teklifine al', () => showProduction(currentWorkObj(), {
      room, agent, brief:turn.replies.map(reply => reply.text).join('\n').slice(0,3000)
    })));
    if (job && currentWorkObj()) actions.append(studioButton('Yanıtı teslim için düzenle', () => {
      const note = studioControl('textarea', {required:true, maxLength:3000, rows:4,
        value:turn.replies.map(reply => reply.text).join('\n\n').slice(0, 3000)});
      const draft = studioForm('Bu metni onaya sun', async () => {
        await api('/api/ekip-teslim', {job:job.id, version:job.versions[0]?.version || 0,
          action:'deliver', note:note.value, asset:'',
          ...(turn.contexts?.some(item => item.job === job.id) ? {context_kind:'conversation',context_owner:turn.id} : {})});
        await showCompany(currentWorkObj(), assets);
      });
      draft.form.append(studioField('Teslim metni', note), draft.action);
      actions.replaceChildren(draft.form);
      note.focus();
    }));
    const timestamp = element('time', studioDate(turn.created));
    timestamp.dateTime = turn.created;
    menu.append(menuLabel, actions);
    card.append(timestamp, menu);
    transcript.append(card);
  }
  if (!state.turns.length) transcript.append(element('p', 'Henüz mesaj yok.', 'chat-empty'));
  if (selectedParts.length) updateSelectionStatus();

  const message = studioControl('textarea', {
    required:true, rows:2, maxLength:4000, placeholder:'Mesaj yaz…',
    value:chatDrafts.get(draftKey)?.message ?? seed
  });
  message.setAttribute('aria-label', 'Mesaj');
  message.dataset.chatInput = 'true';
  const mode = studioSelect([...(state.gemini ? [['gemini','Gemini ile sohbet']] : []), ['local','Yerel hafıza okuması']]);
  const model = element('select');
  if (state.gemini) mode.value = chatDrafts.get(draftKey)?.mode || 'gemini';
  fillGeminiPicker(model, state.models, state.priced_models, chatDrafts.get(draftKey)?.model);
  const modelField = studioField('Gemini modeli', model);
  const modeButton = studioButton('', () => { settings.open = !settings.open; });
  modeButton.classList.add('chat-mode');
  modeButton.setAttribute('aria-label', 'Çalışma biçimi ve model');
  header.insertBefore(modeButton, settings);
  if (!state.gemini && !isPhone) {
    const connectAi = studioButton('Gemini bağla', () => byId('open-connections')?.click());
    connectAi.classList.add('chat-connect-ai');
    header.insertBefore(connectAi, modeButton);
  }
  const agentsBar = element('div', '', 'room-agents-bar');
  if (!agent && data.rooms[room]?.length) {
    agentsBar.append(element('span', 'Odadaki ajanlar (ilgililer birlikte yanıtlar · Meczup denetiminde):', 'room-agents-label'));
    for (const member of data.rooms[room]) {
      const chip = studioButton('@' + member, () => {
        const prefix = '@' + member + ' ';
        if (!message.value.includes(prefix)) {
          message.value = (message.value ? message.value.trimEnd() + ' ' : '') + prefix;
          message.dispatchEvent(new Event('input', {bubbles:true}));
        }
        message.focus();
      });
      chip.classList.add('room-agent-chip');
      agentsBar.append(chip);
    }
  } else {
    agentsBar.hidden = true;
  }

  const context = element('details', '', 'chat-context');
  context.append(element('summary', 'Gemini’ye eklenecek bağlam'));
  const memoryCheck = studioControl('input', {type:'checkbox', checked:chatDrafts.get(draftKey)?.include_memory ?? true});
  const historyCheck = studioControl('input', {type:'checkbox', checked:chatDrafts.get(draftKey)?.include_history ?? true});
  const personalCheck = studioControl('input', {type:'checkbox', checked:chatDrafts.get(draftKey)?.include_personal_context ?? true});
  const previewBeforeSend = studioControl('input', {type:'checkbox', checked:chatDrafts.get(draftKey)?.previewBeforeSend ?? false});
  const checkboxLabel = (text, control) => {
    const label = element('label', '', 'chat-checkbox');
    label.append(control, document.createTextNode(text));
    return label;
  };
  context.append(checkboxLabel('Hafıza kayıtlarını ve ajan yöntemini ekle', memoryCheck),
    checkboxLabel('Son sohbet mesajlarını ekle', historyCheck),
    checkboxLabel('Meczup’un onaylı kişisel çalışma ilkelerini ekle', personalCheck),
    checkboxLabel('Göndermeden önce bağlamı ayrı önizle', previewBeforeSend));
  const skillChecks = [];
  for (const skill of skillCatalog.skills.filter(item => item.enabled)) {
    const check = studioControl('input',{type:'checkbox',value:skill.id});
    check.checked = (chatDrafts.get(draftKey)?.skill_ids || []).includes(skill.id);
    skillChecks.push(check);
    context.append(checkboxLabel('Beceri: ' + skill.name + ' (v' + skill.version + ')', check));
  }
  if (skillCatalog.skills.length && !skillChecks.length) context.append(
    element('p','Bu ajan için izin verilmiş beceri yok. Sohbet ayarlarından beceri kataloğunu açıp içeriği inceleyerek izin verebilirsin.'));
  const textAssets = assets.filter(item => !item.url && /\.(txt|md|csv|srt|vtt)$/i.test(item.name));
  if (textAssets.length) {
    const fieldset = element('fieldset', '', 'chat-assets');
    fieldset.append(element('legend', 'Dosya kesitleri'));
    for (const asset of textAssets) {
      const check = studioControl('input', {type:'checkbox', value:asset.id});
      fieldset.append(checkboxLabel(asset.name, check));
    }
    context.append(fieldset);
  }

  const preview = element('section', '', 'chat-review');
  preview.hidden = true;
  const status = element('p', '', 'chat-status');
  status.setAttribute('role', 'status');
  const selectedAssets = () => [...context.querySelectorAll('.chat-assets input:checked')].map(control => control.value);
  const chosenSkills = () => skillChecks.filter(control => control.checked).map(control => control.value);
  const input = () => ({...scope, message:message.value, mode:mode.value, model:model.value,
    assets:mode.value === 'gemini' ? selectedAssets() : [],
    skill_ids:mode.value === 'gemini' ? chosenSkills() : [],
    include_memory:mode.value === 'local' || memoryCheck.checked || personalCheck.checked,
    include_personal_context:mode.value === 'gemini' && personalCheck.checked,
    include_history:historyCheck.checked,
    excluded_memory:mode.value === 'gemini' ? excludedMemory : []});
  const rememberDraft = () => chatDrafts.set(draftKey, {message:message.value, mode:mode.value,
    model:model.value, skill_ids:chosenSkills(),
    include_memory:memoryCheck.checked, include_history:historyCheck.checked,
    include_personal_context:personalCheck.checked, previewBeforeSend:previewBeforeSend.checked});
  let reviewVersion = 0;
  let excludedMemory = [];
  const clearReview = () => {
    reviewVersion++;
    preview.hidden = true;
    preview.replaceChildren();
    send.action.hidden = false;
  };
  const post = async (payload, approved = {}) => {
    const submittedDraft = chatDrafts.get(draftKey);
    message.readOnly = true;
    status.textContent = payload.mode === 'gemini' ? 'Gemini yanıtı bekleniyor…' : 'Hafıza okunuyor…';
    try {
      await api('/api/sohbet', {...payload, ...approved});
      if (chatDrafts.get(draftKey) === submittedDraft) {
        chatDrafts.set(draftKey, {...submittedDraft, mode:payload.mode, model:payload.model, message:''});
      }
      if (chatWorkspace.has(windowKey)) await showConversation(room, agent, scope.work, job, '', true);
    } finally {
      message.readOnly = false;
      status.textContent = '';
    }
  };
  const send = studioForm('Gönder', async () => {
    const payload = input();
    if (!payload.message.trim()) return;
    if (meczupExplicitTaskCommand(payload.message)) {
      const turns = state.turns.map(turn => ({
        message:turn.message, answer:turn.replies.map(reply => reply.agent + ': ' + reply.text).join('\n')
      }));
      draftInstruction(meczupConversationTaskDraft(turns));
      return;
    }
    rememberDraft();
    if (payload.mode === 'local') return post(payload);
    if (!payload.model) throw new Error('Kullanılabilir bir Gemini modeli seç.');
    const version = ++reviewVersion;
    const review = await api('/api/sohbet-onizle', payload);
    if (version !== reviewVersion || !panel.isConnected || panel.hidden) return;
    if (!previewBeforeSend.checked) {
      return post(payload, {approval:review.approval, request_id:review.request_id});
    }
    const parts = ['1 mesaj'];
    if (review.memory_count) parts.push(review.memory_count + ' hafıza kaydı');
    if (review.history_count) parts.push(review.history_count + ' sohbet turu');
    if (review.asset_count) parts.push(review.asset_count + ' dosya kesiti');
    if (review.skill_count) parts.push(review.skill_count + ' izinli beceri');
    const records = element('details', '', 'chat-review-records');
    records.append(element('summary', 'Hafıza kayıtlarını düzenle'));
    for (const item of review.memory_items || []) {
      const remove = studioButton('Çıkar', () => {
        excludedMemory = [...excludedMemory, item.id];
        clearReview();
        send.form.requestSubmit();
      });
      remove.setAttribute('aria-label', item.kind + ' kaydını çıkar');
      const row = element('div', '', 'chat-review-record');
      row.append(element('span', item.kind + ' · ' + item.note), remove);
      records.append(row);
    }
    const details = element('details');
    details.append(element('summary', 'Gönderilecek içeriği gör'), element('pre', review.prompt, 'studio-preview'));
    const actions = element('div', '', 'studio-row');
    const confirm = studioButton('Gemini’ye gönder', async () => {
      cancel.disabled = true;
      try { await post(payload, {approval:review.approval, request_id:review.request_id}); }
      finally { cancel.disabled = false; }
    });
    confirm.classList.replace('quiet', 'primary');
    const cancel = studioButton('Vazgeç', () => { clearReview(); message.focus(); });
    actions.append(confirm, cancel);
    preview.replaceChildren(element('strong', 'Gemini’ye gidecek içerik'),
      element('p', parts.join(' · ') + ' / ' + review.model),
      element('p', 'Bu çağrının maliyeti önizlemede bilinmiyor; mevcut API bütçesi sınırları uygulanır.'),
      ...(!payload.include_memory ? [element('p', 'Bu gönderime hafıza kayıtları ve ajan yöntemi eklenmedi.')] : []),
      element('p', 'Eser adı ve ajan rolü de gönderilir.'), details, actions);
    if (review.memory_count) preview.insertBefore(records, details);
    preview.hidden = false;
    send.action.hidden = true;
    confirm.focus();
  });
  const updateMode = () => {
    const remote = mode.value === 'gemini';
    modeButton.textContent = remote ? 'Gemini' : 'Yerel';
    modelField.hidden = !remote;
    context.hidden = !remote;
  };
  for (const control of [mode, model, message, context]) {
    control.addEventListener('input', () => {
      excludedMemory = [];
      rememberDraft();
      clearReview();
    });
  }
  mode.addEventListener('change', updateMode);
  message.addEventListener('keydown', event => {
    if (event.key === 'Enter' && (event.ctrlKey || event.metaKey) && !event.isComposing && !send.action.disabled && !send.action.hidden) {
      event.preventDefault();
      send.form.requestSubmit();
    }
  });
  send.form.classList.add('chat-composer');
  if (!isPhone) {
    const roomChatActions = element('div', '', 'meczup-action-bar');
    const directModel = studioSelect([
      ['auto', 'Model: Otomatik (0 token)'],
      ['pro', 'Model: Gemini Pro (En güçlü)'],
      ['flash', 'Model: Gemini Flash (Dengeli)'],
      ['lite', 'Model: Gemini Flash-Lite (En düşük token)']
    ]);
    directModel.setAttribute('aria-label', 'Doğrudan görev modeli');
    const directLabel = agent
      ? '⚡ ' + agent + ' görev olarak alsın (Meczup bilgide)'
      : '⚡ ' + (roomNames[room] || room) + ' görev olarak alsın (Meczup bilgide)';
    const directBtn = studioButton(directLabel, async () => {
      const typed = message.value.trim();
      const recent = (state.turns || []).slice(-4).map(t => 'Sen: ' + t.message).join('\n');
      const brief = typed || recent;
      if (!brief) throw new Error('Önce bu ' + (agent ? 'uzmana' : 'odaya') + ' verilecek görevi yaz.');
      const send = extra => api('/api/hiyerarsi-islem', {
        action: 'launch', request_id: newRequestId(),
        work: scope.work || '', focus: window.activeFocusWork || '',
        route: agent ? 'agent' : 'room',
        room, ...(agent ? {agent} : {}),
        model_choice: directModel.value,
        title: brief.split('\n')[0].slice(0, 90), brief, ...extra
      });
      let launched;
      try {
        launched = await send({});
      } catch (error) {
        if (!error.data?.work_choice) throw error;
        // S25-a: eser belirsiz — tek satır soru (son eser · başka eser · yeni eser / araştırma).
        roomChatActions.querySelector('.work-choice')?.remove();
        roomChatActions.append(workChoiceLine(error.data.work_choice, async picked => {
          const again = await send(picked);
          roomChatActions.querySelector('.work-choice')?.remove();
          if (typed) { message.value = ''; rememberDraft(); }
          notify('Görev başlatıldı: ' + ((again.room_plan || {}).line || ''));
          if (typeof showPersonalStudio === 'function') await showPersonalStudio(again.work);
        }));
        return;
      }
      if (typed) { message.value = ''; rememberDraft(); }
      notify('Görev başlatıldı: ' + (launched.stages || []).map(s => (roomNames[s.room] || s.room) + ' (' + s.agent + (s.model ? ' · ' + s.model : '') + ')').join(' → '));
      if (typeof showPersonalStudio === 'function') await showPersonalStudio(launched.work);
    });
    directBtn.classList.add('meczup-action-primary');
    roomChatActions.append(directBtn, directModel);
    send.form.append(roomChatActions);
  }
  const entry = element('div', '', 'chat-entry');
  entry.append(message, send.action);
  send.form.append(preview, status, entry);
  settingsBody.append(studioField('Eser', project), studioField('Çalışma biçimi', mode), modelField, context);
  if (!agent && data.rooms[room]) {
    settingsBody.append(element('p', 'Bir ajana seslen: ' + data.rooms[room].map(name => '@' + name).join(' · '), 'studio-message'));
  }
  settingsBody.append(memory, publicResearchTools(writeMemory, memoForm));
  if (scope.work && room === 'finance') settingsBody.append(paperPortfolioControls(scope.work), strategyTools(scope, assets, state.tests));
  if (['finance','analysis'].includes(room)) settingsBody.append(researchTools(writeMemory, memoForm));
  const financeHost = room === 'finance' && typeof financeDesk === 'function' ? element('details', '', 'finance-desk') : null;
  if (financeHost) void financeDesk(financeHost);  // S10: piyasa masası sohbetin üstünde
  panel.append(header, agentsBar, ...(financeHost ? [financeHost] : []), transcript, tools.draft, tools.strip, send.form);
  updateMode();
  transcript.scrollTop = transcript.scrollHeight;

}

function paperPortfolioControls(work) {
  const section = companyDetails('Sanal portföy');
  const book = element('div');
  const price = element('p');
  const usd = new Intl.NumberFormat('tr-TR', {style:'currency', currency:'USD'});
  const units = new Intl.NumberFormat('tr-TR', {maximumFractionDigits:8});
  const refresh = async () => {
    const state = await api(queryPath('/api/sanal-portfoy', {work}));
    book.replaceChildren(element('p', 'Sanal nakit · ' + usd.format(state.cash / 100)));
    for (const position of state.positions) book.append(element('p', position.symbol + ' · ' + units.format(position.quantity / 1e8)));
    const trades = companyDetails('Son sanal işlemler');
    for (const trade of state.trades) trades.append(element('p',
      [studioDate(trade.created), trade.symbol, trade.side, units.format(trade.quantity / 1e8),
        usd.format(trade.cents / 100)].join(' · ')));
    if (state.trades.length) book.append(trades);
  };
  const symbol = studioControl('input', {value:'BTC-USD', required:true, maxLength:20});
  const side = studioSelect([['Alış','Alış'], ['Satış','Satış']]);
  const quantity = studioControl('input', {inputMode:'decimal', required:true, maxLength:20});
  const quote = studioButton('Coinbase fiyatını getir', async () => {
    const result = await api('/api/piyasa-fiyati', {symbol:symbol.value});
    price.textContent = [result.symbol, 'Son fiyat ' + result.price, 'Alış ' + result.ask, 'Satış ' + result.bid,
      studioDate(result.observed), result.fresh ? '' : 'Son işlem fiyatı eski'].filter(Boolean).join(' · ');
  });
  let id = '';
  const order = studioForm('Sanal işlemi kaydet', async () => {
    if (!id) id = Array.from(crypto.getRandomValues(new Uint8Array(16)),
      byte => byte.toString(16).padStart(2,'0')).join('');
    await api('/api/sanal-islem', {id, work, symbol:symbol.value, side:side.value, quantity:quantity.value});
    id = '';
    quantity.value = '';
    await refresh();
  });
  for (const control of [symbol, side, quantity]) control.addEventListener('input', () => { id = ''; });
  order.form.append(studioField('USD paritesi', symbol), quote, price,
    studioField('İşlem', side), studioField('Adet', quantity), order.action);
  section.append(element('p', '10.000 USD sanal başlangıç bakiyesi. İşlem anındaki alış ve satış fiyatlarıyla simüle edilir.'),
    studioButton('Portföyü yenile', refresh), book, order.form);
  return section;
}

function strategySummary(result) {
  const window = result.holdout ? 'Doğrulama (' + result.evaluated_bars + ' gün) · ' : '';
  return window + 'Net %' + result.net + ' · Al ve tut %' + result.benchmark +
    ' · En büyük düşüş %' + result.drawdown + ' · ' + result.trades + ' işlem';
}

function strategyTools(scope, assets, tests) {
  const section = element('details');
  section.append(element('summary', 'Strateji denemeleri'));
  section.append(element('p', 'Hareketli ortalama denemesi. Dünkü kapanış sinyali ertesi açılışta uygulanır. CSV sütunları tarih,open,close. Varsayımsal sonuçlar.'));
  const select = studioSelect(assets.filter(asset => !asset.url && /\.csv$/i.test(asset.name))
    .map(asset => [asset.id, asset.name]));
  const fast = studioControl('input', {type:'number', min:2, max:249, value:10, required:true});
  const slow = studioControl('input', {type:'number', min:3, max:250, value:30, required:true});
  const cost = studioControl('input', {type:'number', min:0, max:1000, value:10, required:true});
  const result = element('p');
  const holdout = studioControl('input', {type:'checkbox', checked:true});
  const ledger = companyDetails('Son simülasyon işlemleri');
  ledger.hidden = true;
  const run = studioForm('Geçmiş veride dene', async () => {
    const response = await api('/api/strateji-dene', {...scope, asset:select.value,
      fast:Number(fast.value), slow:Number(slow.value), cost:Number(cost.value), holdout:holdout.checked});
    result.textContent = strategySummary(response);
    ledger.querySelectorAll('p').forEach(item => item.remove());
    ledger.hidden = false;
    if (!response.fills.length) ledger.append(element('p', 'Bu aralıkta işlem oluşmadı.'));
    for (const fill of response.fills) ledger.append(element('p',
      fill.day + ' · ' + fill.side + ' · Fiyat ' + fill.price + ' · Adet ' + fill.units));
  });
  run.action.disabled = !select.options.length;
  run.form.append(studioField('Fiyat dosyası', select), studioField('Kısa ortalama', fast),
    studioField('Uzun ortalama', slow), studioField('İşlem maliyeti (baz puan)', cost),
    studioField('Son %30’u ayrı doğrulama olarak simüle et', holdout), run.action);
  section.append(run.form, result, ledger);
  for (const test of tests) section.append(element('p', studioDate(test.created) + ' · ' + strategySummary(test.result)));
  return section;
}

function publicResearchTools(writeMemory, memoForm) {
  const section = element('details');
  section.append(element('summary', 'Açık akademik kaynak ara'));
  const results = element('div', '', 'studio-list');
  const query = studioControl('input', {required:true, maxLength:200, placeholder:'Örn. Anadolu saz icra gelenekleri'});
  const search = studioForm('Arama ifadesini Crossref’e gönder', async () => {
    const response = await api('/api/acik-kaynak', {query:query.value});
    results.replaceChildren(...response.items.map(item => {
      const card = element('article', '', 'studio-record');
      const info = [item.date, item.journal].filter(Boolean).join(' · ');
      card.append(studioLink(item.title, item.url), element('p', info), studioButton('Kaynak notu oluştur', () => {
        writeMemory(null, '', item.title + (info ? '\n' + info : ''), 'Kaynak');
        memoForm.querySelector('input[type=url]').value = item.url;
      }));
      return card;
    }));
    if (!response.items.length) results.append(element('p', 'Bu ifadeyle eşleşen künye bulunamadı.'));
  });
  search.form.append(studioField('Herkese açık arama ifadesi', query), search.action);
  section.append(search.form, results);
  return section;
}

function researchTools(writeMemory, memoForm) {
  const section = element('details');
  section.append(element('summary', 'Otomatik piyasa ve makro takibi'));
  const results = element('div', '', 'studio-list');
  const enabled = studioControl('input', {type:'checkbox'});
  const renderFeed = status => {
    enabled.checked = Boolean(status.enabled);
    const cards = (status.items || []).map(item => {
      const record = element('article', '', 'studio-record');
      record.append(studioLink(item.title, item.url), element('p', item.date), studioButton('Kaynak notu oluştur', () => {
        writeMemory(null, '', item.title + '\n' + item.date, 'Kaynak');
        memoForm.querySelector('input[type=url]').value = item.url;
      }));
      return record;
    });
    if (status.checked) cards.unshift(element('p', 'Son otomatik kontrol · ' + studioDate(status.checked)));
    if (status.error) cards.unshift(element('p', status.error, 'studio-error'));
    results.replaceChildren(...cards);
  };
  enabled.addEventListener('change', () => studioAction(enabled, async () => {
    renderFeed(await api('/api/kaynak-izle', {enabled:enabled.checked}));
  }));
  section.addEventListener('toggle', () => {
    if (section.open) studioAction(enabled, async () => renderFeed(await api('/api/kaynak-tara')));
  });
  const note = element('p', 'TCMB, Fed ve diğer kayıtlı resmî piyasa akışları Finans ve Analiz ajan rutinleriyle otomatik izlenir.', 'studio-message');
  const label = element('label');
  label.append(enabled, element('span', 'Atölye açıkken makro piyasa akışlarını otomatik kontrol et'));
  const controls = [note, label];
  if (typeof showStudioRoutines === 'function') {
    controls.push(studioButton('Tüm piyasa ve rutin kaynaklarını yönet', () => showStudioRoutines()));
  }
  section.append(...controls, results);
  return section;
}

const publicationStudios = {
  YouTube:'https://studio.youtube.com/', Instagram:'https://www.instagram.com/',
  TikTok:'https://www.tiktok.com/tiktokstudio/', X:'https://x.com/compose/post'
};
const publicationModes = {test:'Deneme', manual:'Elle yayın', live:'X · Onaylı yayın',
  youtube_private:'YouTube · Özel yükleme', instagram_reel:'Instagram · Reels yayını',
  tiktok_draft:'TikTok · Gelen kutusuna taslak'};
let publicationRefresh;

function youtubeDeclaration(value = null) {
  const control = studioSelect([['','Seç'], ['no','Hayır'], ['yes','Evet']]);
  control.required = true;
  if (value !== null) control.value = value ? 'yes' : 'no';
  return control;
}

function oauthRefreshFields() {
  const panel = element('details');
  panel.append(element('summary', 'Oturumu otomatik yenile · İsteğe bağlı'));
  const fields = {
    client_id: studioControl('input', {autocomplete:'off', maxLength:500}),
    client_secret: studioControl('input', {type:'password', autocomplete:'off', maxLength:500}),
    refresh_token: studioControl('input', {type:'password', autocomplete:'off', maxLength:2000})
  };
  panel.append(studioField('OAuth istemci kimliği veya anahtarı', fields.client_id),
    studioField('İstemci sırrı (sağlayıcı istiyorsa)', fields.client_secret),
    studioField('OAuth yenileme belirteci', fields.refresh_token));
  return {panel,
    values:() => Object.fromEntries(Object.entries(fields).map(([key, field]) => [key, field.value])),
    clear:() => Object.values(fields).forEach(field => { field.value = ''; })
  };
}

function youtubeTestControls(status, works, reload) {
  const block = element('details');
  block.append(element('summary', 'YouTube · Özel test yüklemesi'));
  const token = studioControl('input', {type:'password', autocomplete:'off', maxLength:2000, required:true});
  const renewal = oauthRefreshFields();
  const remember = studioControl('input', {type:'checkbox', checked:true});
  renewal.panel.append(studioField('YouTube bağlantısını bu cihazda kalıcı olarak şifreli hatırla (sen koparana kadar bağlı kalır)', remember));
  const connect = studioForm('YouTube kanalını doğrula', async () => {
    await api('/api/youtube-oturum', {token:token.value, ...renewal.values(), remember:remember.checked});
    token.value = '';
    renewal.clear();
    await reload();
    notify('YouTube kanalı doğrulandı.');
  });
  connect.form.append(studioField('YouTube OAuth erişim belirteci', token), renewal.panel, connect.action);
  block.append(connect.form);
  const account = status.youtube;
  if (!account) return block;
  block.open = true;
  block.append(element('p', 'Kanal · ' + [account.title, account.handle].filter(Boolean).join(' · ')),
    studioButton('YouTube bağlantısını kaldır', async () => {
      await api('/api/youtube-oturum', {token:''});
      await reload();
    }));

  const work = studioSelect([['','Eser seç'], ...works.map(item => [item.id, item.title])]);
  work.required = true;
  const asset = studioSelect([['','MP4 dosyası seç']]);
  asset.required = true;
  const title = studioControl('input', {required:true, maxLength:100});
  const children = youtubeDeclaration();
  const synthetic = youtubeDeclaration();
  const confirmed = studioControl('input', {type:'checkbox', required:true});
  const result = element('div', '', 'studio-message');
  result.setAttribute('aria-live', 'polite');
  const upload = studioForm('YouTube’a özel yükle', async () => {
    const fields = [work, asset, title, children, synthetic, confirmed];
    const data = {account:account.id, work:work.value, asset:asset.value, title:title.value,
      for_children:children.value === 'yes', synthetic:synthetic.value === 'yes', confirmed:confirmed.checked};
    for (const field of fields) field.disabled = true;
    result.textContent = 'Video YouTube’a yükleniyor…';
    try {
      const uploaded = await api('/api/youtube-ozel-test', data);
      result.replaceChildren(element('p', 'Özel video yüklendi.'), studioLink('YouTube Studio’da aç', uploaded.url));
    } catch (error) {
      result.textContent = error.message;
      throw error;
    } finally {
      confirmed.checked = false;
      for (const field of fields) field.disabled = false;
    }
  });
  work.addEventListener('change', () => studioAction(work, async () => {
    confirmed.checked = false;
    asset.replaceChildren(new Option('MP4 dosyası seç', ''));
    const workId = work.value;
    if (!workId) return;
    const {assets} = await api(queryPath('/api/eser', {work:workId}));
    if (work.value !== workId) return;
    for (const item of assets.filter(file => !file.url && /\.mp4$/i.test(file.name))) {
      asset.add(new Option(item.name, item.id));
    }
  }));
  upload.form.addEventListener('input', event => {
    if (event.target !== confirmed) confirmed.checked = false;
  });
  upload.form.append(studioField('Eser', work), studioField('Eserdeki MP4 dosyası', asset),
    studioField('YouTube video başlığı', title), studioField('Çocuklara özel mi?', children),
    studioField('Beyan gerektiren değiştirilmiş veya yapay içerik var mı?', synthetic),
    studioField('Seçilen videoyu bu kanala özel görünürlükte yüklemeyi onaylıyorum.', confirmed),
    upload.action, result);
  block.append(upload.form);
  return block;
}

const socialModes = {instagram_reel:'Instagram', tiktok_draft:'TikTok'};

function socialConnection(mode, account, reload) {
  const platform = socialModes[mode];
  const section = element('details');
  section.append(element('summary', platform + ' · Hesap bağlantısı'));
  if (account) section.append(element('p', 'Bağlı hesap · ' + account.label));
  const token = studioControl('input', {type:'password', autocomplete:'off', maxLength:2000, required:true});
  const page = studioControl('input', {inputMode:'numeric', pattern:'[0-9]{1,32}', maxLength:32, required:true});
  const renewal = mode === 'tiktok_draft' ? oauthRefreshFields() : null;
  const remember = studioControl('input', {type:'checkbox', checked:true});
  const connect = studioForm(platform + ' hesabını doğrula', async () => {
    const result = await api('/api/sosyal-oturum', {
      mode, token:token.value, page:page.value, ...renewal?.values(), remember:remember.checked
    });
    token.value = '';
    renewal?.clear();
    await reload();
    notify(platform + ' hesabı doğrulandı · ' + result.account.label);
  });
  if (mode === 'instagram_reel') connect.form.append(studioField('Bağlı Facebook Sayfasının kimliği', page));
  connect.form.append(studioField(mode === 'instagram_reel' ? 'Meta Sayfa erişim belirteci' :
    'TikTok OAuth erişim belirteci', token));
  if (renewal) connect.form.append(renewal.panel);
  connect.form.append(studioField(platform + ' bağlantısını bu cihazda kalıcı olarak şifreli hatırla (sen koparana kadar bağlı kalır)', remember));
  connect.form.append(connect.action);
  section.append(connect.form);
  if (account) section.append(studioButton('Bağlantıyı kaldır', async () => {
    await api('/api/sosyal-oturum', {mode, token:''});
    await reload();
  }));
  return section;
}

function publicationCheckLabel(item) {
  if (item.status !== 'Platform işliyor' || !item.next_check) return '';
  const label = item.check_failures ? 'Yeniden sorgu ' + item.check_failures + '/3' : 'Sonraki durum sorgusu';
  return label + ' · ' + studioDate(item.next_check);
}

async function showPublication(draft = {}, selectedId = '', connections = false) {
  const publicationPath = selectedId ? queryPath('/api/yayin', {id:selectedId}) : '/api/yayin';
  const status = await api(publicationPath);
  const workData = isPhone ? {works:[]} : await api('/api/eserler');
  const panel = studioSection(isPhone ? 'Yayın onayları' : connections ? 'Bağlantılar' : 'Yayın takvimi');
  const list = element('div', '', 'studio-list');
  const targetTimeZone = Intl.DateTimeFormat().resolvedOptions().timeZone;
  panel.append(element('p', 'Saat dilimi · ' + targetTimeZone, 'studio-message'));
  if (!isPhone) panel.append(element('p', 'Zamanlanmış işlemler için Atölye çalışıyor olmalı.', 'studio-message'));
  if (selectedId) {
    panel.append(studioButton('Tüm yayınlara dön', () => showPublication()),
      studioButton('Yönetime dön', showManagement));
  }
  if (!isPhone && !selectedId) {
    const settings = element('details');
    settings.append(element('summary', 'Model ve platform bağlantıları'));
    settings.open = connections || Boolean(status.x || status.youtube || Object.keys(status.social || {}).length);
    const key = studioControl('input', {type:'password', autocomplete:'off', maxLength:250, placeholder:'AIza…'});
    const rememberGemini = studioControl('input', {type:'checkbox', checked:true});
    const freeTierGemini = studioControl('input', {type:'checkbox', checked:true});
    const gemini = studioForm('Gemini anahtarını kaydet ve etkinleştir', async () => {
      const result = await api('/api/gemini-oturum', {
        key:key.value, remember:rememberGemini.checked, free_tier:freeTierGemini.checked
      });
      key.value = '';
      await showPublication(draft, '', connections);
      if (chatWorkspace.has('meczup')) showMeczupChat('', true, false).catch(() => {});
      notify(result.catalog_error || (result.remembered ? 'Gemini anahtarı şifreli kasaya kaydedildi ve etkinleştirildi.' : 'Gemini oturumu güncellendi.'), Boolean(result.catalog_error));
    });
    gemini.form.append(
      studioField('Gemini API anahtarı (ücretsiz proje — taramalar ve günlük işler)', key),
      studioField('Bu cihazda şifreli hatırla (Android Keystore / Yerel Kasa — uygulama kapanınca silinmez)', rememberGemini),
      studioField('Ücretsiz kota %99 güvenlik frenini etkinleştir (manuel USD bütçesi gerektirmez)', freeTierGemini),
      gemini.action
    );
    // İkinci yuva: faturalı (krediyle ödenen) proje anahtarı. Kitap metni ve Pro yalnız bununla gider.
    const paidKey = studioControl('input', {type:'password', autocomplete:'off', maxLength:250, placeholder:'AIza…'});
    const paidForm = studioForm('Ücretli anahtarı kaydet', async () => {
      await api('/api/gemini-oturum', {slot:'paid', key:paidKey.value, remember:true});
      paidKey.value = '';
      await showPublication(draft, '', connections);
      notify('Ücretli Gemini anahtarı şifreli kasaya kaydedildi. Kitap metni ve Pro artık bu anahtarla gider.');
    });
    paidForm.form.append(
      element('p', workData.gemini_paid ? 'Ücretli anahtar bağlı.' :
        'Ücretli anahtar yok: kitap metni taşıyan eserlerde metin modele gönderilmez (ücretsiz katman içeriği eğitimde kullanabilir).', 'sub'),
      studioField('Ücretli (faturalı Google projesi) Gemini anahtarı — kitap metni ve Pro için', paidKey),
      paidForm.action
    );
    if (workData.gemini_paid) {
      paidForm.form.append(studioButton('Ücretli anahtarı kaldır', async () => {
        await api('/api/gemini-oturum', {slot:'paid', key:'', remember:false});
        await showPublication(draft, '', connections);
        notify('Ücretli Gemini anahtarı kaldırıldı.');
      }));
    }
    if (workData.gemini) {
      gemini.form.append(studioButton('Kayıtlı Gemini anahtarını kaldır', async () => {
        await api('/api/gemini-oturum', {key:'', remember:false});
        await showPublication(draft, '', connections);
        notify('Gemini anahtarı cihaz kasasından ve oturumdan kaldırıldı.');
      }));
    }
    const userToken = studioControl('input', {type:'password', autocomplete:'off', maxLength:2000});
    const xRenewal = oauthRefreshFields();
    const rememberX = studioControl('input', {type:'checkbox', checked:true});
    const x = studioForm('X hesabını doğrula', async () => {
      await api('/api/x-oturum', {token:userToken.value, ...xRenewal.values(), remember:rememberX.checked});
      userToken.value = '';
      xRenewal.clear();
      await showPublication(draft, '', connections);
    });
    x.form.append(studioField('X OAuth kullanıcı erişim belirteci', userToken), xRenewal.panel,
      studioField('X bağlantısını bu cihazda kalıcı olarak şifreli hatırla', rememberX), x.action);
    if (status.x) x.form.append(studioButton('X bağlantısını kaldır', async () => {
      await api('/api/x-oturum', {token:''});
      await showPublication(draft, '', connections);
    }));
    settings.append(element('p', 'Şifreli hatırlamayı seçtiğin Gemini ve platform anahtarları Android Keystore / yerel AES-256-GCM kasada saklanır; ZIP yedeklerine asla dahil edilmez.'),
      element('p', (workData.gemini ? 'Gemini · Aktif' : 'Gemini · Anahtar bekliyor') + (workData.gemini_paid ? ' (+ ücretli anahtar)' : '') + ' · ' + (status.x ? 'X · ' + status.x.label : 'X · Bağlı hesap yok')),
      gemini.form, paidForm.form, x.form, youtubeTestControls(status, workData.works, () => showPublication(draft, '', connections)),
      ...Object.keys(socialModes).map(mode => socialConnection(mode, status.social?.[mode], () => showPublication(draft, '', connections))));
    if (typeof renderMultiSocialSection === 'function') {
      settings.append(renderMultiSocialSection(() => showPublication(draft, '', connections)));
    }
    if (typeof renderS30Section === 'function') settings.append(renderS30Section());  // S30

    if (connections) {
      panel.append(settings);
      return;
    }
    const editor = element('details');
    editor.open = Boolean(draft.title);
    editor.append(element('summary', draft.id ? 'Yayın taslağını düzelt' : 'Yeni yayın taslağı'));
    const platform = studioSelect(status.platforms.map(value => [value, value]));
    const mode = studioSelect(Object.entries(publicationModes));
    const account = studioControl('input', {required:true, maxLength:100, placeholder:'Kanal veya hesap adı'});
    const title = studioControl('input', {required:true, maxLength:110, value:draft.title || ''});
    const text = studioControl('textarea', {required:true, maxLength:4000, rows:4, value:draft.body || ''});
    const work = studioSelect([['','Eser seçilmedi'], ...workData.works.map(item => [item.id, item.title])]);
    const asset = studioSelect([['','Dosya seçilmedi']]);
    const due = studioControl('input', {type:'datetime-local', required:true});
    const cadence = studioSelect([['0','Tek sefer'], ['1','Her gün'], ['7','Her hafta']]);
    const children = youtubeDeclaration(draft.for_children ?? null);
    const synthetic = youtubeDeclaration(draft.synthetic ?? null);
    const youtubeFields = element('div');
    youtubeFields.append(element('p', 'Kanal bağlantısının yükleme saatinde etkin olması gerekir.', 'studio-message'),
      studioField('Çocuklara yönelik mi?', children),
      studioField('Beyan gerektiren değiştirilmiş veya yapay içerik var mı?', synthetic));
    if (draft.platform) platform.value = draft.platform;
    if (draft.mode) mode.value = draft.mode;
    if (draft.work) work.value = draft.work;
    if (draft.due) {
      const value = new Date(draft.due);
      value.setMinutes(value.getMinutes() - value.getTimezoneOffset());
      due.value = value.toISOString().slice(0, 16);
    }
    account.value = draft.account || '';
    let availableAssets = [];
    let enteredAccount = draft.mode === 'live' || draft.mode === 'youtube_private' || socialModes[draft.mode] ? '' : account.value;
    const socialHint = element('p', '', 'studio-message');
    const renderAssets = selected => {
      const mp4 = ['youtube_private','tiktok_draft'].includes(mode.value);
      asset.replaceChildren(new Option('Dosya seçilmedi', ''));
      for (const item of availableAssets) {
        const xFile = /\.(?:jpe?g|png|mp4)$/i.test(item.name);
        if (mode.value === 'instagram_reel' ? Boolean(item.url) :
            !item.url && (!mp4 || /\.mp4$/i.test(item.name)) && (mode.value !== 'live' || xFile)) {
          asset.add(new Option(item.name, item.id));
        }
      }
      if ([...asset.options].some(option => option.value === selected)) asset.value = selected;
    };
    const toggleLive = () => {
      const liveOption = mode.querySelector('[value=live]');
      const youtubeOption = mode.querySelector('[value=youtube_private]');
      liveOption.disabled = platform.value !== 'X' || !status.x;
      youtubeOption.disabled = platform.value !== 'YouTube';
      for (const [value, name] of Object.entries(socialModes)) {
        mode.querySelector('[value=' + value + ']').disabled = platform.value !== name;
      }
      if (mode.selectedOptions[0].disabled) mode.value = 'manual';
      const live = mode.value === 'live';
      const privateUpload = mode.value === 'youtube_private';
      const social = socialModes[mode.value];
      account.disabled = live || privateUpload || Boolean(social);
      asset.required = work.required = privateUpload || Boolean(social);
      text.maxLength = live ? 280 : mode.value === 'instagram_reel' ? 2200 : 4000;
      socialHint.hidden = !social && !live;
      socialHint.textContent = live ?
        'İstersen esere eklediğin bir JPG, PNG veya MP4 dosyasını seç. Dosya onay kartında görünür.' :
        mode.value === 'instagram_reel' ?
        'Meta’nın erişebildiği doğrudan HTTPS video bağlantısını Eserler’e ekle. Onaylanan Reels hesabında yayımlanır.' :
        'Eserde kayıtlı MP4 TikTok gelen kutusuna gider. Metni TikTok’ta ekleyebilir ve paylaşımı orada tamamlayabilirsin.';
      title.maxLength = privateUpload ? 100 : 110;
      cadence.disabled = Boolean(draft.company_job) || privateUpload || Boolean(social);
      if (cadence.disabled) cadence.value = '0';
      youtubeFields.hidden = !privateUpload;
      children.disabled = synthetic.disabled = !privateUpload;
      account.value = live ? status.x.label : privateUpload ?
        (status.youtube?.handle || status.youtube?.title || 'YouTube bağlantısı gerekli') :
        social ? (status.social?.[mode.value]?.label || social + ' bağlantısı gerekli') : enteredAccount;
      renderAssets(draft.company_job ? draft.asset : asset.value);
    };
    const selectAssets = async (selected = '') => {
      const workId = work.value;
      availableAssets = [];
      renderAssets('');
      const result = workId ? await api(queryPath('/api/eser', {work:workId})) : {assets:[]};
      if (work.value !== workId) return;
      availableAssets = result.assets;
      renderAssets(selected);
    };
    account.addEventListener('input', () => { enteredAccount = account.value; });
    work.addEventListener('change', () => studioAction(work, () => selectAssets()));
    platform.addEventListener('change', toggleLive);
    mode.addEventListener('change', toggleLive);
    toggleLive();
    if (draft.copy_source) {
      platform.disabled = mode.disabled = account.disabled = true;
      cadence.disabled = true;
      editor.append(element('p', 'Önceki kayıt · ' + draft.account + ' · Yeni yayın saatini seç.'));
    }
    await selectAssets(draft.asset);
    if (draft.company_job) {
      asset.disabled = work.disabled = true;
      editor.append(element('p', 'Onaylı teslim · Sürüm ' + draft.company_version +
        '. Yayın hesabı, metni ve saati ayrıca onaylanır.'));
      if(draft.source_lineage)editor.append(sourceClipSummary(draft.source_lineage.source_clip));
    }
    let pendingDraft;
    const edit = studioForm('Onaya gönder', async () => {
      const privateUpload = mode.value === 'youtube_private';
      if (privateUpload && !status.youtube) throw new Error('Önce YouTube kanalını doğrula.');
      const social = socialModes[mode.value];
      if (social && !status.social?.[mode.value]) throw new Error('Önce ' + social + ' hesabını doğrula.');
      const targetAccount = mode.value === 'live' ? status.x.id : privateUpload ? status.youtube.id :
        social ? status.social[mode.value].id : account.value;
      if (draft.copy_source && (targetAccount !== draft.account || mode.value !== draft.mode)) {
        throw new Error('Yeni taslak için önce kayıttaki hesabı yeniden bağla.');
      }
      const payload = {
        id:draft.id || '', copy_source:draft.copy_source || '', company_job:draft.company_job || '', company_version:draft.company_version ?? null,
        platform:platform.value, mode:mode.value, title:title.value,
        account:targetAccount,
        body:text.value, for_children:children.value === 'yes', synthetic:synthetic.value === 'yes',
        work:work.value, asset:asset.value, due:new Date(due.value).toISOString(), cadence:Number(cadence.value)
      };
      const fingerprint = JSON.stringify(payload);
      if (pendingDraft?.fingerprint !== fingerprint) pendingDraft = {fingerprint,id:newRequestId()};
      const saved = await api('/api/yayin', {...payload,request_id:pendingDraft.id});
      if (draft.copy_source) {
        await showPublication({}, saved.id);
        if (saved.reused) notify('Bu kayıt için mevcut yayın taslağı açıldı.');
      } else {
        await showPublication();
        notify('Yayın taslağı kaydedildi; ayrı yayın onayı bekliyor.');
      }
    });
    edit.form.append(studioField('Platform', platform), studioField('Yayın biçimi', mode), studioField('Hesap', account),
      studioField('Yayın başlığı', title), studioField('Gönderi metni', text), studioField('Eser', work),
      studioField('Dosya veya video bağlantısı', asset), studioField('Yayın tarihi ve saati', due), youtubeFields, socialHint);
    if (!draft.id && !draft.company_job && !draft.copy_source) edit.form.append(studioField('Tekrar', cadence),
      element('p', 'Rutin her tarih için ayrı taslak açar. {tarih} Türkiye tarihini, {eser} seçili eserin adını ekler.', 'studio-message'));
    edit.form.append(edit.action);
    editor.append(edit.form);
    panel.append(editor, settings);
  }
  panel.append(element('h3', 'Gönderiler'), list);
  if (!isPhone && !connections && typeof renderLivingAutomationSection === 'function') {
    panel.append(renderLivingAutomationSection(() => showPublication(draft, selected, connections)));
  }

  const renderList = data => {
    const entries = isPhone ? data.entries.filter(item => ['Onay bekliyor','Bağlantı bekliyor'].includes(item.status)) : data.entries;
    const openHistories = new Set([...list.querySelectorAll('details[data-publication-history][open]')]
      .map(history => history.dataset.publicationHistory));
    const openReconciliations = new Set([...list.querySelectorAll('details[data-publication-reconcile][open]')]
      .map(form => form.dataset.publicationReconcile));
    const cards = entries.map(item => {
      const card = element('article', '', 'studio-record');
      const privateUpload = item.mode === 'youtube_private';
      const connected = privateUpload ? data.youtube : item.mode === 'live' ? data.x : data.social?.[item.mode];
      const account = connected?.id === item.account ? (connected.label || connected.handle || connected.title) : item.account;
      card.append(element('strong', item.title),
        element('p', item.platform + ' · ' + account + ' · ' + publicationModes[item.mode]),
        element('p', studioDate(item.due) + ' · ' + item.status), element('p', item.body));
      const nextCheck = publicationCheckLabel(item);
      if (nextCheck) card.append(element('p', nextCheck));
      if (!isPhone && item.copied_from) card.append(
        studioButton('Önceki yayın kaydını aç', () => showPublication({}, item.copied_from)));
      if (item.asset_name) card.append(element('p', 'Dosya veya video bağlantısı · ' + item.asset_name));
      if(item.company_version)card.append(element('p','Kaynak kurgu teslimi · v'+item.company_version));
      if(item.source_lineage)card.append(sourceClipSummary(item.source_lineage.source_clip));
      if (item.asset_url) card.append(studioLink('Onaylanacak video bağlantısını aç', item.asset_url));
      if (privateUpload) card.append(element('p', 'Görünürlük · Özel · Çocuklara yönelik: ' + (item.for_children ? 'Evet' : 'Hayır')
        + ' · Değiştirilmiş/yapay içerik beyanı: ' + (item.synthetic ? 'Evet' : 'Hayır')));
      if (item.result) card.append(item.result.startsWith('https://') ?
        studioLink(privateUpload ? 'YouTube Studio’da aç' : 'Gönderiyi aç', item.result) : element('p', item.result));
      if (item.history.length || item.remote_id || item.reconciliation_note) {
        const history = companyDetails('İşlem geçmişi');
        history.dataset.publicationHistory = item.id;
        history.open = openHistories.has(item.id);
        if (item.remote_id) history.append(element('p', 'Platform işlem kimliği · ' + item.remote_id));
        if (item.reconciliation_note && item.reconciliation_note !== item.result) {
          history.append(element('p', 'Teyit notu · ' + item.reconciliation_note));
        }
        for (const event of item.history) {
          const status = event.previous_status ? event.previous_status + ' → ' + event.status : event.status;
          history.append(element('p', studioDate(event.created) + ' · ' + status));
        }
        card.append(history);
      }
      const actions = element('div', '', 'studio-row');
      const act = async (action, url = '', confirmed = false) => {
        await api('/api/yayin-karar', {id:item.id, action, url, confirmed});
        if (isPhone) refresh();
        renderList(await api(publicationPath));
      };
      if (item.status === 'Onay bekliyor') {
        const authorize = studioControl('input', {type:'checkbox'});
        const approve = studioButton(privateUpload ? 'Zamanlanan özel yüklemeyi onayla' :
          item.mode === 'instagram_reel' ? 'Reels’in Instagram’da yayımlanmasını onayla' :
          item.mode === 'tiktok_draft' ? 'Videonun TikTok gelen kutusuna gönderilmesini onayla' :
          item.mode === 'live' ? 'Bu gönderinin otomatik yayınını onayla' : 'Bu taslağı onayla',
          () => act('approve', '', authorize.checked));
        approve.disabled = true;
        authorize.addEventListener('change', () => { approve.disabled = !authorize.checked; });
        const label = element('label');
        label.append(authorize, document.createTextNode('Hesabı, içeriği ve saati kontrol ettim.'));
        actions.append(label, approve);
        if (!isPhone) actions.append(studioButton('Düzenle', () => showPublication(item)));
      }
      if (item.status === 'Bağlantı bekliyor') {
        if (connected?.id === item.account) {
          const consent = studioControl('input', {type:'checkbox'});
          const resume = studioButton('İşlemi yeniden sıraya al', () => act('resume', '', consent.checked));
          resume.disabled = true;
          consent.addEventListener('change', () => { resume.disabled = !consent.checked; });
          actions.append(studioField('Bu hesapla işleme şimdi devam etmeyi onaylıyorum.', consent), resume);
        } else actions.append(element('p', 'Onaylanan hesabı ana cihazda yeniden bağla.'));
      }
      if (['Onay bekliyor','Planlandı','Elle yayın bekliyor','Bağlantı bekliyor','Yeniden sırada'].includes(item.status) ||
          (item.mode === 'instagram_reel' && item.status === 'Platform işliyor')) actions.append(studioButton('İptal et', () => act('cancel')));
      if (!isPhone && ['Teslim durumu belirsiz', 'YouTube yüklemesi doğrulanmadı'].includes(item.status)) {
        const reconcile = companyDetails('Platform kontrolünü kaydet');
        reconcile.dataset.publicationReconcile = item.id;
        reconcile.open = selectedId === item.id || openReconciliations.has(item.id);
        const link = studioControl('input', {type:'url', required:item.mode !== 'tiktok_draft'});
        const note = studioControl('textarea', {required:true, maxLength:700, rows:2});
        const outcome = studioSelect([['', 'Kontrol sonucunu seç'], ['found', 'Gönderiyi buldum'],
          ['not_found', 'Gönderiyi bulamadım']]);
        outcome.required = true;
        const confirmed = studioControl('input', {type:'checkbox', required:true});
        outcome.addEventListener('change', () => {
          link.disabled = outcome.value === 'not_found';
          link.required = !link.disabled && item.mode !== 'tiktok_draft';
          confirmed.checked = false;
        });
        const verify = studioForm('Kontrolü kaydet', async () => {
          await api('/api/yayin-karar', {id:item.id, action:'reconcile', outcome:outcome.value,
            url:link.disabled ? '' : link.value, note:note.value, confirmed:confirmed.checked});
          renderList(await api(publicationPath));
        });
        reconcile.append(element('p', 'Gönderiyi veya gelen kutusunu platformda kontrol et.'));
        verify.form.append(studioField('Kontrol sonucu', outcome), studioField('Platform bağlantısı', link),
          studioField('Kontrol notu', note), studioField('Doğru hesabı kontrol ettim.', confirmed), verify.action);
        reconcile.append(verify.form);
        actions.append(reconcile);
      }
      if (!isPhone && ['Platformda bulunamadı', 'Yayın saati geçti', 'Onay süresi doldu'].includes(item.status)) {
        actions.append(studioButton('Yeni taslağa kopyala', () => showPublication({
          copy_source:item.id, platform:item.platform, mode:item.mode, account:item.account,
          title:item.title, body:item.body, work:item.work, asset:item.asset,
          company_job:item.company_job, company_version:item.company_version,
          for_children:item.for_children, synthetic:item.synthetic
        })));
      }
      if (!isPhone && item.status === 'Elle yayın bekliyor') {
        actions.append(studioLink(item.platform + ' ekranını aç', publicationStudios[item.platform]));
        const link = studioControl('input', {type:'url', required:true});
        const record = studioForm('Yayın bağlantısını kaydet', () => act('record', link.value));
        record.form.append(studioField('Yayımlanan gönderi bağlantısı', link), record.action);
        actions.append(record.form);
      }
      card.append(actions);
      return card;
    });
    if (!isPhone) for (const rule of data.rules) {
      const card = element('article', '', 'studio-record');
      card.append(element('strong', rule.title + ' · Rutin'),
        element('p', rule.platform + ' · Sonraki taslak ' + studioDate(rule.next_due)),
        studioButton('Yeni taslak üretimini durdur', async () => {
          await api('/api/yayin-karar', {id:rule.id, action:'stop'});
          renderList(await api(publicationPath));
        }));
      cards.push(card);
    }
    list.replaceChildren(...(cards.length ? cards : [element('p', isPhone ? 'Bekleyen yayın onayı yok.' : 'Henüz yayın taslağı yok.')]));
  };
  renderList(status);
  clearInterval(publicationRefresh);
  publicationRefresh = setInterval(async () => {
    if (!panel.isConnected || panel.hidden || (!isPhone && !deskDialog.open)) {
      clearInterval(publicationRefresh);
      return;
    }
    if (list.contains(document.activeElement) || list.querySelector('input:checked, details[data-publication-reconcile][open]')) return;
    try { renderList(await api(publicationPath)); } catch {}
  }, 10000);
}

async function showOpportunities() {
  const [{items}, library] = await Promise.all([api('/api/firsatlar'), api('/api/eserler')]);
  const panel = studioSection('Fırsat takibi');
  const title = studioControl('input', {required:true, maxLength:160});
  const url = studioControl('input', {type:'url', required:true, maxLength:2000});
  const due = studioControl('input', {type:'date'});
  const checked = studioControl('input', {type:'date', required:true,
    value:new Intl.DateTimeFormat('sv-SE', {timeZone:'Europe/Istanbul'}).format(new Date())});
  const note = studioControl('textarea', {maxLength:1600, rows:3});
  const sourceDate = studioControl('input', {type:'date', required:true});
  const work = studioSelect([['', 'Görev açarken seç'], ...library.works.map(item => [item.id,item.title])]);
  const room = studioSelect(Object.keys(library.rooms).map(id => [id,roomNames[id] || id]));
  room.value = 'marketing';
  const reason = studioControl('textarea', {required:true, maxLength:700, rows:2});
  const proposed = studioControl('textarea', {required:true, maxLength:700, rows:2});
  const scope = studioControl('textarea', {required:true, maxLength:500, rows:2});
  const priority = studioSelect([['','Öncelik belirtilmedi'],['acil','Acil'],['incelemeye_deger','İncelemeye değer'],['bekle','Bekle']]);
  const aiPolicy = studioControl('input', {maxLength:300, placeholder:'Örn. AI kullanımı yasak / özgün katkı şartı'});
  const fee = studioControl('input', {maxLength:120, placeholder:'Örn. Ücretsiz / 500 TL'});
  const pubReq = studioControl('input', {maxLength:240, placeholder:'Örn. Daha önce yayımlanmamış eser'});
  const rightsStatus = studioControl('input', {maxLength:240, placeholder:'Örn. Şartnameden teyit edilecek'});
  const unknowns = studioControl('textarea', {maxLength:400, rows:2, placeholder:'Teyit gereken bilinmeyen koşullar'});
  const save = studioForm('Fırsatı kaydet', async () => {
    await api('/api/firsatlar', {action:'save', title:title.value, url:url.value,
      due:due.value, checked:checked.value, note:note.value, source_date:sourceDate.value,
      work:work.value, room:room.value, reason:reason.value, proposed:proposed.value, signal_scope:scope.value,
      priority:priority.value, ai_policy:aiPolicy.value, fee:fee.value,
      publication_requirement:pubReq.value, rights_review_status:rightsStatus.value, eligibility_unknowns:unknowns.value});
    await showOpportunities();
  });
  const radarExtra = companyDetails('Yarışma / çağrı koşulları (öncelik, AI, ücret, telif — isteğe bağlı)');
  radarExtra.append(
    studioField('Öncelik', priority), studioField('AI kullanım koşulu', aiPolicy),
    studioField('Katılım ücreti', fee), studioField('Yayımlanmışlık koşulu', pubReq),
    studioField('Telif / kullanım maddesi durumu', rightsStatus), studioField('Teyit gereken bilinmeyenler', unknowns)
  );
  save.form.append(studioField('Başlık', title), studioField('Kaynak adresi', url), studioField('Son başvuru', due),
    studioField('Kaynak / olay tarihi', sourceDate), studioField('İlgili eser', work), studioField('Sorumlu oda', room),
    studioField('Meczup’a uygunluk gerekçesi', reason), studioField('Önerilen iş', proposed),
    studioField('Sinyalin kapsamı ve erişim sınırı', scope),
    studioField('Kaynağı kontrol ettiğin tarih', checked), studioField('Başvuru koşulları ve not', note), radarExtra, save.action);
  const create = companyDetails('Fırsat ekle veya güncelle');
  create.append(save.form);
  panel.append(create);
  if (!items.length) panel.append(element('p', 'Kayıtlı fırsat yok.'));
  const priorityLabels = {acil:'Acil', incelemeye_deger:'İncelemeye değer', bekle:'Bekle'};
  for (const entry of items) {
    const card = element('article', '', 'studio-record');
    const head = element('div');
    head.append(studioLink(entry.title, entry.url));
    if (entry.priority && priorityLabels[entry.priority]) {
      head.append(element('span', priorityLabels[entry.priority], 'priority-badge is-' + entry.priority));
    }
    card.append(head,
      element('p', [entry.due && 'Son başvuru ' + entry.due, 'Kontrol ' + entry.checked,
        entry.archived && 'Arşivde'].filter(Boolean).join(' · ')), element('p', entry.note),
      element('p', 'Kaynak tarihi · ' + (entry.source_date || 'Belirtilmedi')),
      element('p', 'Sorumlu oda · ' + (roomNames[entry.room] || entry.room || 'Belirtilmedi')),
      element('p', 'Uygunluk · ' + (entry.reason || 'Belirtilmedi')),
      element('p', 'Öneri · ' + (entry.proposed || 'Belirtilmedi')),
      element('p', 'Sinyal kapsamı · ' + (entry.signal_scope || 'Belirtilmedi')));
    const extraBits = [
      entry.ai_policy && 'AI: ' + entry.ai_policy,
      entry.fee && 'Ücret: ' + entry.fee,
      entry.publication_requirement && 'Yayın şartı: ' + entry.publication_requirement,
      entry.rights_review_status && 'Telif: ' + entry.rights_review_status,
      entry.eligibility_unknowns && 'Teyit: ' + entry.eligibility_unknowns
    ].filter(Boolean);
    if (extraBits.length) card.append(element('p', extraBits.join(' · ')));
    const edit = studioButton('Kartı düzenle', () => {
      title.value = entry.title; url.value = entry.url; due.value = entry.due; checked.value = entry.checked;
      note.value = entry.note; sourceDate.value = entry.source_date; work.value = entry.work;
      room.value = entry.room || 'marketing'; reason.value = entry.reason; proposed.value = entry.proposed;
      scope.value = entry.signal_scope; priority.value = entry.priority || ''; aiPolicy.value = entry.ai_policy || '';
      fee.value = entry.fee || ''; pubReq.value = entry.publication_requirement || '';
      rightsStatus.value = entry.rights_review_status || ''; unknowns.value = entry.eligibility_unknowns || '';
      create.open = true; title.focus();
    });
    card.append(edit);
    if (!entry.archived) card.append(studioButton('Görev aç', async () => {
      card.append(await opportunityTaskControls(entry, library));
    }));
    for (const link of entry.tasks || []) card.append(studioButton('Mevcut kampanya görevini aç', () => openOpportunityJob(link, library)));
    card.append(studioButton(entry.archived ? 'Arşivden çıkar' : 'Arşivle', async () => {
      await api('/api/firsatlar', {action:entry.archived ? 'restore' : 'archive', id:entry.id});
      await showOpportunities();
    }));
    panel.append(card);
  }
}

async function openOpportunityJob(link, library) {
  const work = library.works.find(item => item.id === link.work);
  if (!work) throw new Error('Görevin eseri bulunamadı.');
  const {assets} = await api(queryPath('/api/eser', {work:work.id}));
  return showCompany(work, assets, link.job);
}

async function opportunityTaskControls(entry, library) {
  const section = companyDetails('Fırsattan kampanya görevi');
  section.open = true;
  const work = studioSelect(library.works.filter(item => !entry.work || item.id === entry.work).map(item => [item.id,item.title]));
  const audio = studioSelect([]), learning = studioSelect([]);
  let choices = [];
  const load = async () => {
    choices = [];
    audio.replaceChildren(); learning.replaceChildren();
    if (!work.value) return;
    const context = await api(queryPath('/api/firsat-kampanya', {work:work.value}));
    choices = context.audio;
    audio.add(new Option('Onaylı ses teslimini seç', ''));
    choices.forEach((item,index) => audio.add(new Option(item.name + ' · v' + item.version, String(index))));
    learning.add(new Option('Önceki çıkarım kullanma', ''));
    context.learnings.forEach(item => learning.add(new Option(item.title + ' · ' + item.content.lesson, item.id)));
  };
  work.addEventListener('change', () => studioAction(work, load));
  await load();
  audio.required = true;
  const start = studioControl('input', {required:true, inputMode:'decimal', value:'0', maxLength:12});
  const end = studioControl('input', {required:true, inputMode:'decimal', maxLength:12});
  const create = studioForm('Kampanya görevini aç', async () => {
    const selected = audio.value === '' ? null : choices[Number(audio.value)];
    if (!selected) throw new Error('Onaylı ses teslim sürümünü seç.');
    const result = await api('/api/firsat-gorev', {opportunity:entry.id, work:work.value,
      audio_job:selected.job, audio_version:selected.version, start:start.value, end:end.value, learning:learning.value});
    notify(result.existing ? 'Bu fırsatın mevcut görevi açılıyor.' : 'Kampanya ve ekip görevleri kaydedildi.');
    await openOpportunityJob({...result, work:work.value}, library);
  });
  create.form.append(studioField('Kampanyanın eseri', work), studioField('Onaylı ses teslim sürümü', audio),
    studioField('Başlangıç (saniye)', start), studioField('Bitiş (saniye)', end),
    studioField('Önceki kampanya çıkarımı', learning), create.action);
  section.append(element('p', 'Analiz → Pazarlama → Kurgu → Sosyal Medya. Kitle araştırması ve görsel fikir hazırlığı bağımsız açılır. Harcama veya yayın başlamaz.'), create.form);
  return section;
}

async function showGoogleReports() {
  const {works} = await api('/api/eserler');
  const panel = studioSection('Google raporları');
  const service = studioSelect([['search','Search Console'], ['ads','Google Ads'],
    ['adsense','AdSense'], ['gmail','Gmail gelen kutusu']]);
  const target = studioControl('input', {maxLength:600});
  const token = studioControl('input', {type:'password', autocomplete:'off', required:true, maxLength:2000});
  const developer = studioControl('input', {type:'password', autocomplete:'off', maxLength:100});
  const manager = studioControl('input', {maxLength:14});
  const targetField = studioField('Mülk, hesap veya arama', target);
  const developerField = studioField('Geliştirici belirteci', developer);
  const managerField = studioField('Yönetici müşteri kimliği (isteğe bağlı)', manager);
  const output = element('div');
  const descriptions = {search:'Mülk adresi, örn. sc-domain:ornek.com',
    ads:'Google Ads müşteri kimliği', adsense:'AdSense yayıncı kimliği, pub-…',
    gmail:'Gelen kutusu araması, örn. newer_than:7d'};
  const update = () => {
    output.replaceChildren();
    target.value = token.value = developer.value = manager.value = '';
    targetField.firstElementChild.textContent = descriptions[service.value];
    target.setAttribute('aria-label', descriptions[service.value]);
    target.required = service.value !== 'gmail';
    developerField.hidden = managerField.hidden = service.value !== 'ads';
    developer.required = service.value === 'ads';
  };
  service.addEventListener('change', update);
  update();
  const form = studioForm('Veriyi getir', async () => {
    const selected = service.value;
    const payload = {service:selected, target:target.value, token:token.value,
      developer_token:developer.value, manager:manager.value};
    token.value = developer.value = '';
    const report = await api('/api/google-rapor', payload);
    if (!output.isConnected || selected !== service.value) return;
    output.replaceChildren(element('p', report.period));
    if (!report.rows.length) output.append(element('p', 'Bu sorgu için kayıt dönmedi.'));
    const room = selected === 'gmail' ? 'mail' : 'marketing';
    const available = works.filter(work => work.rooms.includes(room));
    const workSelect = studioSelect(available.map(work => [work.id, work.title]));
    if (available.length && report.rows.length) output.append(studioField('Eser', workSelect));
    for (const row of report.rows) {
      const record = element('article', '', 'studio-record');
      const detail = row.map((value,index) => report.headers[index] + ' · ' + value).join('\n');
      for (const line of detail.split('\n')) record.append(element('p', line));
      if (available.length) record.append(studioButton(selected === 'gmail' ? 'Yanıt taslağı hazırla' : 'Pazarlamada değerlendir',
        () => showConversation(room, selected === 'gmail' ? 'Gelen Kutusu Sorumlusu' :
          selected === 'adsense' ? 'AdSense ve Gelir Uzmanı' : selected === 'search' ? 'SEO ve GEO Uzmanı' :
          'Reklam ve Bütçe Uzmanı', workSelect.value, null,
          (selected === 'gmail' ? 'Bu ileti önizlemesinden yanıt taslağı hazırla. ' : 'Bu rapor satırını değerlendir. ') +
          '\n' + report.period + '\n' + detail)));
      output.append(record);
    }
  });
  form.form.append(studioField('Google hizmeti', service), targetField,
    studioField('Google OAuth erişim belirteci', token), developerField, managerField, form.action);
  panel.append(form.form, output);
}

async function openTodayItem(item) {
  // M15: sohbet sorusu ve plan bekleyen iş sohbette doğar; dokununca sohbet açılır (karar satırdaki düğmelerde).
  if ((item.kind === 'chat_offer' || item.kind === 'plan_wait') && typeof showMeczupChat === 'function') return showMeczupChat('', true);
  if (item.kind === 'publication') return showPublication({}, item.id);
  if (item.kind === 'character_post' && typeof openTodayCharacterPost === 'function') return openTodayCharacterPost(item.id);
  if (item.kind === 'comment' && typeof openTodayComment === 'function') return openTodayComment(item.id);
  if (item.kind === 'specialist_suggestion' && typeof openTodaySpecialistSuggestion === 'function') return openTodaySpecialistSuggestion(item.id);
  if (item.kind === 'research_pitch' && typeof openTodayResearchPitch === 'function') return openTodayResearchPitch(item.id);
  if (item.kind === 'skill_growth' && typeof openTodaySkillGrowth === 'function') return openTodaySkillGrowth(item.id);
  if (item.kind === 'trust_suggestion' && typeof openTodayTrustSuggestion === 'function') return openTodayTrustSuggestion(item.id);
  if (item.kind === 'hierarchy' && typeof showPersonalStudio === 'function') return showPersonalStudio(item.work || '');
  if (item.kind === 'agent') {
    const task = await api(queryPath('/api/ajan-gorevi', {id:item.id}));
    const panel = studioSection('Ajan görevi');
    const card = taskCard(task, null, 0, async () => {
      await refreshToday(true);
      byId('desk-dialog').close();
    });
    card.open = true;
    panel.append(card);
    return;
  }
  const [{works}, {assets}] = await Promise.all([
    api('/api/eserler'), api(queryPath('/api/eser', {work:item.work}))
  ]);
  const project = works.find(work => work.id === item.work);
  if (!project) throw new Error('Eser bulunamadı.');
  if (item.kind === 'production') return showProduction(project, {}, item.id);
  await showCompany(project, assets, item.id);
}

const todayLanes = [
  ['approval', 'Onay bekliyor', 'Bekleyen onay yok.'],
  ['blocked', 'İşlem gerekiyor', 'Takılan iş yok.'],
  ['next', 'Sıradaki ekip işleri', 'Açık ekip görevi yok.'],
  ['running', 'Kuyrukta ve yürüyen', 'Yürüyen veya planlanmış iş yok.']
];
let todayRequest = 0;
let todaySnapshot = '';
let todayExpanded = new Set();
const todayOpenLanes = new Set(['approval']);

// S12 (e): Bugün boşken dört "0" yerine Meczup'un günlük özeti; doluyken özet üstte, yalnız dolu bölümler.
function todayBrief(brief, quiet) {
  const box = element('section', '', 'today-brief');
  box.setAttribute('aria-label', 'Meczup’un günlük özeti');
  box.append(element('p', (brief?.greeting || 'Merhaba.') + ' Meczup’un özeti:', 'today-brief-title'));
  const list = element('ul');
  for (const line of brief?.lines || []) list.append(element('li', line));
  // S27: kapanan model kendiliğinden yenisine geçti; tek dokunuşla geri alınır.
  for (const notice of brief?.model_notices || []) {
    const item = element('li', notice.text + ' ');
    if (notice.kind === 'price_offer') {  // D14(c): resmî fiyat — kaydetmek sahibin kararı
      item.append(studioButton('Kaydet', async () => { await api('/api/model-bildirim', {id: notice.id, action: 'accept'}); item.remove(); }),
        studioButton('Hayır', async () => { await api('/api/model-bildirim', {id: notice.id, action: 'seen'}); item.remove(); }));
      list.append(item);
      continue;
    }
    const action = notice.kind === 'migrated' || notice.undo ? 'undo' : 'seen';
    item.append(studioButton(action === 'undo' ? 'Geri al' : 'Tamam', async () => {
      await api('/api/model-bildirim', {id: notice.id, action});
      item.remove();
    }));
    if (notice.kind === 'character') {  // M2c: karakter önerisi — Ekle / Hayır
      item.replaceChildren(notice.text + ' ',
        studioButton('Ekle', async () => { await api('/api/model-bildirim', {id: notice.id, action: 'add'}); item.remove(); }),
        studioButton('Hayır', async () => { await api('/api/model-bildirim', {id: notice.id, action: 'seen'}); item.remove(); }));
      list.append(item);
      continue;
    }
    // M2c: öğrenilmiş iniş satırı — Geri al yanında Tamam (inişi kabul edip satırı kapatır).
    if (notice.kind === 'learning' && notice.undo) item.append(studioButton('Tamam', async () => {
      await api('/api/model-bildirim', {id: notice.id, action: 'seen'});
      item.remove();
    }));
    list.append(item);
  }
  const flowWaiting = (brief?.flow?.requests || []).length + (brief?.flow?.unmatched || []).length
    + (brief?.flow?.sound || []).length + (brief?.flow?.offer ? 1 : 0) + (brief?.flow?.brake ? 1 : 0)
    + (brief?.suno || []).length + (brief?.music || []).length + (brief?.finance ? 1 : 0);
  if (quiet && !flowWaiting) list.append(element('li', 'Bekleyen onay, takılan ya da sıradaki iş yok.'));
  box.append(list);
  // S26: "Flow'da üret" görev kartları (istem, biçim, süre, ses) ve sahnesi sorulan klipler.
  const flowCards = typeof flowSection === 'function' ? flowSection(brief?.flow, () => refreshToday(true), {showWork:true}) : null;
  if (flowCards) box.append(flowCards);
  // 6v: Suno kartları (kredi freni/onay, Suno'da elle, soru, tamam + Geri al).
  const sunoCards = typeof sunoSection === 'function' ? sunoSection(brief?.suno, () => refreshToday(true), {showWork:true}, brief?.music) : null;
  if (sunoCards) box.append(sunoCards);
  // S10: günlük piyasa özeti (Finans → Meczup); Tamam / Geri al.
  if (brief?.finance && typeof financeCard === 'function') box.append(financeCard(brief.finance, () => refreshToday(true)));
  // S16: kabul sihirbazı (yeni sürümde Başla, yarım oturumda Sürdür).
  if (brief?.acceptance && typeof acceptanceTodayCard === 'function') box.append(acceptanceTodayCard(brief.acceptance, () => refreshToday(true)));
  if (quiet && !flowWaiting && brief?.hint) box.append(element('p', brief.hint, 'today-brief-hint'));
  return box;
}

function renderToday(data) {
  const grid = byId('today-grid');
  const groups = new Map(todayLanes.map(([key]) => [key, []]));
  for (const item of data.items) groups.get(item.lane).push(item);
  const quiet = data.items.length === 0;
  const lanes = [todayBrief(data.brief, quiet)];
  for (const [key, label, empty] of todayLanes) {
    const items = groups.get(key);
    if (!items.length) continue;
    const lane = element('details', '', 'today-lane');
    lane.open = todayOpenLanes.has(key) && items.length > 0;
    lane.addEventListener('toggle', () => {
      if (lane.open) todayOpenLanes.add(key);
      else todayOpenLanes.delete(key);
    });
    const heading = element('summary', '', 'today-lane-head');
    heading.append(element('span', label), element('span', String(items.length)));
    lane.append(heading);
    if (!items.length) lane.append(element('p', empty, 'today-empty'));
    const list = element('ul');
    for (const item of todayExpanded.has(key) ? items : items.slice(0, 5)) {
      const row = element('li');
      const control = studioButton('', () => openTodayItem(item));
      control.className = 'today-item';
      const kind = {
        team:'Ekip', agent:'Ajan', publication:'Yayın', production:'Üretim',
        hierarchy:'Meczup Paketi', character_post:'Otomatik Paylaşım',
        comment:'Yorum Yanıtı', specialist_suggestion:'Uzman Önerisi',
        research_pitch:'Bağımsız Araştırma Önerisi', skill_growth:'Beceri Gelişimi', trust_suggestion:'Güven Önerisi',
        chat_offer:'Sohbet sorusu', plan_wait:'Meczup'
      }[item.kind] || item.kind;
      const detail = item.kind === 'team' ? roomNames[item.detail] || item.detail : item.detail;
      const key = todayItemKey(item);
      if (key) row.dataset.key = key;
      const due = item.when || item.due && (item.kind === 'team'
        ? new Intl.DateTimeFormat('tr-TR', {dateStyle:'medium', timeZone:'UTC'}).format(new Date(item.due))
        : studioDate(item.due));
      control.append(element('span', [item.work_title, kind].filter(Boolean).join(' · '), 'today-context'),
        element('strong', item.title),
        element('span', [item.status, detail, due].filter(Boolean).join(' · '), 'today-meta'));
      row.append(control);
      // Duran Meczup işi: neden satırda; tek dokunuşla yeniden dene.
      if (item.kind === 'hierarchy' && item.lane === 'blocked') row.append(studioButton('Yeniden dene', async () => {
        await api('/api/hiyerarsi-islem', {action: 'stopped_retry', run: item.id});
        refreshToday(true);
      }));
      // M15: sohbetteki soru burada da cevaplanır; sohbet satırı kendiliğinden kapanır (aynı kayıt).
      if (item.kind === 'chat_offer') row.append(...todayOfferActions(item, row));
      if (item.kind === 'plan_wait') row.append(studioButton('Geri al', async () => {
        const result = await api('/api/hiyerarsi-islem', {action: 'plan_wait_cancel', id: item.id});
        if (result.message) notify(result.message);
        refreshToday(true);
      }));
      list.append(row);
    }
    if (items.length) lane.append(list);
    if (items.length > 5) lane.append(studioButton(todayExpanded.has(key) ? 'Daha az göster' : 'Tümünü göster', () => {
      if (todayExpanded.has(key)) todayExpanded.delete(key);
      else todayExpanded.add(key);
      renderToday(data);
      laneFocus(key);
    }));
    lane.dataset.todayLane = key;
    lanes.push(lane);
  }
  grid.replaceChildren(...lanes);
}

// M15: Bugün satırının bildirim anahtarı (owner_waiting.decisions ile aynı önekler).
function todayItemKey(item) {
  if (item.kind === 'hierarchy') return (item.lane === 'blocked' ? 'durdu:' : 'paket:') + item.id;
  const prefix = {chat_offer:'soru', character_post:'paylasim', comment:'yorum', publication:'yayin', trust_suggestion:'guven',
    specialist_suggestion:'uzman', research_pitch:'arastirma', skill_growth:'beceri'}[item.kind];
  return prefix ? prefix + ':' + item.id : '';
}

// M15: "İş olarak başlatayım mı?" / "Hangi eser için?" — Başlat (ya da eser seçimi) · Sohbet olarak kalsın.
function todayOfferActions(item, row, after = () => refreshToday(true)) {
  const start = async (extra = {}) => {
    let result;
    try {
      result = await api('/api/hiyerarsi-islem', {action: 'chat_launch', turn: item.id, ...extra});
    } catch (error) {
      if (!error.data?.work_choice) throw error;
      row.querySelector('.work-choice')?.remove();
      row.append(workChoiceLine(error.data.work_choice, start, 'chat-select-ask work-choice'));
      return;
    }
    if (result.message) notify(result.message);
    await after();
  };
  const stay = studioButton('Sohbet olarak kalsın', async () => {
    await api('/api/hiyerarsi-islem', {action: 'chat_dismiss', turn: item.id});
    await after();
  });
  if (item.choice) return [workChoiceLine(item.choice, start, 'chat-select-ask work-choice'), stay];
  return [studioButton('Başlat', () => start({work: item.work || ''})), stay];
}

// M15: Android bildirimine dokununca (TabletActivity) Bugün açılır, ilgili bölüm genişler, satıra gidilir.
window.atolyeOpen = async function atolyeOpen(target, key = '') {
  if (target !== 'onay') return;
  if (isPhone) { if (typeof setPhoneTab === 'function') setPhoneTab('approvals'); return; }
  if (typeof deskDialog !== 'undefined' && deskDialog?.open) deskDialog.close();
  const laneKey = String(key).startsWith('durdu:') ? 'blocked' : 'approval';
  todayOpenLanes.add(laneKey);
  todayExpanded.add(laneKey);
  const toggle = byId('open-today');
  if (toggle && toggle.getAttribute('aria-expanded') !== 'true') toggle.click();
  await refreshToday(true);
  const row = key && [...byId('today-grid').querySelectorAll('li[data-key]')].find(node => node.dataset.key === key);
  if (!row) return;
  const lane = row.closest('details');
  if (lane) lane.open = true;
  row.classList.add('is-target');
  row.scrollIntoView({block: 'center'});
  row.querySelector('button')?.focus({preventScroll: true});
};

function laneFocus(key) {
  byId('today-grid').querySelector('[data-today-lane="' + key + '"] > button')?.focus({preventScroll:true});
}

async function refreshToday(force = false) {
  if (!token || !byId('open-today').matches('[aria-expanded=true]') || (!force && (document.hidden || byId('desk-dialog').open))) return;
  const request = ++todayRequest;
  const work = byId('today-work');
  const selected = work.value;
  const status = byId('today-status');
  try {
    const data = await api(queryPath('/api/bugun', {work:selected}));
    if (request !== todayRequest || !byId('open-today').matches('[aria-expanded=true]')) return;
    status.textContent = '';
    const choices = JSON.stringify(data.works);
    if (choices !== work.dataset.choices) {
      work.replaceChildren(new Option('Tüm eserler', ''), ...data.works.map(item => new Option(item.title, item.id)));
      work.value = selected;
      work.dataset.choices = choices;
      if (work.selectedIndex < 0) {
        work.value = '';
        return refreshToday(true);
      }
    }
    const snapshot = JSON.stringify(data.items);
    if (force || (snapshot !== todaySnapshot && !byId('today-grid').contains(document.activeElement))) {
      todaySnapshot = snapshot;
      renderToday(data);
    }
  } catch (error) {
    if (request === todayRequest) status.textContent = 'İş listesi alınamadı. ' + error.message;
  }
}

if (!isPhone) {
  byId('today-date').textContent = new Intl.DateTimeFormat('tr-TR', {dateStyle:'full', timeZone:'Europe/Istanbul'}).format(new Date());
  byId('today-work').addEventListener('change', () => { todayExpanded.clear(); refreshToday(true); });
  byId('desk-dialog').addEventListener('close', () => refreshToday(true));
  setInterval(refreshToday, 5000);
  byId('open-connections').addEventListener('click', () => studioAction(byId('open-connections'), () => showPublication({}, '', true)));
  byId('open-google-reports').addEventListener('click', () => studioAction(byId('open-google-reports'), showGoogleReports));
  byId('open-management').addEventListener('click', () => studioAction(byId('open-management'), showManagement));
  byId('open-works').addEventListener('click', () => studioAction(byId('open-works'), showWorks));
  byId('open-publication').addEventListener('click', () => studioAction(byId('open-publication'), () => showPublication()));
  byId('room-chat').addEventListener('click', () => studioAction(byId('room-chat'), () => showConversation(selectedRoom)));
  byId('room-analysis').addEventListener('click', () => studioAction(byId('room-analysis'), () => showWorkAnalysis()));
  byId('room-ledger').addEventListener('click', () => studioAction(byId('room-ledger'), () => showWorkLedger()));
  byId('agent-chat').addEventListener('click', () => studioAction(byId('agent-chat'), () => showConversation(selectedRoom, chosenAgent)));
} else if (byId('phone-publication')) {
  byId('phone-publication').addEventListener('click', () => studioAction(byId('phone-publication'), () => showPublication()));
}

function downloadBlob(blob, name) {
  const link = element('a');
  link.download = name;
  link.href = URL.createObjectURL(blob);
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}

async function downloadWorkAsset(id, name) {
  if (window.AtolyeFiles) {
    window.AtolyeFiles.postMessage(JSON.stringify({asset:id, name}));
    return;
  }
  const response = await fetch(queryPath('/api/eser-indir', {id}), {headers:{Authorization:'Bearer ' + token}});
  if (!response.ok) throw new Error('Eser dosyası indirilemedi.');
  downloadBlob(await response.blob(), name);
}

async function connectMcpPreset(preset, onDone) {
  // S26-Suno (6v): tek dokunuşla bağlan — keşif, istemci kaydı ve izin sayfası; dönüş kendiliğinden tamamlanır.
  const started = await api('/api/mcp-araclari', {action:'connect', preset});
  if (started.no_auth) { notify(started.notice); if (onDone) await onDone(); return; }
  window.open(started.authorize_url, '_blank', 'noopener');
  notify(started.notice);
  const until = Date.now() + 180000;
  const tick = async () => {
    const data = await api('/api/mcp-araclari').catch(() => null);
    const row = (data?.items || []).find(s => s.id === started.server && s.credential_in_memory);
    if (row) { notify((row.name || 'MCP') + ' bağlandı · ' + row.tools.length + ' araç.'); if (onDone) await onDone(row); return; }
    if (Date.now() < until) setTimeout(tick, 3000);
  };
  setTimeout(tick, 3000);
}

function sunoConnectionLine(host, refresh) {
  api('/api/mcp-araclari').then(data => {
    const row = (data.items || []).find(s => s.preset === 'suno_official');
    host.replaceChildren();
    if (row && row.credential_in_memory) {
      host.append(element('p', 'Suno bağlı · ' + row.tools.length + ' araç' + (row.skipped?.length ? ' (' + row.skipped.length + ' araç şeması desteklenmiyor)' : '')),
        studioButton('Bağlantıyı kaldır', async () => { await api('/api/mcp-araclari', {action:'forget', server:row.id}); await refresh(); }));
    } else {
      host.append(studioButton(row ? 'Suno’yu yeniden bağla' : 'Suno’yu bağla', () => connectMcpPreset('suno_official', refresh)));
    }
  }).catch(() => {});
}

function musicDraftControls(work) {
  // S27 (4 Aralık 2026 kararı): müzik Suno'da üretilir; Atölye müzik modeli çağırmaz.
  // Gerekirse karşılaştırma için sahip elle üretip esere ekler. Eski Lyria kayıtları aşağıda görünmeye devam eder.
  const section = element('details');
  section.append(element('summary', 'Müzik taslağı (Suno)'));
  const prompt = studioControl('textarea', {required:true, maxLength:3500, rows:4,
    placeholder:'Tür, tempo, enstrümanlar, bölüm yapısı ve duygu'});
  const exportPrompt = studioButton('Suno briefini indir', () => {
    if (!prompt.value.trim()) throw new Error('Önce üretim briefini yaz.');
    if (window.AtolyeFiles) {
      window.AtolyeFiles.postMessage(JSON.stringify({text:prompt.value, name:'suno-briefi.txt'}));
      return;
    }
    downloadBlob(new Blob([prompt.value], {type:'text/plain;charset=utf-8'}), 'suno-briefi.txt');
  });
  const connection = element('div', '', 'suno-connection');
  if (typeof sunoPanel === 'function') sunoPanel(work, connection).catch(() => sunoConnectionLine(connection, () => sunoPanel(work, connection)));
  else sunoConnectionLine(connection, () => sunoConnectionLine(connection));
  section.append(connection, studioField('Üretim briefi', prompt), exportPrompt,
    element('p', 'Müzik Suno’da üretilir; çıkan dosyayı esere eklemen yeterli.'));
  return section;
}

function musicRequestCard(request, refresh) {
  const card = element('article', '', 'studio-record');
  card.append(element('strong', request.name + ' · ' + request.state), element('p', request.model));
  if (request.error) card.append(element('p', request.error));
  if (request.state === 'Belirsiz') card.append(element('p',
    'Yeni üretimden önce sağlayıcıdaki kullanımı kontrol et. Durum sorgulama ve yerel kurtarma yeni üretim başlatmaz.'));
  if (request.asset) card.append(studioButton('Müzik çıktısını indir', () => downloadWorkAsset(request.asset, request.name)));
  card.append(studioButton('Üretim durumunu kontrol et', async () => {
    await api(queryPath('/api/muzik-istek', {id:request.id}));
    await refresh();
  }));
  if (request.recoverable && (request.error || !request.asset)) card.append(studioButton('Yerel müzik kaydını kurtar', async () => {
    await api('/api/muzik-kurtar', {id:request.id});
    await refresh();
  }));
  return card;
}

function companyDetails(label) {
  const details = element('details');
  details.append(element('summary', label));
  return details;
}

function companyTarget(work, requiredAgent = false) {
  const room = studioSelect(work.rooms.map(id => [id, roomNames[id] || id]));
  const agent = studioSelect([]);
  const update = () => {
    agent.replaceChildren();
    if (!requiredAgent) agent.add(new Option('Tüm oda', ''));
    for (const name of work.companyRooms[room.value]) agent.add(new Option(name, name));
  };
  room.addEventListener('change', update);
  update();
  return {room, agent};
}

function sourceAudioDelivery(job) {
  const current=job?.versions?.[0];
  return job?.room==='Müzisyen' && current?.asset && /\.(wav|mp3|m4a|aac|ogg|flac)$/i.test(current.asset_name || '');
}

function sourceClipFields(job) {
  const current=job.versions[0],panel=element('div','','studio-record');
  const start=studioControl('input',{type:'number',min:0,step:0.001,value:0,required:true});
  const end=studioControl('input',{type:'number',min:0.001,step:0.001,required:true});
  panel.append(element('p','Kurguya sabit ses girdisi · '+current.asset_name+' · v'+current.version),
    studioField('Kaynak ses giriş (saniye)',start),studioField('Kaynak ses çıkış (saniye)',end));
  return {panel,start,end,read:()=>({job:job.id,version:current.version,asset:current.asset,digest:current.digest,
    start_ms:Math.round(Number(start.value)*1000),end_ms:Math.round(Number(end.value)*1000)})};
}

function sourceClipSummary(clip) {
  return element('p','Sabit ses girdisi · '+clip.name+' · v'+clip.version+' · '+(clip.start_ms/1000)+'–'+(clip.end_ms/1000)+' saniye · SHA-256 '+clip.digest);
}

function companyJobForm(work, submit, isHandoff, parent = null) {
  const {room, agent} = companyTarget(work);
  const title = studioControl('input', {maxLength:120, required:true});
  const brief = studioControl('textarea', {maxLength:3000, required:true, rows:3});
  const due = studioControl('input', {type:'date'});
  const criteria = studioControl('textarea', {maxLength:1200, rows:2});
  const route = studioSelect([['meczup','Meczup dağıtsın'],['room','Odaya ver'],['agent','Ajana ver']]);
  route.value = isHandoff ? 'room' : 'meczup';
  const updateRoute = () => { room.disabled = route.value === 'meczup'; agent.disabled = route.value !== 'agent';
    agent.required = route.value === 'agent'; };
  route.addEventListener('change', updateRoute); updateRoute();
  let pending;
  const clip = sourceAudioDelivery(parent) ? sourceClipFields(parent) : null;
  const updateClip = () => { if(!clip)return;clip.panel.hidden=room.value!=='Kurgu' && route.value!=='meczup';
    clip.start.required=clip.end.required=!clip.panel.hidden; };
  if(clip){room.value='Kurgu';room.dispatchEvent(new Event('change'));agent.value='Video Kurgucusu';
    room.addEventListener('change',updateClip);route.addEventListener('change',updateClip);updateClip();}
  const editor = studioForm(isHandoff ? 'Onaylı sürümü devret' : 'Görevi aç', () => {
    const data = {route:route.value, room:room.value, agent:route.value === 'agent' ? agent.value : '',
      title:title.value, brief:brief.value, due:due.value, review_criteria:criteria.value,
      ...(clip && !clip.panel.hidden ? {source_clip:clip.read()} : {})};
    const fingerprint = JSON.stringify(data);
    if (pending?.fingerprint !== fingerprint) pending = {fingerprint, id:newRequestId()};
    return submit({...data, request_id:pending.id});
  });
  editor.form.append(studioField('Görev verme yolu', route), studioField('Oda', room), studioField('Ajan', agent), studioField('Görev başlığı', title),
    studioField('Talimat', brief), studioField('Hedef tarih', due),
    studioField('Denetim ölçütleri (doldurulursa denetim zorunlu)', criteria), editor.action);
  if(clip)editor.form.insertBefore(clip.panel,editor.action);
  return editor.form;
}

const workflowTemplates = [
  {name:'Ses ve Yankı · Kısa video', steps:[
    ['Müzisyen', 'Müzisyen', 'Ses seçkisi', 'Onaylı kayıttan kısa video için kullanılacak bölümü, zaman kodunu ve vokal kararlarını teslim et.', 'Kaynak sürümü ve zaman kodu belli.'],
    ['Kurgu', 'Video Kurgucusu', 'Kısa video kurgusu', 'Devralınan sesi kullan. Görsel üretim gerekiyorsa önce araç ve bütçe teklifi hazırla. Dikey MP4 ve altyazıyı teslim et.', 'Ses anlaşılır. Görsel, altyazı ve ses eşzamanlı.'],
    ['social', '', 'Yayın hazırlığı', 'Teslimi önizle. Başlık, açıklama, mecra ve hedef saat öner. Yayın için onaya sun.', 'Onaylı dosya sürümü ve hedef mecra belli.']
  ]},
  {name:'İz ve Gölge · Sanatçı dosyası', steps:[
    ['Tasarı', 'Araştırmacı', 'Kaynak dosyası', 'Sanatçı ve eseri için doğrulanabilir kaynaklar, tarih ve kaynak kesitlerini derle.', 'İddiaların kaynak ve erişim tarihi kayıtlı.'],
    ['Redaktör', 'Editör', 'Anlatım metni', 'Devralınan kaynaklarla anlatım metnini hazırla. Olgu, alıntı ve yorumu ayır.', 'Alıntılar kaynak kesitleriyle eşleşiyor.'],
    ['Kurgu', 'Video Kurgucusu', 'Görsel anlatım', 'Onaylı metin üzerinden sahne planı, ses bölümleri ve altyazı hazırla.', 'Metin sürümü ve sahne-ses eşleşmesi belli.']
  ]},
  {name:'Meczup Kitabı · Şiir, Redaksiyon ve Baskı Provası', steps:[
    ['Redaktör', 'Editör', 'Bölüm ve yapı incelemesi', 'Asıl nüshayı (son hal) değiştirmeden çalışma kopyasında şiir sırasını, anlatı akışını ve bölüm geçişlerini değerlendir.', 'Asıl nüsha korundu; yapısal öneriler ayrı notta.'],
    ['Redaktör', 'Redaktör', 'Dil ve imla kontrolü', 'Türkçe harf, dize kırımı, italik ve noktalama tutarlılığını yazarın ses ritmini bozmadan incele.', 'Yazım düzeltmeleri ile şiirsel tercihler ayrıldı.'],
    ['Redaktör', 'Mizanpajcı', 'A5 baskı provası', 'Onaylı metin sürümünden okunabilir DOCX/A5 baskı provası ve iç kenar boşluğu kontrolünü hazırla.', 'Satır kırımları ve Türkçe karakterler doğrulandı.'],
    ['Redaktör', 'Kitap Yayıncısı', 'Künye ve teslim listesi', 'Son prova, kapak, künye ve dağıtım hazırlığını tek kontrol listesinde topla.', 'Onaylı sürüm özeti ve teslim kalemleri tam.']
  ]},
  {name:'Ses ve Yankı · Tam Bölüm (Güfte → 2.5D Klip → Çok Dilli Yayın)', steps:[
    ['Redaktör', 'Şair', 'Güfte ve ritim kilidi', 'Eserin son onaylı güftesini, dize ritmini ve çeviri için özel terim listesini sabitle.', 'Onaylı güfte sürümü ve terim sözlüğü kayıtlı.'],
    ['Müzisyen', 'Müzisyen', 'Vokal ve ses master hazırlığı', 'Sıcak, doğal, orta bölge vokal tercihiyle düzenleme notlarını ve onaylı WAV master dosyasını bağla.', 'Onaylı WAV özeti ve süre doğrulandı.'],
    ['Kurgu', 'Video Kurgucusu', '2.5D boyalı sahne ve altyazı', 'Mevcut boyalı kareler veya Flow klipleriyle 2 kare ön onaylı 2.5D kurguyu ve çok dilli SRT dosyalarını hazırla.', '2 kare onayı, -14 LUFS ses dengesi ve 6 soruluk jüri tamam.'],
    ['social', 'Sosyal Medya Yayıncısı', 'Çok dilli yayın ve ölçüm', 'Mühürlü paketten YouTube (özel/publishAt + SRT + kapak), kısa kesit ve 1/3/7 gün ölçüm planını onaya sun.', 'Paket kimliği, dil izleri ve yayın kapsamı teyitli.']
  ]}
];

function workflowProgress(plan, openJob) {
  const section = companyDetails(plan.title);
  section.open = true;
  const list = element('ol', '', 'workflow-stages');
  for (const stage of plan.stages) {
    const row = element('li');
    row.append(element('strong', stage.title), element('span', [
      roomNames[stage.room], stage.agent, stage.state, stage.version && 'Teslim v' + stage.version
    ].filter(Boolean).join(' · ')));
    if (stage.id) row.append(studioButton('Adımı aç', () => openJob(stage.id)));
    list.append(row);
  }
  section.append(list);
  return section;
}

function workflowForm(work, refresh) {
  const section = companyDetails('Yeni görev zinciri');
  if (!work.rooms.length) return section;
  const title = studioControl('input', {required:true, maxLength:120});
  const stages = element('div');
  const readers = new Map();
  const create = studioForm('Zinciri başlat', async () => {
    await api('/api/ekip-akisi', {work:work.id, title:title.value, stages:[...readers.values()].map(read => read())});
    await refresh();
  });
  const add = studioButton('Adım ekle', () => appendStage());
  function appendStage(template = []) {
    if (readers.size >= 8) return;
    const item = element('fieldset', '', 'studio-record');
    const {room, agent} = companyTarget(work);
    const [roomKey, agentName, stageTitle, instruction, checks] = template;
    if (roomKey) {
      room.value = roomKey;
      room.dispatchEvent(new Event('change'));
      agent.value = agentName;
    }
    const name = studioControl('input', {required:true, maxLength:120});
    const brief = studioControl('textarea', {required:true, maxLength:1200, rows:2});
    const due = studioControl('input', {type:'date'});
    const criteria = studioControl('textarea', {maxLength:500, rows:2});
    name.value = stageTitle || '';
    brief.value = instruction || '';
    criteria.value = checks || '';
    const remove = studioButton('Adımı kaldır', () => {
      if (readers.size <= 2) return;
      readers.delete(item);
      item.remove();
    });
    item.append(studioField('Oda', room), studioField('Ajan', agent),
      studioField('Görev başlığı', name), studioField('Talimat', brief), studioField('Hedef tarih', due),
      studioField('Denetim ölçütleri', criteria), remove);
    readers.set(item, () => ({room:room.value, agent:agent.value, title:name.value,
      brief:brief.value, due:due.value, review_criteria:criteria.value}));
    stages.append(item);
  }
  appendStage();
  appendStage();
  const supported = workflowTemplates.filter(template => template.steps.every(([room]) => work.rooms.includes(room)));
  if (supported.length) {
    const preset = studioSelect([['', 'Şablon seç'], ...supported.map((item, index) => [String(index), item.name])]);
    const apply = studioButton('Şablonu yükle', () => {
      if (preset.value === '') return;
      if ((title.value.trim() || [...readers.values()].some(read => read().title || read().brief)) &&
          !window.confirm('Yazdığın adımlar bu şablonla değiştirilsin mi?')) return;
      const template = supported[Number(preset.value)];
      title.value = template.name;
      stages.replaceChildren();
      readers.clear();
      for (const step of template.steps) appendStage(step);
    });
    create.form.append(studioField('İş akışı şablonu', preset), apply);
  }
  create.form.append(studioField('Zincir adı', title), stages, add, create.action);
  section.append(create.form);
  return section;
}

function operationCost(operation) {
  if (!operation.paid) return 'Ücretsiz';
  if (operation.estimate === null) return 'Maliyet bilinmiyor · ücret veya kredi gerekebilir';
  return 'Tahmini maliyet · ' + (operation.estimate / 1000).toLocaleString('tr-TR') + ' ' + operation.currency;
}

function operationForm(job, refresh) {
  const section = companyDetails('İşlem ekle');
  const name = studioControl('input', {required:true, maxLength:120});
  const mode = studioSelect([['manual', 'Dış araç · elle çalıştır ve sonucu kaydet'], ['demo', 'Yerel deneme · sağlayıcıya bağlanmaz']]);
  // D14(e): bağlı MCP aracı varsa "Atölye kendisi çalıştırır" biçimi; elle yazılan araç adı bağlı bir araca uyarsa ipucu.
  const mcpBox = element('div');
  const mcpServer = studioSelect([]);
  const mcpTool = studioSelect([]);
  const mcpArgs = studioControl('textarea', {maxLength:6000, rows:3, value:'{}'});
  const mcpHint = element('p', '', 'muted');
  mcpHint.hidden = true;
  let mcpItems = [];
  mcpBox.append(studioField('Bağlı MCP sunucusu', mcpServer), studioField('MCP aracı', mcpTool), studioField('Araç alanları (JSON)', mcpArgs));
  const fillTools = () => {
    const server = mcpItems.find(item => item.id === mcpServer.value);
    mcpTool.replaceChildren(...(server?.tools || []).map(t => { const o = element('option', t.name); o.value = t.name; return o; }));
  };
  mcpServer.addEventListener('change', fillTools);
  api('/api/mcp-araclari').then(data => {
    mcpItems = (data.items || []).filter(item => (item.tools || []).length);
    if (!mcpItems.length) return;
    const option = element('option', 'Bağlı MCP aracı · Atölye çalıştırır, sonucu kendisi kaydeder');
    option.value = 'mcp';
    mode.prepend(option);
    mcpServer.replaceChildren(...mcpItems.map(item => { const o = element('option', item.name); o.value = item.id; return o; }));
    fillTools();
    update();
  }).catch(() => {});
  const tool = studioControl('input', {required:true, maxLength:120});
  const fee = studioSelect([['paid', 'Ücretli veya maliyet bilinmiyor'], ['free', 'Ücretsiz olduğunu doğruladım']]);
  const estimate = studioControl('input', {type:'number', min:0, step:0.001});
  const currency = studioControl('input', {required:true, maxLength:40, value:'kredi'});
  const demoName = studioControl('input', {maxLength:100, value:'deneme.txt'});
  const content = studioControl('textarea', {maxLength:6000, rows:3, value:'Yerel deneme verisi. Gerçek üretim çıktısı değildir.'});
  const manual = element('div');
  const price = element('div');
  price.append(studioField('Tahmini maliyet (bilinmiyorsa boş bırak)', estimate), studioField('Para veya kredi birimi', currency));
  manual.append(studioField('Araç ve model', tool), studioField('Ücret durumu', fee), price);
  const demo = element('div');
  demo.append(studioField('Deneme çıktı dosyası adı', demoName), studioField('Deneme dosyasının içeriği', content));
  const update = () => {
    mcpBox.hidden = mode.value !== 'mcp';
    const words = tool.value.toLocaleLowerCase('tr').split(/\s+/).filter(w => w.length >= 3);
    const match = mode.value === 'manual' && words.length
      && mcpItems.find(item => words.some(w => (item.name + ' ' + (item.tools || []).map(t => t.name).join(' ')).toLocaleLowerCase('tr').includes(w)));
    mcpHint.hidden = !match;
    if (match) mcpHint.textContent = match.name + ' bağlı: “Bağlı MCP aracı” biçimini seçersen Atölye kendisi çalıştırıp sonucu kaydeder.';
    manual.hidden = mode.value !== 'manual';
    demo.hidden = mode.value !== 'demo';
    price.hidden = fee.value !== 'paid';
    tool.required = mode.value === 'manual';
    currency.required = mode.value === 'manual' && fee.value === 'paid';
    demoName.required = content.required = mode.value === 'demo';
  };
  mode.addEventListener('change', update);
  fee.addEventListener('change', update);
  tool.addEventListener('input', update);
  update();
  const editor = studioForm('İşlemi kaydet', async () => {
    let args = {};
    if (mode.value === 'mcp') {
      try { args = JSON.parse(mcpArgs.value || '{}'); } catch { throw new Error('Araç alanları geçerli JSON olmalı.'); }
    }
    await api('/api/ekip-islem', {job:job.id, name:name.value, mode:mode.value,
      tool:tool.value, paid:['manual', 'mcp'].includes(mode.value) && fee.value === 'paid', estimate:estimate.value,
      currency:currency.value, demo_name:demoName.value, demo_content:content.value,
      ...(mode.value === 'mcp' ? {server:mcpServer.value, mcp_tool:mcpTool.value, arguments:args} : {})});
    await refresh();
  });
  editor.form.append(element('p', 'İşlemler sırayla ilerler. Hata sonrası yalnız başarısız işlem yeniden denenir.'),
    studioField('İşlem adı (ör. Kurgu veya Altyazı)', name), studioField('Çalışma biçimi', mode), mcpBox, mcpHint, manual, demo, editor.action);
  section.append(editor.form);
  return section;
}

function operationCard(operation, assets, refresh) {
  const card = element('article', '', 'studio-record');
  card.append(element('strong', operation.name + ' · ' + operation.state),
    element('p', operation.tool + ' · ' + operationCost(operation)));
  if (operation.error) {
    card.append(element('p', 'Hata nedeni · ' + operation.error));
    const last = operation.last_success;
    card.append(element('p', last ? 'Son başarılı çıktı · ' + last.name + ' · ' + last.output : 'Henüz başarılı çıktı yok.'));
    if (last?.asset) card.append(studioButton(last.asset_name || 'Son başarılı dosyayı indir',
      () => downloadWorkAsset(last.asset, last.asset_name || 'cikti')));
  }
  if (operation.output) card.append(element('p', operation.output));
  if (operation.asset) card.append(studioButton(operation.asset_name || 'İşlem çıktısını indir',
    () => downloadWorkAsset(operation.asset, operation.asset_name || 'cikti')));
  if (operation.can_run) {
    const controls = element('div');
    const run = studioButton(operation.state === 'Hata' ? 'Yeniden dene' : 'İşlemi başlat', async () => {
      const request = {id:operation.id, attempt:operation.attempt};
      if (!operation.paid) {
        await api('/api/ekip-islem-calistir', request);
        await refresh();
        return;
      }
      const preview = await api('/api/ekip-islem-onizle', request);
      const approval = element('div');
      approval.append(element('p', preview.name + ' · ' + preview.tool), element('p', operationCost(preview)));
      if (preview.mode === 'manual') approval.append(element('p', 'Onaydan sonra dış aracı elle çalıştırıp sonucu kaydet. Atölye sağlayıcıya otomatik istek göndermez.'));
      const consent = studioControl('input', {type:'checkbox'});
      approval.append(studioField(preview.estimate === null
        ? 'Maliyetin bilinmediğini gördüm; yalnız bu denemeyi onaylıyorum.'
        : 'Aracı ve tahmini maliyeti gördüm; yalnız bu denemeyi onaylıyorum.', consent));
      approval.append(studioButton('Bu denemeyi onayla ve başlat', async () => {
        if (!consent.checked) throw new Error('Bu deneme için onay kutusunu işaretle.');
        await api('/api/ekip-islem-calistir', {...request, approval:preview.approval, confirmed:true});
        await refresh();
      }), studioButton('Vazgeç', () => { controls.replaceChildren(run); }));
      controls.replaceChildren(approval);
    });
    controls.append(run);
    card.append(controls);
  }
  if (operation.state === 'Sonuç bekleniyor') {
    card.append(element('p', 'Dış aracı elle çalıştır. Tamamlandığında dosyayı esere ekleyip aşağıdan seç; hata aldıysan nedenini kaydet.'));
    const output = studioControl('textarea', {required:true, maxLength:3000, rows:2});
    const asset = studioSelect([['', 'Yalnız metin çıktısı'], ...assets.filter(item => !item.url).map(item => [item.id, item.name])]);
    const done = studioForm('İşlem çıktısını kaydet', async () => {
      await api('/api/ekip-islem-sonuc', {id:operation.id, attempt:operation.attempt,
        action:'complete', output:output.value, asset:asset.value});
      await refresh();
    });
    done.form.append(studioField('Çıktı notu', output), studioField('Çıktı dosyası', asset), done.action);
    const error = studioControl('textarea', {required:true, maxLength:2000, rows:2});
    const failed = studioForm('İşlemi hatalı olarak kaydet', async () => {
      await api('/api/ekip-islem-sonuc', {id:operation.id, attempt:operation.attempt, action:'fail', error:error.value});
      await refresh();
    });
    failed.form.append(studioField('Hata nedeni', error), failed.action);
    card.append(done.form, failed.form);
  }
  if (operation.attempts.length) {
    const history = companyDetails('İşlem denemeleri · ' + operation.attempts.length);
    for (const attempt of operation.attempts) history.append(element('p',
      attempt.attempt + '. deneme · ' + attempt.state + ' · ' + attempt.tool +
      (attempt.approved ? ' · Kullanıcı onayı ' + studioDate(attempt.approved) : '') +
      (attempt.error ? ' · ' + attempt.error : '')));
    card.append(history);
  }
  return card;
}

function companyJobCard(job, work, assets, refresh) {
  const operations = job.operations || [];
  const failed = operations.find(operation => operation.state === 'Hata');
  const card = companyDetails(job.title + ' · ' + (failed ? failed.name + ' · Hata' : job.state));
  card.open = Boolean(failed);
  card.classList.add('studio-record');
  card.append(element('p', (roomNames[job.room] || job.room) + (job.agent ? ' · ' + job.agent : '') +
    (job.due ? ' · ' + job.due : '')), element('p', job.brief));
  if (Array.isArray(job.chain) && job.chain.length) {
    const chain = companyDetails('Görev zinciri · ' + job.chain.length + ' kayıt');
    const entries = element('div', '', 'studio-list');
    job.chain.forEach(entry => entries.append(element('p',
      entry.sequence + '. ' + entry.sender + ' → ' + entry.recipient +
      (entry.note ? ' · ' + entry.note.slice(0, 160) : ''))));
    chain.append(entries);
    card.append(chain);
  }
  if(job.source_clip)card.append(sourceClipSummary(job.source_clip));
  const needsClip = job.room==='Kurgu' && !job.source_clip && job.source?.asset_name && /\.(wav|mp3|m4a|aac|ogg|flac)$/i.test(job.source.asset_name);
  if(needsClip && job.state==='Açık' && !job.versions.length){
    const clip=sourceClipFields({id:job.parent,versions:[{...job.source,version:job.parent_version}]}),bind=studioForm('Kaynak ses aralığını sabitle',async()=>{
      await api('/api/ekip-ses-araligi',{job:job.id,source_clip:clip.read()});await refresh();});
    bind.form.append(clip.panel,bind.action);card.append(bind.form);
  }
  if (job.room === 'Kurgu' && job.agent) card.append(studioButton('Ajan iş tanımı ve kurallar', () =>
    showAgentSpecialization(work, job.agent, job.id)));
  if (job.assignment) card.append(element('p', 'Görev yolu · ' +
    ({meczup:'Meczup → oda → ajan',room:'Oda → ajan',agent:'Doğrudan ajan'}[job.assignment.route] || job.assignment.route) +
    ' · ' + job.assignment.origin));
  for (const task of job.agent_tasks || []) {
    const result = companyDetails('Bağlı ajan görevi · ' + task.state);
    result.append(element('p', task.id), element('p', task.result || 'Sonuç henüz kaydedilmedi.'));
    card.append(result);
  }
  if (job.campaign) {
    const context = job.campaign, pinned = context.snapshot;
    const summary = companyDetails('Kampanya kaynağı ve sabit ses sürümü');
    summary.open = true;
    summary.append(studioLink(pinned.source.title, pinned.source.url),
      element('p', pinned.source.source_date + ' · ' + pinned.source.reason),
      element('p', work.title + ' · sorumlu oda ' + (roomNames[pinned.source.room] || pinned.source.room)),
      element('p', 'Önerilen iş · ' + pinned.source.proposed),
      element('p', 'Son tarih · ' + (pinned.source.due || 'Yok') + ' · Koşullar · ' + (pinned.source.note || 'Belirtilmedi')),
      element('p', 'Sinyal kapsamı · ' + pinned.source.signal_scope),
      element('p', pinned.audio.name + ' · teslim v' + pinned.audio.version + ' · ' + pinned.start + '–' + pinned.end + ' saniye'),
      studioButton('Onaylı sesi indir', () => downloadWorkAsset(pinned.audio.asset, pinned.audio.name)),
      studioButton('Kampanya planı ve sonuçlar', () => showCampaigns({work:work.id})));
    if (pinned.learning) summary.append(element('p', 'Önceki çıkarım · ' + pinned.learning.content.lesson));
    for (const support of context.support) summary.append(element('p', support.kind + ' · ' + support.state),
      studioButton(support.kind + ' görevini aç', () => showCompany(work, assets, support.id)));
    if (context.brief) summary.append(campaignBriefSummary(context.brief));
    if (job.workflow?.step === 1 && ['Açık','Düzeltme istendi'].includes(job.state)) {
      summary.append(campaignBriefForm(context.campaign, context.brief, refresh));
    }
    card.append(summary);
  }
  if (job.workflow) {
    const flow = job.workflow;
    card.append(element('p', flow.title + ' · Adım ' + (flow.step + 1) + '/' + flow.total));
    if (flow.next) card.append(element('p', 'Onaydan sonra · ' + flow.next.title + ' · ' + roomNames[flow.next.room]));
  }
  if (job.source?.asset) card.append(studioButton(job.source.asset_name || 'Devralınan dosya',
    () => downloadWorkAsset(job.source.asset, job.source.asset_name || 'teslim')));
  if (job.review_criteria) card.append(element('p', 'Denetim ölçütleri · ' + job.review_criteria));
  if (job.source) card.append(element('p', 'Devralınan teslim · ' + job.source.title + ' · v' + job.parent_version),
    element('p', job.source.note + (job.source.asset_name ? ' · ' + job.source.asset_name : '')));
  if (operations.length) {
    const section = companyDetails('İşlemler');
    section.open = operations.some(operation => operation.state === 'Hata' || operation.state === 'Sonuç bekleniyor');
    for (const operation of operations) section.append(operationCard(operation, assets, refresh));
    card.append(section);
  }
  if (job.state === 'Açık' || job.state === 'Düzeltme istendi') card.append(operationForm(job, refresh));
  for (const item of job.versions) {
    if(item.bundle){const packageCard=companyDetails('Teslim v'+item.version+' · paket ve haklar');
      packageCard.append(element('p','Paket SHA-256 '+item.bundle.manifest_sha256));
      for(const file of item.bundle.files)packageCard.append(element('p',file.role+' · '+file.name+' · '+file.rights),studioButton('Paket dosyasını indir · '+file.name,()=>downloadWorkAsset(file.asset,file.name)));
      card.append(packageCard);}
    const revision = element('article', '', 'studio-record');
    revision.append(element('strong', 'Sürüm ' + item.version + ' · ' + studioDate(item.created)), element('p', item.note));
    if (item.contexts?.length) revision.append(specializationSummary(item.contexts));
    if (item.asset) revision.append(studioButton(item.asset_name || 'Sürüm dosyasını indir',
      () => downloadWorkAsset(item.asset, item.asset_name || 'teslim')));
    for (const claim of item.claims) {
      const evidence = companyDetails(claim.kind + ' · ' + claim.claim);
      if (claim.source_url) evidence.append(studioLink('Kaynağı aç', claim.source_url));
      evidence.append(element('p', [claim.source_date && 'Kaynak tarihi ' + claim.source_date,
        claim.checked_date && 'Kontrol tarihi ' + claim.checked_date].filter(Boolean).join(' · ')));
      if (claim.excerpt) evidence.append(element('blockquote', claim.excerpt));
      revision.append(evidence);
    }
    if (item.checks.count) {
      const check = companyDetails('Kaynak ön kontrolü · ' + item.checks.count + ' kayıt');
      for (const finding of item.checks.findings) check.append(element('p', finding.problem + ' · ' + finding.claim));
      if (!item.checks.findings.length) check.append(element('p', 'Alıntı eşleşmesi ve tarih sırası kontrollerinde sorun bulunmadı.'));
      revision.append(check);
    }
    for (const suggestion of item.suggestions) {
      const advice = companyDetails('Gemini denetim önerisi · ' + suggestion.state);
      const duration = suggestion.elapsed_ms == null ? '' : ' · ' + (suggestion.elapsed_ms / 1000).toFixed(1) + ' sn';
      advice.append(element('p', suggestion.model + ' · ' + studioDate(suggestion.created) + duration));
      if (suggestion.stale) advice.append(element('p', 'Bu öneriden sonra kaynak kayıtları değişti.'));
      if (suggestion.answer) advice.append(element('p', suggestion.answer));
      revision.append(advice);
    }
    if (item.review) revision.append(element('p', item.review.verdict + ' · ' + item.review.reviewer),
      element('p', item.review.note));
    for (const [key,value] of Object.entries(item.review?.criteria_checks || {})) revision.append(element('p', key + ' · ' + value));
    card.append(revision);
  }
  const act = async (action, fields = {}) => {
    await api('/api/ekip-teslim', {job:job.id, version:job.versions[0]?.version || 0, action, ...fields});
    await refresh();
  };
  if (job.state === 'Açık' || job.state === 'Düzeltme istendi') {
    const note = studioControl('textarea', {required:true, maxLength:3000});
    const asset = studioSelect([['', 'Metin teslimi'], ...assets.filter(item => !item.url).map(item => [item.id, item.name])]);
    const sources = job.context_sources || [];
    const source = studioSelect([['','Elle / dış araç teslimi · ajan bağlamı belirtilmedi'],
      ...sources.map((item,index) => [String(index),item.agent + ' · ' + item.kind + ' · ' + studioDate(item.created)])]);
    const delivery = studioForm('Sürümü onaya sun', () => {
      const selected = source.value === '' ? null : sources[Number(source.value)];
      return act('deliver', {note:note.value, asset:asset.value,
        ...(selected ? {context_kind:selected.kind,context_owner:selected.owner} : {}),
        ...(confirmClip ? {source_clip:job.source_clip,confirmed_source_clip:confirmClip.checked} : {})});
    });
    const confirmClip = job.room==='Kurgu' && job.source_clip ? studioControl('input',{type:'checkbox',required:true}) : null;
    card.append(studioButton('Bu görev için ajan çalışması başlat', () => {
      setTaskTarget(agentTaskRole(job.agent), job.agent);
      taskCompanyJob = job.id;
      taskRevisionOf = (job.agent_tasks || []).find(task => task.state === 'Onay bekliyor')?.id || '';
      byId('task-work').value = work.id;
      byId('title').value = job.title.slice(0,90);
      const campaign = job.campaign;
      const selected = campaign?.brief ? '\nSeçilen kampanya brifi: ' + JSON.stringify(campaign.brief) : '';
      const instruction = job.brief + selected + (job.source ? '\nDevralınan teslim v' + job.parent_version + ': ' + job.source.note : '');
      if (instruction.length > 4000) throw new Error('Birleşik brif 4000 karakteri aşıyor. Kaynakları ve kampanya brifini kısaltıp yeniden başlat.');
      byId('brief').value = instruction;
      showComposer(true);
    }));
    delivery.form.append(studioField('Teslim notu', note), studioField('Teslim dosyası', asset), delivery.action);
    if(confirmClip)delivery.form.insertBefore(studioField('Kurgu çıktısının bu ses sürümü ve aralığıyla üretildiğini doğruluyorum',confirmClip),delivery.action);
    if (sources.length) delivery.form.insertBefore(studioField('Teslimin üretildiği ajan çalışması',source),delivery.action);
    if (job.room === 'Kurgu') card.append(studioButton('Üretim teklifi hazırla', () => showProduction(work, {
      room:job.room, agent:job.agent, kind:'Video', title:job.title,
      brief:[job.brief, job.source?.note].filter(Boolean).join('\n\n').slice(0, 3000)
    })));
    card.append(studioButton('Sohbette çalış', () => showConversation(job.room, job.agent, work.id, job,
      [job.brief, job.source?.note].filter(Boolean).join('\n\n').slice(0, 4000))));
    if(needsClip && !job.versions.length)card.append(element('p','İlk Kurgu tesliminden önce kaynak ses aralığını sabitle.'));
    else if (operations.every(operation => operation.state === 'Tamamlandı')) card.append(delivery.form);
    else card.append(element('p', 'Teslimden önce bekleyen veya hatalı işlemi tamamla. Önceki çıktılar korunuyor.'));
  }
  if (job.state === 'Onay bekliyor') {
    const revision = companyDetails('Düzeltme iste');
    const reason = studioControl('textarea', {required:true, maxLength:2500});
    const request = studioForm('Düzeltmeye gönder', () => act('revise', {note:reason.value}));
    request.form.append(studioField('Düzeltme notu', reason), request.action);
    if (job.room === 'Kurgu' && job.agent) request.form.append(studioButton('Bu düzeltme için kural öner', () =>
      showAgentSpecialization(work, job.agent, job.id, reason.value)));
    revision.append(request.form);
    const current = job.versions[0];
    if (!current.review) {
      if (Object.keys(work.reviewModels).length) {
        card.append(modelPreviewRunner('Gemini ile denetim önerisi al', [], work.reviewModels,
          model => ({job:job.id, version:current.version, model}),
          '/api/ekip-denetim', refresh));
      }
      card.append(deliveryReviewControls(job, current.version, refresh));
    }
    if ((!job.review_criteria && !current.review) || current.review?.verdict === 'Geçti') {
      if(sourceAudioDelivery(job) && job.workflow?.next?.room==='Kurgu'){
        const clip=sourceClipFields(job),approve=studioForm('Bu sürümü onayla',()=>act('approve',{source_clip:clip.read()}));
        approve.form.append(clip.panel,approve.action);card.append(approve.form);
      }else card.append(studioButton('Bu sürümü onayla', () => act('approve')));
    }
    card.append(revision);
  }
  if ((job.state === 'Onaylandı' || job.state === 'Devredildi') && (!job.campaign || job.workflow?.step === 3)) {
    const version = job.versions[0];
    card.append(studioButton('Yayın taslağı hazırla', () => showPublication({
      work:work.id, asset:version.asset || '', title:job.title.slice(0, 100), body:version.note,
      company_job:job.id, company_version:version.version,source_lineage:version.source_lineage
    })));
  }
  if (job.state === 'Onaylandı' || (job.state==='Devredildi' && sourceAudioDelivery(job))) {
    const handoff = companyDetails('Başka ekibe devret');
    handoff.append(companyJobForm(work, fields => act('handoff', fields), true,job));
    card.append(handoff);
  }
  return card;
}

function goalStateLabel(state) {
  return ({planned:'Planlandı',running:'Çalışıyor',paused:'Duraklatıldı',
    awaiting_approval:'Onay bekliyor',completed:'Tamamlandı',
    cancelled:'İptal edildi',expired:'Süresi doldu'})[state] || state;
}

async function autonomousGoalPanel(work, refresh) {
  const result = await api(queryPath('/api/otonom-hedef', {work:work.id}));
  const section = companyDetails('Sınırlı otonom hedefler · ' + result.goals.length);
  const create = studioForm('Hedef sözleşmesi oluştur', async () => {
    const acceptance = checks.value.split('\n').map(item => item.trim()).filter(Boolean);
    await api('/api/otonom-hedef', {
      action:'create', request_id:newRequestId(), work:work.id,
      goal:goal.value, acceptance, duration_seconds:Number(minutes.value) * 60,
      budget_cents:0, permissions:['local_draft']
    });
    await refresh();
  });
  const goal = studioControl('textarea', {required:true, maxLength:4000, rows:3});
  const checks = studioControl('textarea', {required:true, maxLength:1500, rows:2});
  const minutes = studioControl('input', {type:'number', required:true, min:1, max:1440, value:'120'});
  create.form.append(studioField('Kullanıcının hedefi', goal),
    studioField('Kabul ölçütleri (her satıra bir)', checks),
    studioField('Süre (dakika)', minutes), create.action);
  section.append(element('p', 'Hedef kaydı görev yürütmez; çalıştırma ve harcama ayrı denetlenir.'), create.form);
  for (const item of result.goals) {
    const card = companyDetails(item.goal.slice(0, 100) + ' · ' + goalStateLabel(item.state));
    card.append(element('p', 'Bitiş sınırı · ' + studioDate(item.deadline)),
      element('p', 'Kabul ölçütleri · ' + item.acceptance.join(' · ')));
    if (item.report.length) {
      const evidence = companyDetails('İlerleme ve kanıtlar · ' + item.report.length);
      for (const entry of item.report) {
        if (typeof entry === 'string') evidence.append(element('p', entry));
        else evidence.append(element('p', (entry.at ? studioDate(entry.at) + ' · ' : '') +
          entry.note + (entry.evidence ? ' · ' + entry.evidence : '')));
      }
      card.append(evidence);
    }
    let activeView;
    const renderGoalDetail = async () => {
      const detail = await api(queryPath('/api/otonom-hedef', {work:work.id, id:item.id}));
      const report = detail.status_report;
      const view = companyDetails('Hedef adımları · ' + detail.steps.length);
      const next = report.next_action;
      const nextLabels = {closed:'Hedef kapandı', expired:'Süre doldu',
        approval_required:'Ayrı işlem onayı gerekiyor', paused:'Duraklatıldı',
        plan_required:'İş planı gerekli', ready_to_start:'Başlatılmaya hazır',
        await_delivery_approval:'Onaylı teslim bekleniyor',
        verify_approved_delivery:'Onaylı teslim doğrulanmaya hazır',
        revision_requested:'Görev için düzeltme istenmiş',
        assignment_invalid:'Görev bağlantısı artık geçerli değil',
        assign_existing_job:'Mevcut görev bağlanmalı',
        ready_to_complete:'Tamamlanma kanıtı girilebilir'};
      view.append(element('p', 'Doğrulanan adım: ' + report.completed_steps + '/' +
        report.total_steps + ' · Sıradaki işlem: ' + (nextLabels[next.kind] || next.kind)));
      if (next.job) view.append(element('p', 'Beklenen onaylı görev: ' + next.job));
      if (detail.plan) view.append(studioButton('Plan teslimlerini eşitle', async () => {
        await api('/api/otonom-hedef', {work:work.id, id:item.id, action:'sync_plan'});
        await renderGoalDetail();
      }));
      view.open = true;
      if (!detail.steps.length && item.state === 'planned') {
        const plan = studioForm('Adımları kaydet', async () => {
          const rows = lines.value.trim().split('\n').filter(Boolean).map(line => {
            const parts = line.split('|').map(value => value.trim());
            if (parts.length !== 3) throw Error('Her satır: Başlık | Oda | Ajan');
            return {title:parts[0], room:parts[1], agent:parts[2]};
          });
          await api('/api/otonom-hedef', {work:work.id,id:item.id,action:'plan',steps:rows});
          await refresh();
        });
        const lines = studioControl('textarea', {rows:4, required:true, maxLength:5000,
          placeholder:'Araştırma | Metin | Yazar'});
        plan.form.append(studioField('Başlık | Oda | Ajan (her satıra bir)', lines),plan.action);
        view.append(plan.form);
      }
      for (const step of detail.steps) {
        view.append(element('p', (step.position + 1) + '. ' + step.title + ' · ' +
          step.room + ' / ' + step.agent + ' · ' + step.status +
          (step.job ? ' · Görev ' + step.job : '')));
        if (!detail.plan && step.status === 'pending' && item.state === 'running' &&
            next.kind === 'assign_existing_job' && next.position === step.position) {
          const attach = studioForm('Görevi bağla', async () => {
            await api('/api/otonom-hedef', {work:work.id,id:item.id,action:'link_job',
              position:step.position,job:job.value});
            await refresh();
          });
          const job = studioControl('input', {required:true,maxLength:32,placeholder:'Mevcut görev kimliği'});
          attach.form.append(studioField('Onay sürecindeki mevcut görev',job),attach.action);
          view.append(attach.form);
          const createJob = studioForm('Bu adım için yeni görev aç', async () => {
            await api('/api/otonom-hedef', {work:work.id,id:item.id,
              action:'create_step_job',position:step.position,brief:brief.value});
            await refresh();
          });
          const brief = studioControl('textarea', {required:true,maxLength:4000,rows:3,
            placeholder:'Ajanın yapacağı somut iş, teslim biçimi ve kalite ölçütleri'});
          createJob.form.append(studioField('Görev açıklaması',brief),createJob.action);
          view.append(createJob.form);
        }
        const handoff = report.meczup_handoffs?.find(entry => entry.position === step.position);
        if (handoff && step.status === 'assigned') {
          const draft = handoff.draft_review;
          const info = companyDetails('Ajan → Oda → Meczup · taslak ve denetim');
          info.append(element('p', 'Sonraki işlem: ' + handoff.next_action));
          if (step.job) info.append(studioButton('Bu ekip görevini aç', async () => {
            const {assets} = await api(queryPath('/api/eser', {work:work.id}));
            await showCompany(work, assets, step.job);
          }));
          if (item.state === 'running' && handoff.job_state === 'Açık') {
            const content = studioControl('textarea', {required:true, rows:4, maxLength:60000});
            let pending;
            const save = studioForm('Yerel çalışma metnini taslak olarak kaydet', async () => {
              if (pending?.content !== content.value) pending = {content:content.value, request_id:newRequestId()};
              await api('/api/otonom-hedef', {work:work.id,id:item.id,
                action:'save_local_draft',position:step.position,...pending});
              await refresh();
            });
            save.form.append(studioField('Somut çalışma metni',content),save.action);
            info.append(save.form);
          }
          if (draft.kind !== 'no_draft') {
            info.append(element('p', 'Taslak sürümü ' + draft.version +
              ' · ' + (draft.kind === 'unreviewed' ? 'Henüz denetlenmedi' :
              draft.passed ? 'Metin kuralları geçti' : 'Düzeltme gerekiyor')));
            if (draft.findings?.length) {
              for (const finding of draft.findings) {
                info.append(element('p', finding.check + ': ' +
                  (finding.phrase || finding.expected || 'Kontrol başarısız')));
              }
            }
          }
          if (draft.kind === 'unreviewed' && item.state === 'running') {
            const checks = studioForm('Taslağı ücretsiz metin kontrolünden geçir', async () => {
              const phrases = required.value.split('\n').map(line => line.trim()).filter(Boolean);
              await api('/api/otonom-hedef', {work:work.id,id:item.id,
                action:'review_draft',position:step.position,version:draft.version,
                min_chars:Number(minChars.value),required_phrases:phrases});
              await refresh();
            });
            const minChars = studioControl('input', {type:'number',min:1,max:65536,
              required:true,value:'40'});
            const required = studioControl('textarea', {rows:2,maxLength:2000,
              placeholder:'Zorunlu ifadeler (her satıra bir)'});
            checks.form.append(studioField('Minimum karakter',minChars),
              studioField('Zorunlu ifadeler',required),checks.action);
            info.append(checks.form);
          }
          if (handoff.company_delivery) {
            info.append(element('p', 'Ekip teslimi sürüm ' + handoff.company_delivery.version +
              (handoff.company_approved ? ' · Onaylandı' : ' · Ekip incelemesinde')));
          }
          if (draft.kind === 'reviewed' && draft.passed &&
              handoff.next_action === 'submit_draft_through_company_delivery') {
            const previewButton = studioButton('Teslim metnini önizle', async () => {
              const preview = await api('/api/otonom-hedef', {work:work.id,id:item.id,
                action:'preview_draft_delivery',position:step.position,version:draft.version});
              const submission = companyDetails('Teslim önizlemesi · v' + draft.version);
              submission.open = true;
              submission.append(element('pre', preview.content));
              const request = newRequestId();
              const confirm = studioButton('Ekip denetimine gönder (açık onay)', async () => {
                await api('/api/otonom-hedef', {work:work.id,id:item.id,
                  action:'submit_draft_delivery',position:step.position,
                  version:draft.version,confirm:true,request_id:request,
                  sha256:preview.sha256,company_version:preview.company_version});
                await refresh();
              });
              submission.append(confirm);
              info.append(submission);
              previewButton.disabled = true;
            });
            info.append(previewButton);
          }
          view.append(info);
        }
        if (step.status === 'assigned' && item.state === 'running' &&
            handoff && ['produce_draft','revise_draft','review_draft'].includes(handoff.next_action)) {
          const models = Object.entries(work.reviewModels || {});
          const modelPanel = companyDetails('Gemini ile tek taslak üret');
          if (!models.length) {
            modelPanel.append(element('p', 'Kullanılabilir tarifeli Gemini modeli bulunamadı.'));
          } else {
            const model = studioSelect(models.map(([key,value]) => [key,value]));
            const minChars = studioControl('input', {type:'number',required:true,
              min:1,max:65536,value:'40'});
            const required = studioControl('textarea', {rows:2,maxLength:2000,
              placeholder:'Zorunlu ifadeler (her satıra bir)'});
            const previewArea = element('section');
            // M3-soru (2): ücretsiz katmanda (0 $) önizleme ara adımı yok; ücretli modelde ayrı onay kalır.
            const run = studioForm('Taslağı üret', async () => {
              const phrases = required.value.split('\n').map(line => line.trim()).filter(Boolean);
              const payload = {work:work.id,id:item.id,position:step.position,model:model.value,
                request_id:newRequestId(),min_chars:Number(minChars.value),required_phrases:phrases};
              const preview = await api('/api/otonom-hedef', {...payload,action:'preview_model_draft'});
              const execute = async () => {
                const response = await api('/api/otonom-hedef', {...payload,
                  action:'run_model_draft',approval:preview.approval,confirm:!preview.free});
                notify(response.kind === 'draft_reviewed' ? 'Taslak ve metin kontrolü kaydedildi.' :
                  'Mevcut adımın durumu kontrol edildi.');
                await refresh();
              };
              if (preview.free) return execute();
              previewArea.replaceChildren(element('p',preview.model+' · '+preview.cost),
                element('p',preview.scope),element('pre',preview.prompt,'studio-preview'),
                studioButton('Ücretli çağrıyı onayla', execute));
            });
            for (const control of [model,minChars,required])
              control.addEventListener('input', () => previewArea.replaceChildren());
            run.form.append(studioField('Gemini modeli',model),
              studioField('En az karakter',minChars),
              studioField('Zorunlu ifadeler (isteğe bağlı)',required),run.action);
            modelPanel.append(element('p','Her basış en fazla bir ücretli çağrı yapar; otomatik tekrar yok.'),
              run.form,previewArea);
          }
          view.append(modelPanel);
        }
        if (!detail.plan && step.status === 'assigned' && item.state === 'running' &&
            next.kind === 'verify_approved_delivery' && next.position === step.position) {
          const complete = studioForm('Onaylı teslimi doğrula', async () => {
            await api('/api/otonom-hedef', {work:work.id,id:item.id,action:'complete_step',
              position:step.position,evidence:[proof.value]});
            await refresh();
          });
          const proof = studioControl('input', {required:true,maxLength:1000,placeholder:'Kanıt / dosya referansı'});
          complete.form.append(studioField('Onaylı teslim kanıtı',proof),complete.action);
          view.append(complete.form);
        }
      }
      if (item.state === 'running') {
        const checkpoint = studioForm('İlerleme kaydet', async () => {
          await api('/api/otonom-hedef', {work:work.id, id:item.id,
            action:'checkpoint', note:progressNote.value,
            evidence:progressEvidence.value.trim() || null});
          await refresh();
        });
        const progressNote = studioControl('textarea', {required:true, maxLength:1000, rows:2});
        const progressEvidence = studioControl('input', {maxLength:1000,
          placeholder:'İsteğe bağlı dosya veya kaynak referansı'});
        checkpoint.form.append(studioField('İlerleme açıklaması',progressNote),
          studioField('Kanıt referansı',progressEvidence),checkpoint.action);
        view.append(checkpoint.form);
        if (next.kind === 'ready_to_complete') {
          const finish = studioForm('Hedefi tamamla', async () => {
            await api('/api/otonom-hedef', {work:work.id,id:item.id,action:'complete',
              evidence:finishProof.value.split('\n').map(line => line.trim()).filter(Boolean)});
            await refresh();
          });
          const finishProof = studioControl('textarea', {required:true, rows:3, maxLength:4000,
            placeholder:'Her kabul ölçütü için ayrı satırda kanıt'});
          finish.form.append(studioField('Kabul ölçütleri sırasıyla: ' +
            item.acceptance.join(' · '),finishProof),finish.action);
          view.append(finish.form);
        }
      }
      activeView?.remove();
      card.append(view);
      activeView = view;
    };
    const planButton = studioButton('Plan ve görev bağlantıları', renderGoalDetail);
    card.append(planButton);
    const actions = element('div', '', 'studio-row');
    const available = item.state === 'planned' ? ['start','cancel'] :
      item.state === 'running' ? ['pause','request_approval','cancel'] :
      item.state === 'paused' ? ['resume','cancel'] :
      item.state === 'awaiting_approval' ? ['cancel'] : [];
    for (const action of available) {
      const labels = {start:'Başlat',pause:'Duraklat',resume:'Sürdür',
        request_approval:'Onay beklet',cancel:'İptal'};
      actions.append(studioButton(labels[action], async () => {
        await api('/api/otonom-hedef', {work:work.id, id:item.id, action});
        await refresh();
      }));
    }
    if(item.state==='awaiting_approval')card.append(approvalResolution(work,item.id,refresh));
    card.append(actions);
    section.append(card);
  }
  return section;
}

async function showCompany(project, assets, selectedJob = '') {
  const [{rooms:companyRooms}, status] = await Promise.all([
    api('/api/eserler'), api(queryPath('/api/ekip', {work:project.id, job:selectedJob}))
  ]);
  const work = {...project, companyRooms, reviewModels:status.evaluation_models};
  const refresh = async () => {
    const current = await api(queryPath('/api/eser', {work:project.id}));
    return showCompany(project, current.assets, selectedJob);
  };
  const panel = studioSection('Ekip akışı · ' + work.title);
  panel.append(studioButton('Esere dön', () => showWork(work.id)),
    element('p', status.jobs.filter(job => job.state === 'Onay bekliyor').length + ' teslim onay bekliyor'));
  if (selectedJob) {
    const card = companyJobCard(status.jobs[0], work, assets, refresh);
    card.open = true;
    panel.append(studioButton('Tüm ekip akışı', () => showCompany(project, assets)), card);
    return;
  }
  panel.append(await autonomousGoalPanel(work, refresh));
  const jobs = companyDetails('Yeni ekip görevi');
  jobs.append(companyJobForm(work, async fields => {
    await api('/api/ekip', {work:work.id, ...fields});
    await refresh();
  }, false));
  panel.append(workflowForm(work, refresh), jobs);
  for (const plan of status.workflows) {
    panel.append(workflowProgress(plan, id => showCompany(project, assets, id)));
  }
  for (const job of status.jobs) panel.append(companyJobCard(job, work, assets, refresh));

  const method = companyDetails('Ajan yöntemleri');
  for (const item of status.methods) method.append(element('p', item.agent + ' · v' + item.version + ' · ' + item.note),
    element('p', item.checks));
  const {room, agent} = companyTarget(work, true);
  const note = studioControl('textarea', {required:true, maxLength:2400});
  const checks = studioControl('textarea', {required:true, maxLength:1200});
  const save = studioForm('Yöntemi kaydet', async () => {
    await api('/api/ekip-yontem', {work:work.id, room:room.value, agent:agent.value, note:note.value, checks:checks.value});
    await refresh();
  });
  save.form.append(studioField('Oda', room), studioField('Ajan', agent),
    studioField('Çalışma yöntemi', note), studioField('Teslim kontrol ölçütleri', checks), save.action);
  method.append(save.form);

  const money = companyDetails('Proje bütçesi');
  const format = cents => new Intl.NumberFormat('tr-TR', {style:'currency', currency:'TRY'}).format(cents / 100);
  money.append(element('p', format(status.spent) + ' gider · ' + (status.budget === null ? 'Bütçe girilmedi' : format(status.budget) + ' bütçe')));
  const amount = studioControl('input', {type:'number', min:'0.01', max:1000000000, step:'0.01', required:true});
  const action = studioSelect([['limit', 'Bütçe belirle'], ['cost', 'Gider kaydet']]);
  const reason = studioControl('input', {maxLength:300});
  const saveCost = studioForm('Kaydet', async () => {
    await api('/api/ekip-butce', {work:work.id, action:action.value, cents:Math.round(Number(amount.value)*100), note:reason.value});
    await refresh();
  });
  saveCost.form.append(studioField('İşlem', action), studioField('Tutar (TL)', amount),
    studioField('Gider açıklaması', reason), saveCost.action);
  money.append(saveCost.form);
  const audit = companyDetails('İşlem geçmişi');
  for (const item of status.events) audit.append(element('p', studioDate(item.created) + ' · ' + item.action + ' · ' + item.note));
  panel.append(method, evaluationControls(work, status.evaluations, status.evaluation_models, refresh, status.jobs), money,
    editorialControls(work, status, refresh), audit);
}

function modelUsageControls(data) {
  const panel = companyDetails('Model bütçesi ve kullanım');
  const usd = micros => micros === null ? 'Tutar belirsiz' :
    new Intl.NumberFormat('tr-TR', {style:'currency', currency:'USD', maximumFractionDigits:6}).format(micros / 1000000);
  panel.append(element('p', 'USD tutarları standart ücretli tarifeden hesaplanır. Genel görev bütçesi esere bağlanmayan görevler içindir.'));
  const selected = studioSelect(data.model_budgets.map(item => [item.work, item.title || 'Genel görev']));
  const amount = studioControl('input', {type:'number', min:0, max:1000000, step:'0.000001', required:true});
  const balance = element('p');
  const showBalance = () => {
    const item = data.model_budgets.find(item => item.work === selected.value);
    amount.value = item.limit_micros === null ? '' : item.limit_micros / 1000000;
    balance.textContent = (item.limit_micros === null ? 'Sınır belirlenmedi' : usd(item.limit_micros) + ' sınır') +
      ' · ' + usd(item.used) + ' kullanım · ' + usd(item.held) + ' ayrılan tutar';
  };
  selected.addEventListener('change', showBalance);
  showBalance();
  const budget = studioForm('Model bütçesini kaydet', async () => {
    await api('/api/model-butce', {work:selected.value, micros:Math.round(Number(amount.value)*1000000)});
    await showManagement();
  });
  budget.form.append(studioField('Eser veya genel görev', selected), balance,
    studioField('Model bütçesi (USD)', amount), budget.action);
  const remove = studioButton('Model sınırını kaldır', async () => {
    await api('/api/model-butce', {work:selected.value, remove:true});
    await showManagement();
  });
  panel.append(budget.form, remove);
  for (const item of data.model_usage) {
    const card = element('article', '', 'studio-record');
    card.append(element('strong', (item.task_title || item.work_title || 'Genel görev') + ' · ' + item.purpose),
      element('p', studioDate(item.created) + ' · ' + item.model + ' · ' + item.state + ' · ' + usd(item.micros)));
    if (item.input_tokens !== null) card.append(element('p',
      item.input_tokens + ' giriş / ' + item.output_tokens + ' çıkış tokenı (düşünme dahil)'));
    if (item.note) card.append(element('p', item.note));
    if (item.state === 'Belirsiz') {
      const details = companyDetails('Sağlayıcı kullanımını teyit et');
      const actual = studioControl('input', {type:'number', min:0, max:20000000, step:'0.000001', required:true});
      const note = studioControl('input', {maxLength:300, required:true});
      const confirm = studioForm('Teyidi kaydet', async () => {
        await api('/api/model-kullanim-teyit', {id:item.id, micros:Math.round(Number(actual.value)*1000000), note:note.value});
        await showManagement();
      });
      confirm.form.append(studioField('Sağlayıcıdaki tutar (USD)', actual),
        studioField('Teyit notu', note), confirm.action);
      details.append(confirm.form);
      card.append(details);
    }
    panel.append(card);
  }
  return panel;
}

function reportWorkPicker(panel, works, selected, open) {
  if (!works.length) {
    panel.append(element('p', 'Henüz eser yok.'), studioButton('Eserlere git', () => showWorks()));
    return;
  }
  const select = studioSelect(works.map(work => [work.id, work.title]));
  select.value = selected.id;
  select.addEventListener('change', () => studioAction(select, () => open(select.value)));
  panel.append(studioField('Eser', select), studioButton('Esere dön', () => showWork(selected.id)));
}

async function showWorkAnalysis(id) {
  const {works} = await api('/api/eserler');
  const work = works.find(item => item.id === id) || works[0];
  const data = work && await api(queryPath('/api/eser-olcumleri', {work:work.id}));
  const panel = studioSection('Eser performansı');
  reportWorkPicker(panel, works, work, showWorkAnalysis);
  if (!work) return;

  if (!data.account) panel.append(studioButton('Yayın takviminde YouTube kanalını bağla', () => showPublication()));
  else {
    const url = studioControl('input', {type:'url', required:true, maxLength:2000,
      value:data.reports[0] ? 'https://www.youtube.com/watch?v=' + data.reports[0].video : ''});
    const fetchReport = studioForm('Son 28 günü sorgula ve kaydet', async () => {
      await api('/api/youtube-analiz', {account:data.account.id, work:work.id, video_url:url.value});
      await showWorkAnalysis(work.id);
    });
    fetchReport.form.append(studioField('YouTube video bağlantısı', url), fetchReport.action);
    panel.append(element('p', 'Bağlı kanal · ' + data.account.title), fetchReport.form);
  }

  if (data.tracking.length) {
    const tracking = companyDetails('Otomatik ölçüm takibi');
    tracking.open = true;
    for (const item of data.tracking) {
      const url = 'https://www.youtube.com/watch?v=' + item.video;
      const connected = data.account?.id === item.account;
      const status = !item.enabled ? 'Durduruldu' : !connected ? 'Kanal bağlantısı bekleniyor' :
        'Sonraki kontrol · ' + studioDate(item.next_check);
      tracking.append(studioLink(item.title || item.video, url), element('p', status));
      if (item.error && connected && item.enabled) tracking.append(element('p', item.error, 'studio-error'));
      if (item.enabled || connected) tracking.append(studioButton(item.enabled ? 'Takibi durdur' : 'Takibi yeniden aç', async () => {
        await api('/api/youtube-takip', {work:work.id, account:item.account, video_url:url, enabled:!item.enabled});
        await showWorkAnalysis(work.id);
      }));
    }
    panel.append(tracking);
  }

  if (!data.reports.length) panel.append(element('p', 'Bu esere ait kayıtlı YouTube ölçümü yok.'));
  const offeredTracking = new Set(data.tracking.map(item => item.account + '/' + item.video));
  for (const report of data.reports) {
    const card = element('article', '', 'studio-record');
    const url = 'https://www.youtube.com/watch?v=' + report.video;
    const period = report.start + ' – ' + report.end;
    card.append(studioLink(report.title, url), element('p', period + ' · Son sorgu ' + studioDate(report.checked)));
    const target = report.account + '/' + report.video;
    if (report.account === data.account?.id && !offeredTracking.has(target)) {
      offeredTracking.add(target);
      card.append(studioButton('Günlük takibi aç', async () => {
        await api('/api/youtube-takip', {work:work.id, account:report.account, video_url:url, enabled:true});
        await showWorkAnalysis(work.id);
      }));
    }
    const metrics = report.metrics;
    if (!metrics) {
      card.append(element('p', 'YouTube bu dönem için veri döndürmedi.'));
    } else {
      const summary = metrics.views + ' görüntülenme · ' + metrics.estimatedMinutesWatched +
        ' dakika izlenme · +' + metrics.subscribersGained + ' / −' + metrics.subscribersLost + ' abone';
      const source = 'YouTube Analytics · ' + report.title + ' · ' + period + '\n' + summary + '\n' + url;
      card.append(element('p', summary));
      if (work.rooms.includes('marketing')) {
        card.append(studioButton('Kampanya taslağına al', () => showCampaigns({
          work:work.id, title:(work.title + ' · YouTube tanıtımı').slice(0,120), channel:'YouTube',
          url, plan:source
        })), studioButton('Pazarlama ajanıyla değerlendir', () => showConversation(
          'marketing', 'Kampanya Stratejisti', work.id, null,
          'Bu ölçüme dayanarak hedef, başarı ölçütü ve bütçe üst sınırı içeren bir kampanya taslağı öner.\n' + source)));
      } else {
        card.append(studioButton('Esere Pazarlama erişimi ekle', () => showWorks(work)));
      }
    }
    panel.append(card);
  }
}

function ledgerAmount(amount, currency, scale) {
  if (amount === null) return 'Tutar belirsiz';
  const digits = scale === 1000000 ? 6 : scale === 1000 ? 3 : 2;
  const format = /^[A-Z]{3}$/.test(currency)
    ? {style:'currency', currency, maximumFractionDigits:digits}
    : {maximumFractionDigits:digits};
  const value = new Intl.NumberFormat('tr-TR', format).format(amount / scale);
  return format.currency ? value : value + ' ' + currency;
}

function saveLedgerCsv(data) {
  const columns = [['Tarih', 'Kaynak', 'Tür', 'Açıklama', 'Birim', 'Tutar', 'Onaylanan', 'Vade', 'Durum', 'Belge']];
  for (const entry of data.records) {
    columns.push([entry.created, entry.source, entry.kind, entry.note, entry.currency,
      entry.amount === null || entry.kind === 'Sonuç' ? '' : entry.amount / entry.scale, '', '', '', '']);
  }
  for (const entry of data.production) {
    columns.push([entry.completed || '', 'Üretim', 'Kredi', entry.title + ' · ' + entry.model,
      entry.currency, entry.actual / 1000, entry.planned === null ? '' : entry.planned / 1000, '', '', '']);
  }
  for (const entry of data.payments) {
    columns.push([entry.settled || entry.cancelled || entry.created, 'Vade takibi', entry.kind,
      entry.title, entry.currency, entry.amount / 100, '', entry.due,
      entry.settled ? 'Tamamlandı' : entry.cancelled ? 'İptal edildi' : 'Bekliyor', entry.document_name || '']);
  }
  const escape = value => {
    const raw = String(value);
    const cell = typeof value === 'string' && /^[\s]*[=+@-]/.test(raw) ? "'" + raw : raw;
    return '"' + cell.replaceAll('"', '""') + '"';
  };
  const csv = '\uFEFF' + columns.map(row => row.map(escape).join(',')).join('\r\n');
  const name = 'meczup-eser-muhasebesi.csv';
  if (window.AtolyeFiles) {
    const message = JSON.stringify({text:csv, name});
    if (message.length > 1000000) throw new Error('Dışa aktarmak için daha kısa bir dönem seç.');
    window.AtolyeFiles.postMessage(message);
  } else {
    downloadBlob(new Blob([csv], {type:'text/csv;charset=utf-8'}), name);
  }
}

function paymentControls(work, payments, assets, refresh) {
  const section = companyDetails('Ödemeler ve tahsilatlar');
  section.open = true;
  section.append(element('p', 'Vade kayıtları gelir ve gider toplamlarının dışında gösterilir. Belgeyi önce esere yükleyebilirsin.'));
  const local = assets.filter(asset => !asset.url);
  const documentOptions = [['', 'Belge seçilmedi'], ...local.map(asset => [asset.id, asset.name])];
  const kind = studioSelect([['Ödeme', 'Ödeme'], ['Tahsilat', 'Tahsilat']]);
  const title = studioControl('input', {required:true, maxLength:150});
  const counterparty = studioControl('input', {maxLength:150});
  const currency = studioSelect(['TRY', 'USD', 'EUR'].map(value => [value,value]));
  const amount = studioControl('input', {required:true, inputMode:'decimal', maxLength:18});
  const due = studioControl('input', {type:'date', required:true});
  const document = studioSelect(documentOptions);
  const add = studioForm('Takibe ekle', async () => {
    await api('/api/eser-odeme', {action:'create', work:work.id, kind:kind.value, title:title.value,
      counterparty:counterparty.value, currency:currency.value, amount:amount.value, due:due.value,
      document:document.value});
    await refresh();
  });
  add.form.append(studioField('Tür', kind), studioField('Açıklama', title), studioField('Karşı taraf', counterparty),
    studioField('Para birimi', currency), studioField('Tutar', amount), studioField('Vade', due),
    studioField('Esere yüklenmiş belge', document), add.action);
  const create = companyDetails('Yeni ödeme veya tahsilat');
  create.append(add.form);
  section.append(create);
  if (!payments.length) section.append(element('p', 'Takip edilen ödeme veya tahsilat yok.'));
  const today = new Intl.DateTimeFormat('sv-SE', {timeZone:'Europe/Istanbul'}).format(new Date());
  for (const entry of payments) {
    const card = element('article', '', 'studio-record');
    const status = entry.settled ? 'Tamamlandı · ' + studioDate(entry.settled) :
      entry.cancelled ? 'İptal edildi · ' + studioDate(entry.cancelled) : entry.due < today ? 'Vadesi geçti' : 'Bekliyor';
    card.append(element('strong', entry.title), element('p', [entry.kind, entry.counterparty,
      ledgerAmount(entry.amount, entry.currency, 100), 'Vade ' + entry.due, status].filter(Boolean).join(' · ')));
    const act = async (action, fields = {}) => {
      await api('/api/eser-odeme', {action, work:work.id, id:entry.id, ...fields});
      await refresh();
    };
    if (entry.document_name) card.append(studioButton(entry.document_name,
      () => downloadWorkAsset(entry.document, entry.document_name)));
    const file = studioSelect(documentOptions);
    file.value = entry.document || '';
    const update = studioForm('Belgeyi güncelle', () => act('document', {document:file.value}));
    update.form.append(studioField('Esere yüklenmiş belge', file), update.action);
    const documentEditor = companyDetails('Belgeyi ilişkilendir');
    documentEditor.append(update.form);
    card.append(documentEditor);
    if (!entry.settled && !entry.cancelled) {
      const decision = companyDetails('Durumu güncelle');
      decision.append(studioButton('Gerçekleşti olarak işaretle', () => act('settle')),
        studioButton('Takibi iptal et', () => act('cancel')));
      card.append(decision);
    }
    section.append(card);
  }
  return section;
}

async function showWorkLedger(id, period = {}) {
  const {works} = await api('/api/eserler');
  const work = works.find(item => item.id === id) || works[0];
  const [data, {assets}] = work ? await Promise.all([
    api(queryPath('/api/eser-muhasebe', {work:work.id, ...period})),
    api(queryPath('/api/eser', {work:work.id}))
  ]) : [null, {}];
  const panel = studioSection('Eser muhasebesi');
  reportWorkPicker(panel, works, work, showWorkLedger);
  if (!work) return;
  panel.append(paymentControls(work, data.payments, assets, () => showWorkLedger(work.id, period)));
  const start = studioControl('input', {type:'date', value:period.start || ''});
  const end = studioControl('input', {type:'date', value:period.end || ''});
  const filter = studioForm('Dönemi göster', () => showWorkLedger(work.id, {start:start.value, end:end.value}));
  filter.form.append(studioField('Başlangıç', start), studioField('Bitiş', end), filter.action);
  panel.append(filter.form, studioButton('Kampanyalar', () => showCampaigns({work:work.id})),
    studioButton('Proje bütçesi ve gider kaydı', async () => {
      const {assets} = await api(queryPath('/api/eser', {work:work.id}));
      await showCompany(work, assets);
    }));
  if (data.records.length || data.production.length || data.payments.length) {
    panel.append(studioButton('CSV olarak kaydet', () => saveLedgerCsv(data)));
  }

  const totals = new Map();
  for (const {currency, kind, amount} of data.records) {
    if (kind !== 'Gelir' && kind !== 'Gider') continue;
    const total = totals.get(currency) || {Gelir:0, Gider:0};
    total[kind] += amount;
    totals.set(currency, total);
  }
  for (const [currency, total] of totals) {
    panel.append(element('p', 'Gelir ' + ledgerAmount(total.Gelir, currency, 100) +
      ' · Gider ' + ledgerAmount(total.Gider, currency, 100)));
  }
  if (!data.records.length && !data.production.length) panel.append(element('p', 'Bu dönem için kayıt yok.'));
  for (const entry of data.records) {
    const card = element('article', '', 'studio-record');
    card.append(element('strong', entry.source + ' · ' + entry.kind),
      element('p', entry.note),
      element('p', studioDate(entry.created) + (entry.kind === 'Sonuç' ? '' :
        ' · ' + ledgerAmount(entry.amount, entry.currency, entry.scale))));
    panel.append(card);
  }
  for (const entry of data.production) {
    const card = element('article', '', 'studio-record');
    card.append(element('strong', entry.title), element('p', entry.model + ' · Harcanan ' +
      ledgerAmount(entry.actual, entry.currency, 1000) + ' · Onaylanan ' +
      ledgerAmount(entry.planned, entry.currency, 1000)),
      element('p', entry.completed ? studioDate(entry.completed) : 'Tamamlanma tarihi eski kayıtta bulunmuyor'));
    panel.append(card);
  }
}

async function showManagement() {
  const data = await api('/api/yonetim');
  const panel = studioSection('Yönetim');
  for (const request of data.music_requests || []) panel.append(musicRequestCard(request, showManagement));
  const money = new Intl.NumberFormat('tr-TR', {style:'currency', currency:'TRY'});
  if (!data.works.length) panel.append(element('p', 'Henüz eser eklenmedi.'));
  for (const work of data.works) {
    const card = element('article', '', 'studio-record');
    card.append(studioButton(work.title, () => showWork(work.id)),
      element('p', work.active + ' açık görev · ' + work.reviews + ' teslim onayı · ' +
        money.format(work.spent / 100) + ' gider' +
        (work.budget === null ? '' : ' / ' + money.format(work.budget / 100))));
    panel.append(card);
  }
  const interrupted = companyDetails('Kesintide kalan görevler');
  interrupted.open = data.interrupted_tasks.length > 0;
  for (const task of data.interrupted_tasks) {
    const card = element('article', '', 'studio-record');
    card.append(element('strong', task.title), element('p', task.result));
    revision(task, 'retry', card, () => showManagement());
    interrupted.append(card);
  }
  if (!data.interrupted_tasks.length) interrupted.append(element('p', 'Kesintide kalan görev yok.'));
  if (data.gemini_waiting) interrupted.append(element('p',
    data.gemini_waiting + ' görev Gemini oturumu açılınca devam edecek.'));
  interrupted.open ||= data.gemini_waiting > 0;
  panel.append(interrupted, modelUsageControls(data));
  const deadlines = companyDetails('Görev tarihleri');
  deadlines.open = data.deadlines.length > 0;
  if (!data.deadlines.length) deadlines.append(element('p', 'Tarih verilmiş açık görev yok.'));
  for (const item of data.deadlines) deadlines.append(element('p',
    item.due + ' · ' + item.work_title + ' · ' + item.title + ' · ' + item.state));
  const publications = companyDetails('Yayın durumu');
  const worker = data.publication_worker;
  const health = companyDetails('Takvim işçisi');
  health.open = true;
  const state = worker.started_at ? 'Kontrol sürüyor · ' + studioDate(worker.started_at) :
    worker.consecutive_errors ? 'Son kontrol başarısız · ' + worker.consecutive_errors + ' ardışık hata' :
    worker.last_success ? 'Son kontrol tamamlandı' : 'İlk kontrol bekleniyor';
  health.append(element('p', state));
  if (worker.last_success) health.append(element('p', 'Son başarılı kontrol · ' + studioDate(worker.last_success)));
  if (worker.last_error_at) health.append(element('p',
    'Son işçi hatası · ' + studioDate(worker.last_error_at) + ' · ' + worker.last_error));
  health.append(studioButton('Yönetimi yenile', () => showManagement()));
  publications.append(health);
  if (!data.publications.length) publications.append(element('p', 'İşlem bekleyen yayın yok.'));
  if (data.publication_attention) publications.append(element('p',
    data.publication_attention + ' yayın platformda elle teyit bekliyor.'));
  for (const item of data.publications) {
    const nextCheck = publicationCheckLabel(item);
    const card = element('article', '', 'studio-record');
    card.append(studioButton(item.title, () => showPublication({}, item.id)),
      element('p', studioDate(item.due) + ' · ' + item.platform + ' · ' + item.status +
        (nextCheck ? ' · ' + nextCheck : '')));
    if (item.result && !item.result.startsWith('https://')) card.append(element('p', item.result));
    publications.append(card);
  }
  publications.append(studioButton('Yayın takvimine git', () => showPublication()));
  panel.append(deadlines, publications);
  const analytics = companyDetails('YouTube performansı');
  if (!data.youtube) analytics.append(element('p', 'Yayın takviminde YouTube kanalını bağla.'));
  else {
    const report = element('div');
    analytics.append(studioButton('Son 28 günü sorgula', async () => {
      const result = await api('/api/youtube-analiz', {account:data.youtube.id});
      const metrics = result.metrics;
      report.replaceChildren(element('p', result.account.title + ' · ' + result.start + ' – ' + result.end));
      report.append(element('p', metrics ?
        metrics.views + ' görüntülenme · ' + metrics.estimatedMinutesWatched + ' dakika izlenme · ' +
        metrics.subscribersGained + ' kazanılan, ' + metrics.subscribersLost + ' kaybedilen abone' :
        'YouTube bu aralık için veri döndürmedi.'));
    }), report);
  }
  panel.append(analytics);
  if (typeof renderMemorySection === 'function') {
    panel.append(renderMemorySection());
  }
  if (typeof renderAutonomySettingsSection === 'function') {
    panel.append(renderAutonomySettingsSection(() => showManagement()));
  }
  // S21 + S20: kapsam freni kutusu ve otomatik hata kaydı
  if (typeof renderNextRoundSection === 'function') panel.append(renderNextRoundSection());
  if (typeof renderErrorLogSection === 'function') panel.append(renderErrorLogSection());
  // S16: kabul sihirbazı (rapor ve GitHub hata taslakları burada da)
  if (typeof renderAcceptanceSection === 'function') panel.append(renderAcceptanceSection());
  // S7: gece yedeği (kendiliğinden; burada yalnız hedef, parola, durum ve geri getirme)
  if (typeof renderNightlyBackupSection === 'function') panel.append(renderNightlyBackupSection());
  // S8: MP4 istasyonu (eşli bilgisayar; iş kendiliğinden sıraya girer)
  if (typeof renderMp4StationSection === 'function') panel.append(renderMp4StationSection());
}

function deliveryReviewControls(job, version, refresh) {
  const tools = companyDetails('Kaynak ve denetim kaydı');
  const kind = studioSelect(['Olgu', 'Alıntı', 'Yorum'].map(name => [name, name]));
  const claim = studioControl('textarea', {required:true, maxLength:800, rows:2});
  const url = studioControl('input', {type:'url', maxLength:2000});
  const sourceDate = studioControl('input', {type:'date'});
  const checkedDate = studioControl('input', {type:'date'});
  const excerpt = studioControl('textarea', {maxLength:4000, rows:3});
  const scope = {job:job.id, version};
  const save = studioForm('Kaynağı teslim sürümüne ekle', async () => {
    await api('/api/ekip-kaynak', {...scope, kind:kind.value, claim:claim.value, url:url.value,
      source_date:sourceDate.value, checked_date:checkedDate.value, excerpt:excerpt.value});
    await refresh();
  });
  save.form.append(studioField('İddia türü', kind), studioField('İddia veya birebir alıntı', claim),
    studioField('Kaynak adresi', url), studioField('Kaynak tarihi', sourceDate),
    studioField('Kaynağın açılıp kontrol edildiği tarih', checkedDate),
    studioField('Kaynak kesiti', excerpt), save.action);
  const reviewer = studioControl('input', {required:true, maxLength:100});
  const verdict = studioSelect(['Doğrulanamadı', 'Düzeltme gerekli', 'Geçti'].map(name => [name, name]));
  const note = studioControl('textarea', {required:true, maxLength:2500, rows:3});
  const checks = job.campaign ? Object.fromEntries([
    ['source','Kaynak ve tarih bulgusu'], ['version','Eser, ses sürümü ve zaman aralığı bulgusu'],
    ['language','Meczup diline uygunluk bulgusu'], ['audience_metric','Ölçütün hedef kitleyle ilişkisi / karşı görüş'],
    ['budget','Bütçe ve harcama yetkisi bulgusu']
  ].map(([key,label]) => [key, {label,input:studioControl('textarea', {required:true,maxLength:400,rows:2})}])) : {};
  const review = studioForm('Denetim sonucunu kaydet', async () => {
    await api('/api/ekip-denetim', {...scope, reviewer:reviewer.value, verdict:verdict.value, note:note.value,
      checks:Object.fromEntries(Object.entries(checks).map(([key,field]) => [key,field.input.value]))});
    await refresh();
  });
  review.form.append(studioField('Denetçi adı', reviewer), studioField('Sonuç', verdict),
    ...Object.values(checks).map(field => studioField(field.label,field.input)), studioField('Denetim bulguları', note), review.action);
  tools.append(save.form, review.form);
  return tools;
}

function editorialControls(work, status, refresh) {
  const section = companyDetails('Hafıza bakımı ve ölçüm');
  const memory = companyDetails('Gözden geçirilecek hafıza kayıtları');
  if (!status.memories.length) memory.append(element('p', 'İnceleme bekleyen kayıt yok.'));
  for (const item of status.memories) {
    const card = companyDetails(item.flags.join(' · ') + ' · ' + item.kind);
    card.append(element('p', item.note), element('p', studioDate(item.created)));
    if (item.url) card.append(studioLink('Kaynağı aç', item.url));
    if (item.review_note) card.append(element('p', 'Son inceleme · ' + item.review_note));
    const note = studioControl('input', {required:true, maxLength:1000});
    const next = studioControl('input', {required:true, type:'date'});
    const check = studioForm('İncelemeyi kaydet', async () => {
      await api('/api/ekip-hafiza-bakim', {work:work.id, memory:item.id, note:note.value, review_after:next.value});
      await refresh();
    });
    check.form.append(studioField('İnceleme notu', note), studioField('Sonraki kontrol tarihi', next), check.action);
    card.append(check.form);
    memory.append(card);
  }
  const measurements = companyDetails('Başlangıç ve yayın sonrası ölçüm');
  for (const item of status.measurements) {
    const result = companyDetails(item.series + ' · ' + item.phase + ' · ' + item.observed);
    result.append(element('p', item.metric + ' · ' + item.value), element('p', item.method));
    if (item.url) result.append(studioLink('Ölçüm kaynağını aç', item.url));
    measurements.append(result);
  }
  const series = studioControl('input', {required:true, maxLength:100});
  const phase = studioSelect(['Başlangıç','Sonraki ölçüm','Ölçülemedi'].map(name => [name, name]));
  const metric = studioControl('input', {required:true, maxLength:100});
  const method = studioControl('textarea', {required:true, maxLength:800, rows:2});
  const observed = studioControl('input', {type:'date', required:true});
  const value = studioControl('input', {required:true, maxLength:300});
  const url = studioControl('input', {type:'url', maxLength:2000});
  const baseline = studioSelect([['', 'Elle gir'], ...status.measurements.filter(item => item.phase === 'Başlangıç')
    .map(item => [item.id, item.series + ' · ' + item.metric + ' · ' + item.observed])]);
  baseline.addEventListener('change', () => {
    const selected = status.measurements.find(item => item.id === baseline.value);
    if (selected) {
      series.value = selected.series;
      metric.value = selected.metric;
      method.value = selected.method;
      phase.value = 'Sonraki ölçüm';
    }
  });
  const save = studioForm('Ölçümü kaydet', async () => {
    await api('/api/ekip-olcum', {work:work.id, series:series.value, phase:phase.value, metric:metric.value,
      method:method.value, observed:observed.value, value:value.value, url:url.value});
    await refresh();
  });
  save.form.append(studioField('Başlangıç kaydından doldur', baseline), studioField('Deney veya yayın', series),
    studioField('Aşama', phase), studioField('Ölçüt', metric), studioField('Yöntem ve kapsam', method),
    studioField('Ölçüm tarihi', observed), studioField('Sonuç veya ölçülememe nedeni', value),
    studioField('Kaynak bağlantısı', url), save.action);
  measurements.append(save.form);
  section.append(memory, measurements);
  return section;
}

function evaluationControls(work, cases, models, refresh, jobs = [], includeControls = true) {
  const section = companyDetails('Ajan değerlendirmeleri');
  if (includeControls) section.append(kurguAudioControls(work, jobs, refresh),kurguSubtitleControls(work, jobs, refresh),kurguRoughcutControls(work, jobs, refresh));
  const {room, agent} = companyTarget(work, true);
  const title = studioControl('input', {required:true, maxLength:120});
  const input = studioControl('textarea', {required:true, maxLength:2500, rows:3});
  const expected = studioControl('textarea', {required:true, maxLength:1600, rows:2});
  const saveCase = studioForm('Örneği kaydet', async () => {
    await api('/api/ajan-ornek', {work:work.id, room:room.value, agent:agent.value, title:title.value,
      input:input.value, expected:expected.value});
    await refresh();
  });
  saveCase.form.append(studioField('Oda', room), studioField('Ajan', agent), studioField('Örnek adı', title),
    studioField('Aynı değerlendirmelerde kullanılacak girdi', input), studioField('Beklenen sonuç', expected),
    saveCase.action);
  const create = companyDetails('Yeni değerlendirme örneği');
  create.append(saveCase.form);
  section.append(create);
  for (const item of cases) {
    const card = companyDetails(item.title + ' · ' + item.agent);
    card.append(element('p', item.input), element('p', 'Beklenen · ' + item.expected));
    for (const run of item.runs) {
      const result = companyDetails(run.verdict + ' · ' + run.model + ' · Yöntem ' +
        (run.method_version ? 'v' + run.method_version : 'temel'));
      const duration = run.elapsed_ms == null ? '' : ' · ' + (run.elapsed_ms / 1000).toFixed(1) + ' sn';
      result.append(element('p', studioDate(run.created) + duration));
      if (!run.audio_evidence && !run.media_evidence) result.append(element('p', run.output));
      if (run.media_evidence) result.append(kurguMediaResult(run,work));
      if (run.audio_evidence) {
        const report = run.audio_evidence;
        const proof = companyDetails('Ses okuma kanıtı ve sahne zaman çizelgesi');
        proof.append(element('p', report.readable ? report.limitations : 'Ses okunamadı · ' + report.error));
        const text = element('pre', run.output);
        text.style.whiteSpace = 'pre-wrap';
        text.style.overflowWrap = 'anywhere';
        proof.append(text);
        const raw = element('pre', JSON.stringify(report, null, 2));
        raw.style.whiteSpace = 'pre-wrap';
        raw.style.overflowWrap = 'anywhere';
        const measurements = companyDetails('Ölçüm günlüğü ve kullanılan iş tanımı');
        measurements.append(raw);
        proof.append(measurements);
        proof.append(studioButton('Kanıtı JSON olarak indir', () =>
          downloadBlob(new Blob([JSON.stringify(report, null, 2)], {type:'application/json'}), 'KURGU-01-' + run.id + '.json')));
        result.append(proof);
      }
      if (run.verdict === 'Değerlendirme bekliyor') {
        const verdict = studioSelect(['Geçmedi', 'Kısmen geçti', 'Geçti'].map(label => [label, label]));
        const note = studioControl('textarea', {required:true, maxLength:1500, rows:2});
        const grade = studioForm('Değerlendirmeyi kaydet', async () => {
          await api('/api/ajan-puanla', {run_id:run.id, verdict:verdict.value, note:note.value});
          await refresh();
        });
        grade.form.append(studioField('Sonuç', verdict), studioField('Gerekçe', note), grade.action);
        result.append(grade.form);
      } else {
        result.append(element('p', run.note));
      }
      card.append(result);
    }
    const version = studioSelect([['0', 'Temel yöntem'], ...item.versions.map(row => [String(row.version), 'v' + row.version])]);
    const versions = [['0', 'Temel yöntem'], ...item.versions.map(row => [String(row.version), 'v' + row.version])];
    if (Object.keys(models).length) card.append(evaluationRunner(item, versions, models, refresh));
    else card.append(element('p', 'Gemini ile çalıştırmak için ana cihazda Gemini bağlantısını kur.'));
    for (const request of item.requests) {
      card.append(element('p', studioDate(request.started) + ' · ' + request.status +
        (request.error ? ' · ' + request.error : '')));
    }
    const model = studioControl('input', {required:true, maxLength:120});
    const output = studioControl('textarea', {required:true, maxLength:4500, rows:3});
    const verdict = studioSelect(['Geçmedi', 'Kısmen geçti', 'Geçti'].map(label => [label, label]));
    const note = studioControl('textarea', {required:true, maxLength:1500, rows:2});
    const saveRun = studioForm('Karşılaştırma sonucunu kaydet', async () => {
      await api('/api/ajan-degerlendir', {case_id:item.id, method_version:Number(version.value),
        model:model.value, output:output.value, verdict:verdict.value, note:note.value});
      await refresh();
    });
    saveRun.form.append(studioField('Yöntem sürümü', version), studioField('Model veya model sürümü', model),
      studioField('Üretilen yanıt', output), studioField('Sonuç', verdict),
      studioField('Değerlendirme gerekçesi', note), saveRun.action);
    card.append(saveRun.form);
    section.append(card);
  }
  return section;
}

function kurguAudioControls(work, jobs, refresh) {
  const section = companyDetails('KURGU-01 · Sesinden sahne planı');
  section.append(element('p', 'Yerel 16-bit PCM WAV okuması; kredi ve dış servis kullanılmaz. Söz/vokal tanıma yoktur. Sahne önerisi bağımsız değerlendirme bekler.'));
  const approved = jobs.filter(job => ['Onaylandı', 'Devredildi'].includes(job.state) && job.versions[0]?.asset);
  if (!approved.length) {
    section.append(element('p', 'Önce bu eserde yerel ses dosyasını teslim et, denetle ve onayla.'));
    return section;
  }
  const source = studioSelect(approved.map(job => [job.id, job.title + ' · v' + job.versions[0].version + ' · ' + job.versions[0].asset_name]));
  const start = studioControl('input', {type:'number', min:0, step:0.001, value:3, required:true});
  const end = studioControl('input', {type:'number', min:0.001, step:0.001, value:15, required:true});
  const brief = studioControl('textarea', {required:true, maxLength:1600, rows:3,
    value:'Eşik için kısa klip sahne planı öner. İlk üç saniye karanlık eşik; sonra ölçülen ses değişimlerinde görsel ölçeği değiştir. İzinli görseller henüz seçilmedi.'});
  let pending;
  const form = studioForm('Sesi yerelde oku ve sahne planını kaydet', async () => {
    const selected = approved.find(job => job.id === source.value);
    const payload = {work:work.id, source_job:selected.id, source_version:selected.versions[0].version,
      start_ms:Math.round(Number(start.value)*1000), end_ms:Math.round(Number(end.value)*1000), brief:brief.value};
    const signature = JSON.stringify(payload);
    if (pending?.signature !== signature) pending = {signature, request_id:newRequestId()};
    const result = await api('/api/ajan-kurgu01', {...payload, request_id:pending.request_id});
    notify(result.report.readable ? 'KURGU-01 kaydedildi; bağımsız değerlendirme bekliyor.' :
      'Ses okunamadı; neden değerlendirme kaydına eklendi.', !result.report.readable);
    await refresh();
  });
  form.form.append(studioField('Onaylı ses teslimi ve sürümü', source), studioField('Kaynak giriş (saniye)', start),
    studioField('Kaynak çıkış (saniye)', end), studioField('Sahne planı brifi', brief), form.action);
  section.append(form.form);
  return section;
}


function evaluationRunner(item, versions, models, refresh) {
  return modelPreviewRunner('Gemini ile örneği çalıştır', versions, models,
    (model, method) => ({case_id:item.id, method_version:Number(method), model}),
    '/api/ajan', refresh);
}

function modelPreviewRunner(title, versions, models, payload, endpoint, refresh) {
  const section = companyDetails(title);
  const method = versions.length ? studioSelect(versions) : null;
  const model = studioSelect(Object.entries(models));
  const review = element('div', '', 'studio-record');
  review.hidden = true;
  let revision = 0;
  const clear = () => {
    revision += 1;
    review.hidden = true;
    review.replaceChildren();
  };
  method?.addEventListener('change', clear);
  model.addEventListener('change', clear);
  // M3-soru (2): ücretsiz katmanda (0 $) tek dokunuş: önizleme gösterilmeden çalışır.
  // Ücretli modelde içerik gösterilir ve ayrı onay istenir.
  const preview = studioForm('Çalıştır', async () => {
    clear();
    const expectedRevision = revision;
    const selection = payload(model.value, method?.value);
    const result = await api(endpoint + '-onizle', selection);
    if (revision !== expectedRevision) return;
    const execute = async () => {
      if (method) method.disabled = true;
      model.disabled = preview.action.disabled = true;
      try {
        await api(endpoint + '-calistir', {...selection, request_id:result.request_id, approval:result.approval});
        await refresh();
      } finally {
        if (method) method.disabled = false;
        model.disabled = preview.action.disabled = false;
        clear();
      }
    };
    if (result.free) return execute();
    const prompt = element('pre', result.prompt);
    prompt.style.whiteSpace = 'pre-wrap';
    prompt.style.overflowWrap = 'anywhere';
    const run = studioButton('Ücretli çağrıyı onayla ve Gemini’ye gönder', execute);
    review.append(element('p', result.model + ' · ücretli'), prompt, run);
    review.hidden = false;
  });
  if (method) preview.form.append(studioField('Yöntem sürümü', method));
  preview.form.append(studioField('Gemini modeli', model), preview.action);
  section.append(preview.form, review);
  return section;
}

async function showRoomFiles(project) {
  const [{rooms:companyRooms}, data] = await Promise.all([
    api('/api/eserler'), api(queryPath('/api/oda-dosyalari', {work:project.id}))
  ]);
  const work = {...project, companyRooms};
  const panel = studioSection('Oda ve ajan dosyaları');
  panel.append(studioButton('Esere dön', () => showWork(work.id)));
  const groups = new Map();
  for (const file of data.files) {
    const path = file.room ? [roomNames[file.room], file.agent || 'Oda ortak', file.kind].join(' / ') : 'Sınıflandırılmamış dosyalar';
    if (!groups.has(path)) {
      const group = companyDetails(path);
      group.open = true;
      groups.set(path, group);
      panel.append(group);
    }
    const card = element('article', '', 'studio-record');
    const {room, agent} = companyTarget(work);
    if (work.rooms.includes(file.room)) {
      room.value = file.room;
      room.dispatchEvent(new Event('change'));
      agent.value = file.agent;
    }
    const kind = studioSelect(data.categories.map(value => [value, value]));
    if (file.kind) kind.value = file.kind;
    const move = studioForm('Klasöre yerleştir', async () => {
      await api('/api/oda-dosyalari', {work:work.id, asset:file.id, room:room.value, agent:agent.value, category:kind.value});
      await showRoomFiles(project);
    });
    move.form.append(studioField('Oda', room), studioField('Ajan', agent), studioField('Dosya türü', kind), move.action);
    const organize = companyDetails('Klasörü değiştir');
    organize.append(move.form);
    card.append(element('strong', file.name), studioButton('İndir', () => downloadWorkAsset(file.id, file.name)), organize);
    groups.get(path).append(card);
  }
  if (!groups.size) panel.append(element('p', 'Bu eserde henüz yerel dosya yok.'));
}

async function showProduction(project, seed = {}, selectedId = '') {
  const [{rooms:companyRooms, gemini}, data] = await Promise.all([
    api('/api/eserler'), api(queryPath('/api/uretim', {work:project.id}))
  ]);
  const work = {...project, companyRooms};
  const panel = studioSection('Üretim teklifleri · ' + work.title);
  panel.append(studioButton('Esere dön', () => showWork(work.id)),
    studioButton('Oda ve ajan dosyaları', () => showRoomFiles(project)));
  const draft = companyDetails('Yeni üretim teklifi');
  draft.open = !selectedId && (Boolean(seed.brief) || !data.quotes.length);
  const {room, agent} = companyTarget(work);
  if (work.rooms.includes(seed.room)) {
    room.value = seed.room;
    room.dispatchEvent(new Event('change'));
    agent.value = seed.agent || '';
  }
  const title = studioControl('input', {required:true, maxLength:120, value:seed.title || ''});
  const brief = studioControl('textarea', {required:true, rows:4, maxLength:3000, value:seed.brief || ''});
  const kind = studioSelect(['Görsel', 'Video'].map(value => [value, value]));
  const preparedBy = studioSelect(['Elle', 'Gemini (dışarıdan)'].map(value => [value, value]));
  if (seed.preparedBy) {
    preparedBy.add(new Option(seed.preparedBy, seed.preparedBy));
    preparedBy.value = seed.preparedBy;
  }
  const entries = [];
  const add = studioButton('Araç seçeneği ekle', () => addOption());
  const options = element('div', '', 'studio-list');
  const addOption = (initial = {}) => {
    const card = element('fieldset', '', 'studio-record');
    const provider = studioSelect(Object.keys(data.providers).map(value => [value, value]));
    const model = studioControl('input', {required:true, maxLength:100});
    const resolution = studioControl('input', {required:true, maxLength:40, placeholder:'Örn. 720p'});
    const settings = studioControl('textarea', {required:true, maxLength:800, rows:2, placeholder:'Örn. 16:9, referans görsel, ses kapalı'});
    const rationale = studioControl('textarea', {required:true, maxLength:800, rows:2});
    const count = studioControl('input', {type:'number', min:1, max:20, value:1, required:true});
    const seconds = studioControl('input', {type:'number', min:1, max:600, value:8});
    const duration = studioField('Bir videonun süresi (saniye)', seconds);
    const certainty = studioSelect(['Doğrulanamadı', 'Sağlayıcı ekranından teyitli', 'Tahmini', 'Flow tarifesi', 'Flow görsel kotası'].map(value => [value, value]));
    const flowModel = studioSelect(data.flow_image_models.map(value => [value, value]));
    const flowModelField = studioField('Nano Banana modeli', flowModel);
    const modelField = studioField('Model', model);
    const credits = studioControl('input', {type:'number', min:0, max:1000000, step:'0.001'});
    const checked = studioControl('input', {type:'date'});
    const url = studioControl('input', {type:'url', maxLength:2000});
    const cost = studioField('Çıktı başına kredi', credits);
    const dateField = studioField('Fiyat kontrol tarihi', checked);
    const source = studioField('Fiyat kaynağı (HTTPS)', url);
    const hint = element('p');
    const update = () => {
      for (const choice of certainty.options) {
        choice.disabled = (choice.value === 'Flow görsel kotası' && kind.value !== 'Görsel') ||
          (choice.value === 'Flow tarifesi' && kind.value !== 'Video');
      }
      if (certainty.selectedOptions[0]?.disabled) certainty.value = 'Doğrulanamadı';
      duration.hidden = kind.value !== 'Video';
      seconds.required = !duration.hidden;
      const quota = certainty.value === 'Flow görsel kotası';
      flowModelField.hidden = !quota;
      modelField.hidden = quota;
      model.required = !quota;
      if (quota) provider.value = 'Google Flow';
      provider.disabled = quota;
      const manual = ['Sağlayıcı ekranından teyitli', 'Tahmini'].includes(certainty.value);
      credits.required = checked.required = manual;
      cost.hidden = dateField.hidden = source.hidden = !manual;
      hint.textContent = certainty.value === 'Flow tarifesi' ?
        'Omni Flash 1.2 veya Veo 3.1 Lite için yayımlanan tarife. Hesap ekranındaki tutarı kontrol et.' : quota ?
        '0 Flow kredisi. Çıktı adedi kadar günlük görsel kotası kullanır. Kalan kotayı Flow hesabında kontrol et.' : '';
    };
    kind.addEventListener('change', update);
    certainty.addEventListener('change', () => {
      if (certainty.value === 'Flow tarifesi') {
        provider.value = 'Google Flow';
        model.value = 'Omni Flash 1.2';
        resolution.value = '720p';
      }
      update();
    });
    const read = () => ({
      provider:provider.value, model:certainty.value === 'Flow görsel kotası' ? flowModel.value : model.value,
      resolution:resolution.value, settings:settings.value,
      rationale:rationale.value, count:Number(count.value), seconds:Number(seconds.value), certainty:certainty.value,
      credits:credits.value, checked:checked.value, url:url.value
    });
    card.append(element('legend', 'Araç seçeneği'), studioField('Üretim aracı', provider), modelField, flowModelField,
      studioField('Çözünürlük', resolution), duration, studioField('Üretim adedi', count),
      studioField('Üretim ayarları', settings), studioField('Bu iş için neden uygun?', rationale),
      studioField('Fiyat durumu', certainty), hint, cost, dateField, source,
      studioButton('Seçeneği kaldır', () => {
        if (entries.length === 1) return;
        entries.splice(entries.indexOf(read), 1);
        kind.removeEventListener('change', update);
        card.remove();
        add.hidden = false;
      }));
    for (const [key, control] of Object.entries({provider, model, resolution, settings, rationale, count, seconds, certainty})) {
      if (initial[key] !== undefined) control.value = initial[key];
    }
    if (data.flow_image_models.includes(initial.model)) flowModel.value = initial.model;
    entries.push(read);
    options.append(card);
    add.hidden = entries.length >= 3;
    update();
  };
  if (seed.kind) kind.value = seed.kind;
  for (const option of seed.options || [kind.value === 'Görsel' ?
    {certainty:'Flow görsel kotası', model:data.flow_image_models[0]} : {}]) addOption(option);
  const save = studioForm('Teklifi onaya sun', async () => {
    await api('/api/uretim', {work:work.id, room:room.value, agent:agent.value, title:title.value,
      brief:brief.value, kind:kind.value, prepared_by:preparedBy.value, options:entries.map(read => read())});
    await showProduction(project);
  });
  save.form.append(studioField('Oda', room), studioField('Ajan', agent), studioField('İş adı', title),
    studioField('Üretim briefi', brief), studioField('Briefi hazırlayan', preparedBy), studioField('Çıktı türü', kind), options, add, save.action);
  draft.append(save.form);
  if (gemini) {
    const model = element('select');
    fillGeminiPicker(model, data.models, data.priced_models, seed.model);
    // M3-soru (2): ücretsiz katmanda (0 $) onay kutusu yok; sunucu ücretli model görürse kutu o zaman açılır.
    const consent = studioControl('input', {type:'checkbox'});
    const consentField = studioField('Seçilen model ücretli (maliyeti bu ekranda bilinmiyor): briefi araç önerisi için Gemini’ye göndermeyi onaylıyorum.', consent);
    consentField.hidden = true;
    model.addEventListener('change', () => { consentField.hidden = true; consent.checked = false; });
    let pendingSuggestion;
    const suggest = studioButton('Ajandan araç önerisi al', async () => {
      if (!brief.value.trim()) throw new Error('Önce üretim briefini yaz.');
      if (!consentField.hidden && !consent.checked) throw new Error('Ücretli çağrı için gönderim iznini işaretle.');
      if (!model.value) throw new Error('Kullanılabilir bir Gemini modeli seç.');
      const draft = {title:title.value, brief:brief.value, room:room.value, agent:agent.value, kind:kind.value, model:model.value};
      const fingerprint = JSON.stringify(draft) + consent.checked;
      if (pendingSuggestion?.fingerprint !== fingerprint) pendingSuggestion = {fingerprint, id:newRequestId()};
      let result;
      try {
        result = await api('/api/uretim-oneri', {work:work.id, ...draft, consent:consent.checked, request_id:pendingSuggestion.id});
      } catch (error) {
        if (error.data?.consent_required) { consentField.hidden = false; consent.focus(); }
        throw error;
      }
      if (panel.isConnected && byId('desk-dialog').open) await showProduction(project, {...draft, options:result.options, preparedBy:result.prepared_by});
    });
    draft.append(studioField('Gemini modeli', model), consentField, suggest);
  }
  panel.append(draft);
  const {jobs} = data.quotes.some(quote => quote.state === 'Elle üretim onaylandı' || quote.result?.state !== 'Tamamlandı')
    ? await api(queryPath('/api/ekip', {work:project.id})) : {jobs:[]};
  const selected = selectedId && data.quotes.find(quote => quote.id === selectedId);
  if (selected) {
    panel.append(studioButton('Tüm teklifleri göster', () => showProduction(project)), productionCard(selected, project, jobs));
    return;
  }
  for (const quote of data.quotes) panel.append(productionCard(quote, project, jobs));
}

function productionCredits(value, currency) {
  return value === null ? 'Maliyet doğrulanamadı' :
    new Intl.NumberFormat('tr-TR', {maximumFractionDigits:3}).format(value / 1000) + ' ' + currency;
}

function productionTargetControls(jobs, quote, initial = {}) {
  const section = element('div');
  const matching = jobs.filter(job => ['Açık','Düzeltme istendi'].includes(job.state) &&
    job.room === quote.room && (!quote.agent || job.agent === quote.agent));
  const job = studioSelect([['','Yalnız dosyayı sakla'], ...matching.map(item => [item.id,item.title])]);
  const operation = studioSelect([]);
  const field = studioField('Sonucun bağlanacağı işlem', operation);
  const update = () => {
    const selected = matching.find(item => item.id === job.value);
    const operations = selected?.operations || [];
    operation.replaceChildren(new Option('İşlem seç', ''), ...operations
      .filter(item => item.mode === 'manual' && item.state === 'Sonuç bekleniyor')
      .map(item => new Option(item.name + ' · deneme ' + item.attempt, item.id)));
    field.hidden = !operations.length;
    operation.required = Boolean(operations.length);
  };
  if (matching.some(item => item.id === initial.job)) job.value = initial.job;
  job.addEventListener('change', update);
  update();
  if ([...operation.options].some(item => item.value === initial.operation)) operation.value = initial.operation;
  section.append(studioField('Sonucun bağlanacağı ekip görevi', job), field,
    element('p', 'İşlemli görevde yalnız seçilen işlem tamamlanır. Teslimi tüm işlemler bitince ayrıca onaya sun.'));
  return {section, read: () => {
    const selected = matching.find(item => item.id === job.value);
    const step = selected?.operations?.find(item => item.id === operation.value);
    if (selected?.operations?.length && !step) throw new Error('Sonuç bekleyen dış araç işlemini seç.');
    return {job:job.value, job_version:selected?.versions[0]?.version || 0,
      operation:step?.id || '', operation_attempt:step?.attempt ?? ''};
  }};
}

function productionCard(quote, project, jobs) {
  const card = element('article', '', 'studio-record');
  card.append(element('h3', quote.title), element('p', quote.state + ' · ' + quote.kind + ' · ' +
    roomNames[quote.room] + (quote.agent ? ' / ' + quote.agent : '')), element('p', quote.brief));
  if (quote.prepared_by) card.append(element('p', 'Briefi hazırlayan · ' + quote.prepared_by));
  const change = async fields => {
    await api('/api/uretim-karar', {id:quote.id, ...fields});
    await showProduction(project);
  };
  for (const [index, option] of quote.options.entries()) {
    const item = element('div', '', 'studio-record');
    const cheaper = quote.options.filter(other => other.provider === option.provider &&
      other.count === option.count && other.seconds === option.seconds &&
      other.total !== null && option.total !== null && other.total < option.total);
    item.append(element('strong', option.provider + ' · ' + option.model + (quote.chosen === index ? ' · Seçildi' : '')),
      element('p', option.resolution + ' · ' + option.count + ' çıktı' + (option.seconds ? ' · ' + option.seconds + ' sn' : '')),
      element('p', productionCredits(option.total, option.currency) + ' · ' + option.certainty +
        (option.checked ? ' · ' + option.checked : '')),
      element('p', option.settings), element('p', option.rationale));
    if (option.quota) item.append(element('p', option.quota.label + ' · ' + option.quota.count +
      ' görsel. Kalan kota Flow hesabından kontrol edilir.'));
    if (cheaper.length) {
      const alternative = cheaper.reduce((best, other) => other.total < best.total ? other : best);
      item.append(element('p', 'Daha düşük kredi · ' + alternative.model + ' · ' +
        productionCredits(alternative.total, alternative.currency) + ' · ' + alternative.rationale));
    }
    if (option.source) item.append(studioLink('Fiyat kaynağını aç', option.source));
    if (quote.state === 'Onay bekliyor' && option.total !== null) {
      const confirm = studioControl('input', {type:'checkbox', required:true});
      const approve = studioForm('Bu seçeneği onayla', () => change({action:'approve', option:index, confirmed:confirm.checked}));
      approve.form.append(studioField(option.quota ? 'Aracı, ayarları ve günlük kotadan kullanılacak görsel adedini onaylıyorum.' :
        'Aracı, ayarları ve toplam kredi tavanını onaylıyorum.', confirm), approve.action);
      item.append(approve.form);
    }
    card.append(item);
  }
  if (quote.state === 'Elle üretim onaylandı') {
    const option = quote.options[quote.chosen];
    const pages = {'Google Flow':'https://labs.google/fx/tools/flow', 'Kling AI':'https://klingai.com/', 'Higgsfield':'https://higgsfield.ai/'};
    card.append(studioLink(option.provider + ' ekranını aç', pages[option.provider]));
    const file = studioControl('input', {type:'file', required:true,
      accept:(quote.kind === 'Video' ? 'video/*' : 'image/*') + ',.zip'});
    const actual = studioControl('input', {type:'number', min:0, max:20000000, step:'0.001', required:true, value:option.quota ? '0' : ''});
    const target = productionTargetControls(jobs, quote);
    const save = studioForm('Üretim sonucunu kaydet', async () => {
      const picked = file.files[0];
      if (!picked || picked.size > 256 * 1024 * 1024) throw new Error('En fazla 256 MB boyutunda bir sonuç dosyası seç.');
      const response = await fetch(queryPath('/api/eser-dosya', {work:project.id, name:picked.name, quote:quote.id, actual:actual.value,
        ...target.read()}), {
        method:'POST', headers:{Authorization:'Bearer ' + token, 'Content-Type':'application/octet-stream'}, body:picked
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error);
      await showProduction(project);
    });
    save.form.append(studioField('Sonuç dosyası (birden fazla çıktı için ZIP)', file),
      studioField(option.quota ? 'Harcanan Flow kredisi' : 'Harcanan toplam kredi', actual));
    save.form.append(target.section);
    save.form.append(save.action);
    card.append(save.form);
  }
  if (['Onay bekliyor', 'Elle üretim onaylandı'].includes(quote.state)) {
    card.append(studioButton('Teklifi iptal et', () => change({action:'cancel'})));
  }
  if (quote.asset) {
    card.append(element('p', 'Harcanan · ' + productionCredits(quote.actual, quote.options[quote.chosen].currency)),
      studioButton(quote.asset_name + ' · İndir', () => downloadWorkAsset(quote.asset, quote.asset_name)));
  }
  if (quote.result && quote.result.state !== 'Tamamlandı') {
    card.append(element('p', quote.result.state + ' · ' + quote.result.error));
    if (quote.result.state !== 'Alınıyor' && quote.result.state !== 'Yükleme kesildi') {
      const target = productionTargetControls(jobs, quote, quote.result);
      const recover = studioForm('Yerel kaydı ve işlem bağlantısını tamamla', async () => {
        const payload = {id:quote.id, ...(quote.result.linked ? {} : target.read())};
        const result = await api('/api/uretim-sonuc-bagla', payload);
        if (result.error) notify(result.error, true);
        await showProduction(project);
      });
      if (!quote.result.linked) recover.form.append(target.section);
      recover.form.append(recover.action);
      card.append(recover.form);
    }
  }
  return card;
}
