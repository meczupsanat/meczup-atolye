'use strict';
// GEL-006: Free personal Meczup conversation. Never POST a task from this module.
let meczupChatDraft = '';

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
  const planOptions = (await api('/api/meczup-sohbet-planlar')).items;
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
  const checkRequest=async requestId=>{
    const result=await api(queryPath('/api/meczup-sohbet-durum',{request_id:requestId}));
    if(result.status==='done') {
      notify('Önceki Meczup yanıtı kayıtlı. Sohbet yeniden gösteriliyor.');
      await showMeczupChat();
    } else if(result.status==='pending') {
      notify('İstek hâlâ işleniyor. Aynı ücretli istek yeniden başlatılmadı.');
    } else if(result.status==='uncertain') {
      notify('İstek sonucu belirsiz. Yeniden ücretlendirme otomatik yapılmayacak.',true);
    } else {
      notify(result.message||'Sohbet isteği bulunamadı.',true);
    }
  };
  if (state.unresolved_requests?.length) {
    const pending=element('details');
    pending.append(element('summary','Yarım kalan / sonucu belirsiz Meczup istekleri · '+
      state.unresolved_requests.length));
    for(const row of state.unresolved_requests) {
      const item=element('div','','studio-record');
      item.append(element('p',(row.state==='pending'?'İşleniyor':'Sonucu belirsiz')+
        ' · '+row.request_id.slice(-8)+' · '+row.created),
        studioButton('Bu isteğin durumunu kontrol et',()=>checkRequest(row.request_id)));
      pending.append(item);
    }
    panel.append(pending);
  }

  const mode=studioSelect([...(state.gemini?[['gemini','Gemini · gerçek serbest sohbet']]:[]),
    ['local','Yerel kayıt · yapay zekâ yanıtı yok']]);
  const model=studioSelect([]);
  if (state.gemini) fillGeminiPicker(model,state.models,state.priced_models,'');
  const shared=studioControl('input',{type:'checkbox',checked:false});
  const includePlan=studioControl('input',{type:'checkbox',checked:false});
  const planPicker=studioSelect(planOptions.map(item=>
    [item.plan,item.work_title+' · '+item.title]));
  const chosenPlan=()=>planOptions.find(item=>item.plan===planPicker.value);
  const message=studioControl('textarea',{rows:3,maxLength:4000,required:true,
    value:seed || meczupChatDraft,placeholder:'Meczup’la konuş… Burada yazdıkların kendiliğinden talimat olmaz.'});
  message.setAttribute('aria-label','Meczup’a sohbet mesajı');
  const consentDetails=element('details');
  consentDetails.append(element('summary','Model ve paylaşılacak bağlam ayarları'));
  const shareLabel=element('label');
  shareLabel.append(shared,document.createTextNode(' Mevcut eser, güncel karar ve görev özetimi de önizleyerek ekle'));
  consentDetails.append(studioField('Sohbet kipi',mode),
    studioField('Gemini modeli',model),shareLabel);
  if(planOptions.length) {
    const planLabel=element('label');
    planLabel.append(includePlan,document.createTextNode(
      ' Seçtiğim planın yalnızca güncel durumunu (oda/ajan/teslim onayı) bu sohbetin Gemini önizlemesine ekle'));
    const localReport=element('section','','studio-record');
    const viewStatus=studioButton('Seçili planın durumunu önce yerelde göster',async()=>{
      const selected=chosenPlan();
      if(!selected)throw new Error('Önce onaylı Meczup planını seç.');
      const report=await api(queryPath('/api/meczup-plan-rapor',
        {work:selected.work,plan:selected.plan}));
      localReport.replaceChildren(
        element('strong',report.title+' · '+report.state),
        element('p',report.completed+' / '+report.total+' aşama bağımsız denetimle onaylandı.'),
        element('p','Sıradaki karar: '+report.next_action),
        element('p','Bu yerel kontrol Gemini kredisi harcamaz; dosya/ses/video içeriğini analiz etmez.'));
      for(const stage of report.stages)
        localReport.append(element('p',(stage.index+1)+'. '+stage.room+
          ' → '+stage.agent+' · '+stage.state+
          (stage.version?' · teslim v'+stage.version:'')+
          (stage.review?' · denetim: '+stage.review.verdict:'')));
    });
    consentDetails.append(studioField('Sohbette konuşmak istediğin onaylı plan',planPicker),
      planLabel,viewStatus,localReport,
      element('p','Modelle paylaşım varsayılan kapalı. Açarsan yalnız planın oda/ajan, sürüm ve denetim durumları gider; dosyalar, notlar ve gerçek medya içeriği gitmez.'));
  } else {
    consentDetails.append(element('p','Henüz onaylanmış çok odalı bir Meczup planı yok. Normal sohbeti sürdürebilirsin.'));
  }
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
    const chosen=chosenPlan();
    if(includePlan.checked&&!chosen)
      throw new Error('Sohbete eklenecek onaylı Meczup planını seç.');
    const payload={mode:mode.value,model:model.value,message:typed,
      include_shared:shared.checked,include_plan_status:includePlan.checked,
      ...(includePlan.checked?{plan_work:chosen.work,plan_id:chosen.plan}:{}),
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
    const check=studioButton('Bu gönderimin durumunu kontrol et',()=>checkRequest(payload.request_id));
    const cancel=studioButton('Sohbete dön',()=>{clearReview();message.focus()});
    preview.replaceChildren(element('strong','Bu bir SOHBET; görev veya talimat oluşturulmaz.'),
      element('p',review.model+' · '+review.history_count+' önceki tur · '+
        (review.shared_summary?'Ortak eser/hafıza özeti dahil':'Ortak çalışma kayıtları dahil değil')),
      element('p',review.plan_summary?
        'Onaylı plan durumu eklenecek: '+review.plan_summary.plan+
        ' · '+review.plan_summary.aşama+'/'+review.plan_summary.toplam+' denetimli aşama':
        'Onaylı plan durumları paylaşılmayacak.'),
      element('p',review.cost),details,sendNow,check,cancel);
    preview.hidden=false;
  });
  const edit=()=>{meczupChatDraft=message.value;clearReview()};
  for(const e of [message,mode,model,shared,includePlan,planPicker])
    e.addEventListener('input',edit);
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
  const planTask=studioButton('Bu konuşmadan çok odalı plan taslağı hazırla',()=>{
    const excerpt=state.turns.slice(-8).map(t=>'Sen: '+t.message+'\nMeczup: '+t.answer).join('\n\n');
    showMeczupPlan(excerpt || message.value);
  });
  bottom.append(transcriptDraft,directTask,planTask);
  send.form.classList.add('chat-composer');
  send.form.append(consentDetails,status,preview,message,send.action);
  panel.append(send.form,bottom);
  transcript.scrollTop=transcript.scrollHeight;
  message.focus();
}
