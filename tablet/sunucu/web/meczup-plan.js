'use strict';
// GEL-011: Plan creation is an explicit owner action. Conversation never creates jobs.
async function showMeczupPlan(seed = '') {
  if (isPhone) throw new Error('Çok odalı planı ana cihazda hazırla.');
  const works = (await api('/api/eserler')).works.map(work => ({
    ...work,
    allowed: Array.isArray(work.rooms) ? work.rooms : JSON.parse(work.rooms)
  })).filter(work => work.allowed.length >= 2);
  const panel = studioSection('Meczup · Çok odalı çalışma planı');
  panel.append(element('p',
    'Normal sohbet burada göreve dönüşmez. Plan yalnız senin seçtiğin oda ve ajanlarla hazırlanır. '
    +'Önizleme onaylanınca sadece ilk ekip işi açılır; sonraki oda önceki teslim onaylandığında açılır.'));
  if (!works.length) {
    panel.append(element('p','En az iki odası açık bir eser gerekiyor. Eserler bölümünde mevcut eserin oda erişimini düzenle.'));
    return;
  }
  const workPicker = studioSelect(works.map(work=>[work.id,work.title]));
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
    const room = studioSelect(options.map(value=>[value,value]));
    room.value = selectedRoom;
    const agent = studioSelect([]);
    const fillAgents = selected => {
      const r=room.value;
      agent.replaceChildren(...(window.__meczupPlanAgents?.[r]||[]).map(value=>new Option(value,value)));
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

  // Same room catalog as the real source-of-truth API. Never invent agents.
  window.__meczupPlanAgents = (await api('/api/eserler')).rooms;
  const readPayload = () => ({
    work:workPicker.value,
    title:planTitle.value,
    goal:goal.value,
    request_id:requestId,
    stages:[...rows.children].map(row=>row.readStep())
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
          stage.room+' · '+stage.state).join(' → ') : 'Ayrıntılı plan kaydı bulunamadı.'));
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
        'Plan açıldı. İlk oda görevi hazır; sonraki oda teslim onayını bekleyecek.');
      await showMeczupPlan();
      const item=byId('open-meczup-plan');if(item)item.focus();
    });
    const list=element('div','','studio-list');
    draft.stages.forEach((step,i)=>{
      const block=element('section','','studio-record');
      block.append(element('strong',(i+1)+'. '+step.room+' → '+step.agent),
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
  panel.append(form,review);
  addStep();
  addStep();
  await showExisting();
}
byId('open-meczup-plan').addEventListener('click',
  ()=>studioAction(byId('open-meczup-plan'),()=>showMeczupPlan()));
