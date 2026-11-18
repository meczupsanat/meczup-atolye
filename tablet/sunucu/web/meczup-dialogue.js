'use strict';
// GEL-006: Free personal Meczup conversation. Never POST a task from this module.
let meczupChatDraft = '';

// Only a standalone affirmative phrase opens an editable draft.
function meczupExplicitTaskCommand(value) {
  const message = String(value || '').trim().toLocaleLowerCase('tr-TR')
    .replace(/\s+/g, ' ').replace(/[.!?…]+$/u, '').trim();
  const subject = '(?:bunu|bu konuşmayı|konuştuklarımızı|konuştuğumuz konuyu|' +
    'konuşup kararlaştırdığımız şeyi|kararlaştırdığımızı|kararlaştırdığımız şeyi|' +
    'anlaştığımız konuyu|üzerinde anlaştığımız konuyu)';
  const asTask = new RegExp('^' + subject +
    '\\s+(?:bir\\s+)?(?:talimat|görev)\\s+olarak\\s+(?:al|kaydet|hazırla) {
  const chosen = String(text || '').trim().slice(0, 4000);
  if (!chosen) throw new Error('Talimatlaştırılacak metni veya cümleyi seç.');
  // No /api/gorev call here. Existing task form remains the approval gate.
  setTaskTarget('');
  byId('task-work').value = '';
  byId('title').value = chosen.split('\n')[0].slice(0, 90);
  byId('brief').value = chosen;
  byId('task-context-preview').hidden = true;
  showComposer(true);
  byId('brief').focus();
}

function chosenTextFrom(node, fallback) {
  const selection = window.getSelection();
  if (selection && selection.rangeCount && selection.toString().trim() &&
      node.contains(selection.anchorNode) && node.contains(selection.focusNode)) {
    return selection.toString().trim().slice(0, 4000);
  }
  return String(fallback || '').slice(0, 4000);
}

async function showMeczupChat(seed = '') {
  const state = await api('/api/meczup-sohbet');
  const panel = studioSection('Meczup · Sohbet', 'chat');
  panel.append(element('p','Burada normal konuşabilirsin; selam vermek görev başlatmaz. ' +
    'Bir cümleyi seçebilir ya da sohbete “Bunu talimat olarak al” yazabilirsin. Bu yalnız taslak açar; görevi sen gönderirsin.'));
  const transcript = element('div','', 'studio-transcript chat-transcript meczup-dialogue');
  transcript.setAttribute('role','log');
  transcript.setAttribute('aria-label','Meczup sohbet geçmişi');
  transcript.tabIndex = 0;

  const renderTurn = (label, content, mode) => {
    const card = element('article','', 'meczup-dialogue-turn');
    const header=element('strong',label,'meczup-dialogue-label');
    const body=element('p',content,'meczup-dialogue-text');
    body.style.whiteSpace = 'pre-wrap';
    const turnToTask=studioButton('Bu metinden talimat taslağı hazırla',() =>
      meczupTaskDraft(chosenTextFrom(body,content)));
    card.append(header,body,turnToTask);
    transcript.append(card);
    return card;
  };
  if (!state.turns.length) transcript.append(element('p','Henüz sohbet yok. İstersen “merhaba” diye başlayabilirsin.'));
  for (const turn of state.turns) {
    renderTurn('Sen',turn.message);
    renderTurn('Meczup'+(turn.mode==='local'?' · yerel kayıt':''),turn.answer);
  }
  panel.append(transcript);

  const mode=studioSelect([...(state.gemini?[['gemini','Gemini · gerçek serbest sohbet']]:[]),
    ['local','Yerel kayıt · yapay zekâ yanıtı yok']]);
  const model=studioSelect([]);
  if (state.gemini) fillGeminiPicker(model,state.models,state.priced_models,'');
  const shared=studioControl('input',{type:'checkbox',checked:true});
  const message=studioControl('textarea',{rows:3,maxLength:4000,required:true,
    value:seed || meczupChatDraft,placeholder:'Meczup’la konuş… Burada yazdıkların kendiliğinden talimat olmaz.'});
  message.setAttribute('aria-label','Meczup’a sohbet mesajı');
  const consentDetails=element('details');
  consentDetails.append(element('summary','Model ve paylaşılacak bağlam ayarları'));
  const shareLabel=element('label');
  shareLabel.append(shared,document.createTextNode(' Mevcut eser, güncel karar ve görev özetimi de önizleyerek ekle'));
  consentDetails.append(studioField('Sohbet kipi',mode),
    studioField('Gemini modeli',model),shareLabel);
  if (!state.gemini) consentDetails.append(element('p','Gemini bağlantısı bu cihazda kapalı. Yerel kip yalnız mesajı kaydeder; yapay zekâ sohbeti taklit etmez.'));
  else consentDetails.append(element('p','Dış modele gidecek içerik her mesajda ayrı gösterilir. '
    +'Dosya içerikleri, imzalama anahtarı ve gizli erişim bilgileri buradan alınmaz.'));
  const preview=element('section','', 'chat-review');
  preview.hidden=true;
  const status=element('p','', 'chat-status');status.setAttribute('role','status');
  const refresh=async()=>{
    meczupChatDraft='';
    await showMeczupChat();
  };
  let reviewVersion=0;
  const clearReview=()=>{reviewVersion++;preview.hidden=true;preview.replaceChildren()};
  const send=studioForm('Meczup’a sohbet mesajı gönder',async()=>{
    const typed=message.value.trim();
    if(!typed)return;
    if (meczupExplicitTaskCommand(typed)) {
      // A UI command is not a paid Gemini message and NEVER posts /api/gorev.
      meczupTaskDraft(meczupConversationTaskDraft(state.turns));
      notify('Konuşma talimat TASLAĞINA aktarıldı. Metni, eseri ve odayı inceleyip ayrıca gönder.');
      return;
    }
    meczupChatDraft=typed;
    const payload={mode:mode.value,model:model.value,message:typed,include_shared:shared.checked,
      request_id:newRequestId()};
    if(payload.mode==='local'){
      status.textContent='Yerel mesaj kaydediliyor…';
      try {await api('/api/meczup-sohbet',payload);await refresh()}
      finally {status.textContent=''}
      return;
    }
    if(!payload.model)throw new Error('Kullanılabilir bir Gemini modeli seç.');
    const version=++reviewVersion;
    status.textContent='Sohbet bağlamı hazırlanıyor…';
    let review;
    try{review=await api('/api/meczup-sohbet-onizle',payload)}
    finally{status.textContent=''}
    if(version!==reviewVersion || !panel.isConnected || panel.hidden)return;
    const details=element('details');
    details.append(element('summary','Gemini’ye gidecek bağlamı ve konuşma geçmişini oku'),
      element('pre',review.prompt,'studio-preview'));
    const sendNow=studioButton('Bu içeriği Gemini’ye gönder',async()=>{
      sendNow.disabled=true;
      status.textContent='Meczup yanıtlıyor…';
      try{await api('/api/meczup-sohbet',{...payload,approval:review.approval,consent:true});await refresh()}
      finally{status.textContent='';sendNow.disabled=false}
    });
    const cancel=studioButton('Sohbete dön',()=>{clearReview();message.focus()});
    preview.replaceChildren(element('strong','Bu bir SOHBET; görev veya talimat oluşturulmaz.'),
      element('p',review.model+' · '+review.history_count+' önceki tur · '+
        (review.shared_summary?'Ortak eser/hafıza özeti dahil':'Ortak çalışma kayıtları dahil değil')),
      element('p',review.cost),details,sendNow,cancel);
    preview.hidden=false;
  });
  const edit=()=>{meczupChatDraft=message.value;clearReview()};
  for(const e of [message,mode,model,shared])e.addEventListener('input',edit);
  mode.addEventListener('change',()=>{model.disabled=mode.value!=='gemini';clearReview()});
  model.disabled=mode.value!=='gemini';
  message.addEventListener('keydown',event=>{
    if(event.key==='Enter'&&(event.ctrlKey||event.metaKey)&&!event.isComposing){
      event.preventDefault();send.form.requestSubmit();
    }
  });
  const bottom=element('div','', 'studio-row');
  const transcriptDraft=studioButton('Bu konuşmadan talimat taslağı hazırla',()=>{
    if(!state.turns.length)throw new Error('Henüz talimata dönüştürülecek bir konuşma yok.');
    const excerpt=state.turns.slice(-8).map(t=>'Sen: '+t.message+'\nMeczup: '+t.answer).join('\n\n');
    meczupTaskDraft(excerpt);
  });
  const directTask=studioButton('Doğrudan yeni talimat ver',()=>meczupTaskDraft(message.value));
  bottom.append(transcriptDraft,directTask);
  send.form.classList.add('chat-composer');
  send.form.append(consentDetails,status,preview,message,send.action);
  panel.append(send.form,bottom);
  transcript.scrollTop=transcript.scrollHeight;
  message.focus();
}
, 'u');
  const convert = new RegExp('^' + subject +
    '\\s+(?:göreve|talimata)\\s+(?:dönüştür|çevir) {
  const chosen = String(text || '').trim().slice(0, 4000);
  if (!chosen) throw new Error('Talimatlaştırılacak metni veya cümleyi seç.');
  // No /api/gorev call here. Existing task form remains the approval gate.
  setTaskTarget('');
  byId('task-work').value = '';
  byId('title').value = chosen.split('\n')[0].slice(0, 90);
  byId('brief').value = chosen;
  byId('task-context-preview').hidden = true;
  showComposer(true);
  byId('brief').focus();
}

