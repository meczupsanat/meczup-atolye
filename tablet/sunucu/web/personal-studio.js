'use strict';
// Personal daily entry. Existing work, room and agent screens remain accessible.
async function showPersonalStudio(selectedWork='', seed='') {
  if(isPhone)throw new Error('Süreli çalışmayı ana Atölye’de başlat.');
  const [library,capabilities,models]=await Promise.all([api('/api/eserler'),api('/api/kisisel-araclar'),api('/api/model-baglantilari')]);
  const panel=studioSection('Meczup · Birlikte çalışalım');
  if(!library.works.length){panel.append(studioButton('İlk eseri ekle',showWorks));return;}
  const picker=studioSelect(library.works.map(w=>[w.id,w.title]));
  if(selectedWork)picker.value=selectedWork;
  panel.append(studioField('Hangi eser üzerinde?',picker));
  const content=element('section');panel.append(content);
  const available=id=>capabilities.tools.some(t=>t.id===id&&t.available);
  const draw=async()=>{
    const work=library.works.find(w=>w.id===picker.value);
    const [data,runs]=await Promise.all([api(queryPath('/api/proje-merkez',{work:work.id})),api(queryPath('/api/kisisel-calisma',{work:work.id}))]);
    content.replaceChildren();
    const goal=studioControl('textarea',{required:true,maxLength:4000,rows:3,value:seed,
      placeholder:'Ulaşmak istediğin sonucu yaz…'});
    const minutes=studioControl('input',{type:'number',min:1,max:1440,value:'60',required:true});
    const preset=studioSelect([
      ['agent_plan','Meczup hedefimi değerlendirsin ve uygun araçlarla çalışsın'],
      ['model_draft','Ajanım hedef için bir çalışma taslağı hazırlasın'],
      ['inventory','Dosyalarımı denetle ve kaldığım işi devretmeye hazırla'],
      ['audio_analysis','Seçtiğim sesi teknik olarak incele'],
      ['audio_convert','Sesimi WAV’a dönüştür ve incele'],
      ['book_layout','Metnimin kitap mizanpajını hazırla'],
      ['ocr','Taranmış belgemin metnini çıkar'],
      ['read_source','Seçtiğim açık kaynağı incele'],
      ['render_video','Görsellerimden sesli video hazırla'],
      ['publication_package','Seçili dosyaların yayın paketini hazırla']]);
    const fields=element('div');const preview=element('section');let request=newRequestId();
    const rows=data.files||[];
    const asset=studioSelect(rows.filter(a=>!a.url).map(a=>[a.id,a.name]));
    const urls=studioControl('input',{type:'url',placeholder:'https://…'});
    const model=studioSelect([
      ...(models.gemini?Object.entries(models.gemini_models).filter(([id,name])=>models.priced_models.includes(name)).map(([id,name])=>['gemini|'+name,'Gemini · '+name]):[]),
      ...models.items.filter(m=>m.connected&&m.enabled).map(m=>['gateway|'+m.id,m.provider+' · '+m.model])]);
    const language=studioSelect([['tur+eng','Türkçe + İngilizce'],['tur','Türkçe'],['eng','İngilizce']]);
    const version=studioSelect((data.documents||[]).map(d=>[String(d.version),'Metin v'+d.version+' · '+d.title]));
    const audio=studioSelect(rows.filter(a=>!a.url&&/\.(wav|mp3|m4a|flac|ogg|aac)$/i.test(a.name)).map(a=>[a.id,a.name]));
    const captions=studioSelect([['','Altyazı ekleme'],...rows.filter(a=>!a.url&&/\.srt$/i.test(a.name)).map(a=>[a.id,a.name])]);
    const captionConfirmed=studioControl('input',{type:'checkbox'});
    const sceneList=element('div');const sceneRows=[];
    for(const [index,file] of rows.filter(a=>!a.url&&/\.(png|jpe?g|webp)$/i.test(a.name)).entries()){
      const box=studioControl('input',{type:'checkbox'});
      const order=studioControl('input',{type:'number',min:1,max:120,value:String(index+1)});
      sceneRows.push({box,order,id:file.id});const row=element('div','','studio-row');
      row.append(studioField(file.name,box),studioField('Sıra',order));sceneList.append(row);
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
        return [{tool:kind,args:{provider,model:identity,allowed_public_urls:urls.value?[urls.value]:[]}}];
      }
      if(kind==='audio_convert')return [{tool:kind,args:{asset:asset.value}},
        {tool:'audio_analysis',args:{asset_from:0}}];
      if(kind==='book_layout')return [{tool:kind,args:{version:Number(version.value)}}];
      if(kind==='read_source')return [{tool:kind,args:{url:urls.value}}];
      if(kind==='render_video'){
        const info=await api(queryPath('/api/yerel-medya-bilgi',{work:work.id,asset:audio.value}));
        const chosen=sceneRows.filter(r=>r.box.checked).sort((a,b)=>Number(a.order.value)-Number(b.order.value));
        if(!chosen.length)throw new Error('Sahnelerde kullanılacak görselleri seç.');
        const scenes=chosen.map((r,i)=>({asset:r.id,start_ms:Math.round(i*info.duration_ms/chosen.length),end_ms:Math.round((i+1)*info.duration_ms/chosen.length)}));
        return [{tool:kind,args:{audio:audio.value,scenes,...(captions.value?{srt:captions.value,caption_confirmed:captionConfirmed.checked}:{})}}];
      }
      if(kind==='publication_package')return [{tool:kind,args:{assets:selectedFiles.filter(r=>r.box.checked).map(r=>r.id)}}];
      return [{tool:kind,args:{asset:asset.value,...(kind==='ocr'?{language:language.value}:{})}}];
    };
    const roomFor=()=>{
      const desired={book_layout:'Redaktör',read_source:'Tasarı',render_video:'Kurgu',
        audio_analysis:'Müzisyen',audio_convert:'Müzisyen',ocr:'Redaktör'}[preset.value];
      const allowed=Array.isArray(work.rooms)?work.rooms:JSON.parse(work.rooms);
      if(desired&&!allowed.includes(desired))throw new Error('Bu araç için '+desired+' odasını eserde aç.');
      return desired||allowed[0];
    };
    const drawFields=()=>{
      fields.replaceChildren();preview.replaceChildren();request=newRequestId();
      const kind=preset.value;
      if(['agent_plan','model_draft'].includes(kind))fields.append(studioField('Çalışacak model',model),
        studioField('Okunmasına izin verdiğin açık kaynak (isteğe bağlı)',urls),
        element('p','Çalışma öncesinde modele gidecek bağlamı ve rezervasyon sınırını göreceksin. Pozitif eser bütçesi gerekir.'));
      if(['audio_analysis','audio_convert','ocr'].includes(kind))fields.append(studioField('Kayıtlı kaynak dosya',asset));
      if(kind==='ocr')fields.append(studioField('Metin dili',language));
      if(kind==='book_layout')fields.append(studioField('Kaynak metin sürümü',version));
      if(kind==='read_source')fields.append(studioField('Okunacak açık kaynak',urls));
      if(kind==='render_video'){
        fields.append(studioField('Kaynak ses',audio),element('p','Görselleri seç ve sıralarını belirle. İlk taslakta süreleri eşit bölünür; sanatsal incelemede düzenlenebilir.'),
          sceneList,studioField('Zamanlı altyazı',captions),studioField('Altyazı metnini ve sürelerini son sesle dinleyerek doğruladım',captionConfirmed));
      }
      if(kind==='publication_package')fields.append(selection);
      if(!available(kind))fields.append(element('p','Bu cihazda gerekli yerel araç bulunmuyor. Çıktı üretilmiş sayılmayacak.'));
    };
    const form=studioForm('Çalışma kapsamını gör',async()=>{
      const room=roomFor();const agents=library.rooms[room]||[];
      const agent=room==='Redaktör'?'Editör':room==='Müzisyen'?'Müzisyen':agents[0];
      const payload={request_id:request,work:work.id,goal:goal.value,
        duration_seconds:Number(minutes.value)*60,room,agent,operations:await readOperations()};
      const shown=await api('/api/kisisel-calisma-onizle',payload);
      const confirm=studioButton('Bu kapsamla çalışmaya başla',async()=>{
        const result=await api('/api/kisisel-calisma',{...payload,approval:shown.approval,confirmed:true});
        seed='';await showPersonalRun(result.id,work);
      });
      preview.replaceChildren(element('h3','Meczup’un çalışma planı'),element('p',shown.notice),
        element('p',shown.operations.map(o=>capabilities.tools.find(t=>t.id===o.tool)?.name||o.tool).join(' → ')),confirm);
      for(const operation of shown.operations.filter(o=>o.args.prompt_snapshot)){
        const details=element('details');details.append(element('summary','Modele gidecek metin ve maliyet'),
          element('p','En fazla rezervasyon · '+(operation.args.maximum_micros/1000000)+' USD'),
          element('pre',operation.args.prompt_snapshot));preview.insertBefore(details,confirm);
      }
    });
    for(const field of [goal,minutes,preset,asset,urls,language,version,audio,captions,captionConfirmed,model])
      field.addEventListener('input',()=>preview.replaceChildren());
    preset.addEventListener('change',drawFields);
    form.form.append(studioField('Hedef',goal),studioField('Çalışma',preset),
      studioField('Süre sınırı (dakika)',minutes),fields,form.action);
    content.append(form.form,preview);
    drawFields();
    if(runs.items.length){
      content.append(element('h3','Bu eserdeki çalışmalar'));
      for(const run of runs.items)content.append(studioButton(run.goal_state+' · '+run.id.slice(-8),()=>showPersonalRun(run.id,work)));
    }
    const advanced=element('details');advanced.append(element('summary','Araştırma, görsel süreklilik ve devir'));
    advanced.append(studioButton('İş devri paketini indir',async()=>{
      const result=await api(queryPath('/api/is-devri',{work:work.id}));
      const link=document.createElement('a');link.href=URL.createObjectURL(new Blob([JSON.stringify(result,null,2)],{type:'application/json'}));
      link.download='meczup-is-devri.json';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000);
    }),studioButton('Seçili bülten kayıtlarını içe aktar',()=>showPersonalDataForm(work,'bulletin')),
      studioButton('Görsel kimlik ve sahne reçeteleri',()=>showPersonalDataForm(work,'scenes')));
    content.append(advanced);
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
    if(content.dataset.snapshot!==fingerprint&&!content.contains(document.activeElement)){
      content.dataset.snapshot=fingerprint;content.replaceChildren();
      content.append(element('p','Hedef · '+goalStateLabel(run.goal_state)),
        element('p','Son durum · '+run.state),element('p','Model kaydı · '+run.cost.external_calls+' çağrı · '+(run.cost.spent_micros/1000000)+' USD'+(run.cost.uncertain?' · belirsiz tutar var':'')));
      if(run.error)content.append(element('p',run.error));
      for(const operation of run.operations){
        const row=element('section','','studio-record');
        row.append(element('strong',operation.tool+' · '+operation.state));
        if(operation.error)row.append(element('p',operation.error));
        for(const out of operation.result?.outputs||[])row.append(studioButton(out.name,()=>downloadWorkAsset(out.asset,out.name)));
        content.append(row);
      }
      for(const delivery of run.deliveries)content.append(studioButton('Sonucu incele · teslim v'+delivery.version,async()=>{
        const data=await api(queryPath('/api/eser',{work:work.id}));await showCompany(work,data.assets,delivery.job);
      }));
      if(run.state==='blocked')content.append(studioButton('Engeli giderdim · kaldığı yerden dene',async()=>{
        await api('/api/kisisel-calisma',{action:'retry',id:identity});await refresh();
      }));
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
  const identities=[...new Map(saved.references.map(r=>[r.identity,r])).values()];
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
  panel.append(element('p','Gemini bağlantısı mevcut ayarlardan sürer. Diğer sağlayıcılar seçtiğin model ve doğruladığın tarife ile kullanılır. Anahtar yalnız bu sunucu oturumunda tutulur.'));
  const provider=studioSelect([['openai','OpenAI'],['anthropic','Claude']]);
  const model=studioControl('input',{required:true,maxLength:100});
  const key=studioControl('input',{type:'password',autocomplete:'off',maxLength:4096});
  const input=studioControl('input',{type:'number',min:0,step:'0.000001',required:true});
  const output=studioControl('input',{type:'number',min:0,step:'0.000001',required:true});
  const source=studioControl('input',{type:'url',required:true});
  const tokens=studioControl('input',{type:'number',min:32,max:8192,value:'1600',required:true});
  const form=studioForm('Modeli, tarifeyi ve bağlantıyı kaydet',async()=>{
    await api('/api/model-baglantilari',{provider:provider.value,model:model.value,api_key:key.value,
      input_rate:Math.round(Number(input.value)*1000000),output_rate:Math.round(Number(output.value)*1000000),
      max_tokens:Number(tokens.value),price_source:source.value,checked:new Date().toISOString(),confirmed:true});
    key.value='';await showAlternateModels();
  });
  form.form.append(studioField('Sağlayıcı',provider),studioField('Hesabındaki model kimliği',model),
    studioField('API anahtarı',key),studioField('Girdi · USD / milyon token',input),
    studioField('Çıktı · USD / milyon token',output),studioField('Kontrol ettiğin tarife bağlantısı',source),
    studioField('En fazla çıktı tokenı',tokens),form.action);panel.append(form.form);
  for(const item of state.items)panel.append(element('p',item.provider+' · '+item.model+' · '+(item.connected?'Bağlantı anahtarı mevcut':'Anahtar bekliyor')));
}

