'use strict';
// Personal daily entry. Existing work, room and agent screens remain accessible.
async function showPersonalStudio(selectedWork='', seed='', revision=null, selectedGoalId='') {
  if(isPhone)throw new Error('Süreli çalışmayı ana Atölye’de başlat.');
  const [library,capabilities,models]=await Promise.all([api('/api/eserler'),api('/api/kisisel-araclar'),api('/api/model-baglantilari')]);
  const panel=studioSection('Meczup · Birlikte çalışalım');
  const quickCreate=host=>{
    const quickTitle=studioControl('input',{required:true,maxLength:110,placeholder:'Eser adı (örn. Eşik)',value:String(seed||'').split('\n')[0].slice(0,80)});
    const quickKind=studioSelect(['Şarkı','Video','Kitap','Araştırma','Diğer'].map(v=>[v,v]));
    const roomsByKind={
      'Şarkı':['Müzisyen','Kurgu','Tasarı','social','marketing','analysis'],
      'Video':['Kurgu','Müzisyen','Tasarı','social','marketing','analysis'],
      'Kitap':['Redaktör','Tasarı','Kurgu','marketing','social','analysis'],
      'Araştırma':['Tasarı','analysis','finance','Redaktör'],
      'Diğer':['Tasarı','Redaktör','Kurgu','analysis','social']
    };
    const quickForm=studioForm('Eseri aç ve Meczup’la devam et',async()=>{
      const created=await api('/api/eser',{title:quickTitle.value,kind:quickKind.value,rooms:roomsByKind[quickKind.value]||Object.keys(library.rooms)});
      await showPersonalStudio(created.id, seed, revision, selectedGoalId);
    });
    quickForm.form.append(studioField('Eser adı',quickTitle),studioField('Tür',quickKind),quickForm.action);
    host.append(quickForm.form);
    return quickForm;
  };
  if(!library.works.length){
    // M17-e: yedek form ekranın ortasında durmaz; tek kapalı "Elle seçenekler" altında.
    panel.append(element('p','Henüz eser yok.', 'studio-message'));
    const elle=elleSecenekler();
    quickCreate(elle);
    elle.append(studioButton('İlk eseri ekle',showWorks));
    panel.append(elle);
    return;
  }
  // S25-a (6k): sessizce en son esere açılmaz. Seçilen → odak → tek eser; değilse tek satır soru.
  const picker=studioSelect([['','— Eser seç —'],...library.works.map(w=>[w.id,w.title])]);
  if(selectedWork&&[...picker.options].some(o=>o.value===selectedWork))picker.value=selectedWork;
  else if(window.activeFocusWork&&[...picker.options].some(o=>o.value===window.activeFocusWork))picker.value=window.activeFocusWork;
  else if(library.works.length===1)picker.value=library.works[0].id;
  else picker.value='';
  panel.append(studioField('Hangi eser üzerinde?',picker));
  const content=element('section');panel.append(content);
  const available=id=>capabilities.tools.some(t=>t.id===id&&t.available);
  const draw=async()=>{
    const work=library.works.find(w=>w.id===picker.value);
    if(!work){
      const choice=library.work_choice||{works:library.works.map(w=>({id:w.id,title:w.title})),last:library.works[0]?{id:library.works[0].id,title:library.works[0].title}:null};
      // Yol haritası 8: hedef eser seçmeden de verilir; Meczup sohbetinde işe adını Atölye koyar.
      content.replaceChildren(element('p','Eser seçmeden de olur: hedefini Meczup sohbetine yaz, işe adını ben veririm.','sub'),workChoiceLine(choice,async picked=>{
        if(picked.work){picker.value=picked.work;await draw();return;}
        content.replaceChildren(element('p','Yeni eser ya da araştırma: adını ve türünü seç.','studio-message'));
        quickCreate(content);
      },'chat-select-ask work-choice'));
      return;
    }
    const [data,runs,goals,episode,hier]=await Promise.all([
      api(queryPath('/api/proje-merkez',{work:work.id})),
      api(queryPath('/api/kisisel-calisma',{work:work.id})),
      api(queryPath('/api/otonom-hedef',{work:work.id})),
      api(queryPath('/api/bolum-paketi',{work:work.id})),
      api(queryPath('/api/hiyerarsi',{work:work.id}))
    ]);
    content.replaceChildren();
    // M17-e: iş Meczup'a (ya da oda/ajan sohbetine) verilir; bu ekran yalnız durumu gösterir. Eski başlatma
    // formları, Yaratıcı DNA, tek araçlı çalışma kapsamı ve gelişmiş araçlar tek kapalı "Elle seçenekler" altında.
    const elle=elleSecenekler();
    elle.open=Boolean(revision||selectedGoalId);

    // === 1. UNIFIED BEN <-> MECZUP <-> ODA <-> AJAN LIVING HIERARCHY ===
    const hierCard=element('section','','studio-record hierarchy-card');
    hierCard.append(
      element('h3','Yaşayan Atölye · Ben ↔ Meczup ↔ Oda ↔ Ajan')
    );
    if(!(hier.chains||[]).length)hierCard.append(element('p','Şu an çalışan iş yok.','sub'));
    const chainBrief=studioControl('textarea',{rows:2,maxLength:4000,value:seed||'',placeholder:'Örn: Bu güfteyi bestele, 2.5D görsel sahne planla, tanıtım ve yayın takvimini hazırla…'});
    const chainRoute=studioSelect([
      ['meczup','Meczup yönetsin (ilgili tüm odalar ve ajanlar uçtan uca)'],
      ['room','Doğrudan seçili odaya ver (Meczup denetler)'],
      ['agent','Doğrudan seçili ajana ver (Oda + Meczup denetler)']
    ]);
    const allowedRooms=Array.isArray(work.rooms)?work.rooms:JSON.parse(work.rooms||'[]');
    const chainRoom=studioSelect(allowedRooms.map(r=>[r,roomNames[r]||r]));
    const chainAgent=studioSelect([]);
    const syncChainAgents=()=>{
      const r=chainRoom.value;
      chainAgent.replaceChildren(...(library.rooms[r]||[]).map(a=>new Option(a,a)));
    };
    syncChainAgents();
    chainRoom.addEventListener('change',syncChainAgents);
    const tiers=models.live_tiers||{};
    const chainModel=studioSelect([
      ['auto','Otomatik (0 token — işe göre en verimli model)'],
      ['pro','Gemini Pro · En güçlü'+(tiers.strong?' ('+tiers.strong+')':'')],
      ['flash','Gemini Flash · Dengeli'+(tiers.standard?' ('+tiers.standard+')':'')],
      ['lite','Gemini Flash-Lite · En düşük token'+(tiers.cheap?' ('+tiers.cheap+')':'')],
      ...(models.items||[]).filter(m=>m.connected&&m.enabled).map(m=>['gateway:'+m.id,m.provider+' · '+m.model])
    ]);
    const routeExtra=element('div','','studio-row');
    routeExtra.hidden=true;
    routeExtra.append(studioField('Hedef oda',chainRoom),studioField('Uzman ajan',chainAgent),studioField('Oda / ajan modeli',chainModel));
    const routingHint=element('p','Meczup en güçlü Pro ile yönetir; oda ve ajanların modelini işin ağırlığına göre 0 ekstra tokenle otomatik atar.','sub');
    chainRoute.addEventListener('change',()=>{
      const isMeczup=chainRoute.value==='meczup';
      routeExtra.hidden=isMeczup;
      routingHint.hidden=!isMeczup;
    });

    const chainForm=studioForm('🚀 Başla, Meczup Yönetsin (Oda & Ajan Zinciri)',async()=>{
      const text=chainBrief.value.trim();
      if(!text)throw new Error('Meczup’a verilecek talimatı yaz.');
      const res=await api('/api/hiyerarsi-islem',{
        action:'launch',request_id:newRequestId(),work:work.id,
        title:text.split('\n')[0].slice(0,90),brief:text,
        route:chainRoute.value,
        ...(chainRoute.value!=='meczup'?{room:chainRoom.value,model_choice:chainModel.value}:{}),
        ...(chainRoute.value==='agent'?{agent:chainAgent.value}:{}),
        asset_ids:(data.files||[]).filter(f=>!f.url).slice(0,12).map(f=>f.id)
      });
      notify('Meczup zinciri başlattı · '+((res.room_plan||{}).line||(res.stages||[]).map(s=>roomNames[s.room]||s.room).join(' → ')));
      seed='';
      setTimeout(()=>{if(panel.isConnected)draw().catch(()=>{});},900);
      await draw();
    });
    chainForm.form.append(studioField('Meczup’a tek cümlelik talimat',chainBrief),studioField('Yönetim ve devir yolu',chainRoute),routingHint,routeExtra,chainForm.action);
    elle.append(chainForm.form);

    // Active & awaiting-approval Meczup chains
    const chains=hier.chains||[];
    if(chains.length){
      const chainList=element('div','','studio-list');
      for(const ch of chains.slice(0,8)){
        const box=element('article','','studio-record chain-package');
        const stateTr=({running:'Odalar çalışıyor',awaiting_owner:'Son onayını bekliyor',approved:'Onaylandı · Mühürlendi',blocked:'Engel var',cancelled:'Geri alındı'})[ch.state]||ch.state;
        const roundNo=ch.revision||ch.revision_round||1;
        const isDirectRoom=Boolean(ch.meczup_cc && ch.supervisor!=='Meczup');
        box.append(
          element('strong',ch.title+' · Tur '+roundNo+' · '+stateTr),
          element('p','Denetleyen: '+ch.supervisor+(isDirectRoom?' (Doğrudan oda teslimi · Meczup bilgide)':'')+' · Yol: '+(ch.stages||[]).map(s=>(roomNames[s.room]||s.room)+' ('+s.agent+(s.model?' · '+s.model:'')+')').join(' → '),'sub')
        );
        // S25-a: seçilen odalar, nedenleri ve kim kimi bekler — tek satır; yanlışsa "Geri al".
        const planRow=element('div','','studio-actions-row room-plan-row');
        planRow.append(element('p',(ch.room_plan?.line||'')+(ch.work_source?.why&&ch.work_source.source!=='given'?' · Eser: '+(ch.work_title||'')+' ('+ch.work_source.why+')':''),'sub room-plan'));
        if(['running','blocked','awaiting_owner'].includes(ch.state)){
          planRow.append(studioButton('Geri al',async()=>{
            const res=await api('/api/hiyerarsi-islem',{action:'chain_undo',run:ch.id});
            notify(res.message||'Zincir durdu.');
            await draw();
          }));
        }
        box.append(planRow);
        // S25-b: odaların seçtiği ajanlar ve canlı durum (hangi oda çalışıyor, hangisi kimi bekliyor).
        if(ch.agent_line)box.append(element('p',ch.agent_line,'sub agent-line'));
        if(ch.live?.line&&['running','blocked'].includes(ch.state))box.append(element('p',ch.live.line,'sub chain-live'));
        // S25-c: odalar arası soru (Meczup üzerinden) ve cevabı tek satır; yerel kipte sorulmadığı yazar.
        for(const q of ch.question_lines||[])box.append(element('p',q,'sub room-question'));
        if(ch.question_note)box.append(element('p',ch.question_note,'sub room-question is-local'));
        if(ch.meczup_read)box.append(element('p',ch.meczup_read.line+(ch.meczup_read.text?' — '+ch.meczup_read.text:''),'sub meczup-read is-'+ch.meczup_read.state));
        const orkPlan=(ch.stages||[]).filter(s=>s.orchestra);
        if(orkPlan.length)box.append(element('p','Orkestra (0 token): '+orkPlan.map(s=>(roomNames[s.room]||s.room)+' '+s.orchestra.environment+'×'+s.orchestra.risk+(s.orchestra.reasons?.length?' · '+s.orchestra.reasons[0]:'')).join(' → '),'sub orchestra-plan'));
        if(ch.orchestra?.blocked?.lines?.length)box.append(element('pre',ch.orchestra.blocked.lines.join('\n'),'studio-preview orchestra-blocked'));
        if(ch.owner_package){
          const pkg=ch.owner_package;
          if(pkg.meczup_note)box.append(element('p',pkg.meczup_note));
          if(pkg.dna_audit?.profile){
            box.append(element('span','Yaratıcı DNA ('+pkg.dna_audit.profile+'): '+(pkg.dna_audit.passed?'Uyumlu':'Uyarı var ('+pkg.dna_audit.violations.length+')'),'badge '+(pkg.dna_audit.passed?'badge-ok':'badge-warn')));
          }
          for(const d of pkg.deliverables||[]){
            const rLabel=d.room_label||roomNames[d.room]||d.room;
            if(d.preview_text){
              const reader=element('details','','deliverable-reader');
              reader.append(
                element('summary','📄 Oku: '+rLabel+' · '+d.agent+' (v'+d.version+')'),
                element('pre',d.preview_text,'studio-preview deliverable-body')
              );
              if(d.asset){
                const dlRow=element('div','','studio-actions-row');
                dlRow.append(studioButton('İndir: '+d.name,()=>downloadWorkAsset(d.asset,d.name)));
                reader.append(dlRow);
              }
              box.append(reader);
            }else{
              const row=element('div','','studio-actions-row');
              row.append(element('small',rLabel+' · '+d.agent+' (v'+d.version+')'));
              if(d.asset)row.append(studioButton('İndir: '+d.name,()=>downloadWorkAsset(d.asset,d.name)));
              box.append(row);
            }
          }
          const trail=element('details');
          trail.append(element('summary','İki katmanlı devir izi ('+((ch.handoff_log||[]).length)+' kayıt)'));
          for(const h of ch.handoff_log||[]){
            trail.append(element('p','['+h.tier+'] '+h.from+' → '+h.to+' · '+h.note,'sub'));
          }
          box.append(trail);
        }
        // S25-a: Meczup paketi Pro ile okuyup öyle getirir; okuma sürerken (en çok 3 dk) karar düğmeleri bekler.
        const reading=ch.state==='awaiting_owner'&&ch.meczup_read?.state==='pending'&&(Date.now()-Date.parse(ch.meczup_read.created||0))<180000;
        if(reading){
          setTimeout(()=>{if(panel.isConnected&&!document.hidden)draw().catch(()=>{});},2500);
        }else if(ch.state==='awaiting_owner'){
          const revInput=studioControl('input',{placeholder:'Düzeltme notun (örn: Nakarat temposunu düşür, sahneyi karanlıklaştır)…',maxLength:1200});
          const pubAtInput=studioControl('input',{type:'datetime-local'});
          const btnRow=element('div','','studio-actions-row');
          btnRow.append(
            studioButton('✅ Paketi Onayla (Meczup Mührü)',async()=>{
              const decided=await api('/api/hiyerarsi-islem',{
                action:'decide',work:work.id,chain:ch.id,decision:'approve',confirmed:true,
                ...(pubAtInput.value?{publish_at:new Date(pubAtInput.value).toISOString(),schedule_publications:true}:{})
              });
              // L10 (K6): platformu içerik seçer; uymayan atlanır, hiçbiri uymazsa yayın açılmaz.
              const planned=(decided?.scheduled_publications||[]).map(p=>p.platform);
              notify(planned.length?'Paket onaylandı; yayın takvimine alındı: '+planned.join(', ')+'.'
                :pubAtInput.value?'Paket onaylandı; bu iş için uygun platform olmadığından yayın açılmadı.'
                :'Meczup paketi onaylandı ve teslimler mühürlendi.');
              await draw();
            }),
            studioButton('↩ Düzeltme İste (İlgili Odaya Gönder)',async()=>{
              if(!revInput.value.trim())throw new Error('Düzeltme notunu kısaca yaz.');
              await api('/api/hiyerarsi-islem',{action:'decide',work:work.id,chain:ch.id,decision:'revise',feedback:revInput.value.trim(),request_id:newRequestId()});
              notify('Düzeltme ilgili odaya ve ajana iletildi.');
              setTimeout(()=>{if(panel.isConnected)draw().catch(()=>{});},900);
              await draw();
            })
          );
          // M18-a: K1 devri elle değil — oda başka bir odaya ihtiyaç duyunca Meczup kendisi devralır.
          box.append(studioField('Tek onayla yayın zamanla · K4 Ek A (isteğe bağlı)',pubAtInput),revInput,btnRow);
        }else if(ch.state==='running'){
          box.append(element('p','Çalışıyor · durum kendiliğinden yenilenir.','sub'));
        }
        chainList.append(box);
      }
      hierCard.append(chainList);
      if(chains.some(c=>c.state==='running')){
        setTimeout(()=>{
          if(!panel.isConnected||document.hidden)return;
          const activeEl=document.activeElement;
          if(activeEl&&panel.contains(activeEl)&&['INPUT','TEXTAREA','SELECT'].includes(activeEl.tagName))return;
          draw().catch(()=>{});
        },1800);
      }
    }

    // Creative DNA & 1-Click Work Story Compiler
    const dnaDetails=element('details');
    dnaDetails.append(element('summary','Yaratıcı DNA Kalkanı & Eserin Hikâyesi'));
    const dnaPresets=hier.dna_presets||{};
    const dnaSel=studioSelect(Object.entries(dnaPresets).map(([k,v])=>[k,v.label]));
    if(hier.dna?.profile_key)dnaSel.value=hier.dna.profile_key;
    const dnaCustom=studioControl('input',{value:hier.dna?.custom_rules||'',placeholder:'Ek yaratıcı kurallar (isteğe bağlı)',maxLength:600});
    const dnaRow=element('div','','studio-actions-row');
    dnaRow.append(
      studioButton('Yaratıcı DNA kuralını kaydet',async()=>{
        await api('/api/hiyerarsi-islem',{action:'save_dna',work:work.id,profile_key:dnaSel.value,custom_rules:dnaCustom.value});
        notify('Eserin Yaratıcı DNA kuralları güncellendi.');await draw();
      }),
      studioButton('📖 İlk Harften Son Notaya: Eserin Hikâyesini Derle',async()=>{
        const st=await api('/api/hiyerarsi-islem',{action:'compile_story',work:work.id,use_ai:true});
        notify('Eserin hikâyesi derlendi ve havuza kaydedildi ('+st.file.name+').');
        downloadWorkAsset(st.file.asset,st.file.name);
      })
    );
    dnaDetails.append(studioField('Seri / Yaratıcı DNA profili',dnaSel),studioField('Ek kurallar',dnaCustom),dnaRow);
    elle.append(dnaDetails);
    content.append(hierCard);

    // === 2. BOUNDED LOCAL / SINGLE-TOOL STUDIO ===
    const existingGoal=studioSelect([['','Yeni bir hedef'],...goals.goals.filter(g=>['running','planned'].includes(g.state)&&!runs.items.some(r=>r.goal===g.id)).map(g=>[g.id,g.goal])]);
    if(selectedGoalId&&[...existingGoal.options].some(o=>o.value===selectedGoalId))existingGoal.value=selectedGoalId;
    const goal=studioControl('textarea',{required:true,maxLength:4000,rows:3,value:seed,
      placeholder:'Ulaşmak istediğin sonucu yaz…'});
    const minutes=studioControl('input',{type:'number',min:1,max:1440,value:'60',required:true});
    const preset=studioSelect([
      ['agent_plan','Meczup hedefimi değerlendirsin ve uygun araçlarla çalışsın'],
      ['model_draft','Ajanım hedef için bir çalışma taslağı hazırlasın'],
      ['inventory','Dosyalarımı denetle ve kaldığım işi devretmeye hazırla'],
      ['audio_analysis','Seçtiğim sesi teknik olarak incele'],
      ['local_transcription','Sesimin Türkçe dökümünü yerel olarak çıkar'],
      ['audio_convert','Sesimi WAV’a dönüştür ve incele'],
      ['book_layout','Metnimin kitap mizanpajını hazırla'],
      ['ocr','Taranmış belgemin metnini çıkar'],
      ['read_source','Seçtiğim açık kaynağı incele'],
      ['render_video','Görsel ve kliplerimden sesli video hazırla'],
      ['publication_package','Seçili dosyaların yayın paketini hazırla']]);
    const fields=element('div');const preview=element('section');let request=newRequestId();
    const rows=data.files||[];
    const asset=studioSelect(rows.filter(a=>!a.url).map(a=>[a.id,a.name]));
    const urls=studioControl('input',{type:'url',placeholder:'https://…'});
    const episodeText=studioControl('input',{type:'checkbox'});
    const model=studioSelect([
      ...(models.gemini?Object.entries(models.gemini_models).filter(([id,name])=>models.priced_models.includes(name)).map(([id,name])=>['gemini|'+name,'Gemini · '+name]):[]),
      ...models.items.filter(m=>m.connected&&m.enabled).map(m=>['gateway|'+m.id,m.provider+' · '+m.model])]);
    const currentBudget=models.budgets.find(b=>b.work===work.id)?.limit_micros;
    const budget=studioControl('input',{type:'number',min:0,step:'0.000001',placeholder:models.free_limit_active?'İsteğe bağlı (%99 ücretsiz kota freni aktif)':'örn. 0.50 (veya %99 ücretsiz kota açın)',value:currentBudget===null||currentBudget===undefined?'':String(currentBudget/1000000)});
    const language=studioSelect([['tur+eng','Türkçe + İngilizce'],['tur','Türkçe'],['eng','İngilizce']]);
    const version=studioSelect((data.documents||[]).map(d=>[String(d.version),'Metin v'+d.version+' · '+d.title]));
    const audio=studioSelect(rows.filter(a=>!a.url&&/\.(wav|mp3|m4a|flac|ogg|aac)$/i.test(a.name)).map(a=>[a.id,a.name]));
    const captions=studioSelect([['','Altyazı ekleme'],...rows.filter(a=>!a.url&&/\.srt$/i.test(a.name)).map(a=>[a.id,a.name])]);
    const captionConfirmed=studioControl('input',{type:'checkbox'});
    const sceneList=element('div');const sceneRows=[];
    for(const [index,file] of rows.filter(a=>!a.url&&/\.(png|jpe?g|webp|mp4|webm|mov|mkv)$/i.test(a.name)).entries()){
      const box=studioControl('input',{type:'checkbox'});
      const order=studioControl('input',{type:'number',min:1,max:120,value:String(index+1)});
      const seconds=studioControl('input',{type:'number',min:0,max:7200,step:'.001',value:'0'});
      const sourceStart=studioControl('input',{type:'number',min:0,max:7200,step:'.001',value:'0'});
      sceneRows.push({box,order,seconds,sourceStart,id:file.id});const row=element('div','','studio-row');
      row.append(studioField(file.name,box),studioField('Sıra',order),studioField('Sahne süresi · sn (0: otomatik)',seconds),studioField('Videoda kaynak giriş · sn',sourceStart));sceneList.append(row);
    }
    const selection=element('div');const selectedFiles=[];
    for(const file of rows.filter(a=>!a.url)){
      const box=studioControl('input',{type:'checkbox'});
      selectedFiles.push({box,id:file.id});selection.append(studioField(file.name,box));
    }
    const readOperations=async()=>{
      const kind=preset.value;
      if(!available(kind))throw new Error('Bu araç bu cihazda hazır değil. Uyumlu masaüstü yürütücüsünde çalıştırılabilir.');
      if(kind==='inventory')return [{tool:'inventory',args:{}},{tool:'handoff',args:{}}];
      if(['agent_plan','model_draft'].includes(kind)){
        if(!model.value)throw new Error('Önce kullanılabilir model bağlantısını kur.');
        const [provider,identity]=model.value.split('|');
        return [{tool:kind,args:{provider,model:identity,allowed_public_urls:urls.value?[urls.value]:[],include_episode_text:episodeText.checked}}];
      }
      if(kind==='audio_convert')return [{tool:kind,args:{asset:asset.value}},
        {tool:'audio_analysis',args:{asset_from:0}}];
      if(kind==='book_layout')return [{tool:kind,args:{version:Number(version.value)}}];
      if(kind==='read_source')return [{tool:kind,args:{url:urls.value}}];
      if(kind==='render_video'){
        const info=await api(queryPath('/api/yerel-medya-bilgi',{work:work.id,asset:audio.value}));
        const chosen=sceneRows.filter(r=>r.box.checked).sort((a,b)=>Number(a.order.value)-Number(b.order.value));
        if(!chosen.length)throw new Error('Sahnelerde kullanılacak görselleri seç.');
        const manual=chosen.reduce((sum,r)=>sum+Math.round(Number(r.seconds.value)*1000),0);
        const automatic=chosen.filter(r=>Number(r.seconds.value)===0).length;
        if(manual>info.duration_ms||(!automatic&&Math.abs(manual-info.duration_ms)>100))throw new Error('Sahne süreleri sesin tamamını karşılamalı. Kalan süre için 0 seçebilirsin.');
        let time=0,rest=info.duration_ms-manual;
        const scenes=chosen.map((r,i)=>{const length=Number(r.seconds.value)===0?Math.round(rest/automatic):Math.round(Number(r.seconds.value)*1000);const start_ms=time;time+=length;return {asset:r.id,start_ms,end_ms:i===chosen.length-1?info.duration_ms:time,source_start_ms:Math.round(Number(r.sourceStart.value)*1000)};});
        return [{tool:kind,args:{audio:audio.value,scenes,...(captions.value?{srt:captions.value,caption_confirmed:captionConfirmed.checked}:{})}}];
      }
      if(kind==='publication_package')return [{tool:kind,args:{assets:selectedFiles.filter(r=>r.box.checked).map(r=>r.id)}}];
      return [{tool:kind,args:{asset:asset.value,...(kind==='ocr'?{language:language.value}:{})}}];
    };
    const roomFor=()=>{
      const desired={book_layout:'Redaktör',read_source:'Tasarı',render_video:'Kurgu',
        audio_analysis:'Müzisyen',audio_convert:'Müzisyen',local_transcription:'Müzisyen',ocr:'Redaktör'}[preset.value];
      const allowed=Array.isArray(work.rooms)?work.rooms:JSON.parse(work.rooms);
      if(desired&&!allowed.includes(desired))throw new Error('Bu araç için '+desired+' odasını eserde aç.');
      return desired||allowed[0];
    };
    const drawFields=()=>{
      fields.replaceChildren();preview.replaceChildren();request=newRequestId();
      const kind=preset.value;
      if(['agent_plan','model_draft'].includes(kind)){
        if(!model.options.length){
          fields.append(element('p','Bu çalışma için önce Gemini veya ek model bağlantısı gerekir.','studio-message'),
            studioButton('Gemini / Model bağlantısını kur',()=>byId('open-connections')?.click()));
        }
        fields.append(studioField('Çalışacak model',model),studioField('Bu eserin toplam model bütçesi (USD)',budget),
          studioField('Okunmasına izin verdiğin açık kaynak (isteğe bağlı)',urls),
          element('p','Çalışma öncesinde modele gidecek bağlamı ve rezervasyon sınırını göreceksin. Pozitif eser bütçesi gerekir.'));
      }
      if(episode.plan&&['agent_plan','model_draft'].includes(kind))fields.append(studioField('Bölümün seçili kaynak metni ve zamanlama SRT dosyasını bu modele dahil et',episodeText));
      if(['audio_analysis','audio_convert','local_transcription','ocr'].includes(kind))fields.append(studioField('Kayıtlı kaynak dosya',asset));
      if(kind==='ocr')fields.append(studioField('Metin dili',language));
      if(kind==='book_layout')fields.append(studioField('Kaynak metin sürümü',version));
      if(kind==='read_source')fields.append(studioField('Okunacak açık kaynak',urls));
      if(kind==='render_video'){
        fields.append(studioField('Kaynak ses',audio),element('p','Görselleri veya hazır klipleri sırala. Sahne süresini belirleyebilir ya da kalan sürenin eşit dağıtılması için 0 bırakabilirsin. Kliplerin özgün sesi yerine seçtiğin ana ses kullanılır.'),
          sceneList,studioField('Zamanlı altyazı',captions),studioField('Altyazı metnini ve sürelerini son sesle dinleyerek doğruladım',captionConfirmed));
      }
      if(kind==='publication_package')fields.append(selection);
      if(!available(kind))fields.append(element('p','Bu adım bilgisayar aracı gerektirir. Tablette video üretimi için Eser Merkezi → Canlı 2.5D Sahne Stüdyosu doğrudan çalışır.','sub'));
    };
    const form=studioForm('Çalışma kapsamını gör',async()=>{
      const room=roomFor();const agents=library.rooms[room]||[];
      const agent=room==='Redaktör'?'Editör':room==='Müzisyen'?'Müzisyen':agents[0];
      if(['agent_plan','model_draft'].includes(preset.value)&&budget.value!==''){
        const micros=Math.round(Number(budget.value)*1000000);if(micros!==currentBudget)await api('/api/model-butce',{work:work.id,micros});
      }
      const payload={request_id:request,work:work.id,goal:goal.value,
        duration_seconds:Number(minutes.value)*60,room,agent,operations:await readOperations()};
      if(revision)Object.assign(payload,{id:revision.id,position:revision.position});
      if(existingGoal.value&&!revision){
        const linked=await api(queryPath('/api/otonom-hedef',{work:work.id,id:existingGoal.value}));
        const open=linked.steps.filter(s=>s.status!=='completed');
        if(!open.length)throw new Error('Hedefin açık aşaması bulunmuyor.');
        if(!['agent_plan','model_draft'].includes(preset.value)&&open.length>1)throw new Error('Çok aşamalı hedef için Meczup araç planını seç.');
        payload.goal_id=existingGoal.value;payload.room=open[0].room;payload.agent=open[0].agent;
        payload.operations=open.flatMap(step=>(payload.operations.length?payload.operations:[{tool:preset.value,args:{}}]).filter(op=>op.position===undefined||op.position===open[0].position).map(op=>({...op,position:step.position,args:{...op.args,...(step.position>0&&['agent_plan','model_draft'].includes(op.tool)?{inherit_previous:true}:{})}})));
      }
      const shown=await api(revision?'/api/kisisel-calisma':'/api/kisisel-calisma-onizle',revision?{...payload,action:'revision_preview'}:payload);
      const confirm=studioButton('Bu kapsamla çalışmaya başla',async()=>{
        const result=await api('/api/kisisel-calisma',{...payload,...(revision?{action:'revise'}:{}),approval:shown.approval,confirmed:true});
        seed='';await showPersonalRun(result.id,work);
      });
      preview.replaceChildren(element('h3','Meczup’un çalışma planı'),element('p',shown.notice),
        element('p',shown.operations.map(o=>capabilities.tools.find(t=>t.id===o.tool)?.name||o.tool).join(' → ')),confirm);
      if (shown.creative_preferences) {
        const creative=element('details');
        creative.append(element('summary','Eser tercihleri · sürüm '+shown.creative_preferences.version),
          element('p',shown.creative_preferences.preferences||'Bu eser için yazılmış özel tercih yok.'),
          element('small','Bu tercihler plan ve teslim kanıtına bağlanır. Değişirse ilgili çalışma yeniden değerlendirilir.'));
        preview.insertBefore(creative,confirm);
      }
      if (shown.preflight) {
        const report = element('details', '', 'studio-preflight');
        report.open = !shown.preflight.local_ready;
        report.append(element('summary', shown.preflight.local_ready ? 'İş öncesi kontrol · bilinen eksik yok' : 'İş öncesi kontrol · ortam bilgisi'));
        for (const check of shown.preflight.checks) {
          report.append(element('p', check.name + ' · ' + check.details.join(' '),
            check.status === 'unavailable' ? 'studio-error' : ''));
        }
        const disk = shown.preflight.storage;
        report.append(element('p', disk.status === 'unknown' ? disk.details :
          'Boş alan ' + Math.floor(disk.free_bytes / 1048576) + ' MB · önerilen başlangıç alanı ' +
          Math.ceil(disk.suggested_free_bytes / 1048576) + ' MB. ' + disk.details));
        report.append(element('p', shown.preflight.notice));
        preview.insertBefore(report, confirm);
      }
      for(const operation of shown.operations.filter(o=>o.args.prompt_snapshot)){
        const details=element('details');details.append(element('summary','Modele gidecek metin ve maliyet'),
          element('p','En fazla rezervasyon · '+(operation.args.maximum_micros/1000000)+' USD'),
          element('pre',operation.args.prompt_snapshot));preview.insertBefore(details,confirm);
      }
    });
    existingGoal.addEventListener('change',()=>{const chosen=goals.goals.find(g=>g.id===existingGoal.value);if(chosen)goal.value=chosen.goal;preview.replaceChildren();});
    for(const field of [existingGoal,goal,minutes,preset,asset,urls,language,version,audio,captions,captionConfirmed,model,budget])
      field.addEventListener('input',()=>preview.replaceChildren());
    form.form.addEventListener('input',()=>preview.replaceChildren());
    preset.addEventListener('change',drawFields);
    form.form.append(...(revision?[]:[studioField('Mevcut plana bağla (isteğe bağlı)',existingGoal)]),studioField('Hedef',goal),studioField('Çalışma',preset),
      studioField('Süre sınırı (dakika)',minutes),fields,form.action);
    elle.append(form.form,preview);
    drawFields();
    if(runs.items.length){
      content.append(element('h3','Bu eserdeki çalışmalar'));
      for(const run of runs.items)content.append(studioButton(goalStateLabel(run.goal_state)+' · '+run.id.slice(-8),()=>showPersonalRun(run.id,work)));
    }
    const advanced=element('details');advanced.append(element('summary','Araştırma, görsel süreklilik ve devir'));
    advanced.append(studioButton('İş devri paketini indir',async()=>{
      const result=await api(queryPath('/api/is-devri',{work:work.id}));
      const link=document.createElement('a');link.href=URL.createObjectURL(new Blob([JSON.stringify(result,null,2)],{type:'application/json'}));
      link.download='meczup-is-devri.json';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000);
    }),studioButton('Seçili bülten kayıtlarını içe aktar',()=>showPersonalDataForm(work,'bulletin')),
      studioButton('Görsel kimlik ve sahne reçeteleri',()=>showPersonalDataForm(work,'scenes')),
      studioButton('Kaynaklı ölçümlerden deney önerileri',()=>showMeasurementIdeas(work)),
      studioButton('Kanıtlı öğrenme ve beceri önerileri',()=>showWorkLessons(work,library.rooms)),
      studioButton('İzinli dış okuma araçları',()=>showMcpTools(work)),
      ...(work.rooms.includes('finance')?[studioButton('Sanal portföy ve ekstre mutabakatı',()=>showPaperAccount(work))]:[]));
    elle.append(advanced);
    content.append(elle);
  };
  picker.addEventListener('change',()=>studioAction(picker,draw));await draw();
}