function chosenTextFrom(node, fallback) {
  const selection = window.getSelection();
  if (selection && selection.rangeCount && selection.toString().trim() &&
      node.contains(selection.anchorNode) && node.contains(selection.focusNode)) {
    return selection.toString().trim().slice(0, 4000);
  }
  return String(fallback || '').slice(0, 4000);
}

async function showMeczupChat(seed = '') {
  const state = await api('/api/meczup-sohbet');
  const panel = studioSection('Meczup · Sohbet', 'chat');
  panel.append(element('p','Burada normal konuşabilirsin; selam vermek görev başlatmaz. ' +
    'Bir cümleyi seçerek veya üzerinde anlaştığımız konuşmayı aktararak ayrıca talimat hazırlayabilirsin.'));
  const transcript = element('div','', 'studio-transcript chat-transcript meczup-dialogue');
  transcript.setAttribute('role','log');
  transcript.setAttribute('aria-label','Meczup sohbet geçmişi');
  transcript.tabIndex = 0;

  const renderTurn = (label, content, mode) => {
    const card = element('article','', 'meczup-dialogue-turn');
    const header=element('strong',label,'meczup-dialogue-label');
    const body=element('p',content,'meczup-dialogue-text');
    body.style.whiteSpace = 'pre-wrap';
    const turnToTask=studioButton('Bu metinden talimat taslağı hazırla',() =>
      meczupTaskDraft(chosenTextFrom(body,content)));
    card.append(header,body,turnToTask);
    transcript.append(card);
    return card;
  };
  if (!state.turns.length) transcript.append(element('p','Henüz sohbet yok. İstersen “merhaba” diye başlayabilirsin.'));
  for (const turn of state.turns) {
    renderTurn('Sen',turn.message);
    renderTurn('Meczup'+(turn.mode==='local'?' · yerel kayıt':''),turn.answer);
  }
  panel.append(transcript);

  const mode=studioSelect([...(state.gemini?[['gemini','Gemini · gerçek serbest sohbet']]:[]),
    ['local','Yerel kayıt · yapay zekâ yanıtı yok']]);
  const model=studioSelect([]);
  if (state.gemini) fillGeminiPicker(model,state.models,state.priced_models,'');
  const shared=studioControl('input',{type:'checkbox',checked:true});
  const message=studioControl('textarea',{rows:3,maxLength:4000,required:true,
    value:seed || meczupChatDraft,placeholder:'Meczup’la konuş… Burada yazdıkların kendiliğinden talimat olmaz.'});
  message.setAttribute('aria-label','Meczup’a sohbet mesajı');
  const consentDetails=element('details');
  consentDetails.append(element('summary','Model ve paylaşılacak bağlam ayarları'));
  const shareLabel=element('label');
  shareLabel.append(shared,document.createTextNode(' Mevcut eser, güncel karar ve görev özetimi de önizleyerek ekle'));
  consentDetails.append(studioField('Sohbet kipi',mode),
    studioField('Gemini modeli',model),shareLabel);
  if (!state.gemini) consentDetails.append(element('p','Gemini bağlantısı bu cihazda kapalı. Yerel kip yalnız mesajı kaydeder; yapay zekâ sohbeti taklit etmez.'));
  else consentDetails.append(element('p','Dış modele gidecek içerik her mesajda ayrı gösterilir. '
    +'Dosya içerikleri, imzalama anahtarı ve gizli erişim bilgileri buradan alınmaz.'));
  const preview=element('section','', 'chat-review');
  preview.hidden=true;
  const status=element('p','', 'chat-status');status.setAttribute('role','status');
  const refresh=async()=>{
    meczupChatDraft='';
    await showMeczupChat();
  };
  let reviewVersion=0;
  const clearReview=()=>{reviewVersion++;preview.hidden=true;preview.replaceChildren()};
  const send=studioForm('Meczup’a sohbet mesajı gönder',async()=>{
    const typed=message.value.trim();
    if(!typed)return;
    meczupChatDraft=typed;
    const payload={mode:mode.value,model:model.value,message:typed,include_shared:shared.checked,
      request_id:newRequestId()};
    if(payload.mode==='local'){
      status.textContent='Yerel mesaj kaydediliyor…';
      try {await api('/api/meczup-sohbet',payload);await refresh()}
      finally {status.textContent=''}
      return;
    }
    if(!payload.model)throw new Error('Kullanılabilir bir Gemini modeli seç.');
    const version=++reviewVersion;
    status.textContent='Sohbet bağlamı hazırlanıyor…';
    let review;
    try{review=await api('/api/meczup-sohbet-onizle',payload)}
    finally{status.textContent=''}
    if(version!==reviewVersion || !panel.isConnected || panel.hidden)return;
    const details=element('details');
    details.append(element('summary','Gemini’ye gidecek bağlamı ve konuşma geçmişini oku'),
      element('pre',review.prompt,'studio-preview'));
    const sendNow=studioButton('Bu içeriği Gemini’ye gönder',async()=>{
      sendNow.disabled=true;
      status.textContent='Meczup yanıtlıyor…';
      try{await api('/api/meczup-sohbet',{...payload,approval:review.approval,consent:true});await refresh()}
      finally{status.textContent='';sendNow.disabled=false}
    });
    const cancel=studioButton('Sohbete dön',()=>{clearReview();message.focus()});
    preview.replaceChildren(element('strong','Bu bir SOHBET; görev veya talimat oluşturulmaz.'),
      element('p',review.model+' · '+review.history_count+' önceki tur · '+
        (review.shared_summary?'Ortak eser/hafıza özeti dahil':'Ortak çalışma kayıtları dahil değil')),
      element('p',review.cost),details,sendNow,cancel);
    preview.hidden=false;
  });
  const edit=()=>{meczupChatDraft=message.value;clearReview()};
  for(const e of [message,mode,model,shared])e.addEventListener('input',edit);
  mode.addEventListener('change',()=>{model.disabled=mode.value!=='gemini';clearReview()});
  model.disabled=mode.value!=='gemini';
  message.addEventListener('keydown',event=>{
    if(event.key==='Enter'&&(event.ctrlKey||event.metaKey)&&!event.isComposing){
      event.preventDefault();send.form.requestSubmit();
    }
  });
  const bottom=element('div','', 'studio-row');
  const transcriptDraft=studioButton('Bu konuşmadan talimat taslağı hazırla',()=>{
    if(!state.turns.length)throw new Error('Henüz talimata dönüştürülecek bir konuşma yok.');
    const excerpt=state.turns.slice(-8).map(t=>'Sen: '+t.message+'\nMeczup: '+t.answer).join('\n\n');
    meczupTaskDraft(excerpt);
  });
  const directTask=studioButton('Doğrudan yeni talimat ver',()=>meczupTaskDraft(message.value));
  bottom.append(transcriptDraft,directTask);
  send.form.classList.add('chat-composer');
  send.form.append(consentDetails,status,preview,message,send.action);
  panel.append(send.form,bottom);
  transcript.scrollTop=transcript.scrollHeight;
  message.focus();
}
, 'u');
  return asTask.test(message) || convert.test(message) ||
    /^bu konuşmadan\s+(?:bir\s+)?(?:talimat|görev)\s+(?:çıkar|hazırla)$/u.test(message);
}

