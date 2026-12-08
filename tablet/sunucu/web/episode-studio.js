'use strict';

// One folded editor in the existing work window. No new top-level navigation.
function episodeStudio(work, hub, state, refresh, episodeStatus) {
  const section=companyDetails('Çok dilli bölüm · '+(state.ready?'paket hazırlanabilir':'hazırlık'));
  section.dataset.episode=work.id;
  const status=element('div');
  status.append(element('p',state.plan ? state.plan.languages.join(' · ')+' · '+state.plan.title : 'Kaynak master ve hedef dilleri belirle.'));
  for(const reason of state.blockers)status.append(element('p',reason,'studio-error'));
  status.append(element('small',state.notice));section.append(status);
  if(episodeStatus){
    const cost=episodeStatus.cost;const overview=companyDetails('Bölümün kısa durumu ve kaynakları');
    overview.append(element('p',episodeStatus.message),
      element('p','Model · gerçekleşen '+(cost.spent_micros/1000000)+' USD · ayrılmış '+(cost.held_micros/1000000)+' USD · henüz ayrılmamış üst tahmin '+(cost.planned_unreserved_micros/1000000)+' USD'),
      element('p',cost.budget_micros===null?'Eser model bütçesi belirlenmedi.':'Eser model bütçesi '+(cost.budget_micros/1000000)+' USD'),
      element('small',cost.notice));
    if(cost.unknown_amounts)overview.append(element('p',cost.unknown_amounts+' model kaydının tutarı bilinmiyor.','studio-error'));
    section.append(overview);
  }
  const editor=projectChoice([['plan','Kaynak ve dil planı'],['metadata','Başlık ve açıklama'],['subtitle','Altyazı dosyası'],
    ['social','Sosyal medya metni'],['translation','Çeviri metni'],['dub','Dublaj dosyası'],['cut','Platform kesiti'],
    ['thumbnail','Kapak'],['promotion','Tanıtım planı'],['campaign','Bölüm olaylarından organik hazırlık'],['glossary','Eser adı ve terim eşlemesi'],['translate','Uzun metin ve altyazı çevirisi'],['workflow','Odalar birlikte hazırlasın'],['review','Çıktıları incele'],['media','Gerçek kare ve sesle uzman incelemesi'],['package','Bölüm paketi'],['release','Bölümün yayın kararı'],['orchestra','Orkestra, model kademesi ve bağımsız denetim'],['trend_radar','Trend radarı ve proje önerileri'],['cinecode','Boyalı kare + 2.5D sahne ve 6 soruluk jüri'],['growth','Seri, çoklu platform ölçüm, topluluk ve reklam planı'],['diagnostics','Tanı ve geçici alan']],'Bir işlem seç');
  const jumpTo=target=>{editor.value=target;editor.dispatchEvent(new Event('change'));};
  let nextTitle='Kaynak ve hedef dilleri belirle',nextDesc='Bölümün ana ses/video kaynağını ve yayın dillerini tek kez kaydet.',nextTarget='plan';
  if(state.plan){
    if(state.ready&&!(state.packages||[]).length){
      nextTitle='Bölüm paketi oluşturmaya hazır';nextDesc='Tüm zorunlu çıktılar incelemeden geçti; tek yerel paket mühürleyebilirsin.';nextTarget='package';
    }else if((state.packages||[]).length){
      nextTitle='Yayın kararına veya YouTube eklerine geç';nextDesc='Mühürlü paket hazır; yayın takvimi, zamanlı yayın (publishAt) veya tanıtıma geçebilirsin.';nextTarget='release';
    }else if((state.blockers||[]).length){
      nextTitle='Odalarla eksikleri tamamla veya incele';nextDesc=state.blockers[0];nextTarget='workflow';
    }else{
      nextTitle='Çıktıları incele veya 2.5D sahne kur';nextDesc='Onay bekleyen çıktıları kontrol et ya da boyalı karelerle 2.5D sahne oluştur.';nextTarget='review';
    }
  }
  const nextCard=element('div','','next-step-card');
  const nextInfo=element('div','','next-step-copy');
  nextInfo.append(element('small','Sıradaki tek adım','next-step-eyebrow'),element('strong',nextTitle),element('p',nextDesc));
  const nextBtn=studioButton('Bu adıma geç',()=>jumpTo(nextTarget));nextBtn.className='primary';
  nextCard.append(nextInfo,nextBtn);
  const quickBar=element('div','','quick-pills');
  for(const [k,lbl] of [['cinecode','2.5D Sahne'],['orchestra','Orkestra & DEVIR'],['growth','Büyüme & YouTube'],['trend_radar','Trend Radarı']]){
    quickBar.append(studioButton(lbl,()=>jumpTo(k)));
  }
  section.append(nextCard,quickBar,studioField('Bölümde düzenlenecek alan',editor));
  const body=element('div');section.append(body);
  let mediaURLs=[];
  const clearMedia=()=>{for(const url of mediaURLs)URL.revokeObjectURL(url);mediaURLs=[];};
  deskDialog.addEventListener('close',clearMedia,{once:true});
  const local=hub.files.filter(file=>!file.url);
  const filePicker=(selected='')=>{const node=projectChoice(local.map(file=>[file.id,file.name]));node.value=selected;return node;};
  const call=(action,values,request_id)=>api('/api/bolum-islem',{work:work.id,action,request_id:request_id||newRequestId(),...values});
  const save=async(action,values,id)=>{const result=await call(action,values,id);await refresh();return result;};
  const chooseLanguage=()=>studioSelect((state.plan?.languages||['tr','en']).map(tag=>[tag,tag]));
  const draw=()=>{
    clearMedia();body.replaceChildren();const kind=editor.value;const contract=state.plan;
    if(kind==='orchestra'){orchestraPane(work,body);return;}
    if(kind==='trend_radar'){trendRadarPane(work,body);return;}
    if(kind==='cinecode'){cinecodePane(work,local,body);return;}
    if(kind==='growth'){growthPane(work,local,body);return;}
    if(kind==='media'){
      const choices=work.rooms.filter(room=>['Kurgu','Müzisyen','Redaktör'].includes(room));
      if(!choices.length){body.append(element('p','Medya incelemesi için ilgili görsel/ses/yazı odasını eserde aç.'));return;}
      const room=studioSelect(choices.map(value=>[value,roomNames[value]||value]));const agent=studioSelect([]);
      const agents=()=>{agent.replaceChildren(...(work.companyRooms[room.value]||[]).map(value=>new Option(value,value)));
        if(room.value==='Kurgu')agent.value='Görsel Yönetmen';};agents();room.onchange=agents;
      const deliveries=new Map();
      for(const file of hub.files)for(const version of file.versions||[]){
        if(!deliveries.has(version.job)||deliveries.get(version.job).version<version.version)deliveries.set(version.job,{...version,asset:file.id});
      }
      const delivery=projectChoice([...deliveries.values()].map(row=>[row.job,(hub.jobs.find(job=>job.id===row.job)?.title||'Teslim')+' · v'+row.version]),'Ayrı dosya incelemesi');
      const selectedAsset=filePicker();selectedAsset.onchange=()=>{const matches=[...deliveries.values()].filter(row=>row.asset===selectedAsset.value);delivery.value=matches.length===1?matches[0].job:'';};
      delivery.onchange=()=>{if(delivery.value)selectedAsset.value=deliveries.get(delivery.value).asset;};
      const fields={asset:projectLabel(selectedAsset,'Kaynak medya dosyası'),delivery:projectLabel(delivery,'Bağlı güncel teslim (isteğe bağlı)'),
        review_room:projectLabel(room,'Denetim odası'),reviewer:projectLabel(agent,'İnceleyen uzman'),
        start_seconds:projectLabel(projectInput('0','number'),'İlk zaman (saniye)'),
        end_seconds:projectLabel(projectInput('0','number'),'Son zaman (0: ilk 30 saniyeye kadar)'),
        interval:projectLabel(projectInput('2','number'),'Kare aralığı (saniye)'),
        criteria:projectLabel(projectText(),'İnceleme ölçütleri (isteğe bağlı)'),
        include_episode_text:projectLabel(projectInput('','checkbox'),'Bölüm kaynak metni/SRT de modele dahil olsun')};
      const shown=element('div');let epoch=0;
      const form=projectForm(body,'Gerçek medya örneklerini ve maliyeti gör',fields,async values=>{
        const ticket=++epoch;shown.replaceChildren();clearMedia();
        const preview=await api('/api/medya-denetim-onizle',{...values,work:work.id,request_id:newRequestId(),model:'kapsamli',
          ...(values.delivery?{job:values.delivery,version:deliveries.get(values.delivery).version}:{}),
          start_ms:Math.round(values.start_seconds*1000),end_ms:Math.round(values.end_seconds*1000),sample_interval_ms:Math.round(values.interval*1000)});
        if(ticket!==epoch||!shown.isConnected)return {};
        shown.append(element('p',preview.notice),element('p','İncelenen aralık '+preview.coverage.start_ms+'–'+preview.coverage.end_ms+' ms. '+preview.coverage.unseen),
          element('p','Üst rezervasyon '+(preview.maximum_micros/1000000)+' USD · '+preview.model));
        if(preview.source.independence==='producer_not_recorded')shown.append(element('p','Üretici kaydı bağlı değil; üreticiden bağımsızlık ayrıca doğrulanmalı.'));
        for(const sample of preview.samples){
          const response=await fetch(queryPath('/api/eser-indir',{id:sample.asset}),{headers:{Authorization:'Bearer '+token}});
          if(!response.ok)throw new Error('Denetim örneği açılamadı.');
          const received=await response.blob();const blob=new Blob([received],{type:sample.mime});if(ticket!==epoch||!shown.isConnected)return {};
          const url=URL.createObjectURL(blob);mediaURLs.push(url);
          const node=sample.kind==='frame'?studioControl('img',{src:url,alt:'Kare '+sample.index+' · '+sample.at_ms+' ms'}):studioControl('audio',{src:url,controls:true,preload:'metadata'});
          node.style.maxWidth='100%';if(sample.kind==='frame')node.dataset.mediaFrame=String(sample.index);shown.append(node);
        }
        const prompt=companyDetails('Modele gidecek kapsam ve ölçütler');prompt.append(element('pre',preview.prompt));shown.append(prompt);
        shown.append(studioButton('Bu örneklerle uzman görüşünü al',async()=>{
          if(ticket!==epoch)throw new Error('Medya seçimi değişti. Yeniden önizle.');
          const result=await api('/api/medya-denetim',{work:work.id,request_id:preview.id,preview:preview.id,approval:preview.approval,confirmed:true});
          shown.replaceChildren(element('p','Örneklenmiş aralık için model önerisi · insan kabulü ve yayın değildir.'),
            element('p',result.report.model_findings.summary));clearMedia();
          for(const finding of result.report.model_findings.findings)shown.append(element('p',finding.at_ms+' ms · '+finding.observation+' · '+finding.suggestion));
          if(result.current_source_stale)shown.append(element('p','Kaynak değişti. Bu öneri güncel kabul edilemez.','studio-error'));
          for(const output of result.outputs)shown.append(projectDownload(output));
        }));return {};
      });
      const invalidate=()=>{epoch++;shown.replaceChildren();clearMedia();};
      form.form.form.addEventListener('input',invalidate);form.form.form.addEventListener('change',invalidate);
      body.append(shown);return;
    }
    if(kind==='plan'){
      const c=contract||{};
      projectForm(body,'Bölüm planını kaydet',{
        title:projectLabel(projectInput(c.title||work.title),'Bölüm başlığı'),
        languages:projectLabel(projectInput((c.languages||['tr','en']).join(', ')),'Yayın dilleri (virgülle)'),
        source_language:projectLabel(projectInput(c.source_language||'tr'),'Kaynak dil'),
        master:projectLabel(filePicker(c.sources?.master?.asset),'Kaynak master'),
        transcript:projectLabel(filePicker(c.sources?.transcript?.asset),'Doğrulanmış kaynak metin (isteğe bağlı)'),
        timing:projectLabel(filePicker(c.sources?.timing?.asset),'Kaynak zamanlama SRT (isteğe bağlı)'),
        cover:projectLabel(filePicker(c.sources?.cover?.asset),'Kapak kaynağı (isteğe bağlı)'),
        dubbing_languages:projectLabel(projectInput((c.dubbing_languages||[]).join(', ')),'Dublaj istenen diller (isteğe bağlı)'),
        platforms:projectLabel(projectInput((c.platforms||['YouTube']).join(', ')),'Platformlar (YouTube, Instagram, TikTok, X)'),
        timezone:projectLabel(projectInput(c.timezone||'Europe/Istanbul'),'Saat dilimi'),
        series:projectLabel(projectInput(c.series),'Seri'),
        audience:projectLabel(projectText(c.audience),'Hedef izleyici / ülkeler'),
        brand_tone:projectLabel(projectText(c.brand_tone),'Kanalın anlatımı ve üslubu')
      },(values,id)=>save('plan',{...values,version:c.version||0,
        languages:values.languages.split(',').map(s=>s.trim()).filter(Boolean),
        platforms:values.platforms.split(',').map(s=>s.trim()).filter(Boolean),
        dubbing_languages:values.dubbing_languages.split(',').map(s=>s.trim()).filter(Boolean),
        sources:Object.fromEntries(['master','transcript','timing','cover'].filter(key=>values[key]).map(key=>[key,values[key]])),
        glossary:c.glossary||[]},id));return;
    }
    if(!kind)return;
    if(kind==='diagnostics'){
      body.append(element('p','Yerel araçlar ve geçici aktarım alanı okunuyor…'));
      api('/api/atolye-tani').then(report=>{
        if(!body.isConnected||editor.value!==kind)return;
        body.replaceChildren(element('p',report.application.version+' · '+report.application.id),element('p',report.notice));
        for(const tool of report.tools)body.append(element('p',tool.tool+' · '+(tool.present?(tool.version||'kurulu'):'bu cihazda yok')));
        const dev=companyDetails('Diğer · tanı dosyası');
        dev.append(studioButton('Tanı dosyasını indir',async()=>{const saved=await api('/api/tani-islem',{work:work.id,action:'export',request_id:newRequestId()});await downloadWorkAsset(saved.asset,saved.name);}));
        body.append(dev);
        const choices=[];
        for(const file of report.temporary_files){const box=studioControl('input',{type:'checkbox',disabled:!file.eligible});
          body.append(studioField(file.id.slice(0,8)+' · '+file.bytes+' bayt · '+file.reason,box));choices.push({box,file});}
        if(choices.some(row=>row.file.eligible))body.append(studioButton('Seçili geçici dosyaları temizle',async()=>{
          await api('/api/tani-islem',{work:work.id,action:'clean',request_id:newRequestId(),confirmed:true,
            files:choices.filter(row=>row.box.checked).map(row=>({id:row.file.id,proof:row.file.proof}))});draw();
        }));
      }).catch(error=>{body.replaceChildren(element('p',error.message,'studio-error'));});return;
    }
    if(!contract){body.append(element('p','Önce kaynak ve dil planını kaydet.'));return;}
    if(kind==='campaign'){
      const connected=element('div');body.append(connected);episodePromotionPane(work,connected,{files:local,languages:contract.languages,openReview:()=>{editor.value='workflow';draw();}});return;
    }
    if(kind==='translate'){
      const connected=element('div');body.append(connected);episodeTranslationPane(work,contract,connected);return;
    }
    if(kind==='workflow'){
      body.append(element('p','Mevcut oda işleri tek hazırlık kararıyla yürür. Modellerin ürettiği taslaklar toplu insan incelemesine gelir. Teknik dosya/ses ölçümü gerçek karelerle uzman incelemesinden ayrıdır.'));
      Promise.all([api(queryPath('/api/bolum-hazirlik',{work:work.id})),api('/api/model-baglantilari')]).then(([overview,models])=>{
        if(!body.isConnected||editor.value!==kind)return;body.replaceChildren();
        const selected=[];const roles=element('fieldset');roles.append(element('legend','Bu bölüme katılacak hazırlık odaları'));
        for(const role of overview.roles){
          const box=studioControl('input',{type:'checkbox',disabled:!work.rooms.includes(role.room)});
          selected.push({id:role.id,box});roles.append(studioField(role.title+' · '+(roomNames[role.room]||role.room)+(box.disabled?' · eserde kapalı':''),box));
        }
        body.append(roles);
        const model=projectChoice([
          ...(models.gemini?Object.entries(models.gemini_models).filter(([id,name])=>models.priced_models.includes(name)).map(([id,name])=>['gemini|'+name,'Gemini · '+name]):[]),
          ...models.items.filter(row=>row.connected&&row.enabled).map(row=>['gateway|'+row.id,row.provider+' · '+row.model])
        ],'Yalnız teknik yerel adımlar / model seç');
        const minutes=studioControl('input',{type:'number',min:1,max:1440,value:'60'});
        const share=studioControl('input',{type:'checkbox'});
        body.append(studioField('Hazırlık modeli',model),studioField('Çalışma süresi (dakika)',minutes),
          studioField('Bölümün kaynak metni ve zamanlama SRT’si seçilen modele gitsin',share));
        const shown=element('div');let epoch=0;
        for(const node of [roles,model,minutes,share])node.addEventListener('change',()=>{epoch++;shown.replaceChildren();});
        // M3b-4: üst tahmin 0 USD ve eser metni gitmiyorsa önizleme ara adımı yok, hazırlık doğrudan başlar.
        body.append(studioButton('Hazırlığı başlat',async()=>{
          const ticket=++epoch;const [provider,modelId]=model.value.split('|');
          const preview=await api('/api/bolum-hazirlik-islem',{work:work.id,action:'preview',request_id:newRequestId(),
            roles:selected.filter(row=>row.box.checked).map(row=>row.id),provider:provider||'gemini',model:modelId||'',
            duration_seconds:Number(minutes.value)*60,include_episode_text:share.checked});
          if(ticket!==epoch||!shown.isConnected)return;
          const start=async()=>{
            if(ticket!==epoch)throw new Error('Hazırlık seçimi değişti.');
            await api('/api/bolum-hazirlik-islem',{work:work.id,action:'start',request_id:newRequestId(),preview:preview.id,approval:preview.approval,confirmed:true});draw();
          };
          if(!preview.maximum_micros&&!share.checked)return start();
          shown.replaceChildren(element('p',preview.notice),element('p',preview.tasks.length+' oda/dil çalışması · toplam üst tahmin '+preview.maximum_micros/1000000+' USD'));
          for(const task of preview.tasks){const card=companyDetails(task.title);card.append(element('p',task.body.room+' → '+task.body.agent));
            for(const op of task.preview.operations){card.append(element('p',op.tool));if(op.args.prompt_snapshot)card.append(element('pre',op.args.prompt_snapshot));}
            shown.append(card);}
          shown.append(studioButton('Bu kapsamla bütün hazırlığı başlat',start));
        }),shown);
        const runList=element('div');body.append(runList);let reviewing=false;let runSignature='';
        const renderRuns=items=>{
        const open=new Set([...runList.querySelectorAll('[data-episode-workflow][open]')].map(node=>node.dataset.episodeWorkflow));runList.replaceChildren();
        for(const run of items){
          const card=companyDetails('Bölüm hazırlığı · '+run.id.slice(0,8));card.dataset.episodeWorkflow=run.id;card.dataset.ready=String(run.ready_for_review);card.open=open.has(run.id);
          if(run.source_error)card.append(element('p',run.source_error,'studio-error'));
          for(const task of run.tasks){const detail=companyDetails(task.title+' · '+task.state);
            if(task.error)detail.append(element('p',task.error,'studio-error'));
            for(const output of task.outputs)detail.append(projectDownload(output));card.append(detail);}
          if(run.ready_for_review)card.append(studioButton('Bütün teslimleri birlikte incele',async()=>{
            reviewing=true;let review;
            try{review=await api('/api/bolum-hazirlik-islem',{work:work.id,action:'review_preview',request_id:newRequestId(),workflow:run.id});}
            catch(error){reviewing=false;throw error;}
            const inspect=element('div');inspect.append(element('p',review.notice));
            for(const item of review.artifact_details){const detail=companyDetails(item.slot+' · v'+item.version);
              if(item.content.title)detail.append(element('h4',item.content.title),element('p',item.content.description));
              if(item.content.body)detail.append(element('p',item.content.body));
              if(item.content.file)detail.append(projectDownload({asset:item.content.file.asset,name:item.content.file.name}));inspect.append(detail);}
            const reviewer=projectInput();const note=projectText();const confirmed=studioControl('input',{type:'checkbox'});
            inspect.append(studioField('Toplu incelemeyi yapan',reviewer),studioField('Dosya, anlam, zamanlama ve çıktı inceleme notu',note),
              studioField('Listelenen bütün oda dosyalarını ve dil çıktılarını inceledim',confirmed),
              studioButton('Bu teslimlere tek inceleme kararı ver',async()=>{
                if(!confirmed.checked)throw new Error('Önce listelenen dosyaları incele.');
                await api('/api/bolum-hazirlik-islem',{work:work.id,action:'accept',request_id:newRequestId(),workflow:run.id,
                  approval:review.approval,confirmed:true,reviewer:reviewer.value,note:note.value});await refresh();
              }));card.append(inspect);
          }));
          if(run.tasks.some(task=>!['completed','cancelled','expired'].includes(task.state)))card.append(studioButton('Bu hazırlığı durdur',async()=>{
            await api('/api/bolum-hazirlik-islem',{work:work.id,action:'cancel',request_id:newRequestId(),workflow:run.id});draw();
          }));runList.append(card);
        }
        };
        renderRuns(overview.items);runSignature=JSON.stringify(overview.items);
        const poll=async()=>{
          if(!runList.isConnected||editor.value!==kind)return;
          try{if(!reviewing){const latest=await api(queryPath('/api/bolum-hazirlik',{work:work.id}));
            if(!runList.isConnected||editor.value!==kind)return;const next=JSON.stringify(latest.items);
            if(next!==runSignature){runSignature=next;renderRuns(latest.items);}}}
          catch(error){if(runList.isConnected)runList.title=error.message;}
        };degisinceCalistir(poll,{canli:()=>runList.isConnected&&editor.value===kind});  // M13: olayla
      }).catch(error=>{body.append(element('p',error.message,'studio-error'));});return;
    }
    if(kind==='release'){
      const connected=element('div');body.append(connected);
      api(queryPath('/api/bolum-yayin',{work:work.id})).then(overview=>{
        if(!connected.isConnected||editor.value!==kind)return;connected.replaceChildren();
        connected.append(element('p','İncelenmiş bölüm paketinin dilleri ve platform metinleri aynı yayın kararına bağlanır. YouTube dil başlıklarını ve ayrı SRT izlerini aktarır. Son görünürlük seçimi varsayılan olarak gizlidir; kamuya açma ayrıca aynı önizlemede açıkça seçilir. TikTok gelen kutusu kamuya yayın değildir. Instagram yerel MP4 dosyasını Meta’ya aktararak Reels yayımlayabilir.'));
        const pack=projectChoice(state.packages.map(row=>[row.id,row.approved+' · '+row.id.slice(0,8)]),'İncelenmiş yerel paket seç');
        const date=new Date(Date.now()+3600000);const when=projectInput(new Date(date.getTime()-date.getTimezoneOffset()*60000).toISOString().slice(0,16),'datetime-local');
        const children=studioControl('input',{type:'checkbox'});const synthetic=studioControl('input',{type:'checkbox'});
        const visibility=studioSelect([['private','Gizli kalsın'],['public','Diller hazır olunca herkese açılsın']]);
        const measurements=[1,3,7].map(days=>({days,box:studioControl('input',{type:'checkbox'})}));
        connected.append(studioField('Yayınlanacak bölüm paketi',pack),studioField('Hedef zaman (cihazın saat dilimi)',when));
        const selected=[];const labels={manual:'Elle dosyalı teslim',youtube_private:'YouTube gizli yükleme',live:'X herkese açık gönderi',tiktok_draft:'TikTok gelen kutusuna teslim',instagram_reel:'Instagram Reels yayını'};
        for(const platform of contract.platforms){
          const card=companyDetails(platform);const box=studioControl('input',{type:'checkbox'});
          const mode=studioSelect(overview.modes[platform].map(value=>[value,labels[value]]));const asset=filePicker(contract.sources.master.asset);
          const account=projectInput();const updateAccount=()=>{account.readOnly=mode.value!=='manual';account.value=overview.accounts.social[mode.value]?.id||overview.accounts[platform]||'';};updateAccount();mode.onchange=updateAccount;
          card.append(studioField(platform+' bu karara dahil',box),studioField(platform+' işlem türü',mode),studioField(platform+' hedef hesap',account),studioField(platform+' dosya sürümü',asset));
          if(platform==='YouTube'){
            const options=companyDetails('YouTube görünürlük, beyan ve ölçüm seçenekleri');
            options.append(studioField('YouTube: çocuklara yönelik içerik',children),studioField('YouTube: gerçekçi yapay içerik beyanı',synthetic),studioField('YouTube son görünürlük kararı',visibility),
              element('p','İsteğe bağlı ölçüm: yayımlanan videonun ilk Pasifik takvim günleri okunur; ilk gün kısmi olabilir. Her dönem en çok üç deneme, tek analiz teslimi. Ülke bilgisi izleyici dili sayılmaz.'));
            for(const item of measurements)options.append(studioField('YouTube ölçümü: ilk '+item.days+' takvim günü',item.box));
            card.append(options);
          }
          selected.push({platform,box,mode,asset,account});connected.append(card);
        }
        const shown=element('div');let epoch=0;
        // M17-c2: yalnız 'input' — metin kutusundan onaya geçerken gelen geç 'change' önizlemeyi düşürmesin.
        connected.addEventListener('input',event=>{if(event.target.closest('[data-release-records]'))return;epoch++;shown.replaceChildren();otomatik();});
        // M17-c2: yayın hedeflerinin önizlemesi seçim değişince kendisi yazılır; karar yine tek onayda.
        const onizle=async()=>{
          const ticket=++epoch;const preview=await api('/api/bolum-yayin-islem',{work:work.id,action:'preview',request_id:newRequestId(),package:pack.value,
            entries:selected.filter(row=>row.box.checked).map(row=>({platform:row.platform,mode:row.mode.value,account:row.account.value,asset:row.asset.value,due:new Date(when.value).toISOString(),
              ...(row.mode.value==='youtube_private'?{for_children:children.checked,synthetic:synthetic.checked,youtube_visibility:visibility.value,analysis_periods:measurements.filter(item=>item.box.checked).map(item=>item.days)}:{})}))});
          if(ticket!==epoch||!shown.isConnected)return;shown.replaceChildren(element('p',preview.notice));
          for(const target of preview.entries){const card=companyDetails(target.entry.platform+' · '+target.entry.account);card.open=true;
            if(target.youtube_languages)card.append(element('p',target.youtube_languages.notice));
            if(target.analysis)card.append(element('p',target.analysis.notice));
            card.append(element('p',target.effect),element('p',new Date(target.entry.due).toLocaleString()+' · '+target.file.name),
              element('h4',target.entry.title),element('pre',target.entry.body));shown.append(card);}
          shown.append(studioButton('Listelenen yayın kapsamını tek kararla planla',async()=>{
            if(ticket!==epoch)throw new Error('Yayın seçimi değişti. Yeniden önizle.');
            const saved=await api('/api/bolum-yayin-islem',{work:work.id,action:'approve',request_id:newRequestId(),preview:preview.id,approval:preview.approval,confirmed:true});
            shown.replaceChildren(element('p','Bölüm yayın kararı kaydedildi. '+saved.notice));
            for(const entry of saved.entries)shown.append(element('p',entry.platform+' · '+entry.status+' · '+entry.effect));
            sourceErrors.set(saved.id,saved.source_error||'');await refreshRecords();
          }));
        };connected.append(shown);const otomatik=kendiligindenOnizle(shown,onizle,{hazir:()=>selected.some(row=>row.box.checked)});
        const records=element('div');records.dataset.releaseRecords='true';connected.append(records);
        const sourceErrors=new Map();const editing=new Set();let recordsSignature='',readVersion=0;
        const renderRecords=items=>{
        for(const release of items)if(release.source_checked!==false)sourceErrors.set(release.id,release.source_error||'');
        const next=JSON.stringify(items);if(editing.size||next===recordsSignature)return;recordsSignature=next;
        const open=new Set([...records.querySelectorAll('[data-release-id][open]')].map(node=>node.dataset.releaseId));
        const recoveries=new Set([...records.querySelectorAll('[data-recovery-publication][open]')].map(node=>node.dataset.recoveryPublication));records.replaceChildren();
        for(const release of items){const card=companyDetails('Yayın kararı · '+studioDate(release.created));card.dataset.releaseId=release.id;card.open=open.has(release.id);
          if(sourceErrors.get(release.id))card.append(element('p',sourceErrors.get(release.id),'studio-error'));
          for(const entry of release.entries){card.append(element('p',entry.platform+' · '+entry.status+(entry.result?' · '+entry.result:'')));
            if(entry.youtube_visibility)card.append(element('p','YouTube görünürlük · '+entry.youtube_visibility.state+(entry.youtube_visibility.error?' · '+entry.youtube_visibility.error:'')));
            if(entry.analysis){card.append(element('p','Analiz odası · '+entry.analysis.state));
              for(const period of entry.analysis.periods)card.append(element('p',period.days+' günlük ölçüm · '+period.state+' · '+period.attempts+'/3 deneme'+(period.error?' · '+period.error:'')));
              if(entry.analysis.report)card.append(projectDownload({asset:entry.analysis.report,name:'bolum-yayin-olcum-raporu.json'}));}
            for(const track of entry.youtube_language_tracks||[])card.append(element('p',track.language+' altyazı · '+track.state+(track.error?' · '+track.error:'')));
            if(entry.youtube_recovery_available){
              // M17-c3: takılan işlem kendiliğinden bir kez kurtarılır; bu kapalı satır yalnız kasıtlı duruşta (yedekten dönüş,
              // "durdur") ya da ikinci takılmada görünür.
              const recovery=companyDetails('Elle seçenekler · durdurulan işlemi aynı videoda yeniden kontrol et');
              recovery.dataset.recoveryPublication=entry.publication;recovery.open=recoveries.has(entry.publication);
              const resume=studioControl('input',{type:'checkbox'});const result=element('div');let revision=0;
              if(entry.youtube_originally_public)recovery.append(studioField('İzler doğrulanınca kamuya açmayı yeni kapsamla sürdür',resume));
              resume.onchange=()=>{editing.add(entry.publication);revision++;result.replaceChildren();};
              recovery.append(element('p','Yeni video veya altyazı oluşturulmaz. Aynı ad/kimlikteki mevcut izler sınırlı olarak kontrol edilir; bulunmayan iz platformda incelenir.'),studioButton('Aynı videoyu kontrol et',async()=>{
                // M3b-4: kontrol yeni video ya da altyazı oluşturmaz, maliyetsiz; kapsam önizlemesi ara adımı yok.
                editing.add(entry.publication);const version=++revision;const preview=await api('/api/bolum-yayin-islem',{work:work.id,action:'recovery_preview',request_id:newRequestId(),publication:entry.publication,resume_public:resume.checked});
                if(version!==revision||!result.isConnected)return;
                await api('/api/bolum-yayin-islem',{work:work.id,action:'recovery_approve',request_id:newRequestId(),preview:preview.id,approval:preview.approval,confirmed:true});editing.delete(entry.publication);recordsSignature='';await refreshRecords();
              }),result);recovery.addEventListener('toggle',()=>{if(recovery.isConnected&&!recovery.open){editing.delete(entry.publication);recordsSignature='';refreshRecords().catch(error=>notify(error.message,true));}});card.append(recovery);
            }
            if(entry.edited_after_decision)card.append(element('p','Takvim kaydı bu karardan sonra değişti.','studio-error'));}
          if(release.entries.some(entry=>entry.mode==='youtube_private'&&(entry.status!=='Yayımlandı'||entry.analysis&&['waiting_public','collecting'].includes(entry.analysis.state))))card.append(studioButton('Yeni YouTube dil, yayın ve ölçüm işlemlerini durdur',async()=>{
            await api('/api/bolum-yayin-islem',{work:work.id,action:'cancel_postprocess',request_id:newRequestId(),release:release.id,confirmed:true});editing.clear();recordsSignature='';await refreshRecords();
          }));records.append(card);}
        };
        async function refreshRecords(){const version=++readVersion;const fresh=await api(queryPath('/api/bolum-yayin',{work:work.id,state_only:1}));if(version===readVersion&&records.isConnected)renderRecords(fresh.items);}
        renderRecords(overview.items);
        const poll=async()=>{if(!records.isConnected)return;try{await refreshRecords();}catch(error){if(records.isConnected)notify(error.message,true);}};degisinceCalistir(poll,{canli:()=>records.isConnected});  // M13: olayla
      }).catch(error=>connected.append(element('p',error.message,'studio-error')));return;
    }
    if(kind==='glossary'){
      for(const row of contract.glossary)body.append(element('p',row.source+' → '+row.target+' · '+row.language));
      projectForm(body,'Terim eşlemesini kaydet',{
        source:projectLabel(projectInput(),'Kaynak ad / terim'),target:projectLabel(projectInput(),'Hedef dilde karşılığı'),
        language:projectLabel(chooseLanguage(),'Terimin hedef dili')
      },(values,id)=>save('plan',{...contract,sources:Object.fromEntries(Object.entries(contract.sources).map(([role,row])=>[role,row.asset])),
        glossary:[...contract.glossary.filter(row=>!(row.language===values.language&&row.source===values.source)),values]},id));return;
    }
    if(kind==='review'){
      for(const item of state.artifacts){
        const row=companyDetails(item.slot+' · v'+item.version+' · '+({approved:'incelendi',stale:'güncel değil',review_required:'inceleme bekliyor'}[item.state]));
        row.append(element('p',item.content.title||item.content.body||item.content.file?.name||''));
        for(const reason of item.reasons)row.append(element('p',reason,'studio-error'));
        if(item.content.description)row.append(element('p',item.content.description));
        if(item.content.file)row.append(projectDownload(item.content.file));
        if(!item.stale)projectForm(row,'İnceleme kararını kaydet',{
          reviewer:projectLabel(projectInput(),'İnceleyen'),
          verdict:projectLabel(studioSelect([['approved','Uygun'],['changes_requested','Düzeltme gerekli']]),'Dil / dosya kararı'),
          note:projectLabel(projectText(),'Anlam, şiirsel ton, özel adlar, okunabilirlik ve zamanlama incelemesi')
        },(values,id)=>save('review',{...values,artifact:item.id},id));
        body.append(row);
      }return;
    }
    if(kind==='package'){
      // M17-c3: son dil çıktısı da onaylanınca yerel paket kendiliğinden sabitlenir (maliyetsiz, dışarıya gitmez);
      // burada yalnız ne beklendiği görünür.
      if(state.ready&&!state.packages.length)body.append(element('p','Paket hazır; ilk onaylı incelemeyle kendiliğinden sabitlenir.','studio-message'));
      else if(!state.ready){body.append(element('p','Bütün dil çıktıları incelenince paket kendiliğinden sabitlenir. Bekleyenler:','studio-message'));
        for(const reason of state.blockers||[])body.append(element('p',reason,'studio-error'));}
      for(const pack of state.packages)body.append(studioButton('Yerel paketi indir · '+pack.approved,async()=>{
        const saved=await call('export',{package:pack.id});await downloadWorkAsset(saved.asset,saved.name);
      }));return;
    }
    const tag=chooseLanguage();const platform=projectChoice(contract.platforms.map(value=>[value,value]),'Tüm platformlar için ortak');
    body.append(studioField('Çıktının dili',tag),studioField('Çıktının platformu',platform));
    const formArea=element('div');body.append(formArea);
    const renderVariant=()=>{
      formArea.replaceChildren();const old=state.artifacts.find(row=>row.slot===[kind,tag.value,platform.value].join(':'));
      const c=old?.content||{};const fields={};
      if(kind==='metadata'){
        fields.title=projectLabel(projectInput(c.title),'Hedef dilde başlık');
        fields.description=projectLabel(projectText(c.description,5),'Hedef dilde açıklama');
        fields.cover_text=projectLabel(projectInput(c.cover_text),'Kapak metni (isteğe bağlı)');
      }else if(['social','translation','promotion'].includes(kind))fields.body=projectLabel(projectText(c.body,6),'Hedef dilde metin');
      else fields.asset=projectLabel(filePicker(c.file?.asset),'Bu dilin çıktı dosyası');
      if(kind==='dub'){
        fields.voice_source=projectLabel(projectText(c.voice_source),'Sesin kaynağı / konuşmacı');
        fields.voice_permission=projectLabel(projectText(c.voice_permission),'Ses kullanım izni');
        fields.performance=projectLabel(studioSelect([['spoken','Konuşma dublajı'],['sung','Çevrilmiş şarkı icrası']]),'İcra türü');
        if(c.performance)fields.performance.value=c.performance;
      }
      projectForm(formArea,'Dil çıktısını kaydet',fields,(values,id)=>save('artifact',{
        ...values,kind,language:tag.value,platform:platform.value,version:old?.version||0},id));
    };
    tag.onchange=renderVariant;platform.onchange=renderVariant;renderVariant();
  };
  editor.onchange=draw;return section;
}

