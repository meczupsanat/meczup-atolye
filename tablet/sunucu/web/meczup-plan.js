'use strict';
// GEL-011: Plan creation is an explicit owner action. Conversation never creates jobs.
async function showMeczupPlan(seed = '', source = null, selectedWork = '') {
  if (isPhone) throw new Error('Çok odalı planı ana cihazda hazırla.');
  const library = await api('/api/eserler');
  const works = library.works.map(work => ({
    ...work,
    allowed: Array.isArray(work.rooms) ? work.rooms : JSON.parse(work.rooms)
  })).filter(work => work.allowed.length >= 2);
  const panel = studioSection('Meczup · Çok odalı çalışma planı');
  panel.append(element('p',
    'Normal sohbet burada göreve dönüşmez. Plan yalnız senin seçtiğin oda ve ajanlarla hazırlanır. '
    +'Önizleme onaylanınca sadece ilk ekip işi açılır; sonraki oda önceki teslim onaylandığında açılır.'));
  if (!works.length) {
    panel.append(element('p','En az iki odası açık bir eser gerekiyor. Yeni eser açarken odalar türüne göre otomatik seçilir.'),
      studioButton('Eser aç / odaları düzenle', () => showWorks()));
    return;
  }
  const labelRoom = key => (typeof roomNames !== 'undefined' && roomNames[key]) || key;
  const workPicker = studioSelect(works.map(work=>[work.id,work.title]));
  if (source || selectedWork) workPicker.value = source?.work || selectedWork;
  const planTitle = studioControl('input',{maxLength:120,required:true,
      value:String(seed || '').split('\n')[0].slice(0,120)});
  const goal = studioControl('textarea',{rows:4,maxLength:2000,required:true,
      value:String(seed || '').slice(0,2000),
      placeholder:'Sohbetten kararlaştırılan hedef veya açık iş tanımı…'});
  const rows = element('div','', 'studio-list');
  const review = element('section','','studio-review');
  review.hidden = true;
  let requestId = newRequestId();
  const invalidate = () => {
    requestId = newRequestId();
    review.hidden = true;
    review.replaceChildren();
  };
  const currentWork = () => works.find(item=>item.id===workPicker.value);
  const addStep = (initial={}) => {
    if (rows.children.length >= 8) throw new Error('En fazla sekiz oda adımı seç.');
    const row = element('section','', 'studio-record meczup-plan-stage');
    const number = element('h3','Oda adımı '+(rows.children.length+1));
    const options = currentWork().allowed;
    const selectedRoom = initial.room && options.includes(initial.room) ?
      initial.room : options[rows.children.length % options.length];
    const room = studioSelect(options.map(value=>[value,labelRoom(value)]));
    room.value = selectedRoom;
    const agent = studioSelect([]);
    const fillAgents = selected => {
      const r=room.value;
      agent.replaceChildren(...(library.rooms?.[r]||[]).map(value=>new Option(value,value)));
      if(selected && [...agent.options].some(opt=>opt.value===selected)) agent.value=selected;
    };
    fillAgents(initial.agent);
    const title = studioControl('input',{required:true,maxLength:120,value:initial.title || ''});
    const brief = studioControl('textarea',{required:true,rows:3,maxLength:3000,
      value:initial.brief || ''});
    const criteria = studioControl('textarea',{required:true,rows:2,maxLength:1200,
      value:initial.review_criteria || ''});
    row.dataset.planningStep='true';
    row.readStep=()=>({room:room.value,agent:agent.value,title:title.value,
      brief:brief.value,review_criteria:criteria.value});
    const remove = studioButton('Bu adımı kaldır',()=>{
      if(rows.children.length<=2)throw new Error('En az iki oda adımı kalmalı.');
      row.remove();
      [...rows.children].forEach((child,index)=>child.querySelector('h3').textContent=
        'Oda adımı '+(index+1));
      invalidate();
    });
    room.addEventListener('change',()=>{fillAgents();invalidate()});
    row.append(number, studioField('İlgili oda',room),studioField('Sorumlu ajan',agent),
      studioField('Bu adımın adı',title),studioField('Ajana verilecek iş',brief),
      studioField('Teslim için kabul ölçütü',criteria),remove);
    rows.append(row);
    invalidate();
  };

  const launchAutonomousPlan = async (workId, planId, goalText) => {
    const attached = await api('/api/otonom-hedef', {
      work:workId, plan:planId, action:'attach_plan', confirm:true, duration_seconds:24 * 60 * 60
    });
    await showPersonalStudio(workId, goalText || attached.goal || '', null, attached.id || '');
  };

  // Same source-of-truth room catalog as the work list; no global agent state.
  const readPayload = () => ({
    work:workPicker.value,
    title:planTitle.value,
    goal:goal.value,
    request_id:requestId,
    stages:[...rows.children].map(row=>row.readStep()),
    ...(source && source.work === workPicker.value ? {selection_version:source.version} : {})
  });
  const showExisting = async() => {
    const record = await api(queryPath('/api/meczup-planlar',{work:workPicker.value}));
    const historic = element('details');
    historic.append(element('summary','Bu eserde onaylanmış Meczup planları · '+record.items.length));
    for (const saved of record.items) {
      const item = element('div','','studio-record');
      const workflow = saved.workflow;
      item.append(element('strong',workflow?.title || saved.plan),
        element('p',saved.goal),
        element('p', workflow ? workflow.stages.map(stage=>
          labelRoom(stage.room)+' · '+stage.state).join(' → ') : 'Ayrıntılı plan kaydı bulunamadı.'));
      const resultArea=element('section','','studio-list');
      const showReturn=studioButton('Meczup’un oda → ajan → kullanıcı geri bildirim raporunu aç',async()=>{
        const report=await api(queryPath('/api/meczup-plan-rapor',
          {work:workPicker.value,plan:saved.plan}));
        resultArea.replaceChildren(element('h3','Meczup raporu · '+report.state),
          element('p',report.completed+' / '+report.total+' doğrulanmış aşama'),
          element('p','Sıradaki karar: '+report.next_action),
          element('p',report.limitations));
        for(const stage of report.stages) {
          const part=element('section','','studio-record');
          part.append(element('strong',(stage.index+1)+'. '+labelRoom(stage.room)+' → '+stage.agent),
            element('p',stage.title+' · '+stage.state),
            element('p','Kabul ölçütü: '+stage.criteria),
            element('p','Sıradaki adım: '+stage.next_action));
          if(stage.delivery) {
            part.append(element('p','Teslim v'+stage.delivery.version+': '+stage.delivery.note));
            if(stage.delivery.asset) {
              const asset=stage.delivery.asset;
              part.append(element('p','Kaynak: '+asset.name+
                ' · SHA-256: '+asset.sha256));
              if (asset.local) part.append(studioButton('Teslim dosyasını indir',
                () => downloadWorkAsset(asset.id,asset.name)));
            }
          }
          if(stage.review)part.append(element('p',
             'İnsan/bağımsız denetim: '+stage.review.reviewer+' · '+
             stage.review.verdict+' · '+stage.review.note));
          for (const entry of stage.chain || []) part.append(element('p',
            entry.sender+' → '+entry.recipient+(entry.version ? ' · v'+entry.version : '')));
          for(const note of stage.agent_notes) {
            part.append(element('p','Ajan çalışması · '+note.state+
              (note.excerpt?' · '+note.excerpt:' (ayrı teslim onayı gerekebilir)')));
          }
          resultArea.append(part);
        }
      });
      const runAuto = studioButton('Otonom yürüt (Meczup yönetsin)', () =>
        launchAutonomousPlan(saved.work, saved.plan, saved.goal));
      runAuto.classList.replace('quiet', 'primary');
      const startGoal = studioButton('Onaylı planı üretim takibine bağla', async () => {
        await api('/api/otonom-hedef', {work:saved.work, plan:saved.plan, action:'attach_plan',
          confirm:true, duration_seconds:24 * 60 * 60});
        const {assets} = await api(queryPath('/api/eser', {work:saved.work}));
        await showCompany(works.find(work => work.id === saved.work), assets);
      });
      item.append(runAuto,showReturn,startGoal,resultArea);
      historic.append(item);
    }
    panel.append(historic);
  };
  const makePlan=studioForm('Planı önizle · henüz görev açılmaz',async()=>{
    const payload=readPayload();
    const fingerprint=JSON.stringify(payload);
    const draft=await api('/api/meczup-plan-onizle',payload);
    review.hidden=false;
    const confirm=studioButton('Bu planı onayla ve ilk oda işini aç',async()=>{
      if(JSON.stringify(readPayload())!==fingerprint)
        throw new Error('Plan değişti; yeniden önizleyerek onayla.');
      const result=await api('/api/meczup-plan-onay',
        {...payload,approval:draft.approval,confirmed:true});
      notify(result.replayed?'Bu plan zaten onaylanmış; yeniden iş açılmadı.':
        'Plan onaylandı. Şimdi Meczup’un arka planda otonom yürütmesini başlatabilirsin.');
      const startAutoNow = studioButton('Meczup şimdi arka planda başlatsın (Otonom yürüt)', () =>
        launchAutonomousPlan(payload.work, result.plan, payload.goal));
      startAutoNow.classList.replace('quiet', 'primary');
      const reloadPlans = studioButton('Onaylı planlar listesini yenile', () => showMeczupPlan('', null, payload.work));
      review.replaceChildren(
        element('h3', 'Plan onaylandı · İlk oda işi hazır'),
        element('p', 'İstersen Meczup bu planı arka planda adım adım yürütsün ve biten teslimi sana onay için getirsin.'),
        startAutoNow,
        reloadPlans
      );
      review.hidden = false;
    });
    const list=element('div','','studio-list');
    draft.stages.forEach((step,i)=>{
      const block=element('section','','studio-record');
      block.append(element('strong',(i+1)+'. '+labelRoom(step.room)+' → '+step.agent),
        element('p',step.title),element('p',step.brief),
        element('p','Kabul: '+step.review_criteria));
      list.append(block);
    });
    review.replaceChildren(element('h3','Meczup planı · açık onay bekliyor'),
      element('p',draft.notice),element('p',draft.fee),list,confirm);
  });
  const appendStep = studioButton('Oda adımı ekle',()=>addStep());
  const form=makePlan.form;
  form.append(studioField('Eser',workPicker),studioField('Planın başlığı',planTitle),
    studioField('Amaç / konuşmadan seçilen talimat',goal), rows,
    appendStep,makePlan.action);
  // Any edit invalidates the preview; it cannot authorize different stages.
  form.addEventListener('input',invalidate);
  form.addEventListener('change',invalidate);
  workPicker.addEventListener('change',async()=>{
    rows.replaceChildren();
    addStep();
    addStep();
    invalidate();
    panel.querySelector('details')?.remove();
    await showExisting();
  });
  if(library.gemini) {
    const account=await api('/api/meczup-sohbet');
    const ai=element('details');
    ai.append(element('summary','Gemini’den oda planı taslağı önerisi al · ücretli / isteğe bağlı'),
      element('p','Yalnız bu ekranda yazdığın hedef ve bu esere izinli oda/ajan adları Gemini’ye gider. '
        +'Önizleme ücretsizdir; model yanıtı gerçek eser dosyalarını incelemez. '
        +'Önerilen adımlar kendiliğinden göreve dönüşmez.'));
    const picker=studioSelect([]);
    fillGeminiPicker(picker,account.models,account.priced_models,'');
    const promptPreview=element('section','','studio-preview');
    promptPreview.hidden=true;
    const propose=studioButton('Gönderilecek plan metnini ve maliyetini önizle',async()=>{
      if(!goal.value.trim())throw new Error('Önce plan hedefini yaz.');
      if(!picker.value)throw new Error('Kullanılabilir Gemini modeli seç.');
      // Every new paid proposal is a distinct, visibly approved intent.
      const requestId=newRequestId();
      const payload={work:workPicker.value,goal:goal.value,model:picker.value,request_id:requestId};
      const fingerprint=JSON.stringify(payload);
      const data=await api('/api/meczup-plan-ai-onizle',payload);
      const confirm=studioButton('Bu hedefi Gemini’ye gönder · maliyet oluşabilir',async()=>{
        if(JSON.stringify({work:workPicker.value,goal:goal.value,
             model:picker.value,request_id:requestId})!==fingerprint)
          throw new Error('Hedef, eser veya model değişti; yeniden önizle.');
        const response=await api('/api/meczup-plan-ai-oner',
          {...payload,approval:data.approval,consent:true});
        // A model response is UNTRUSTED DATA. Show it first, before allowing
        // the owner to copy the steps into editable controls.
        const suggestions=element('div','','studio-list');
        for(const [index,item] of response.stages.entries()) {
          suggestions.append(element('strong',(index+1)+'. '+labelRoom(item.room)+' → '+item.agent),
            element('p',item.title),element('p',item.brief),
            element('p','Kabul ölçütü: '+item.review_criteria));
        }
        const apply=studioButton('Bu öneriyi düzenlenebilir plan taslağına aktar',()=>{
          rows.replaceChildren();
          for(const item of response.stages)addStep(item);
          planTitle.value=response.title;
          invalidate();
          promptPreview.hidden=true;
          promptPreview.replaceChildren();
          ai.open=false;
          notify('Gemini önerisi yalnız düzenlenebilir taslağa aktarıldı. Görev açılmadı; ayrıca plan onayı gerekli.');
        });
        promptPreview.replaceChildren(element('h3','Gemini önerisi · insan incelemesi bekliyor'),
          element('p',response.notice),suggestions,apply);
        promptPreview.hidden=false;
      });
      const details=element('details');
      details.append(element('summary','Modele gönderilecek metni tam olarak incele'),
        element('pre',data.prompt,'studio-preview'));
      promptPreview.replaceChildren(element('p',data.cost),element('p',data.notice),
        element('p','Model: '+data.model),details,confirm);
      promptPreview.hidden=false;
    });
    const clear=()=>{promptPreview.hidden=true;promptPreview.replaceChildren()};
    for(const control of [goal,workPicker,picker])
      control.addEventListener('input',clear);
    ai.append(studioField('Gemini plan önerisi modeli',picker),propose,promptPreview);
    panel.append(ai);
  } else {
    panel.append(element('p','Gemini bağlantısı yok. Planı tamamen yerel olarak elle hazırlayabilir veya önce Gemini bağlayabilirsin.'),
      studioButton('Gemini bağla', () => byId('open-connections')?.click()));
  }
  panel.append(form,review);
  addStep();
  addStep();
  await showExisting();
}
byId('open-meczup-plan').addEventListener('click',
  ()=>studioAction(byId('open-meczup-plan'),()=>showMeczupPlan()));