if(!isPhone){
  byId('open-meczup-daily').addEventListener('click',()=>studioAction(byId('open-meczup-daily'),()=>showMeczupChat()));
  byId('start-personal-work').addEventListener('click',()=>studioAction(byId('start-personal-work'),()=>showPersonalStudio()));
  const dock=byId('desk-dock');const details=element('details','','secondary-tools');details.append(element('summary','Çalışma araçları'));
  for(const id of ['open-guide','open-meczup-plan','open-atlas','open-development','open-publication'])details.append(byId(id));
  dock.append(details);byId('open-tasks').textContent='İşler';
  const setting=element('details');setting.append(element('summary','Diğer model bağlantıları'),studioButton('Model bağlantılarını düzenle',showAlternateModels));byId('desk-settings').append(setting);
  let pending=false;
  const refresh=async()=>{
    if(!connected||document.hidden||pending||deskDialog.open)return;
    pending=true;
    try{
      const [{items},runs]=await Promise.all([api('/api/bugun'),api('/api/kisisel-calisma')]);
      const home=byId('personal-home');home.hidden=false;
      byId('personal-home-status').textContent=items.length+' açık iş / karar · '+runs.items.filter(r=>r.goal_state==='running').length+' süreli çalışma';
      const target=byId('personal-home-items');if(!target.contains(document.activeElement)){
        target.replaceChildren(...items.slice(0,4).map(item=>studioButton(item.title+' · '+item.status,()=>openTodayItem(item))));
      }
    }catch(error){byId('personal-home-status').textContent=error.message;}
    finally{pending=false;}
  };
  setInterval(refresh,5000);refresh();
}