function episodeTranslationPane(work,contract,container){
  if(!contract){container.append(element('p','Önce kaynak ve dil planını kaydet.'));return;}
  const call=(action,values)=>api('/api/bolum-ceviri-islem',{work:work.id,action,request_id:newRequestId(),...values});
  container.append(element('p','Uzun kaynak seçili dil için parçalara ayrılır. SRT sıra ve zamanları korunur. Birleşen dosya tek teslimde incelenir; çeviri kalitesi insan kabulü bekler.'));
  Promise.all([api('/api/model-baglantilari'),api(queryPath('/api/bolum-ceviri',{work:work.id}))]).then(([models,initial])=>{
    if(!container.isConnected)return;
    const role=projectChoice([['timing','Kaynak SRT zamanlaması'],['transcript','Kaynak metni']].filter(([id])=>contract.sources[id]));
    const language=projectChoice(contract.languages.filter(tag=>tag!==contract.source_language).map(tag=>[tag,tag]),'Hedef dil seç');
    const model=projectChoice([
      ...(models.gemini?Object.entries(models.gemini_models).filter(([id,name])=>models.priced_models.includes(name)).map(([id,name])=>['gemini|'+name,'Gemini · '+name]):[]),
      ...models.items.filter(row=>row.connected&&row.enabled).map(row=>['gateway|'+row.id,row.provider+' · '+row.model])
    ],'Çeviri modeli seç');
    const minutes=studioControl('input',{type:'number',min:1,max:1440,value:'60'});
    const share=studioControl('input',{type:'checkbox'});const shown=element('div');let epoch=0;
    container.append(studioField('Çeviri kaynağı',role),studioField('Çevirinin hedef dili',language),studioField('Çeviri modeli',model),
      studioField('Çeviri çalışma süresi (dakika)',minutes),studioField('Gösterilen kaynak parçaları seçili modele aktarılsın',share));
    for(const field of [role,language,model,minutes,share])field.addEventListener('input',()=>{epoch++;shown.replaceChildren();otomatik();});
    // M17-c2: parçalar ve toplam maliyet seçim değişince kendisi yazılır; başlatma yine tek onayda.
    const onizle=async()=>{
      const ticket=++epoch;const [provider,modelId]=model.value.split('|');
      const preview=await call('preview',{role:role.value,language:language.value,provider,model:modelId||'',share_source:share.checked,duration_seconds:Number(minutes.value)*60});
      if(ticket!==epoch||!shown.isConnected)return;
      shown.replaceChildren(element('p',preview.parts+' parça · ilk çağrıların toplam üst sınırı '+(preview.maximum_micros/1000000)+' USD'),element('p',preview.notice));
      const scope=companyDetails('Modele gidecek parçalar ve ortak sözlük');
      for(const op of preview.operations.filter(row=>row.args._translation_part)){const part=companyDetails('Parça '+(op.args._translation_part.index+1));part.append(element('pre',op.args.prompt_snapshot));scope.append(part);}shown.append(scope);
      shown.append(studioButton('Bu parçalı çeviri kapsamını başlat',async()=>{
        if(ticket!==epoch)throw new Error('Çeviri seçimi değişti. Yeniden önizle.');
        await call('start',{preview:preview.id,approval:preview.approval,confirmed:true});shown.replaceChildren(element('p','Parçalı çeviri mevcut yazı atölyesinde başladı.'));await updateRuns();
      }));
    };container.append(shown);const otomatik=kendiligindenOnizle(shown,onizle,{hazir:()=>!!(role.value&&language.value&&model.value)});otomatik();
    const runs=element('div');container.append(runs);let editing=false,signature='';
    const render=items=>{
      const next=JSON.stringify(items.map(run=>({id:run.id,state:run.state,error:run.error,goal:run.goal_state,artifact:run.artifact,accepted:run.accepted,parts:run.parts,deliveries:run.deliveries})));
      if(editing||next===signature)return;signature=next;
      const open=new Set([...runs.querySelectorAll('[data-translation-run][open]')].map(node=>node.dataset.translationRun));runs.replaceChildren();
      for(const run of items){const card=companyDetails(run.language+' · parçalı çeviri · '+run.state);card.dataset.translationRun=run.id;card.open=open.has(run.id);card.dataset.state=run.state;
        if(run.error)card.append(element('p',run.error,'studio-error'));
        const choices=[];const canRevise=!run.accepted&&run.goal_state==='running'&&['blocked','awaiting_review','awaiting_revision'].includes(run.state);
        const revision=companyDetails('Yalnız seçili parçaları düzelt');
        for(const part of run.parts){
          card.append(element('p','Parça '+(part.index+1)+' · '+part.state+' · ek düzeltme '+part.corrections+'/2'+(part.error?' · '+part.error:'')));
          if(canRevise){const box=studioControl('input',{type:'checkbox',disabled:!['done','blocked'].includes(part.state)||part.corrections>=2});choices.push({index:part.index,box});revision.append(studioField('Parça '+(part.index+1)+' düzeltmeye dahil',box));}
        }
        for(const op of run.operations.filter(row=>row.tool==='translation_assemble'))for(const output of op.result?.outputs||[])card.append(projectDownload(output));
        if(run.accepted)card.append(element('p','Birleşik çeviri ve ekip teslimi insan tarafından kabul edildi.'));
        else if(run.state==='awaiting_review'){
          card.append(element('p','Birleşik dosya mevcut ekip tesliminde insan incelemesi bekliyor.'),studioButton('Birleşik çeviriyi ve kanıtlarını incele',async()=>{
            editing=true;const preview=await call('review_preview',{run:run.id});const inspect=element('div');
            inspect.append(element('p',preview.notice));if(preview.content.body)inspect.append(element('pre',preview.content.body));
            const listed=new Set(run.operations.flatMap(op=>op.result?.outputs||[]).map(file=>file.asset));
            for(const file of preview.bundle.files)if(!listed.has(file.asset))inspect.append(projectDownload(file));
            const reviewer=projectInput();const note=projectText();const reviewed=studioControl('input',{type:'checkbox'});
            inspect.append(studioField('Çeviriyi inceleyen kişi',reviewer),studioField('Anlam, şiirsel ton, sözlük ve zamanlama inceleme notu',note),studioField('Birleşik çeviriyi ve parça kanıtlarını inceledim',reviewed),
              studioButton('Bu çeviriye tek inceleme kararı ver',async()=>{
                await call('accept',{preview:preview.id,approval:preview.approval,reviewer:reviewer.value,note:note.value,reviewed:reviewed.checked});editing=false;signature='';await updateRuns();
              }));card.append(inspect);
          }));
        }
        if(canRevise){const feedback=projectText();const review=element('div');let version=0;
          revision.append(studioField('Seçili parçalar için düzeltme notu',feedback));
          const invalidate=()=>{editing=true;version++;review.replaceChildren();otomatik();};feedback.addEventListener('input',invalidate);for(const choice of choices)choice.box.addEventListener('change',invalidate);
          // M17-c2: seçili düzeltmenin yeni maliyeti seçim değişince kendisi yazılır.
          const onizle=async()=>{
            editing=true;const ticket=++version;const preview=await call('revision_preview',{run:run.id,parts:choices.filter(row=>row.box.checked).map(row=>row.index),feedback:feedback.value});
            if(ticket!==version||!review.isConnected)return;
            review.replaceChildren(element('p',preview.operations.length+' yeni çağrı · üst sınır '+(preview.maximum_micros/1000000)+' USD · önceki kapsamda bekleyen üst sınır '+(preview.still_pending_maximum_micros/1000000)+' USD'),element('p',preview.notice));
            review.append(studioButton('Yalnız bu parça düzeltmelerini başlat',async()=>{
              if(ticket!==version)throw new Error('Düzeltme seçimi değişti. Yeniden önizle.');
              await call('revise',{preview:preview.request_id,approval:preview.approval,confirmed:true});editing=false;signature='';await updateRuns();
            }));
          };revision.append(review);const otomatik=kendiligindenOnizle(review,onizle,{bekle:800,hazir:()=>choices.some(row=>row.box.checked)&&!!feedback.value.trim()});card.append(revision);
        }
        if(!run.accepted&&!['completed','cancelled','expired'].includes(run.goal_state))card.append(studioButton('Bu çeviriyi durdur',async()=>{await call('cancel',{run:run.id,confirmed:true});editing=false;signature='';await updateRuns();}));
        runs.append(card);
      }
    };
    async function updateRuns(){if(!container.isConnected)return;const current=await api(queryPath('/api/bolum-ceviri',{work:work.id}));if(container.isConnected)render(current.items);}
    render(initial.items);
    const poll=async()=>{if(!container.isConnected)return;try{await updateRuns();}catch(error){if(container.isConnected)notify(error.message,true);}};degisinceCalistir(poll,{canli:()=>container.isConnected});  // M13: olayla
  }).catch(error=>{if(container.isConnected)container.append(element('p',error.message,'studio-error'));});
}