async function showPersonalRun(identity,work){
  const panel=studioSection('Meczup · Çalışmanın durumu');
  const content=element('section');panel.append(content);let stopped=false;
  const refresh=async()=>{
    if(stopped||!panel.isConnected)return;
    const run=await api(queryPath('/api/kisisel-calisma',{id:identity,work:work.id}));
    const fingerprint=JSON.stringify(run);
    const editing=content.contains(document.activeElement)&&document.activeElement.matches('input,textarea,select,[contenteditable="true"]');
    if(content.dataset.snapshot!==fingerprint&&!editing&&!content.querySelector('[data-remote-key]')){
      content.dataset.snapshot=fingerprint;content.replaceChildren();
      content.append(element('p','Hedef · '+goalStateLabel(run.goal_state)),
        element('p','Son durum · '+personalStateLabel(run.state)),element('p','Model kaydı · '+run.cost.external_calls+' çağrı · '+(run.cost.spent_micros/1000000)+' USD'+(run.cost.uncertain?' · belirsiz tutar var':'')));
      if(run.error)content.append(element('p',run.error));
      if(run.creative_preferences_state==='changed')content.append(element('p','Eser tercihleri değişti. Bu çalışma önceki tercihlere bağlı; güncel tercihlerle düzeltme veya yeni çalışma hazırlanmalı.','studio-error'));
      for(const operation of run.operations){
        const row=element('section','','studio-record personal-tool-result');
        row.append(element('strong',personalToolLabel(operation.tool)+' · '+personalStateLabel(operation.state)));
        if(operation.error)row.append(element('p',operation.error));
        for(const out of operation.result?.outputs||[])row.append(studioButton(out.name,()=>downloadWorkAsset(out.asset,out.name)));
        content.append(row);
      }
      for(const delivery of run.deliveries)content.append(studioButton('Sonucu incele · teslim v'+delivery.version,async()=>{
        const data=await api(queryPath('/api/eser',{work:work.id}));await showCompany(work,data.assets,delivery.job);
      }));
      if(run.goal_state==='awaiting_approval')content.append(approvalResolution(work,run.goal,refresh));
      if(['awaiting_revision','blocked'].includes(run.state))content.append(studioButton('Düzeltme kapsamını hazırla',()=>showPersonalStudio(work.id,run.goal_title,{id:identity,position:run.operations.find(o=>o.state==='blocked')?.position??run.deliveries[0]?.position??0})));
      if(run.state==='blocked')content.append(studioButton('Engeli giderdim · kaldığı yerden dene',async()=>{
        await api('/api/kisisel-calisma',{action:'retry',id:identity});await refresh();
      }));
      // S8: istasyona giden adım bilgisayarı bekler; elle uzak araç izni gerekmez.
      if(run.station){
        const line=element('p',(run.station.state==='claimed'?'Bilgisayarda işleniyor: ':'Bilgisayar istasyonu bekleniyor: ')+run.station.label+' · bilgisayar açılınca kendiliğinden işlenir.','studio-message');
        line.dataset.stationLine=run.station.state;
        content.append(line,studioButton('Geri al',async()=>{await api('/api/mp4-istasyonu',{action:'undo',job:run.station.id});await refresh();}));
      }
      else if(['blocked','remote_waiting'].includes(run.state))content.append(remoteToolPanel(run,work,refresh));
      for(const [action,label] of [['pause','Duraklat'],['resume','Sürdür'],['cancel','İptal et']]){
        if((action==='pause'&&run.goal_state==='running')||(action==='resume'&&run.goal_state==='paused')||
           (action==='cancel'&&['running','paused','awaiting_approval','planned'].includes(run.goal_state)))
          content.append(studioButton(label,async()=>{
            await api('/api/otonom-hedef',{work:work.id,id:run.goal,action});await refresh();
          }));
      }
    }
    if(panel.isConnected&&deskDialog.open&&!['completed','cancelled','expired'].includes(run.goal_state))
      setTimeout(()=>refresh().catch(e=>notify(e.message,true)),2000);
  };
  deskDialog.addEventListener('close',()=>{stopped=true},{once:true});await refresh();
}