function meczupConversationTaskDraft(turns) {
  if (!Array.isArray(turns) || !turns.length) {
    throw new Error('Önce Meczup’la konuş veya doğrudan yeni talimat ver.');
  }
  const excerpt = turns.slice(-6).map(turn =>
    'Sen: ' + String(turn.message || '').slice(0, 1400) +
    '\nMeczup: ' + String(turn.answer || '').slice(0, 1400)).join('\n\n');
  return ('Meczup ile kararlaştırılan görev taslağı. Kapsamı, eseri ve ilgili odayı ' +
    'göndermeden önce düzenle. Bu geçmiş henüz bir görev değildir.\n\n' +
    excerpt.slice(-3700)).slice(0, 4000);
}

function meczupTaskDraft(text) {
  const chosen = String(text || '').trim().slice(0, 4000);
  if (!chosen) throw new Error('Talimatlaştırılacak metni veya cümleyi seç.');
  // No /api/gorev call here. Existing task form remains the approval gate.
  setTaskTarget('');
  byId('task-work').value = '';
  byId('title').value = chosen.split('\n')[0].slice(0, 90);
  byId('brief').value = chosen;
  byId('task-context-preview').hidden = true;
  showComposer(true);
  byId('brief').focus();
}

function chosenTextFrom(node, fallback) {
  const selection = window.getSelection();
  if (selection && selection.rangeCount && selection.toString().trim() &&
      node.contains(selection.anchorNode) && node.contains(selection.focusNode)) {
    return selection.toString().trim().slice(0, 4000);
  }
  return String(fallback || '').slice(0, 4000);
}