// Event handoffs share the normal work editor and existing campaign/job ledgers.
function episodePromotionPane(work,container,productionOptions){
 const call=(action,values)=>api('/api/bolum-tanitim-islem',{work:work.id,action,request_id:newRequestId(),...values});
 container.append(element('p','Kayıtlı bölüm kararından yerel organik plan, doğrulanmış YouTube kamuya yayını sonrası sosyal hazırlık ve ölçüm sonrası pazarlama değerlendirmesi oluşur. Mevcut oda işlerine kaynak dosyası eklenir; uzman üretimi henüz yapılmış sayılmaz. Paylaşım, model çağrısı, reklam harcaması veya yorum gönderimi başlatılmaz.'));
 Promise.all([api(queryPath('/api/bolum-yayin',{work:work.id,state_only:1})),api(queryPath('/api/bolum-tanitim',{work:work.id}))]).then(([releases,initial])=>{
  if(!container.isConnected)return;
  const release=projectChoice(releases.items.map(row=>[row.id,'Yayın kararı · '+studioDate(row.created)]));
  const days=studioControl('input',{type:'number',min:1,max:90,value:'30'});const shown=element('div');let epoch=0;
  container.append(studioField('Organik hazırlığın yayın kararı',release),studioField('Yerel olay takibi süresi (gün)',days));
  for(const node of [release,days])for(const event of ['input','change'])node.addEventListener(event,()=>{epoch++;shown.replaceChildren();});
  // M3b-4: yerel organik hazırlık maliyetsiz ve dışarıya gitmez; kapsam önizlemesi ara adımı yok.
  container.append(studioButton('Yerel tanıtım hazırlığını başlat',async()=>{
   const ticket=++epoch;const preview=await call('preview',{release:release.value,days:Number(days.value)});
   if(ticket!==epoch||!shown.isConnected)return;
   await call('approve',{preview:preview.id,approval:preview.approval,confirmed:true});
   shown.replaceChildren(element('p','Sınırlı yerel organik hazırlık kaydedildi ('+preview.languages.join(' · ')+'; en çok '+preview.maximum_jobs+' mevcut oda işi). Mevcut odalar ve kampanya defteri kullanılır.'));await update();
  }),shown);
  const records=element('div');container.append(records);let signature='',version=0;
  const render=items=>{
   const next=JSON.stringify(items);if(next===signature)return;signature=next;
   const opened=new Set([...records.querySelectorAll('[data-promotion-scope][open]')].map(node=>node.dataset.promotionScope));records.replaceChildren();
   for(const row of items){const card=companyDetails('Organik hazırlık · '+({active:'Olayları izliyor',paused:'Duraklatıldı',blocked:'Engel var',expired:'Süre doldu',cancelled:'Durduruldu'}[row.state]||row.state));card.dataset.promotionScope=row.id;card.open=opened.has(row.id);
    card.append(element('p','Mevcut kampanya · '+row.campaign));if(row.error)card.append(element('p',row.error,'studio-error'));
    for(const event of row.events)card.append(element('p',event.title+' · '+event.state));
    if(row.state==='active')card.append(studioButton('Yeni yerel tanıtım işlerini durdur',async()=>{await call('cancel',{scope:row.id,confirmed:true});signature='';await update();}));
    records.append(card);
   }
  };
  async function update(){const ticket=++version;const state=await api(queryPath('/api/bolum-tanitim',{work:work.id}));if(records.isConnected&&ticket===version)render(state.items);}
  render(initial.items);
  if(productionOptions){const production=companyDetails('Ajan üretimi, kesit ve yayın');container.append(production);production.addEventListener('toggle',()=>{if(production.open&&!production.dataset.initialized){production.dataset.initialized='true';episodePromotionProductionPane(work,production,productionOptions);}});}
  const poll=async()=>{if(!records.isConnected)return;try{await update();}catch(error){if(records.isConnected)notify(error.message,true);}};degisinceCalistir(poll,{canli:()=>records.isConnected});  // M13: olayla
 }).catch(error=>{if(container.isConnected)container.append(element('p',error.message,'studio-error'));});
}