async function showPersonalDataForm(work,kind){
  const scenes=kind==='scenes';const panel=studioSection(scenes?'Görsel süreklilik':'Bülten aktarımı');
  const title=studioControl('input',{required:true,maxLength:180});
  const note=studioControl('textarea',{rows:4,maxLength:2000});
  if(!scenes){
    const url=studioControl('input',{type:'url',required:true});
    const form=studioForm('Seçtiğim kaynağı içe aktar',async()=>{
      const result=await api('/api/bulten-aktar',{work:work.id,confirmed:true,
        items:[{url:url.value,title:title.value,evidence:note.value}]});
      notify(result.created?'Kaynak Atlas’a alındı.':'Bu bağlantı zaten kayıtlı.');
    });
    form.form.append(studioField('Kaynak başlığı',title),studioField('Bağlantı',url),
      studioField('Bültenden aldığın bilgi ve koşullar',note),form.action);panel.append(form.form);
    const upload=studioControl('input',{type:'file',accept:'.json,application/json'});
    const batch=studioForm('Seçili bülten dosyasını aktar',async()=>{
      if(!upload.files[0])throw new Error('Bülten dışa aktarım dosyasını seç.');
      if(upload.files[0].size>1000000)throw new Error('Bülten dosyası en çok 1 MB olmalı.');
      const items=JSON.parse(await upload.files[0].text());
      const result=await api('/api/bulten-aktar',{work:work.id,confirmed:true,items});
      notify(result.created+' kaynak eklendi, tekrarlar korunarak atlandı.');
    });batch.form.append(studioField('Bülten dışa aktarımı',upload),batch.action);panel.append(batch.form);return;
  }
  const [saved,library]=await Promise.all([api(queryPath('/api/gorsel-sureklilik',{work:work.id})),api(queryPath('/api/eser',{work:work.id}))]);
  const asset=studioSelect(library.assets.filter(f=>!f.url).map(f=>[f.id,f.name]));
  const type=studioSelect([['character','Karakter'],['location','Mekân'],['costume','Kostüm'],['style','Görsel üslup']]);
  const identities=saved.references.filter((r,i,all)=>all.findIndex(v=>v.identity===r.identity)===i);
  const identity=studioSelect([['','Yeni görsel kimlik'],...identities.map(r=>[r.identity,r.name])]);
  const form=studioForm('Bu görsel kimliği ve referansı kaydet',async()=>{
    const existing=identities.find(r=>r.identity===identity.value);
    const slug=identity.value||('ref-'+newRequestId().slice(0,12));
    const result=await api('/api/gorsel-referans',{work:work.id,identity:slug,
      base_version:existing?.version||0,name:title.value,kind:type.value,asset:asset.value,
      description:note.value,confirmed:true});
    notify('Görsel referans v'+result.version+' kaydedildi.');await showPersonalDataForm(work,kind);
  });
  form.form.append(studioField('Görsel kimlik',identity),studioField('Adı',title),
    studioField('Türü',type),studioField('Referans görseli',asset),studioField('Korunacak özellikler',note),form.action);
  panel.append(form.form);
  for(const reference of identities)panel.append(element('p',reference.name+' · '+reference.kind+' · v'+reference.version+' · '+reference.description));
  const recipe=element('details');recipe.append(element('summary','Sahne reçetesi hazırla'));
  const name=studioControl('input',{required:true,maxLength:120});const prompt=studioControl('textarea',{required:true,rows:4,maxLength:4000});
  const start=studioControl('input',{type:'number',min:0,value:'0',required:true});
  const end=studioControl('input',{type:'number',min:0,value:'10',required:true});
  const model=studioControl('input',{maxLength:100});const seed=studioControl('input',{maxLength:100});
  const refs=identities.map(r=>({r,box:studioControl('input',{type:'checkbox'})}));
  const create=studioForm('Sahne tarifini kaydet',async()=>{
    await api('/api/sahne-recetesi',{work:work.id,title:name.value,shots:[{
      start_ms:Math.round(Number(start.value)*1000),end_ms:Math.round(Number(end.value)*1000),
      prompt:prompt.value,model:model.value,seed:seed.value,
      references:refs.filter(x=>x.box.checked).map(x=>({identity:x.r.identity,version:x.r.version}))}]});
    notify('Sahne reçetesi ve referans sürümleri kaydedildi.');await showPersonalDataForm(work,kind);
  });create.form.append(studioField('Sahne adı',name),studioField('Başlangıç saniyesi',start),
    studioField('Bitiş saniyesi',end),studioField('Görsel anlatım ve üretim tarifi',prompt),
    studioField('Kullanılan üretim modeli (varsa)',model),studioField('Üretim tohumu / seed (varsa)',seed));
  for(const x of refs)create.form.append(studioField(x.r.name+' · v'+x.r.version,x.box));
  create.form.append(create.action);recipe.append(create.form);panel.append(recipe);
  for(const row of saved.recipes)panel.append(element('p',row.title+' · v'+row.version+' · '+row.content.length+' sahne'));
}