async function showMeczupChat(seed = '') {
  const state = await api('/api/meczup-sohbet');
  const panel = studioSection('Meczup · Sohbet', 'chat');
  panel.append(element('p','Burada normal konuşabilirsin; selam vermek görev başlatmaz. ' +
    'Bir cümleyi seçerek veya üzerinde anlaştığımız konuşmayı aktararak ayrıca talimat hazırlayabilirsin.'));
  const transcript = element('div','', 'studio-transcript chat-transcript meczup-dialogue');
  transcript.setAttribute('role','log');
  transcript.setAttribute('aria-label','Meczup sohbet geçmişi');
  transcript.tabIndex = 0;

  const renderTurn = (label, content, mode) => {
    const card = element('article','', 'meczup-dialogue-turn');
    const header=element('strong',label,'meczup-dialogue-label');
    const body=element('p',content,'meczup-dialogue-text');
    body.style.whiteSpace = 'pre-wrap';
    const turnToTask=studioButton('Bu metinden talimat taslağı hazırla',() =>
      meczupTaskDraft(chosenTextFrom(body,content)));
    card.append(header,body,turnToTask);
    transcript.append(card);
    return card;
  };
  if (!state.turns.length) transcript.append(element('p','Henüz sohbet yok. İstersen “merhaba” diye başlayabilirsin.'));
  for (const turn of state.turns) {
    renderTurn('Sen',turn.message);
    renderTurn('Meczup'+(turn.mode==='local'?' · yerel kayıt':''),turn.answer);
  }
  panel.append(transcript);

  const mode=studioSelect([...(state.gemini?[['gemini','Gemini · gerçek serbest sohbet']]:[]),
    ['local','Yerel kayıt · yapay zekâ yanıtı yok']]);
  const model=studioSelect([]);
  if (state.gemini) fillGeminiPicker(model,state.models,state.priced_models,'');
  const shared=studioControl('input',{type:'checkbox',checked:true});
  const message=studioControl('textarea',{rows:3,maxLength:4000,required:true,
    value:seed || meczupChatDraft,placeholder:'Meczup’la konuş… Burada yazdıkların kendiliğinden talimat olmaz.'});
  message.setAttribute('aria-label','Meczup’a sohbet mesajı');
  const consentDetails=element('details');
  consentDetails.append(element('summary','Model ve paylaşılacak bağlam ayarları'));
  const shareLabel=element('label');
  shareLabel.append(shared,document.createTextNode(' Mevcut eser, güncel karar ve görev özetimi de önizleyerek ekle'));
  consentDetails.append(studioField('Sohbet kipi',mode),
    studioField('Gemini modeli',model),shareLabel);
  if (!state.gemini) consentDetails.append(element('p','Gemini bağlantısı bu cihazda kapalı. Yerel kip yalnız mesajı kaydeder; yapay zekâ sohbeti taklit etmez.'));
  else consentDetails.append(element('p','Dış modele gidecek içerik her mesajda ayrı gösterilir. '
    +'Dosya içerikleri, imzalama anahtarı ve gizli erişim bilgileri buradan alınmaz.'));
  const preview=element('section','', 'chat-review');
  preview.hidden=true;
  const status=element('p','', 'chat-status');status.setAttribute('role','status');
  const refresh=async()=>{
    meczupChatDraft='';
    await showMeczupChat();
  };
  let reviewVersion=0;
  const clearReview=()=>{reviewVersion++;preview.hidden=true;preview.replaceChildren()};
  const send=studioForm('Meczup’a sohbet mesajı gönder',async()=>{
    const typed=message.value.trim();
    if(!typed)return;
    meczupChatDraft=typed;
    const payload={mode:mode.value,model:model.value,message:typed,include_shared:shared.checked,
      request_id:newRequestId()};
    if(payload.mode==='local'){
      status.textContent='Yerel mesaj kaydediliyor…';
      try {await api('/api/meczup-sohbet',payload);await refresh()}
      finally {status.textContent=''}
      return;
    }
    if(!payload.model)throw new Error('Kullanılabilir bir Gemini modeli seç.');
    const version=++reviewVersion;
    status.textContent='Sohbet bağlamı hazırlanıyor…';
    let review;
    try{review=await api('/api/meczup-sohbet-onizle',payload)}
    finally{status.textContent=''}
    if(version!==reviewVersion || !panel.isConnected || panel.hidden)return;
    const details=element('details');
    details.append(element('summary','Gemini’ye gidecek bağlamı ve konuşma geçmişini oku'),
      element('pre',review.prompt,'studio-preview'));
    const sendNow=studioButton('Bu içeriği Gemini’ye gönder',async()=>{
      sendNow.disabled=true;
      status.textContent='Meczup yanıtlıyor…';
      try{await api('/api/meczup-sohbet',{...payload,approval:review.approval,consent:true});await refresh()}
      finally{status.textContent='';sendNow.disabled=false}
    });
    const cancel=studioButton('Sohbete dön',()=>{clearReview();message.focus()});
    preview.replaceChildren(element('strong','Bu bir SOHBET; görev veya talimat oluşturulmaz.'),
      element('p',review.model+' · '+review.history_count+' önceki tur · '+
        (review.shared_summary?'Ortak eser/hafıza özeti dahil':'Ortak çalışma kayıtları dahil değil')),
      element('p',review.cost),details,sendNow,cancel);
    preview.hidden=false;
  });
  const edit=()=>{meczupChatDraft=message.value;clearReview()};
  for(const e of [message,mode,model,shared])e.addEventListener('input',edit);
  mode.addEventListener('change',()=>{model.disabled=mode.value!=='gemini';clearReview()});
  model.disabled=mode.value!=='gemini';
  message.addEventListener('keydown',event=>{
    if(event.key==='Enter'&&(event.ctrlKey||event.metaKey)&&!event.isComposing){
      event.preventDefault();send.form.requestSubmit();
    }
  });
  const bottom=element('div','', 'studio-row');
  const transcriptDraft=studioButton('Bu konuşmadan talimat taslağı hazırla',()=>{
    if(!state.turns.length)throw new Error('Henüz talimata dönüştürülecek bir konuşma yok.');
    const excerpt=state.turns.slice(-8).map(t=>'Sen: '+t.message+'\nMeczup: '+t.answer).join('\n\n');
    meczupTaskDraft(excerpt);
  });
  const directTask=studioButton('Doğrudan yeni talimat ver',()=>meczupTaskDraft(message.value));
  bottom.append(transcriptDraft,directTask);
  send.form.classList.add('chat-composer');
  send.form.append(consentDetails,status,preview,message,send.action);
  panel.append(send.form,bottom);
  transcript.scrollTop=transcript.scrollHeight;
  message.focus();
}

// Node regression exports only. No browser permission or external connector.
if (typeof module !== 'undefined' && module.exports) {
  module.exports = {meczupExplicitTaskCommand, meczupConversationTaskDraft};
}