function studioFutureLocal(minutes=30){
 const time=new Date(Date.now()+minutes*60000);
 return new Date(time.getTime()-time.getTimezoneOffset()*60000).toISOString().slice(0,16);
}

function episodePromotionProductionPane(work,container,options){
 const call=(action,values)=>api('/api/bolum-tanitim-islem',{work:work.id,action,request_id:newRequestId(),...values});
 Promise.all([api('/api/model-baglantilari'),api(queryPath('/api/bolum-tanitim',{work:work.id})),api(queryPath('/api/bolum-yayin',{work:work.id,state_only:1}))]).then(([models,initial,releases])=>{
  if(!container.isConnected)return;
  const jobs=element('fieldset');jobs.append(element('legend','Üretilecek mevcut oda işleri'));const jobChoices=new Map();
  const tags=options.languages.map(language=>({language,box:studioControl('input',{type:'checkbox',checked:true})}));
  const languages=element('fieldset');languages.append(element('legend','Tanıtım üretim dilleri'));for(const row of tags)languages.append(studioField('Tanıtım dili · '+row.language,row.box));
  const model=projectChoice([
   ...(models.gemini?Object.values(models.gemini_models).filter(name=>models.priced_models.includes(name)).map(name=>['gemini|'+name,'Gemini · '+name]):[]),
   ...models.items.filter(row=>row.connected&&row.enabled).map(row=>['gateway|'+row.id,row.provider+' · '+row.model])
  ],'Üretim modeli seç');
  const clip=projectChoice(options.files.filter(file=>file.name.toLowerCase().endsWith('.mp4')).map(file=>[file.id,file.name]),'Yalnız metin / video kesiti yok');
  const begin=projectInput('0','number'),end=projectInput('1','number'),minutes=projectInput('60','number'),share=projectInput('','checkbox');
  container.append(jobs,languages,studioField('Tanıtım üretim modeli',model),studioField('Tanıtım çalışma süresi (dakika)',minutes),
   studioField('İsteğe bağlı tanıtım kaynak MP4',clip),studioField('Tanıtım kesiti başlangıcı (saniye)',begin),studioField('Tanıtım kesiti bitişi (saniye)',end),
   studioField('Onaylı tanıtım girdileri ve seçili kesit altyazısı gösterilen modele gitsin',share));
  const shown=element('div');let epoch=0,previewOpen=false;
  const invalidate=()=>{epoch++;previewOpen=false;shown.replaceChildren();otomatik();};
  for(const node of [jobs,languages,model,clip,begin,end,minutes,share])node.addEventListener('input',invalidate);
  // M17-c2: tanıtım üretiminin kapsamı ve toplam maliyeti seçim değişince kendisi yazılır; üretim yine tek onayda.
  const onizle=async()=>{
   const ticket=++epoch;const [provider,modelId]=model.value.split('|');
   const preview=await call('production_preview',{jobs:[...jobChoices].filter(([id,node])=>node.checked&&!node.disabled).map(([id])=>id),
    languages:tags.filter(row=>row.box.checked).map(row=>row.language),provider,model:modelId||'',share_dossier:share.checked,duration_seconds:Number(minutes.value)*60,
    ...(clip.value?{clip:{asset:clip.value,start_ms:Math.round(Number(begin.value)*1000),end_ms:Math.round(Number(end.value)*1000)}}:{})});
   if(ticket!==epoch||!shown.isConnected)return;
   previewOpen=true;shown.replaceChildren(element('p',preview.notice),element('p',preview.tasks.length+' mevcut oda işi · toplam üst tahmin '+preview.maximum_micros/1000000+' USD'));
   const scope=companyDetails('Gösterilen kaynaklar ve model bağlamı');
   for(const task of preview.tasks){scope.append(element('h4',task.title));for(const op of task.preview.operations)if(op.args.prompt_snapshot)scope.append(element('pre',op.args.prompt_snapshot));}
   shown.append(scope,studioButton('Bu kapsamla mevcut işlerde tanıtım üret',async()=>{
    if(ticket!==epoch)throw new Error('Üretim seçimi değişti. Yeniden önizle.');
    await call('production_start',{preview:preview.id,approval:preview.approval,confirmed:true});previewOpen=false;shown.replaceChildren(element('p','Mevcut oda işlerinde üretim başladı.'));
    shown.append(studioButton('Toplu teslim incelemesine geç',options.openReview));await update();
   }));
  };container.append(shown);
  const otomatik=kendiligindenOnizle(shown,onizle,{hazir:()=>!!model.value&&[...jobChoices.values()].some(node=>node.checked&&!node.disabled)&&tags.some(row=>row.box.checked)});
  const records=element('div');container.append(records);const editing=new Set();let signature='',readVersion=0;
  const render=items=>{
   for(const scope of items)for(const event of scope.events){
    let box=jobChoices.get(event.job);
    if(!box){box=studioControl('input',{type:'checkbox'});jobChoices.set(event.job,box);box.value=event.job;box.dataset.promotionJob=event.job;jobs.append(studioField('Üretilecek iş · '+event.title,box));}
    const disabled=!!event.production||event.state!=='Açık';
    if(box.disabled!==disabled){box.disabled=disabled;if(disabled&&box.checked){box.checked=false;epoch++;if(previewOpen){previewOpen=false;shown.replaceChildren();}}}
   }
   const next=JSON.stringify(items);if(editing.size||next===signature)return;signature=next;
   const opened=new Set([...records.querySelectorAll('[data-promotion-run][open]')].map(node=>node.dataset.promotionRun));records.replaceChildren();
   for(const scope of items)for(const event of scope.events){const run=event.production;if(!run)continue;
    const card=companyDetails('Tanıtım üretimi · '+personalStateLabel(run.state));card.dataset.promotionRun=run.run;card.open=opened.has(run.run);
    if(run.error)card.append(element('p',run.error,'studio-error'));
    for(const part of run.languages)card.append(element('p',part.language+' · '+personalStateLabel(part.state)+' · ek düzeltme '+part.corrections+'/2'));
    if(run.state==='awaiting_review')card.append(studioButton('Tanıtımın toplu teslimlerini incele',options.openReview));
    if(!run.accepted&&['blocked','awaiting_review','awaiting_revision'].includes(run.state)&&run.goal_state==='running'){
     const revise=companyDetails('Yalnız seçili tanıtım dillerini düzelt');const selected=[];
     for(const part of run.languages){const box=studioControl('input',{type:'checkbox',disabled:!['done','blocked'].includes(part.state)||part.corrections>=2});selected.push({language:part.language,box});revise.append(studioField('Tanıtım düzeltme dili · '+part.language,box));}
     const feedback=projectText(),quote=element('div');let version=0;
     const dirty=()=>{editing.add(run.run);version++;quote.replaceChildren();};for(const part of selected)part.box.addEventListener('change',dirty);feedback.addEventListener('input',dirty);
     revise.append(studioField('Tanıtım düzeltme notu',feedback),studioButton('Seçili dillerde düzelt',async()=>{
      // M3b-4: yeni çağrının üst sınırı 0 USD ise önizleme ara adımı yok; ücretliyse tutar ve onay kalır.
      editing.add(run.run);const ticket=++version;const preview=await call('revision_preview',{run:run.run,languages:selected.filter(row=>row.box.checked).map(row=>row.language),feedback:feedback.value});
      if(ticket!==version||!quote.isConnected)return;
      const redo=async()=>{if(ticket!==version)throw new Error('Düzeltme seçimi değişti.');await call('revise',{preview:preview.request_id,approval:preview.approval,confirmed:true});editing.delete(run.run);signature='';await update();};
      if(!preview.maximum_micros)return redo();
      quote.replaceChildren(element('p',preview.notice),element('p','Yeni çağrı üst sınırı '+preview.maximum_micros/1000000+' USD'));
      quote.append(studioButton('Yalnız bu tanıtım dillerini yeniden üret',redo));
     }),quote);revise.addEventListener('toggle',()=>{if(revise.isConnected&&!revise.open){editing.delete(run.run);signature='';update().catch(error=>notify(error.message,true));}});card.append(revise);
    }
    if(run.accepted){
     const publish=companyDetails('İncelenen tanıtımı yayın takvimine aktar');const chosen=[];
     const when=projectInput(studioFutureLocal(),'datetime-local'),rights=projectChoice([['Kendi eserim','Kendi eserim'],['İzinli','Paylaşım iznim var']],'Kaynak ve türev paylaşım hakkı');
     publish.append(studioField('Tanıtım takvimi başlangıcı (cihazın saat dilimi)',when),studioField('Tanıtım kaynak ve türev hakkı',rights));
     for(const platform of scope.contract.platforms){const target=companyDetails(platform);const box=projectInput('','checkbox');
      // D14(a): YouTube tanıtım kesiti bölümün kullandığı yoldan (Shorts gizli yükleme) gider; elle devir yalnız seçilirse.
      const modes={YouTube:[['youtube_private','YouTube Shorts gizli yükleme'],['manual','Dosyalı elle teslim']],X:[['manual','Elle teslim'],['live','X herkese açık gönderi']],Instagram:[['manual','Elle teslim'],['instagram_reel','Instagram Reels']],TikTok:[['manual','Elle teslim'],['tiktok_draft','TikTok gelen kutusu']]};
      const mode=studioSelect(modes[platform]);const account=projectInput();const sync=()=>{account.readOnly=mode.value!=='manual';account.value=releases.accounts.social[mode.value]?.id||releases.accounts[platform]||'';};sync();mode.onchange=sync;
      target.append(studioField(platform+' tanıtımı bu karara dahil',box),studioField(platform+' tanıtım işlem türü',mode),studioField(platform+' tanıtım hesabı',account));
      const row={platform,box,mode,account};
      if(platform==='YouTube'){row.children=projectInput('','checkbox');row.synthetic=projectInput('','checkbox');const flags=element('div');flags.append(studioField('YouTube tanıtımı çocuklar için yapıldı',row.children),studioField('YouTube tanıtımında gerçekçi sentetik/değiştirilmiş içerik var',row.synthetic));const show=()=>{flags.hidden=mode.value!=='youtube_private';};show();mode.addEventListener('change',show);target.append(flags);}
      chosen.push(row);publish.append(target);
     }
     const quote=element('div');let version=0;
     publish.addEventListener('input',()=>{editing.add(run.run);version++;quote.replaceChildren();otomatik();});
     // M17-c2: gerçek yayın hedefleri seçim değişince kendisi yazılır; planlama yine tek onayda.
     const onizle=async()=>{
      editing.add(run.run);const ticket=++version;const preview=await call('publish_preview',{run:run.run,anchor:new Date(when.value).toISOString(),rights:rights.value,
       targets:chosen.filter(row=>row.box.checked).map(row=>({platform:row.platform,mode:row.mode.value,account:row.account.value,...(row.mode.value==='youtube_private'?{for_children:row.children.checked,synthetic:row.synthetic.checked}:{})}))});
      if(ticket!==version||!quote.isConnected)return;quote.replaceChildren(element('p',preview.notice));
      for(const item of preview.entries){const detail=companyDetails(item.entry.platform+' · '+item.language+' · '+new Date(item.entry.due).toLocaleString());detail.open=true;detail.append(element('p',item.entry.account),element('p',item.entry.body));if(item.media)detail.append(projectDownload(item.media));quote.append(detail);}
      quote.append(studioButton('Bu tanıtım metni ve dosyalarını tek kararla planla',async()=>{if(ticket!==version)throw new Error('Yayın kapsamı değişti.');await call('publish_approve',{preview:preview.id,approval:preview.approval,confirmed:true});editing.delete(run.run);signature='';await update();}));
     };publish.append(quote);const otomatik=kendiligindenOnizle(quote,onizle,{hazir:()=>chosen.some(row=>row.box.checked)});publish.addEventListener('toggle',()=>{if(publish.isConnected&&!publish.open){editing.delete(run.run);signature='';update().catch(error=>notify(error.message,true));}});card.append(publish);
    }
    for(const entry of run.publications)card.append(element('p',entry.platform+' · '+entry.status+' · '+new Date(entry.due).toLocaleString()));
    if(run.publications.some(row=>['Planlandı','Onay bekliyor','Bağlantı bekliyor','Yeniden sırada','Elle yayın bekliyor'].includes(row.status)))card.append(studioButton('Bekleyen tanıtım yayınlarını durdur',async()=>{await call('publish_cancel',{run:run.run,confirmed:true});editing.delete(run.run);signature='';await update();}));
    records.append(card);
   }
  };
  async function update(){const ticket=++readVersion;const latest=await api(queryPath('/api/bolum-tanitim',{work:work.id}));if(records.isConnected&&ticket===readVersion)render(latest.items);}
  render(initial.items);
  const poll=async()=>{if(!records.isConnected)return;try{if(container.open!==false)await update();}catch(error){if(records.isConnected)records.title=error.message;}};degisinceCalistir(poll,{canli:()=>records.isConnected});  // M13: olayla
 }).catch(error=>{if(container.isConnected)container.append(element('p',error.message,'studio-error'));});
}