async function showAlternateModels(){
  const state=await api('/api/model-baglantilari');const panel=studioSection('Model bağlantıları');
  panel.append(element('p','Gemini Pro varsayılan bağlantın olarak sürer. İstersen Claude, OpenAI veya kendi bilgisayarındaki yerel açık kaynak modeli (Ollama · sıfır maliyet) kalıcı olarak bağlayabilirsin.'));
  const provider=studioSelect([['anthropic','Claude (Anthropic)'],['openai','OpenAI'],['local_openai','Yerel Açık Kaynak Model (Ollama / localhost · ücretsiz)']]);
  const model=studioControl('input',{required:true,maxLength:100,placeholder:'claude-sonnet-4-5 veya llama3.2'});
  const endpoint=studioControl('input',{type:'url',maxLength:300,placeholder:'http://127.0.0.1:11434/v1'});
  const key=studioControl('input',{type:'password',autocomplete:'off',maxLength:4096});
  const input=studioControl('input',{type:'number',min:0,step:'0.000001',value:'0',required:true});
  const output=studioControl('input',{type:'number',min:0,step:'0.000001',value:'0',required:true});
  const source=studioControl('input',{type:'url',value:'https://localhost/yerel',required:true});
  const tokens=studioControl('input',{type:'number',min:32,max:8192,value:'1600',required:true});
  const rememberKey=studioControl('input',{type:'checkbox',checked:true});
  const epField=studioField('Yerel model adresi (yalnız Ollama / localhost için)',endpoint);
  const syncProviderUI=()=>{
    const isLocal=provider.value==='local_openai';
    epField.hidden=!isLocal;
    if(isLocal){
      if(!endpoint.value)endpoint.value='http://127.0.0.1:11434/v1';
      input.value='0';output.value='0';
      if(!source.value)source.value='https://ollama.com';
    }
  };
  provider.addEventListener('change',syncProviderUI);syncProviderUI();
  const form=studioForm('Modeli, tarifeyi ve bağlantıyı kaydet',async()=>{
    await api('/api/model-baglantilari',{provider:provider.value,model:model.value,api_key:key.value,
      ...(provider.value==='local_openai'?{endpoint_url:endpoint.value.trim()}:{}),
      remember:rememberKey.checked,
      input_rate:Math.round(Number(input.value)*1000000),output_rate:Math.round(Number(output.value)*1000000),
      max_tokens:Number(tokens.value),price_source:source.value,checked:new Date().toISOString(),confirmed:true});
    key.value='';await showAlternateModels();
  });
  form.form.append(studioField('Sağlayıcı',provider),epField,studioField('Hesabındaki model kimliği',model),
    studioField('API anahtarı (yerel Ollama için boş bırakabilirsin)',key),
    studioField('Bu cihazda kalıcı olarak şifreli hatırla (sen koparana kadar bağlı kalır)',rememberKey),
    studioField('Girdi · USD / milyon token',input),
    studioField('Çıktı · USD / milyon token',output),studioField('Kontrol ettiğin tarife bağlantısı',source),
    studioField('En fazla çıktı tokenı',tokens),form.action);panel.append(form.form);
  for(const item of state.items)panel.append(element('p',item.provider+' · '+item.model+' · '+(item.connected?(item.remembered?'Bağlı · Şifreli kasada kayıtlı':'Bağlantı anahtarı mevcut (oturum)'):'Anahtar bekliyor')));
}

