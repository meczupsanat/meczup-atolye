'use strict';

let phoneTeamView = null;

function clearPhoneTeamView(unauthorized = false) {
  const view = phoneTeamView;
  phoneTeamView = null;
  if (view) for (const url of view.urls) URL.revokeObjectURL(url);
  if (!view && !(unauthorized && isPhone)) return;
  if (unauthorized) {
    const panel = view?.panel || byId('desk-content').querySelector('.studio-panel');
    panel?.replaceChildren(element('p','Telefon oturumu sona erdi. Yeniden eşleştir.'));
    if (byId('desk-dialog').open) byId('desk-dialog').close();
  }
}

function stalePhoneTeamView(message) {
  const view = phoneTeamView;
  if (!view || view.kind !== 'detail') return;
  view.stale = true;
  view.confirmed.checked = false;
  view.confirmed.disabled = true;
  view.status.textContent = message;
  for (const control of view.controls) { control.disabled = true; control.dataset.keepDisabled = 'true'; }
}

function updatePhoneTeamStatus(items) {
  const view = phoneTeamView;
  if (!view || view.kind !== 'detail' || !view.panel.isConnected || !byId('desk-dialog').open) return;
  if (view.pendingDecision) {
    stalePhoneTeamView('Karar yanıtı alınamadı. Yeni karar vermeden aynı isteğin sonucunu kontrol et.');
    return;
  }
  const current = items.find(item => item.id === view.detail.job);
  if (!current) stalePhoneTeamView('Bu teslim artık onay beklemiyor. Eski ekrandan karar verilemez; listeyi yenile.');
  else if (current.version !== view.detail.version || current.revision !== view.detail.revision) {
    stalePhoneTeamView('Teslim sürümü veya denetim kaydı değişti. Bu ekran v' + view.detail.version + ' içindir; yeni sürümü açıp yeniden incele.');
  }
}

async function showPhoneTeamList() {
  clearPhoneTeamView();
  const {items} = await api('/api/telefon-teslimler');
  const panel = studioSection('Bekleyen ekip teslimleri');
  phoneTeamView = {kind:'list',panel,urls:[]};
  panel.append(element('p','Ekip teslimi, ajan görevi ve yayın onayından ayrı bir karardır.'));
  // M13: "Listeyi yenile" yerine liste açıkken olayla kendisi yenilenir.
  const live = degisinceCalistir(() => { live.durdur(); return showPhoneTeamList(); }, {dugum: panel});
  if (!items.length) panel.append(element('p','Bekleyen ekip teslimi yok.'));
  for (const item of items) {
    const card = element('article','','studio-record');
    card.append(element('strong',item.title),element('p',item.work_title + ' · ' + (roomNames[item.room] || item.room) + ' · ' + item.agent),
      element('p','Teslim v' + item.version + ' · ' + studioDate(item.created)),
      studioButton('Teslim v' + item.version + ' incele',() => showPhoneTeamDelivery(item.id,item.version)));
    panel.append(card);
  }
}