function orchestraPane(work,container){
 container.append(element('p','Orkestra her işte kendiliğinden çalışır (0 token): iş açılırken risk ve model kademesi planı, her teslimde E×R doğrulama hücresi ve bağımsız JSON denetçi, sahibe giden durakta 5 satırlık rapor, zincir son onaya geldiğinde, onaylandığında ya da durduğunda devir özeti (DEVİR). Bu panel yalnız incelemek içindir.'));
 const area=element('div');container.append(area);
 const load=async(openKey='')=>{
  const open=new Set([...area.querySelectorAll('details[data-ork][open]')].map(n=>n.dataset.ork));
  if(openKey)open.add(openKey);
  const data=await api(queryPath('/api/orkestra',{work:work.id}));if(!area.isConnected)return;area.replaceChildren();
  const tiers=companyDetails('Model kademeleri');tiers.dataset.ork='tiers';tiers.open=open.has('tiers');
  for(const [id,spec] of Object.entries(data.tiers||{}))tiers.append(element('p',spec.label+' · '+spec.model+' — '+spec.description));
  area.append(tiers);
  const limits=companyDetails('Ücretsiz kaynak %99 freni');limits.dataset.ork='limits';limits.open=open.has('limits');
  for(const lim of data.free_limits||[])limits.append(element('p',lim.label+' ('+lim.period+'): '+lim.used_units+'/'+lim.hard_ceiling_99+' (üst sınır '+lim.limit_units+')'));
  // M3b-5b: genel ayar; elle sınır ekleme Ayarlar → Kurallar ve kurulum'a taşındı (burada yalnız durum).
  limits.append(element('p','Gemini bağlanınca ücretsiz kota için %99 freni kendiliğinden kurulur; başka bir kaynağa sınır Ayarlar → Kurallar ve kurulum’da.','sub'));
  area.append(limits);
  const reviews=companyDetails('Bağımsız denetçi kararları ('+(data.reviews||[]).length+')');reviews.dataset.ork='reviews';reviews.open=open.has('reviews');
  for(const r of data.reviews||[])reviews.append(element('p',r.karar+' · tur '+r.round+' · '+r.reviewer+' ('+r.environment+'/'+r.risk+') · engel: '+r.engeller.length+(r.escalate_to_owner?' · Sahibe iletildi':'')));
  area.append(reviews);
  const life=data.lifecycle||{records:[],handoff:null};
  const kindTr={plan:'Plan',verify:'Doğrulama',brief:'Rapor',blocked:'Durma raporu'};
  const auto=companyDetails('Otomatik orkestra kayıtları ('+life.records.length+')');auto.dataset.ork='auto';auto.open=open.has('auto');
  if(!life.records.length)auto.append(element('p','Henüz kayıt yok; ilk iş açıldığında plan, ilk teslimde doğrulama düşer.','sub'));
  for(const rec of life.records){
   const p=rec.payload||{};const when=new Date(rec.created).toLocaleString();
   if(rec.kind==='plan'&&p.stages)auto.append(element('p',kindTr.plan+' · zincir · '+p.stages.map((s,i)=>(i+1)+'. '+(s.environment||'')+'×'+(s.risk||'')).join(' · ')+' · '+when));
   else if(p.line)auto.append(element('p',(kindTr[rec.kind]||rec.kind)+' · '+(rec.subject_kind==='job'?'iş':'zincir')+(rec.version?' v'+rec.version:'')+' · '+p.line+' · '+when));
   else if(p.lines)auto.append(element('pre',(kindTr[rec.kind]||rec.kind)+' · '+when+'\n'+p.lines.join('\n'),'studio-preview'));
  }
  area.append(auto);
  const devir=companyDetails('Kısa devir özeti (DEVİR)');devir.dataset.ork='devir';devir.open=open.has('devir');
  const devirHost=element('div');
  if(life.handoff)devirHost.append(element('p','Son otomatik özet: '+life.handoff.reason+' · '+new Date(life.handoff.generated_at).toLocaleString(),'sub'),element('pre',life.handoff.markdown,'studio-preview'));
  devir.append(
   element('p','Zincir son onaya geldiğinde, onaylandığında ya da durduğunda kendiliğinden yenilenir; aktif iş, açık engel, geçerli kararlar ve sıradaki adım yalnız yerel kayıtlardan derlenir.'),
   devirHost
  );
  // M17 (kendiliğinden): elle "şimdi yenile" yok — bölüm açılınca güncel özet yerel kayıtlardan derlenir (0 token).
  const showBrief=async()=>{
    const brief=await api(queryPath('/api/devir-ozeti',{work:work.id}));
    if(!devirHost.isConnected)return;
    const pre=element('pre',brief.markdown,'studio-preview');
    const copyBtn=studioButton('Devir özetini kopyala',async()=>{
     if(navigator.clipboard?.writeText){await navigator.clipboard.writeText(brief.markdown);notify('Devir özeti panoya kopyalandı.');}
     else notify('Pano erişimi yok; metni yukarıdan seçip kopyalayabilirsin.');
    });
    devirHost.replaceChildren(pre,copyBtn);
  };
  devir.addEventListener('toggle',()=>{if(devir.open)showBrief().catch(error=>notify(error.message,true));});
  if(devir.open)showBrief().catch(error=>notify(error.message,true));
  area.append(devir);
 };
 load().catch(error=>{if(area.isConnected)area.append(element('p',error.message,'studio-error'));});
}