if(!isPhone){
  window.activeFocusWork='';
  const startWork=byId('start-personal-work');
  startWork.addEventListener('click',()=>studioAction(startWork,()=>showPersonalStudio(window.activeFocusWork||'')));
  const topStatusBar=byId('top-status-bar');
  const focusSelect=byId('active-work-focus');
  const livePill=byId('atelier-live-status');
  if(focusSelect){
    focusSelect.addEventListener('change',()=>{
      window.activeFocusWork=focusSelect.value||'';
      const todayWork=byId('today-work');
      if(todayWork&&[...todayWork.options].some(o=>o.value===window.activeFocusWork)){
        todayWork.value=window.activeFocusWork;
        todayWork.dispatchEvent(new Event('change'));
      }
    });
  }
  if(livePill){
    livePill.addEventListener('click',()=>studioAction(livePill,()=>{
      const topState=window.latestTopApprovals||{};
      // L7 (Ö1): duran iş varken hap onu açar (Bugün → İşlem gerekiyor: neden + Yeniden dene).
      if(topState.stopped>0&&typeof window.atolyeOpen==='function')return window.atolyeOpen('onay','durdu:');
      if(topState.todayInbox>0&&!topState.meczup&&!topState.activeJobs){
        const todayBtn=byId('open-today');
        if(todayBtn&&todayBtn.getAttribute('aria-expanded')!=='true'){todayBtn.click();return;}
      }
      return showPersonalStudio(window.activeFocusWork||'');
    }));
  }
  const modelPill=byId('model-status');
  modelPill?.addEventListener('click',()=>byId('open-connections')?.click());
  const dock=byId('desk-dock');
  const details=element('details','','secondary-tools');
  details.append(element('summary','Çalışma araçları'));
  const menu=element('div','','secondary-tools-menu');
  for(const id of ['open-guide','open-atlas','open-development','open-publication']){
    const btn=byId(id);
    if(btn){
      btn.addEventListener('click',()=>{details.open=false;});
      menu.append(btn);
    }
  }
  details.append(menu);
  document.addEventListener('pointerdown',event=>{
    if(details.open&&!details.contains(event.target))details.open=false;
  });
  document.addEventListener('keydown',event=>{
    if(event.key==='Escape'&&details.open)details.open=false;
  });
  const goalGroup=element('div','','dock-goal-group');
  const homeStatus=byId('personal-home-status');
  homeStatus.className='dock-goal-status';
  goalGroup.append(homeStatus,startWork);
  dock.append(details,goalGroup);
  byId('open-tasks').textContent='İşler';
  byId('personal-home').hidden=true;
  const setting=element('details');setting.append(element('summary','Diğer model bağlantıları'),studioButton('Model bağlantılarını düzenle',showAlternateModels),elleSecenekler(studioButton('Ses dökümü tarifesini kaydet',showAudioTariff)));byId('desk-settings').append(setting);
  let pending=false;
  let chatStarted=false;
  const refresh=async()=>{
    if(!connected||document.hidden||pending||deskDialog.open)return;
    pending=true;
    try{
      const [{items,works},runs,hier]=await Promise.all([
        api(queryPath('/api/bugun',window.activeFocusWork?{work:window.activeFocusWork}:{})),
        api(queryPath('/api/kisisel-calisma',window.activeFocusWork?{work:window.activeFocusWork}:{})),
        api(queryPath('/api/hiyerarsi',window.activeFocusWork?{work:window.activeFocusWork}:{}))
      ]);
      if (!chatStarted) {
        chatStarted=true;
        showMeczupChat('',false,false).catch(error => notify(error.message,true));
      }
      if(topStatusBar)topStatusBar.hidden=false;
      if(focusSelect&&Array.isArray(works)){
        const cur=window.activeFocusWork||'';
        const sig=works.map(w=>w.id+':'+w.title).join('|');
        if(focusSelect.dataset.sig!==sig){
          focusSelect.dataset.sig=sig;
          focusSelect.replaceChildren(new Option('Odak: Tüm eserler',''),...works.map(w=>new Option('Odak: '+w.title,w.id)));
          if([...focusSelect.options].some(o=>o.value===cur))focusSelect.value=cur;
        }
      }
      const running=runs.items.filter(r=>r.goal_state==='running').length;
      const awaitingMeczup=(hier.chains||[]).filter(c=>c.state==='awaiting_owner'||c.state==='awaiting_owner_approval').length;
      homeStatus.textContent=items.length+' açık · '+running+' çalışma'+(awaitingMeczup?' · '+awaitingMeczup+' Meczup onayı':'');
      const target=byId('personal-home-items');if(!target.contains(document.activeElement)){
        target.replaceChildren(...items.slice(0,4).map(item=>studioButton(item.title+' · '+item.status,()=>openTodayItem(item))));
      }
    }catch(error){homeStatus.textContent=error.message;}
    finally{pending=false;}
  };
  window.refreshPersonalHome=refresh;
  degisinceCalistir(refresh);refresh();  // M13: 5 sn yoklama yerine olay
}