async function showPhoneTeamDelivery(job, version) {
  const detail = await api(queryPath('/api/telefon-teslim',{job,...(version == null ? {} : {version})}));
  clearPhoneTeamView();
  const panel = studioSection('Ekip teslimi · v' + detail.version);
  const status = element('p','','studio-message');
  status.setAttribute('role','status');
  const confirmed = studioControl('input',{type:'checkbox',required:true});
  const view = {kind:'detail',panel,detail,status,confirmed,controls:[],urls:[],stale:false,requests:new Map()};
  phoneTeamView = view;
  panel.append(studioButton('Teslim listesine dön',showPhoneTeamList),
    studioButton('Güncel teslimi yeniden aç',() => showPhoneTeamDelivery(job)),
    element('h3',detail.title),element('p',detail.work_title + ' · ' + (roomNames[detail.room] || detail.room) + ' · ' + detail.agent),
    element('p','İncelenen teslim v' + detail.version + ' · ' + studioDate(detail.delivery.created)),
    element('p',detail.brief),element('p','Teslim notu · ' + detail.delivery.note),status);
  if (detail.source) panel.append(element('p','Devralınan teslim · ' + detail.source.title + ' · v' + detail.source.version),element('p',detail.source.note));
  if(detail.source_lineage)panel.append(sourceClipSummary(detail.source_lineage.source_clip));
  if (detail.criteria) panel.append(element('p','Kabul koşulları · ' + detail.criteria));
  if(detail.translation)panel.append(element('p','Bu karar '+detail.translation.language+' çeviri çıktısının kabulünü de aynı dosya ve sürümle kaydeder.'));
  for (const claim of detail.delivery.claims) {
    const evidence = companyDetails(claim.kind + ' · ' + claim.claim);
    if (claim.source_url) evidence.append(studioLink('Kaynağı aç',claim.source_url));
    evidence.append(element('p',[claim.source_date && 'Kaynak tarihi ' + claim.source_date,
      claim.checked_date && 'Kontrol tarihi ' + claim.checked_date].filter(Boolean).join(' · ')));
    if (claim.excerpt) evidence.append(element('blockquote',claim.excerpt));
    panel.append(evidence);
  }
  for (const finding of detail.delivery.checks.findings) panel.append(element('p',finding.problem + ' · ' + finding.claim));
  const review = detail.delivery.review;
  panel.append(element('p',review ? 'Bağımsız denetim · ' + review.verdict + ' · ' + review.reviewer : 'Bağımsız denetim kaydı yok.'));
  for(const suggestion of detail.media_reviews||[]){
    const row=element('details');row.append(element('summary','Gerçek medya örnekleriyle uzman model önerisi'+(suggestion.stale?' · güncel değil':'')),
      element('p',suggestion.model_findings.summary),element('small','Örneklenmiş aralık için görüş; tek başına insan kabulü değildir.'));
    if(suggestion.coverage)row.append(element('p',suggestion.coverage.start_ms+'–'+suggestion.coverage.end_ms+' ms · '+suggestion.coverage.unseen));
    for(const finding of suggestion.model_findings.findings)row.append(element('p',finding.at_ms+' ms · '+finding.observation+' · '+finding.suggestion));
    panel.append(row);
  }
  if (review) {
    panel.append(element('p',review.note));
    for (const [key,value] of Object.entries(review.criteria_checks || {})) panel.append(element('p',
      ({source:'Kaynak',version:'Sürüm',language:'Dil',audience_metric:'Kitle ve ölçüt',budget:'Bütçe'}[key] || key) + ' · ' + value));
  }
  if (detail.blocked) panel.append(element('p',detail.blocked + ' Denetimi ana cihazda tamamladıktan sonra yenile.'));
  if (detail.campaign) {
    const campaign = detail.campaign;
    panel.append(element('p','Kampanya · ' + campaign.status + ' · ses aralığı ' + campaign.start + '–' + campaign.end + ' saniye'));
    if (campaign.brief) panel.append(campaignBriefSummary(campaign.brief));
  }
  for (const operation of detail.operations) panel.append(element('p',operation.name + ' · ' + operation.state +
    (operation.error ? ' · ' + operation.error : '')));
  const preview = element('div','','phone-delivery-preview');
  if (!detail.files.length) panel.append(element('p','Bu sürüm yalnız metin teslimidir.'));
  for (const file of detail.files) {
    const record = element('article','','studio-record');
    record.append(element('strong',file.name),element('p',file.label + (file.version == null ? '' : ' · v' + file.version)),
      element('p',file.size + ' bayt · SHA-256 ' + file.digest));
    const open = studioButton('Dosyayı incele · ' + file.name,async () => {
      if (view.stale) return;
      const response = await sunucuyaSor(queryPath('/api/telefon-teslim-dosya',{
        job:detail.job,version:detail.version,review:detail.review,asset:file.asset
      }),{headers:{Authorization:'Bearer ' + token,'X-Meczup-Device':'phone'}});
      if (!response.ok) {
        const error = await cevapOku(response, false);
        if (response.status === 401 || response.status === 403) clearPhoneTeamView(true);
        else stalePhoneTeamView(error.error || 'Dosya değişti; yeniden incele.');
        throw new Error(error.error || 'Dosya alınamadı.');
      }
      const received = await response.blob();
      if (received.size !== file.size) throw new Error('Dosya aktarımı tamamlanmadı. Yeniden dene.');
      if (phoneTeamView !== view || view.stale) return;
      const blob = new Blob([received],{type:file.mime});
      const url = URL.createObjectURL(blob);view.urls.push(url);
      preview.replaceChildren(element('strong',file.name + ' · ' + file.label + (file.version == null ? '' : ' · v' + file.version)));
      if (file.mime.startsWith('text/') && blob.size <= 256*1024) preview.append(element('pre',await blob.text()));
      else if (file.mime.startsWith('image/')) preview.append(studioControl('img',{src:url,alt:file.name}));
      else if (file.mime.startsWith('audio/') || file.mime.startsWith('video/')) {
        const media=studioControl(file.mime.startsWith('audio/') ? 'audio' : 'video',{src:url,controls:true,preload:'metadata'});
        media.addEventListener('error',()=>{if(phoneTeamView===view&&!view.stale)preview.append(element('p','Bu cihazın oynatıcısı dosyayı açamadı. İndirip cihazındaki uyumlu oynatıcıyla inceleyebilirsin.'));},{once:true});
        preview.append(media);
      } else preview.append(element('p','Bu dosya türünü indirip cihazdaki uygulamayla açabilirsin.'));
      preview.append(studioButton('İndir · ' + file.name,() => downloadBlob(blob,file.name)));
    });
    view.controls.push(open);record.append(open);panel.append(record);
  }
  panel.append(preview);
  const act = async (action,note='') => {
    if (view.stale) throw new Error('Eski teslim için karar verilemez. Yeniden incele.');
    const data = {job:detail.job,version:detail.version,review:detail.review,action,note,confirmed:true};
    const key = JSON.stringify(data);
    if (!view.requests.has(key)) view.requests.set(key,newRequestId());
    return sendDecision({...data,request_id:view.requests.get(key)});
  };
  const sendDecision = async data => {
    try {
      const result = await api('/api/telefon-teslim-karar',data);
      view.pendingDecision = null;
      if (phoneTeamView === view) await showPhoneTeamList();
      notify('Teslim v' + result.version + (result.action === 'approve' ? ' onaylandı.' : ' için düzeltme istendi.'));
      await refresh();
    } catch (error) {
      if (error.status === 400 || error.status === 409) {
        view.pendingDecision = null;
        view.retryReceipt?.remove();
        stalePhoneTeamView(error.message);
      } else if (error.status === 401 || error.status === 403) {
        clearPhoneTeamView(true);
      } else if (phoneTeamView === view) {
        view.pendingDecision = data;
        stalePhoneTeamView('Karar yanıtı alınamadı. Yeni karar vermeden aynı isteğin sonucunu kontrol et.');
        if (!view.retryReceipt) {
          view.retryReceipt = studioButton('Karar sonucunu kontrol et',() => sendDecision(view.pendingDecision));
          panel.append(view.retryReceipt);
        }
      }
      throw error;
    }
  };
  const approve = studioForm('İncelediğim v' + detail.version + ' teslimini onayla',() => {
    if (!confirmed.checked) throw new Error('Bu sürümü incelediğini onayla.');
    return act('approve');
  });
  approve.form.append(studioField('Bu teslim sürümünü, dosyalarını ve denetim bulgularını inceledim',confirmed),
    element('p','Bu karar ekip teslimi içindir; üretim harcaması veya yayın onayı vermez.'),approve.action);
  approve.action.disabled = !detail.can_approve;
  view.controls.push(approve.action);
  const reason = studioControl('textarea',{required:true,maxLength:3000,rows:3});
  const revise = studioForm('Bu sürüm için düzeltme iste',() => act('revise',reason.value));
  revise.form.append(studioField('Düzeltme gerekçesi',reason),revise.action);view.controls.push(revise.action);
  panel.append(approve.form,revise.form);
}

// S9: ekip teslimleri telefonda Onay listesindeki kartlardan açılır (ayrı sekme yok).
if (isPhone) byId('desk-dialog').addEventListener('close',() => clearPhoneTeamView());