function trendRadarPane(work,container){
 container.append(element('p','Dürüst araştırmacı: "Kaynak ne diyor" ile "Benim yorumum" ayrı tutulur. Trend önerileri siz onaylamadan iş açmaz, para harcamaz.'));
 const list=element('div');
 container.append(studioButton('Kaynaklardan trend ve proje önerisi üret',async()=>{
  const res=await api('/api/trend-radar-islem',{work:work.id,action:'synthesize'});notify(res.created+' yeni trend önerisi üretildi.');await load();
 }),list);
 const load=async()=>{
  const data=await api(queryPath('/api/trend-radar',{work:work.id}));if(!list.isConnected)return;list.replaceChildren();
  if(!(data.pitches||[]).length)list.append(element('p','Henüz trend önerisi yok. Açık kaynak veya fırsat ekledikten sonra sentezle.'));
  for(const pitch of data.pitches||[]){
   const card=companyDetails(pitch.title+' · '+pitch.state);
   card.append(element('p','Kaynak ne diyor: '+pitch.source_says),element('p','Yorum: '+pitch.commentary),
    element('p','Öneri ('+pitch.recommendation+'): A: '+pitch.option_a+' | B: '+pitch.option_b));
   if(pitch.state==='pending')card.append(
    studioButton('Onayla ve görev aç',async()=>{await api('/api/trend-radar-islem',{work:work.id,id:pitch.id,action:'decide',decision:'approved',create_job:true,confirmed:true});await load();}),
    studioButton('Sonraya bırak',async()=>{await api('/api/trend-radar-islem',{work:work.id,id:pitch.id,action:'decide',decision:'deferred'});await load();}),
    studioButton('Reddet',async()=>{await api('/api/trend-radar-islem',{work:work.id,id:pitch.id,action:'decide',decision:'rejected'});await load();})
   );
   list.append(card);
  }
  if((data.findings||[]).length){
   const fbox=companyDetails('Kaynaklı araştırmacı bulguları ('+data.findings.length+')');
   for(const f of data.findings)fbox.append(element('p',f.topic+' ['+f.verification+'] — Kaynak: '+f.source_says+' | Yorum: '+f.commentary));
   list.append(fbox);
  }
 };
 load().catch(error=>{if(list.isConnected)list.append(element('p',error.message,'studio-error'));});
}

function growthStateTr(st){
 return ({pending:'Yanıt bekliyor',draft_ready:'Taslak hazır',approved:'Onaylandı',rejected:'Reddedildi',
  approved_plan:'Onaylı plan',paused:'Duraklatıldı',cancelled:'İptal edildi'})[st]||st;
}

// M17-c2: aynı plan sürümü için 2.5D önizleme bir kez istenir (yeniden çizimde tekrar istenmez).
const cinecodeOnizlemeIstendi=new Set();
function cinecodePane(work,localFiles,container){
 container.append(element('p','Boyalı kare + 2.5D Sahne motoru: sıfır video kredisiyle mevcut karelerinizi ve Flow kliplerinizi şarkı vuruşuna ve ses zarfına (amber ışık nefesi) kilitli hareketli sahneye çevirir. Tam üretim öncesi 2 kare onayı, 6 kare ön kontrol kolajı ve 6 soruluk bağımsız görsel jüri bulunur.'));
 const area=element('div');container.append(area);
 const load=async(openBoardId='')=>{
  const open=new Set([...area.querySelectorAll('details[data-board][open]')].map(n=>n.dataset.board));
  if(openBoardId)open.add(openBoardId);
  const data=await api(queryPath('/api/cinecode',{work:work.id}));if(!area.isConnected)return;area.replaceChildren();
  if(data.ffmpeg_available===false)area.append(element('p','Bu cihazda yerel FFmpeg kurulu değil; 2.5D Canlı Sahne Stüdyosu ve Tablette Sesli Video kaydı (MP4, cihaz desteklemiyorsa WebM) FFmpeg gerekmeden doğrudan çalışır. WebM kalırsa MP4’ü eşli bilgisayar istasyonu üretir.'));
  const images=localFiles.filter(f=>/\.(png|jpe?g|webp)$/i.test(f.name));
  const videos=localFiles.filter(f=>/\.(mp4|webm)$/i.test(f.name));
  const wavs=localFiles.filter(f=>/\.wav$/i.test(f.name));
  // S26: esere başka yoldan gelen Flow klibi birden çok sahneye uyuyorsa tek satır soru.
  for(const item of data.flow_unmatched||[])area.append(flowUnmatchedLine(item,()=>load(openBoardId||'')));
  const hasFiles=images.length||videos.length;
  {
   const builder=companyDetails('Yeni 2.5D boyalı sahne planı oluştur');
   const title=projectInput(work.title+' · 2.5D Klip');
   const aspect=studioSelect([['16:9','Yatay 16:9'],['9:16','Dikey 9:16 (Shorts/Reels)'],['1:1','Kare 1:1']]);
   const audio=projectChoice(wavs.map(f=>[f.id,f.name]),'İsteğe bağlı 16-bit PCM WAV');
   const cam=studioSelect(Object.entries(data.camera_moves||{}).map(([k,v])=>[k,v.label]));
   const firstImg=projectChoice([...images,...videos].map(f=>[f.id,f.name]));
   const secondImg=projectChoice([...images,...videos].map(f=>[f.id,f.name]),'İkinci sahne karesi (isteğe bağlı)');
   const extraScenes=[];
   const extraHost=element('div','','studio-list');
   const addExtraBtn=studioButton('+ Ek sahne / Flow klibi ekle',()=>{
    const depthSel=spaceLayerPicker(images,[]);
    const kindSel=studioSelect([['painted_frame','Boyalı kare (2.5D)'],['space_3d','3B mekân (eserin görselleriyle derinlik)'],['flow_clip','Flow video klibi'],['flow_pending','Flow’da üretilecek (istemi Atölye hazırlar)']]);
    if(!hasFiles)kindSel.value='flow_pending';
    const mediaSel=studioSelect([...images,...videos].map(f=>[f.id,f.name]));
    const descInp=projectInput('');
    const audioChk=studioControl('input',{type:'checkbox'});
    const audioNote=projectInput('');
    const durInp=projectInput('4000','number');
    const camSel=studioSelect(Object.entries(data.camera_moves||{}).map(([k,v])=>[k,v.label]));
    const lyrInp=projectInput('');
    const rowEl=element('div','','studio-record');
    const entry={kindSel,mediaSel,durInp,camSel,lyrInp,descInp,audioChk,audioNote,rowEl,depthSel};
    extraScenes.push(entry);
    rowEl.append(element('strong','Ek sahne #'+(extraScenes.length+(hasFiles?2:0))),
     studioField('Tür',kindSel),studioField('Dosya',mediaSel),studioField('Süre (ms)',durInp),
     studioField('Kamera',camSel),studioField('Şiir / söz satırı',lyrInp),
     spaceLayerField(depthSel,kindSel),
     studioField('Flow sahnesinin tarifi',descInp),studioField('Flow klibinin sesi gerekli',audioChk),
     studioField('Ses tarifi (diyalog, fısıltı, kapı…)',audioNote),
     studioButton('Kaldır',()=>{const i=extraScenes.indexOf(entry);if(i>=0)extraScenes.splice(i,1);rowEl.remove();}));
    extraHost.append(rowEl);
   });
   const snap=studioControl('input',{type:'checkbox',checked:true});
   builder.append(studioField('Plan adı',title),studioField('Biçim',aspect),studioField('Ritim için ses (WAV)',audio));
   if(hasFiles)builder.append(studioField('1. boyalı kare',firstImg),studioField('2. boyalı kare',secondImg),studioField('Kamera hareketi',cam));
   else builder.append(element('p','Eserde henüz kare ya da klip yok: “Flow’da üretilecek” sahnelerle plan kurulabilir; istemler Atölye’den gelir.'));
   builder.append(extraHost,addExtraBtn,
    studioField('Sahne kesmelerini şarkı ölçüsüne hizala',snap),
    studioButton('2.5D sahne planını oluştur',async()=>{
     const isVid=id=>videos.some(v=>v.id===id);
     const scenes=[];
     if(hasFiles&&firstImg.value)scenes.push({asset:firstImg.value,source_kind:isVid(firstImg.value)?'flow_clip':'painted_frame',duration_ms:4000,camera:cam.value,atmosphere:'amber_lamp'});
     if(hasFiles&&secondImg.value)scenes.push({asset:secondImg.value,source_kind:isVid(secondImg.value)?'flow_clip':'painted_frame',duration_ms:4000,camera:'slow_breathe',atmosphere:'amber_lamp'});
     for(const ex of extraScenes){
      const pending=ex.kindSel.value==='flow_pending';
      scenes.push({asset:pending?'':ex.mediaSel.value,source_kind:ex.kindSel.value,duration_ms:Math.max(1000,Math.min(60000,Number(ex.durInp.value)||4000)),camera:ex.camSel.value,atmosphere:pending?'none':'amber_lamp',lyric:ex.lyrInp.value,show_caption:!!ex.lyrInp.value,
       ...(pending?{description:ex.descInp.value,audio:ex.audioChk.checked,audio_note:ex.audioNote.value}:{}),
       ...(ex.kindSel.value==='space_3d'?{depth_layers:spaceLayerValues(ex.depthSel)}:{})});
     }
     const created=await api('/api/cinecode-islem',{work:work.id,action:'create',title:title.value,aspect:aspect.value,audio_asset:audio.value,snap_to_bars:snap.checked,scenes});
     const waiting=(created.scenes||[]).filter(sc=>sc.source_kind==='flow_pending').length;
     notify('2.5D sahne planı oluşturuldu.'+(waiting?' Flow’da üretilecek '+waiting+' sahnenin istemi hazır.':''));await load(created.id||'');
    }));
   area.append(builder);
  }
  for(const board of data.storyboards||[]){
   const card=companyDetails(board.title+' · '+board.aspect+' · '+board.scenes.length+' sahne'+(board.style_frames_approved?' · Tarz onaylı':' · 2 kare onayı bekliyor'));
   card.dataset.board=board.id;card.open=open.has(board.id);
   if(board.beat_grid)card.append(element('p','Ritim: '+board.beat_grid.bpm+' BPM (güven '+board.beat_grid.downbeat_confidence+'x) · '+board.beat_grid.notice));
   if(!board.style_frames_approved)card.append(studioButton('Örnek karelerin tarzını onayla',async()=>{
    const indices=board.scenes.slice(0,Math.min(2,board.scenes.length)).map((_,i)=>i);
    await api('/api/cinecode-islem',{work:work.id,action:'approve_style_frames',storyboard:board.id,frame_indices:indices,confirmed:true});await load(board.id);
   }));
   const liveStudioHost=element('div','','cinecode-studio-slot');
   const actionRow=element('div','','studio-actions-row');
   if(typeof mountCinecodeLiveStudio==='function'){
    actionRow.append(studioButton(
      data.ffmpeg_available ? '🎬 Canlı Sahne Stüdyosu & Sesli Video Üret' : '🎬 Videoyu hazırla (Tablette 2.5D Sesli)',
      ()=>mountCinecodeLiveStudio(work,board,liveStudioHost,load)
    ));
   }
   if(board.style_frames_approved){
    // M17-c2: 2.5D önizleme tarz onayında kendiliğinden üretilir; sahne değişip önizleme düştüyse burada kendisi yenilenir.
    const previewKey=board.id+':'+board.version;
    if(!board.preview_html_asset&&!cinecodeOnizlemeIstendi.has(previewKey)){
     cinecodeOnizlemeIstendi.add(previewKey);
     api('/api/cinecode-islem',{work:work.id,action:'preview_html',storyboard:board.id}).then(()=>load(board.id))
      .catch(error=>{const p=element('p',error.message,'studio-message');actionRow.append(p);});
    }
    if(data.ffmpeg_available){
     actionRow.append(
      studioButton('Videoyu hazırla · Atomik MP4 (Bilgisayar FFmpeg)',async()=>{
       const res=await api('/api/cinecode-islem',{work:work.id,action:'render_mp4',storyboard:board.id});notify(res.notice);await load(board.id);
      })
     );
    }
   }
   if(board.rendered_webm_asset){
    actionRow.append(studioButton('Üretilen Sesli WebM Videoyu İndir',()=>downloadWorkAsset(board.rendered_webm_asset,'25d-sahne.webm')));
   }
   if(board.rendered_mp4_asset){
    actionRow.append(studioButton('Üretilen MP4 dosyasını indir',()=>downloadWorkAsset(board.rendered_mp4_asset,'25d-kurgu.mp4')));
   }
   // S26: bu plandaki Flow istekleri — bekleyen kart, yerleşen klip (Geri al).
   const boardFlow=(data.flow_requests||[]).filter(r=>r.storyboard===board.id);
   const flowBox=flowSection({requests:boardFlow},()=>load(board.id));
   if(flowBox)card.append(flowBox);
   const stationLine=(data.station_lines||{})[board.id];
   if(stationLine){const p=element('p',stationLine,'studio-message');p.dataset.stationLine='board';card.append(p);}
   card.append(actionRow,liveStudioHost);
   if(board.preview_html_asset){
    const stageHost=element('div');
    card.append(
     studioButton('Burada oynat (2.5D)',async()=>{
      stageHost.replaceChildren();
      const resp=await fetch(queryPath('/api/eser-indir',{id:board.preview_html_asset}),{headers:{Authorization:'Bearer '+token}});
      if(!resp.ok)throw new Error('2.5D önizleme yüklenemedi.');
      const frame=document.createElement('iframe');frame.sandbox='allow-scripts';frame.srcdoc=await resp.text();
      frame.style.cssText='width:100%;height:340px;border:1px solid #2b354d;border-radius:8px;background:#05070d';
      stageHost.append(frame,studioButton('Önizlemeyi kapat',()=>stageHost.replaceChildren()));
     }),
     studioButton('2.5D HTML önizlemeyi indir',()=>downloadWorkAsset(board.preview_html_asset,'25d-onizleme.html')),
     stageHost
    );
   }
   const sceneEdit=companyDetails('Sahneleri / Flow klibini düzenle ('+board.scenes.length+' sahne)');
   const rows=[];
   const rowsHost=element('div','','studio-list');
   const renderSceneRows=()=>{
    rowsHost.replaceChildren();
    rows.forEach((r,idx)=>{
     const rowCard=element('div','','studio-record');
     const head=element('div','','studio-actions-row');
     head.append(element('strong','Sahne '+(idx+1)));
     if(idx>0)head.append(studioButton('↑ Yukarı',()=>{const tmp=rows[idx-1];rows[idx-1]=rows[idx];rows[idx]=tmp;renderSceneRows();}));
     if(idx<rows.length-1)head.append(studioButton('↓ Aşağı',()=>{const tmp=rows[idx+1];rows[idx+1]=rows[idx];rows[idx]=tmp;renderSceneRows();}));
     if(rows.length>1)head.append(studioButton('Sahneyi sil',()=>{rows.splice(idx,1);renderSceneRows();}));
     rowCard.append(head,studioField('Kaynak türü',r.kind),studioField('Dosya',r.media),
      studioField('Süre (ms)',r.dur),studioField('Hareket',r.cm),studioField('Atmosfer',r.atm),studioField('Şiir / söz satırı',r.lyr),
      spaceLayerField(r.depth,r.kind),
      studioField('Flow sahnesinin tarifi',r.desc),studioField('Flow klibinin sesi gerekli',r.aud),studioField('Ses tarifi',r.audNote));
     rowsHost.append(rowCard);
    });
   };
   const makeSceneRow=sc=>{
    const kind=studioSelect([['painted_frame','Boyalı kare (2.5D)'],['space_3d','3B mekân (eserin görselleriyle derinlik)'],['flow_clip','Flow video klibi'],['flow_pending','Flow’da üretilecek (istemi Atölye hazırlar)']]);kind.value=sc.source_kind||'painted_frame';
    const media=studioSelect([...images,...videos].map(f=>[f.id,f.name]));if(sc.asset)media.value=sc.asset;
    const dur=projectInput(String(sc.duration_ms||4000),'number');
    const cm=studioSelect(Object.entries(data.camera_moves||{}).map(([k,v])=>[k,v.label]));cm.value=sc.camera||'dolly_in';
    const atm=studioSelect([['amber_lamp','Amber lamba'],['night_dust','Gece tozu'],['rain_window','Camda yağmur'],['none','Sade']]);atm.value=sc.atmosphere||'amber_lamp';
    const lyr=projectInput(sc.lyric||'');
    const desc=projectInput(sc.description||'');
    const aud=studioControl('input',{type:'checkbox',checked:!!sc.audio});
    const audNote=projectInput(sc.audio_note||'');
    const depth=spaceLayerPicker(images,(sc.depth_layers||[]).map(l=>l.asset||l));
    return {sc,kind,media,dur,cm,atm,lyr,desc,aud,audNote,depth};
   };
   board.scenes.forEach(sc=>rows.push(makeSceneRow(sc)));
   renderSceneRows();
   sceneEdit.append(rowsHost,
    studioButton('+ Yeni sahne ekle',()=>{
     rows.push(makeSceneRow({asset:(images[0]||videos[0])?.id||'',source_kind:images.length?'painted_frame':'flow_clip',duration_ms:4000,camera:'slow_breathe',atmosphere:'amber_lamp',lyric:''}));
     renderSceneRows();
    }),
    studioButton('Sahne değişikliklerini kaydet',async()=>{
     await api('/api/cinecode-islem',{work:work.id,action:'update_scenes',storyboard:board.id,scenes:rows.map(r=>{
      const pending=r.kind.value==='flow_pending';
      return {asset:pending?'':r.media.value,source_kind:r.kind.value,duration_ms:Math.max(1000,Math.min(60000,Number(r.dur.value)||4000)),camera:r.cm.value,
       atmosphere:r.atm.value,transition:r.sc.transition||'crossfade',lyric:r.lyr.value,show_caption:!!r.lyr.value,
       ...(r.sc.flow_request?{flow_request:r.sc.flow_request}:{}),
       ...(pending?{description:r.desc.value,audio:r.aud.checked,audio_note:r.audNote.value}:{}),
       ...(r.kind.value==='space_3d'?{depth_layers:spaceLayerValues(r.depth)}:{})};
     })});notify('Sahneler güncellendi; yeni 2 kare onayı gerekli.');await load(board.id);
    }));
   card.append(sceneEdit);
   const juryBox=companyDetails('6 soruluk bağımsız görsel jüri ('+(board.jury_reviews||[]).length+')');
   juryBox.append(studioButton('🤖 Otomatik 6 Soruluk Görsel Jüri Çalıştır',async()=>{
    const rev=await api('/api/cinecode-islem',{work:work.id,action:'ai_jury',storyboard:board.id,use_ai:true});
    notify('Görsel jüri tamamlandı: '+rev.score+'/10 ('+rev.reviewer+')');await load(board.id);
   }));
   for(const rev of board.jury_reviews||[]){
    const revCard=element('div','','studio-record');
    revCard.append(element('strong','Jüri tur '+rev.round+' · '+rev.reviewer+' · Puan: '+rev.score+'/10'));
    for(const q of data.jury_questions||[]){
     const ans=rev.answers?.[q.id];
     if(ans)revCard.append(element('p','['+(ans.timecode||'00:00')+'] '+q.question.split(':')[0]+': '+ans.note,'sub'));
    }
    if((rev.fixes||[]).length){
     const checks=rev.fixes.map(fx=>{
      const cb=studioControl('input',{type:'checkbox',checked:(rev.selected_fixes||[]).includes(fx.id)});
      const lbl=element('label');
      lbl.append(cb,document.createTextNode(' ['+fx.timecode+'] '+fx.change+' ('+fx.impact+')'));
      revCard.append(lbl);
      return {id:fx.id,cb};
     });
     revCard.append(studioButton('Seçili jüri düzeltmelerini işaretle',async()=>{
      await api('/api/cinecode-islem',{work:work.id,action:'select_jury_fixes',review:rev.id,fix_ids:checks.filter(x=>x.cb.checked).map(x=>x.id)});
      notify('Uygulanacak jüri düzeltmeleri kaydedildi.');await load(board.id);
     }));
    }
    juryBox.append(revCard);
   }
   // M3b-3: elle jüri formu (ad, puan, 6 cevap, düzeltme) kalktı; jüriyi yukarıdaki otomatik düğme çalıştırır.
   card.append(juryBox);
   area.append(card);
  }
 };
 load().catch(error=>{if(area.isConnected)area.append(element('p',error.message,'studio-error'));});
}