function personalStateLabel(value){return ({running:'Çalışıyor',done:'Dosya hazır',pending:'Sırada',blocked:'Engel var',awaiting_review:'İnceleme bekliyor',awaiting_revision:'Düzeltme bekliyor',completed:'Tamamlandı',remote_waiting:'Uzak araç bekleniyor',expired:'Süre doldu'})[value]||value;}
function personalToolLabel(value){return ({inventory:'Dosya denetimi',handoff:'İş devri',audio_analysis:'Ses analizi',audio_convert:'Ses dönüşümü',render_video:'Video üretimi',book_layout:'Kitap mizanpajı',ocr:'Metin çıkarma',read_source:'Kaynak inceleme',model_draft:'Ajan taslağı',agent_plan:'Meczup araç planı',publication_package:'Yayın paketi',local_transcription:'Yerel döküm',specialist_synthesis:'Uzman oda sentezi'})[value]||value;}
function approvalResolution(work,goal,refresh){
  const note=studioControl('textarea',{required:true,maxLength:1000,placeholder:'Devam kararı ve gerekçesi'});
  const form=studioForm('Mevcut yetkilerle çalışmaya devam et',async()=>{
    await api('/api/otonom-hedef',{work:work.id,id:goal,action:'resolve_approval',decision:'continue_local',request_id:newRequestId(),note:note.value,confirmed:true});await refresh();
  });form.form.append(studioField('Karar gerekçesi',note),element('p','Bu karar yayın, yeni harcama veya özel dosya aktarımı yetkisi eklemez.'),form.action);return form.form;
}
function remoteToolPanel(run,work,refresh){
  const panel=element('details');panel.append(element('summary','Bu adımı bilgisayarımda çalıştır'));
  const pending=run.operations.find(op=>['blocked','remote_waiting'].includes(op.state));
  const existing=run.remote_grants.filter(r=>!r.revoked&&r.state!=='completed');
  if(!pending&&!existing.length){panel.hidden=true;return panel;}
  for(const grant of existing)panel.append(element('p','İzin · '+grant.expires),studioButton('Bu uzak erişimi iptal et',async()=>{
    await api('/api/uzak-arac-izin',{run:run.id,revoke:grant.id});await refresh();
  }));
  if(!pending||existing.length)return panel;
  const args=pending.args;const files=[...new Set([args.asset,args.audio,args.srt,...(args.scenes||[]).map(s=>s.asset)].filter(Boolean))];
  if(!files.length)return panel;
  panel.append(element('p',personalToolLabel(pending.tool)+' için '+files.length+' seçili dosya aktarılacak. Ana Atölye kodu paylaşılmaz. Bilgisayarda uzak_arac.py bu süreli anahtarla çalışır; uzak bağlantıda HTTPS gerekir.'));
  const consent=studioControl('input',{type:'checkbox',required:true});const output=element('div');
  const form=studioForm('Yalnız bu adım için süreli anahtar oluştur',async()=>{
    const result=await api('/api/uzak-arac-izin',{run:run.id,assets:files,hours:1,confirmed_transfer:consent.checked});
    const token=studioControl('input',{readOnly:true,type:'password',value:result.token});
    output.replaceChildren(element('p','Anahtarı bilgisayarındaki yürütücüye bir kez aktar. Bu ekrandan çıkınca tekrar gösterilmez.'),token,
      studioButton('Anahtarı kopyala',async()=>{await navigator.clipboard.writeText(result.token);notify('Süreli anahtar kopyalandı.');}),
      studioButton('Anahtarı aktardım',async()=>{output.remove();await refresh();}),
      ...result.files.map(f=>element('p',f.name+' · '+f.sha256)));
    output.dataset.remoteKey='true';
    form.action.disabled=true;
  });form.form.append(studioField('Bu dosyaların kendi bilgisayarıma aktarımını onaylıyorum',consent),form.action);panel.append(form.form,output);return panel;
}
async function showMeasurementIdeas(work){
  const panel=studioSection('Ölçümlerden deneme önerileri');const data=await api(queryPath('/api/deney-onerileri',{work:work.id}));
  if(!data.items.length)panel.append(element('p','Önce dönem ve içerik sürümü belli bir ölçüm kaydet.'));
  for(const row of data.items){
    const card=element('section');card.append(element('h3',row.hypothesis),element('p','Ölçüm dönemi · '+row.source.start+' – '+row.source.end),
      element('p',Object.entries(row.observed_metrics).map(([name,value])=>name+': '+value).join(' · ')),element('p',row.measurement));panel.append(card);
  }
}
async function showWorkLessons(work,rooms){
  const panel=studioSection('Kanıtlı öğrenme');const scope=studioSelect(work.rooms.flatMap(room=>(rooms[room]||[]).map(agent=>[room+'|'+agent,room+' · '+agent])));
  const content=element('section');panel.append(studioField('Oda ve ajan',scope),content);
  const draw=async()=>{
    const [room,agent]=scope.value.split('|');const data=await api(queryPath('/api/ogrenme-kanitlari',{work:work.id,room,agent}));content.replaceChildren();
    for(const [version,result] of Object.entries(data.method_comparisons))content.append(element('p','Yöntem v'+version+' · '+result.passed+'/'+result.evaluations+' insan değerlendirmesi geçti.'));
    if(!data.lessons.length)content.append(element('p','Bu ajana ait sonuç veya hata dersi henüz kaydedilmemiş.'));
    for(const candidate of data.growth_candidates||[]){
      const box=element('details');box.append(element('summary','Gelişim adayı · '+candidate.skill_name+' · '+candidate.state),element('p',candidate.rationale),element('pre',candidate.proposed_instructions));
      if(candidate.state==='pending')box.append(
        studioButton('Beceri önerisine çevir (Onayla)',async()=>{await api('/api/ogrenme-gelisim',{work:work.id,id:candidate.id,action:'decide',decision:'approved',confirmed:true});notify('Beceri önerisi oluşturuldu.');await draw();}),
        studioButton('Adayı reddet',async()=>{await api('/api/ogrenme-gelisim',{work:work.id,id:candidate.id,action:'decide',decision:'rejected'});await draw();})
      );
      content.append(box);
    }
    for(const lesson of data.lessons){
      const item=element('details');item.append(element('summary',lesson.note),element('p',lesson.evidence));
      const name=studioControl('input',{required:true,maxLength:100});const instructions=studioControl('textarea',{required:true,minLength:60,maxLength:2800,rows:4});
      const form=studioForm('İncelenmek üzere beceri öner',async()=>{
        await api('/api/ogrenme-beceri-oner',{work:work.id,room,agent,lesson:lesson.id,skill_id:'ozel-ders-'+newRequestId().slice(0,12),name:name.value,description:lesson.note.slice(0,280),instructions:instructions.value});notify('Öneri kaydedildi. Ajan becerilerinden incelenip onaylanmadan etkinleşmez.');
      });form.form.append(studioField('Beceri adı',name),studioField('Bu kanıttan çıkarılan uygulanabilir yöntem',instructions),form.action);item.append(elleSecenekler(form.form));content.append(item);// GEL-026-B1: öneri benzer düzeltmelerden kendiliğinden çıkar
    }
  };scope.addEventListener('change',()=>studioAction(scope,draw));await draw();
}
async function showAudioTariff(){
  const panel=studioSection('Ses dökümü tarifesi');panel.append(element('p','Atölye ses dökümü fiyatını bildiği model fiyatından kendisi alır. Bunu yalnız resmî sayfada farklı bir ses fiyatı görürsen doldur.','sub'));const data=await api('/api/model-baglantilari');
  const model=studioSelect(Object.entries(data.gemini_models).map(([id,name])=>[name,name]));
  const input=studioControl('input',{type:'number',min:0,step:'0.000001',required:true});const output=studioControl('input',{type:'number',min:0,step:'0.000001',required:true});const source=studioControl('input',{type:'url',required:true});
  const form=studioForm('Kontrol ettiğim ses tarifesini kaydet',async()=>{
    await api('/api/ses-tarifesi',{model:model.value,input_rate:Math.round(Number(input.value)*1000000),output_rate:Math.round(Number(output.value)*1000000),source:source.value,checked:new Date().toISOString(),confirmed:true});notify('Tarife kaydedildi. Dökümden önce gerçek girdi tokenı sayılarak bütçe ayrılacak.');
  });form.form.append(studioField('Ses kabul eden kayıtlı Gemini modeli',model),studioField('Girdi USD / milyon token',input),studioField('Çıktı USD / milyon token',output),studioField('Ses tarifesinin resmi kaynağı',source),form.action);panel.append(form.form);
}
async function showMcpTools(work){
  const panel=studioSection('İzinli dış okuma araçları');const data=await api('/api/mcp-araclari');
  panel.append(element('p','Yalnız önceden izin verdiğin okuma veya üretim MCP araçları kullanılabilir. Gönderilecek alanları, kredi/hak notunu her çağrıdan önce görürsün.'));
  for(const server of data.items)for(const tool of server.tools){
    const fields=[];const form=studioForm(server.name+' · '+tool.name+(server.room?' ('+roomNames[server.room]||server.room+')':''),async()=>{
      const arguments_={};for(const f of fields)if(f.control.value!==''||f.schema.type==='boolean')arguments_[f.name]=f.schema.type==='boolean'?f.control.checked:['integer','number'].includes(f.schema.type)?Number(f.control.value):f.control.value;
      const payload={request_id:newRequestId(),work:work.id,server:server.id,tool:tool.name,arguments:arguments_};const preview=await api('/api/mcp-onizle',payload);
      const view=element('section');view.append(element('p','Gönderilecek içerik · '+JSON.stringify(preview.arguments)));
      if(preview.rights_note)view.append(element('small',preview.rights_note));
      view.append(studioButton('Bu içeriği seçili araca gönder',async()=>{
        const result=await api('/api/mcp-calistir',{...payload,mode:preview.mode,approval:preview.approval,confirmed:true});for(const out of result.outputs)view.append(studioButton(out.name,()=>downloadWorkAsset(out.asset,out.name)));
      }));form.form.append(view);
    });
    let supported=true;
    for(const [name,schema] of Object.entries(tool.inputSchema.properties||{})){
      if(schema.type==='object'){supported=false;break;}
      const control=schema.enum?studioSelect(schema.enum.map(x=>[String(x),String(x)])):studioControl('input',{type:schema.type==='boolean'?'checkbox':['integer','number'].includes(schema.type)?'number':'text',required:(tool.inputSchema.required||[]).includes(name)});
      fields.push({name,schema,control});form.form.append(studioField(schema.title||name,control));
    }
    if(supported){form.form.append(form.action);panel.append(form.form);}
  }
  const add=element('details');add.append(element('summary','Güvendiğim okuma sunucusunu ekle'));
  const name=studioControl('input',{required:true,maxLength:100});const url=studioControl('input',{type:'url',required:true});const key=studioControl('input',{type:'password',autocomplete:'off'});
  const rememberMcp=studioControl('input',{type:'checkbox',checked:true});
  const allowProd=studioControl('input',{type:'checkbox'});
  const authMode=studioSelect([['bearer','API Anahtarı / Bearer'],['oauth','OAuth Girişi (örn. Suno MCP)']]);
  const roomScope=studioSelect([['','Tüm odalar'],...(work.rooms||[]).map(r=>[r,roomNames[r]||r])]);
  const rights=studioControl('input',{maxLength:400});
  const chosen=element('section');
  if((data.presets||[]).length){
    const bar=element('div');
    for(const preset of data.presets){
      bar.append(studioButton('Şablon: '+preset.name,async()=>{
        name.value=preset.name;url.value=preset.endpoint||'';authMode.value=preset.auth_mode||'oauth';
        allowProd.checked=!!preset.allow_production;if(preset.room&&[...roomScope.options].some(o=>o.value===preset.room))roomScope.value=preset.room;
        rights.value=preset.rights_note||'';
      }));
      if(preset.endpoint&&typeof connectMcpPreset==='function')bar.append(studioButton('Tek dokunuşla bağlan: '+preset.name,()=>connectMcpPreset(preset.id,()=>showMcpTools(work))));
    }
    add.append(bar);
  }
  const discover=studioForm('Bu sunucunun okuma araçlarını göster',async()=>{
    const args={name:name.value,endpoint:url.value,api_key:key.value,remember:rememberMcp.checked,allow_production:allowProd.checked,auth_mode:authMode.value,room:roomScope.value,rights_note:rights.value,confirmed:true};
    const result=await api('/api/mcp-araclari',{...args,action:'discover'});chosen.replaceChildren();
    chosen.append(element('small',result.notice));
    const boxes=result.tools.map(tool=>({tool,box:studioControl('input',{type:'checkbox'})}));
    for(const x of boxes)chosen.append(studioField(x.tool.name+' ('+(x.tool._mode==='production'?'üretim':'okuma')+') · '+(x.tool.description||''),x.box));
    chosen.append(studioButton('Seçtiklerimi izin listesine kaydet',async()=>{await api('/api/mcp-araclari',{...args,tools:boxes.filter(x=>x.box.checked).map(x=>x.tool.name)});key.value='';await showMcpTools(work);}));
  });discover.form.append(studioField('Sunucu adı',name),studioField('Açık HTTPS araç adresi',url),studioField('Kimlik doğrulama',authMode),studioField('Bağlı oda (isteğe bağlı)',roomScope),studioField('Üretim araçlarına izin ver (Suno / görsel / video)',allowProd),studioField('Hak / kredi notu',rights),studioField('API anahtarı (gerekiyorsa)',key),studioField('Bu cihazda şifreli hatırla (Android Keystore / Yerel Kasa)',rememberMcp),discover.action);add.append(discover.form,chosen);panel.append(add);

  const oauthBox=element('details');oauthBox.append(element('summary','OAuth PKCE ile bağlan (Suno MCP / Higgsfield vb.)'));
  const oauthServer=studioSelect([['','Yeni veya seçili sunucu'],...data.items.map(s=>[s.id,s.name+' ('+s.id+')'])]);
  const authUrl=studioControl('input',{type:'url',required:true,placeholder:'https://api.suno.com/oauth/authorize'});
  const tokenUrl=studioControl('input',{type:'url',required:true,placeholder:'https://api.suno.com/oauth/token'});
  const clientId=studioControl('input',{required:true,maxLength:160,placeholder:'MCP istemci kimliği (client_id)'});
  const redirectUri=studioControl('input',{required:true,maxLength:300,value:'http://127.0.0.1:8765/oauth/callback'});
  const scope=studioControl('input',{maxLength:200,value:'mcp'});
  const rememberOauth=studioControl('input',{type:'checkbox',checked:true});
  const oauthResult=element('section');
  const oauthStart=studioForm('OAuth PKCE bağlantısı oluştur',async()=>{
    const started=await api('/api/mcp-araclari',{action:'oauth_start',server:oauthServer.value,authorize_url:authUrl.value,token_url:tokenUrl.value,client_id:clientId.value,redirect_uri:redirectUri.value,scope:scope.value});
    const codeInput=studioControl('input',{required:true,maxLength:512,placeholder:'Otomatik dönmediyse yetki kodunu (code) buraya yapıştırın'});
    const finishForm=studioForm('OAuth girişini tamamla',async()=>{
      const done=await api('/api/mcp-araclari',{action:'oauth_finish',state:started.state,code:codeInput.value,remember:rememberOauth.checked});
      notify('MCP OAuth bağlantısı tamamlandı ('+done.server+').');
      await showMcpTools(work);
    });
    finishForm.form.append(studioField('Dönen yetki kodu (code)',codeInput),finishForm.action);
    oauthResult.replaceChildren(
      element('p',started.notice+' /oauth/callback adresi aynı cihazda otomatik yakalar.'),
      studioLink('Yetkilendirme sayfasını aç (PKCE)',started.authorize_url),
      element('small','Oturum durumu (state): '+started.state),
      finishForm.form
    );
  });
  oauthStart.form.append(studioField('Bağlanacak MCP sunucusu',oauthServer),studioField('Yetkilendirme adresi (authorize_url)',authUrl),
    studioField('Belirteç adresi (token_url)',tokenUrl),studioField('İstemci kimliği (client_id)',clientId),
    studioField('Dönüş adresi (redirect_uri)',redirectUri),studioField('İzin kapsamı (scope)',scope),
    studioField('Belirteci şifreli kasada hatırla',rememberOauth),oauthStart.action);
  oauthBox.append(oauthStart.form,oauthResult);panel.append(oauthBox);
}
async function showPaperAccount(work){
  const panel=studioSection('Sanal portföy');const data=await api(queryPath('/api/sanal-broker',{work:work.id}));panel.append(element('p','Bu ekran gerçek emir göndermez. Kaynak fiyatıyla sanal bakiye ve pozisyon kaydı tutar.'));
  for(const a of data.accounts)panel.append(element('p',a.currency+' · '+(a.cash_cents/100)+' · '+Object.entries(a.positions).map(([s,q])=>s+': '+q).join(', ')));
  const currency=studioSelect(['TRY','USD','EUR','GBP'].map(x=>[x,x]));const capital=studioControl('input',{type:'number',min:1,step:0.01,required:true});
  const fund=studioForm('Başlangıç sanal bakiyesini belirle',async()=>{await api('/api/sanal-broker',{work:work.id,currency:currency.value,action:'fund',capital_cents:Math.round(Number(capital.value)*100),confirmed:true});await showPaperAccount(work);});fund.form.append(studioField('Para birimi',currency),studioField('Başlangıç bakiyesi',capital),fund.action);panel.append(fund.form);
  const symbol=studioControl('input',{required:true,maxLength:30});const side=studioSelect([['buy','Sanal al'],['sell','Sanal sat']]);const quantity=studioControl('input',{required:true,type:'number',min:0.000001,step:'any'});const price=studioControl('input',{required:true,type:'number',min:0.000001,step:'any'});const fee=studioControl('input',{type:'number',min:0,step:0.01,value:'0'});const source=studioControl('input',{required:true,maxLength:1000});
  const order=studioForm('Bu sanal işlemi kaydet',async()=>{await api('/api/sanal-broker',{work:work.id,currency:currency.value,request_id:newRequestId(),symbol:symbol.value,side:side.value,quantity:quantity.value,price:price.value,fee_cents:Math.round(Number(fee.value)*100),source:source.value,observed:new Date().toISOString(),confirmed:true});await showPaperAccount(work);});
  order.form.append(studioField('Varlık simgesi',symbol),studioField('İşlem',side),studioField('Adet',quantity),studioField('Az önce gözlediğin kaynak fiyatı',price),studioField('Komisyon',fee),studioField('Fiyat kaynağı',source),order.action);panel.append(order.form);
  const file=studioControl('input',{type:'file',accept:'.csv',required:true});const reconcile=studioForm('CSV ekstreyi kayıtlarla karşılaştır',async()=>{
    if(!file.files[0]||file.files[0].size>1000000)throw new Error('En çok 1 MB CSV ekstre seç.');const result=await api('/api/sanal-broker',{work:work.id,action:'reconcile',csv:await file.files[0].text()});panel.append(element('p',result.rows+' satır · '+result.findings.length+' uyuşmazlık. Emir kayıtları değiştirilmedi.'),...result.findings.map(f=>element('p',(f.line||'')+' · '+f.kind+' · '+f.id)));
  });reconcile.form.append(element('p','Ekstre kolonları: id, symbol, currency, side, quantity, price, fee_cents'),studioField('Ekstre dosyası',file),reconcile.action);panel.append(reconcile.form);
}