function growthPane(work,localFiles,container){
 container.append(element('p','Seri öğrenmesi (yalnız SHA-doğrulanmış kanıtlar), çoklu platform ölçümleri (eksik veri sıfır sayılmaz, ülke dil değildir), onaylı topluluk yanıtları ve bütçe sınırlı reklam planı (otomatik harcama yok).'));
 const area=element('div');container.append(area);
 const load=async(openKey='')=>{
  const open=new Set([...area.querySelectorAll('details[data-grw][open]')].map(n=>n.dataset.grw));
  if(openKey)open.add(openKey);
  const [data,yt]=await Promise.all([
   api(queryPath('/api/seri-buyume',{work:work.id})),
   api(queryPath('/api/youtube-ek',{work:work.id}))
  ]);
  if(!area.isConnected)return;area.replaceChildren();

  // 1. Cross-work series
  const seriesBox=companyDetails('Eser serisi ve çapraz bölüm öğrenmesi ('+(data.work_series_insights||[]).length+')');
  seriesBox.dataset.grw='series';seriesBox.open=open.has('series');
  for(const ins of data.work_series_insights||[]){
   seriesBox.append(element('p',ins.series_title+' · '+ins.summary.episode_count+' bölüm · '+ins.summary.verified_point_count+' doğrulanmış ölçüm'+(ins.summary.average_views!==null?' · ort. '+ins.summary.average_views+' izlenme':'')));
  }
  const sTitle=projectInput();const sEp=projectInput('1','number');
  seriesBox.append(studioField('Yeni seri adı',sTitle),studioField('Bu eserin bölüm no',sEp),
   studioButton('Seri oluştur ve eseri bağla',async()=>{
    const created=await api('/api/seri-buyume-islem',{action:'create_series',title:sTitle.value});
    await api('/api/seri-buyume-islem',{action:'link_series',series:created.id,work:work.id,episode_number:Number(sEp.value)||1});
    notify('Eser seriye bağlandı.');await load('series');
   }));
  area.append(seriesBox);

  // 2. Multi-platform metrics
  const metBox=companyDetails('Çoklu platform ölçümleri ('+(data.platform_metrics||[]).length+')');
  metBox.dataset.grw='metrics';metBox.open=open.has('metrics');
  for(const m of data.platform_metrics||[]){
   metBox.append(element('p',m.platform+' ('+m.period_days+' gün) · izlenme: '+(m.metrics.views??'veri yok')+' · beğeni: '+(m.metrics.likes??'veri yok')+' · '+m.audience_language_note));
  }
  const mPlat=studioSelect([['Instagram','Instagram'],['X','X'],['TikTok','TikTok'],['YouTube','YouTube']]);
  const mAcc=projectInput('@meczupsanat'),mRef=projectInput(),mDays=projectInput('7','number'),mViews=projectInput('','number'),mLikes=projectInput('','number');
  metBox.append(studioField('Platform',mPlat),studioField('Hesap',mAcc),studioField('Gönderi bağlantısı / kimliği',mRef),
   studioField('Dönem (gün)',mDays),studioField('İzlenme (boş = veri yok)',mViews),studioField('Beğeni (boş = veri yok)',mLikes),
   studioButton('Ölçüm kaydı ekle',async()=>{
    await api('/api/seri-buyume-islem',{action:'record_metrics',work:work.id,platform:mPlat.value,account:mAcc.value,post_ref:mRef.value,
     period_days:Number(mDays.value)||7,views:mViews.value===''?null:Number(mViews.value),likes:mLikes.value===''?null:Number(mLikes.value)});
    notify('Platform ölçümü kaydedildi.');await load('metrics');
   }));
  area.append(metBox);

  // 3. Community comments & approved drafts
  const comBox=companyDetails('Topluluk yorumları ve onaylı yanıt taslakları ('+(data.comments||[]).length+')');
  comBox.dataset.grw='comments';comBox.open=open.has('comments');
  for(const c of data.comments||[]){
   const item=companyDetails(c.platform+' · '+c.author+' · '+growthStateTr(c.state));
   item.append(element('p','Yorum: '+c.body));
   if(c.draft_reply)item.append(element('p','Taslak yanıt: '+c.draft_reply));
   const draftInp=projectInput(c.draft_reply||'');
   item.append(studioField('Yanıt taslağı',draftInp),
    studioButton('🤖 Otomatik Yanıt Taslağı Üret',async()=>{
     const gen=await api('/api/seri-buyume-islem',{action:'draft_reply',work:work.id,id:c.id,draft_reply:'',use_ai:true});
     notify(gen.notice||'Yanıt taslağı üretildi.');await load('comments');
    }),
    studioButton('Taslağı kaydet',async()=>{await api('/api/seri-buyume-islem',{action:'draft_reply',work:work.id,id:c.id,draft_reply:draftInp.value});await load('comments');}));
   if(c.state==='draft_ready')item.append(
    studioButton('Yanıtı onayla (otomatik göndermez)',async()=>{await api('/api/seri-buyume-islem',{action:'decide_reply',work:work.id,id:c.id,decision:'approve',confirmed:true});await load('comments');}));
   comBox.append(item);
  }
  // M3b-3 (sahip, 01:10): elle yorum girme formu kalktı. YouTube, X ve Instagram yorumları canlı yorum işçisiyle
  // kendiliğinden gelir ve Meczup yanıt taslağı yazar (community_sync); bu listedeki eski kayıtlar okunur kalır.
  area.append(comBox);

  // 4. Budget-guarded ad proposal
  const adBox=companyDetails('Bütçe sınırlı reklam planı ('+(data.ad_proposals||[]).length+')');
  adBox.dataset.grw='ads';adBox.open=open.has('ads');
  for(const a of data.ad_proposals||[]){
   const row=element('div');
   row.append(element('p',a.platform+' ('+a.account+') · tavan '+a.budget_cap+' '+a.currency+' · '+a.duration_days+' gün · '+growthStateTr(a.state)+' · dış harcama: '+(a.external_spend_executed?'evet':'hayır')));
   if(a.state==='approved_plan')row.append(studioButton('Planı duraklat',async()=>{await api('/api/seri-buyume-islem',{action:'change_ad',work:work.id,id:a.id,ad_action:'pause'});await load('ads');}));
   adBox.append(row);
  }
  if(localFiles.length){
   const aPlat=studioSelect([['YouTube','YouTube'],['Instagram','Instagram'],['X','X'],['TikTok','TikTok']]);
   const aAcc=projectInput('@meczupsanat'),aCap=projectInput('250','number'),aCur=studioSelect([['TRY','TRY'],['USD','USD'],['EUR','EUR']]);
   const aDays=projectInput('7','number'),aStop=projectInput('Günlük CPC hedefin %30 üstüne çıkarsa durdur'),aAud=projectInput('Akustik şiir ve bağımsız müzik dinleyicileri');
   const aFile=projectChoice(localFiles.map(f=>[f.id,f.name]));
   const aRights=studioControl('input',{type:'checkbox'});const adPreviewHost=element('div');
   adBox.append(studioField('Platform',aPlat),studioField('Reklam hesabı',aAcc),studioField('Bütçe tavanı',aCap),studioField('Para birimi',aCur),
    studioField('Süre (gün)',aDays),studioField('Durdurma kuralı',aStop),studioField('Hedef kitle',aAud),studioField('Kreatif dosyası',aFile),
    studioField('Kreatif kullanım hakkım var',aRights),adPreviewHost);
   // M17-c2: reklam planı önizlemesi (harcama yapmaz) seçim değişince kendisi yazılır; mühür yine tek onayda.
   const adOtomatik=kendiligindenOnizle(adPreviewHost,async()=>{
     const prev=await api('/api/seri-buyume-islem',{action:'preview_ad',request_id:newRequestId(),work:work.id,platform:aPlat.value,account:aAcc.value,
      currency:aCur.value,budget_cap:Number(aCap.value),duration_days:Number(aDays.value),stop_loss_rule:aStop.value,target_audience:aAud.value,
      creative_asset:aFile.value,rights_confirmed:aRights.checked});
     adPreviewHost.replaceChildren(element('p',prev.notice),studioButton('Sınırlı reklam planını mühürle (harcama yapmaz)',async()=>{
      await api('/api/seri-buyume-islem',{action:'approve_ad',work:work.id,preview:prev.id,approval:prev.approval,confirmed:true});
      adPreviewHost.replaceChildren();await load('ads');
     }));
    },{bekle:800,hazir:()=>aRights.checked&&!!aFile.value});
   for(const node of [aPlat,aAcc,aCap,aCur,aDays,aStop,aAud,aFile,aRights])node.addEventListener('input',()=>{adPreviewHost.replaceChildren();adOtomatik();});
  }
  area.append(adBox);

  // 5. Interactive YouTube extras (publishAt, thumbnail/playlist, SRT repair, measurement resume)
  const ytBox=companyDetails('YouTube zamanlı yayın (publishAt), kapak/seri ve onarım kayıtları');
  ytBox.dataset.grw='yt';ytBox.open=open.has('yt');
  ytBox.append(element('p','Zamanlı yayınlar: '+(yt.schedules||[]).length+' · Kapak/seri: '+(yt.extras||[]).length+' · Altyazı onarımı: '+(yt.caption_repairs||[]).length+' · Ölçüm sürdürme: '+(yt.feedback_resumes||[]).length));
  const pubs=yt.eligible_publications||[];
  const schedPubs=pubs.filter(p=>p.can_schedule);
  const repairPubs=pubs.filter(p=>(p.repairable_languages||[]).length>0);
  const resumePubs=pubs.filter(p=>(p.resumable_periods||[]).length>0);
  const thumbFiles=localFiles.filter(f=>/\.(png|jpe?g)$/i.test(f.name));
  const srtFiles=localFiles.filter(f=>/\.srt$/i.test(f.name));

  if(!pubs.length){
   ytBox.append(element('p','Bu eser için özel yüklenmiş veya yayımlanmış YouTube videosu henüz yok. Video yüklendiğinde zamanlı yayın, kapak/seri ve onarım araçları burada otomatik açılır.'));
  }else{
   // 5a. Scheduled publishAt
   if(schedPubs.length){
    const scBox=companyDetails('Zamanlı yayın ayarla (publishAt)');
    const scPub=studioSelect(schedPubs.map(p=>[p.id,p.video+' · '+p.account+' ('+p.status+')']));
    const scWhen=projectInput(studioFutureLocal(60),'datetime-local');
    const scHost=element('div');
    scBox.append(studioField('Özel yüklü YouTube videosu',scPub),studioField('Yayın açılış zamanı (cihaz saat dilimi)',scWhen),scHost);
    // M17-c2: zamanlı yayın önizlemesi bölüm açılınca ve seçim değişince kendisi yazılır; uygulama tek onayda.
    const scOtomatik=kendiligindenOnizle(scHost,async()=>{
      const iso=new Date(scWhen.value).toISOString();
      const prev=await api('/api/youtube-ek-islem',{action:'preview_schedule',request_id:newRequestId(),work:work.id,publication:scPub.value,publish_at:iso});
      scHost.replaceChildren(element('p',prev.notice),studioButton('Zamanlı yayını onayla ve uygula',async()=>{
       await api('/api/youtube-ek-islem',{action:'apply_schedule',work:work.id,preview:prev.id,approval:prev.approval,confirmed:true});
       notify('YouTube zamanlı yayın (publishAt) kaydedildi.');await load('yt');
      }));
     },{hazir:()=>!!(scPub.value&&scWhen.value)});
    for(const node of [scPub,scWhen])node.addEventListener('change',()=>{scHost.replaceChildren();scOtomatik();});scOtomatik();
    ytBox.append(scBox);
   }
   // 5b. Thumbnail <=2MB & Playlist PL...
   const exBox=companyDetails('Kapak görseli (≤2 MB) ve seri oynatma listesi (PL...)');
   const exPub=studioSelect(pubs.map(p=>[p.id,(p.video||p.id)+' · '+p.account+' ('+p.status+')']));
   const exThumb=projectChoice(thumbFiles.map(f=>[f.id,f.name]),'Küçük resim seç (isteğe bağlı, PNG/JPG ≤2 MB)');
   const exList=projectInput('');exList.placeholder='PL... (isteğe bağlı oynatma listesi kimliği)';
   const exHost=element('div');
   exBox.append(studioField('YouTube videosu',exPub),studioField('Küçük resim dosyası',exThumb),studioField('Oynatma listesi kimliği (PL...)',exList),exHost);
   // M17-c2: kapak / seri değişikliğinin önizlemesi seçim değişince kendisi yazılır; uygulama tek onayda.
   const exOtomatik=kendiligindenOnizle(exHost,async()=>{
     const prev=await api('/api/youtube-ek-islem',{action:'preview_extras',request_id:newRequestId(),work:work.id,publication:exPub.value,
      thumbnail_asset:exThumb.value,playlist_id:exList.value.trim()});
     exHost.replaceChildren(element('p',prev.notice),studioButton('Kapak / seri işlemini onayla ve uygula',async()=>{
      await api('/api/youtube-ek-islem',{action:'apply_extras',work:work.id,preview:prev.id,approval:prev.approval,confirmed:true});
      notify('YouTube kapak/seri işlemi tamamlandı.');await load('yt');
     }));
    },{bekle:800,hazir:()=>!!(exPub.value&&(exThumb.value||exList.value.trim()))});
   for(const node of [exPub,exThumb,exList])node.addEventListener('input',()=>{exHost.replaceChildren();exOtomatik();});
   ytBox.append(exBox);
   // 5c. Single-language SRT repair
   if(repairPubs.length&&srtFiles.length){
    const rpBox=companyDetails('Başarısız/eksik tek dil altyazı onarımı (.srt)');
    const rpPub=studioSelect(repairPubs.map(p=>[p.id,p.video+' · '+p.repairable_languages.map(l=>l.language).join(', ')]));
    const rpLang=studioSelect([]);
    const fillLangs=()=>{
     const chosen=repairPubs.find(p=>p.id===rpPub.value)||repairPubs[0];
     rpLang.replaceChildren(...(chosen?.repairable_languages||[]).map(l=>new Option(l.language+' ('+l.state+')',l.language)));
    };
    fillLangs();rpPub.addEventListener('change',fillLangs);
    const rpSrt=studioSelect(srtFiles.map(f=>[f.id,f.name]));
    const rpHost=element('div');
    rpBox.append(studioField('YouTube videosu',rpPub),studioField('Onarılacak dil',rpLang),studioField('İncelenmiş yeni .srt dosyası',rpSrt),rpHost);
    // M17-c2: altyazı onarımının önizlemesi bölüm açılınca ve seçim değişince kendisi yazılır; uygulama tek onayda.
    const rpOtomatik=kendiligindenOnizle(rpHost,async()=>{
      const prev=await api('/api/youtube-ek-islem',{action:'preview_caption_repair',request_id:newRequestId(),work:work.id,
       publication:rpPub.value,language:rpLang.value,asset:rpSrt.value});
      rpHost.replaceChildren(element('p',prev.notice),studioButton('Tek dil altyazı onarımını uygula',async()=>{
       await api('/api/youtube-ek-islem',{action:'apply_caption_repair',work:work.id,preview:prev.id,approval:prev.approval,confirmed:true});
       notify('Altyazı onarımı uygulandı.');await load('yt');
      }));
     },{hazir:()=>!!(rpPub.value&&rpLang.value&&rpSrt.value)});
    for(const node of [rpPub,rpLang,rpSrt])node.addEventListener('change',()=>{rpHost.replaceChildren();rpOtomatik();});rpOtomatik();
    ytBox.append(rpBox);
   }
    // 5d. Measurement resume after cancel / restore (M11/M3b-4: maliyetsiz, dış yayın yok → tek dokunuş)
    if(resumePubs.length){
     // M17-c3: yedekten dönüşte duraklayan ölçüm kendisi sürer; bu kapalı satır yalnız senin durdurduğun ölçüm içindir.
     const rsBox=companyDetails('Elle seçenekler · durdurduğun ölçümü sürdür');
     const rsPub=studioSelect(resumePubs.map(p=>[p.id,p.video+' · kalan dönemler: '+p.resumable_periods.join(', ')+' gün']));
     rsBox.append(studioField('Ölçümü sürdürülecek yayın',rsPub),
      studioButton('Kalan ölçüm dönemlerini sürdür',async()=>{
       const prev=await api('/api/youtube-ek-islem',{action:'preview_feedback_resume',request_id:newRequestId(),work:work.id,publication:rsPub.value});
       await api('/api/youtube-ek-islem',{action:'approve_feedback_resume',work:work.id,preview:prev.id,approval:prev.approval,confirmed:true});
       notify('Kalan YouTube ölçüm dönemleri yeniden başlatıldı.');await load('yt');
      }));
     ytBox.append(rsBox);
    }
  }
  for(const s of yt.schedules||[])ytBox.append(element('p','Zamanlı yayın · '+s.video+' → '+s.publish_at+' ('+s.state+')'));
  for(const x of yt.extras||[])ytBox.append(element('p','Kapak/seri · '+x.video+' · kapak='+(x.thumbnail_asset?'evet':'hayır')+' · liste='+(x.playlist_id||'-')+' ('+x.state+')'));
  for(const r of yt.caption_repairs||[])ytBox.append(element('p','Altyazı onarımı · '+r.video+' · '+r.language+' ('+r.state+')'));
  for(const m of yt.feedback_resumes||[])ytBox.append(element('p','Ölçüm sürdürme · dönemler: '+(m.periods||[]).join(', ')+' gün'));
  area.append(ytBox);
 };
 load().catch(error=>{if(area.isConnected)area.append(element('p',error.message,'studio-error'));});
}



// S15 (6aa): 3B mekân ön katmanları — eserin kendi görselleri (en çok 3; saydam PNG siluet/eşya/ön plan).
function spaceLayerPicker(images,chosen){
  const sel=studioControl('select',{multiple:true,size:Math.min(4,Math.max(2,images.length))});
  sel.setAttribute('aria-label','3B ön katmanlar');
  for(const f of images){const o=document.createElement('option');o.value=f.id;o.textContent=f.name;o.selected=chosen.includes(f.id);sel.append(o);}
  sel.addEventListener('change',()=>{const on=[...sel.selectedOptions];if(on.length>3){on.slice(3).forEach(o=>{o.selected=false;});notify('3B mekânda en çok 3 ön katman olur.');}});
  return sel;
}
function spaceLayerValues(sel){return [...sel.selectedOptions].map(o=>o.value).slice(0,3);}
function spaceLayerField(sel,kindSel){
  const field=studioField('3B ön katmanlar (en çok 3; saydam PNG önerilir)',sel);
  const sync=()=>{field.hidden=kindSel.value!=='space_3d';};
  kindSel.addEventListener('change',sync);sync();
  return field;
}
