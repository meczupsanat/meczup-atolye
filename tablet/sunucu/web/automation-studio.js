'use strict';
// GEL-025: Living Automation UI (K1, K4, K5, K6, K9, K10, K11, K13, K14, K17)

const SOCIAL_PROVIDER_LABELS = {
  youtube: 'YouTube',
  instagram: 'Instagram',
  x: 'X (Twitter)',
  tiktok: 'TikTok'
};

function renderAutonomySettingsSection(onReload) {
  const wrap = element('section', '', 'studio-list autonomy-settings-section');
  const host = element('div', '', 'studio-list');
  wrap.append(host);

  const load = async () => {
    const [autoData, phoneRemote, toolsData] = await Promise.all([
      api('/api/otonomi-kurallari'),
      api('/api/telefon-uzak'),
      api('/api/kisisel-araclar')
    ]);
    if (!wrap.isConnected) return;
    const pol = autoData.policy || {};
    host.replaceChildren();

    // --- K4 3-Katmanlı Otonomi & Bütçe Kuralları ---
    const k4Card = element('article', '', 'studio-record');
    k4Card.append(
      element('h3', 'K4 · 3 Katmanlı Otonomi ve Bütçe Kuralları'),
      element('p',
        'Katman 1 (Otomatik): İç sohbet, taslak, altyazı/çeviri taslağı, tablette 2.5D video ve %99 frenli ücretsiz çağrılar. ' +
        'Katman 2 (Limit içi otomatik): Bütçe sınırın içindeki ücretli işlemler otomatik yürür, muhasebeye işlenir; aşım olursa sorulur. ' +
        'Suno üretimi aylık Suno kredin içinde onay beklemez; kredinin %80’inde durup sorar. Flow sahneleri senin görevin (istem hazır gelir). ' +
        'Katman 3 (Her zaman senin onayın): Ana eser yayını, dış e-posta/sponsorluk, krediyi aşan ya da ek ücret çıkaran Suno işi, bütçe aşımı ve kitabın asıl nüshasını değiştirme.',
        'sub'),
      element('p', 'Bu ayki kayıtlı model harcaması: $' + Number(autoData.monthly_spend_usd || 0).toFixed(4))
    );
    // S4: budget meter, 80% warning and owner-only one-time overage for this month.
    const budget = autoData.budget || {};
    if (budget.level && budget.level !== 'off') {
      const meter = element('div', '', 'budget-meter budget-' + budget.level);
      const pct = Math.min(100, Math.round(Number(budget.ratio || 0) * 100));
      const bar = element('div', '', 'budget-meter-fill');
      bar.style.width = pct + '%';
      const track = element('div', '', 'budget-meter-track');
      track.append(bar);
      meter.append(
        element('strong', '$' + Number(budget.spent_usd || 0).toFixed(2) + ' / $' + Number(budget.cap_usd || 0).toFixed(2) + ' · %' + pct),
        track,
        element('p', budget.message || '', 'sub')
      );
      k4Card.append(meter);
      if (budget.level === 'over' || budget.level === 'warn') {
        const extra = studioControl('input', {type: 'number', min: 1, max: 100, step: '1', value: '2'});
        const overage = studioForm('Bu ay için tek seferlik aşım onayı ver', async () => {
          await api('/api/otonomi-kurallari', {action: 'grant_overage', extra_usd: Number(extra.value) || 0});
          notify('Aşım onayı yalnız bu ay için kaydedildi.');
          await load();
        });
        overage.form.append(studioField('Ek tutar (USD · ay sonunda kendiliğinden düşer)', extra), overage.action);
        k4Card.append(overage.form);
      }
    }

    const layer1Auto = studioControl('input', {type: 'checkbox', checked: pol.layer1_auto !== false});
    const monthlyCap = studioControl('input', {
      type: 'number', min: 0, step: '0.5',
      value: String(((pol.layer2_monthly_cap_micros || 0) / 1000000).toFixed(2))
    });
    const workCap = studioControl('input', {
      type: 'number', min: 0, step: '0.5',
      value: String(((pol.layer2_work_cap_micros || 0) / 1000000).toFixed(2))
    });
    const routineComments = studioControl('input', {type: 'checkbox', checked: pol.auto_reply_routine_comments !== false});
    const routinePosts = studioControl('input', {type: 'checkbox', checked: Boolean(pol.auto_publish_routine_posts)});
    const sensitiveOwner = studioControl('input', {type: 'checkbox', checked: pol.require_owner_political_sensitive !== false});
    const singlePublish = studioControl('input', {type: 'checkbox', checked: pol.single_publish_schedule_approval !== false});

    const k4Form = studioForm('Otomasyon kurallarını kaydet', async () => {
      await api('/api/otonomi-kurallari', {
        action: 'policy',
        layer1_auto: layer1Auto.checked,
        layer2_monthly_cap_micros: Math.round(Math.max(0, Number(monthlyCap.value) || 0) * 1000000),
        layer2_work_cap_micros: Math.round(Math.max(0, Number(workCap.value) || 0) * 1000000),
        auto_reply_routine_comments: routineComments.checked,
        auto_publish_routine_posts: routinePosts.checked,
        require_owner_political_sensitive: sensitiveOwner.checked,
        single_publish_schedule_approval: singlePublish.checked
      });
      notify('K4 otonomi ve bütçe kuralları kaydedildi.');
      await load();
    });
    k4Form.form.append(
      studioField('Katman 1: İç işler ve Meczup sohbeti her mesajda önizleme sormadan aksın', layer1Auto),
      studioField('Aylık ücretli model üst sınırı (USD · aşarsa onayın istenir)', monthlyCap),
      studioField('Eser başı ücretli model üst sınırı (USD)', workCap),
      studioField('Rutin hayran yorumlarına Meczup onayıyla yanıt ver', routineComments),
      studioField('Rutin günlük sosyal paylaşımlar Meczup onayıyla ilerlesin', routinePosts),
      studioField('Siyasi / hassas / toplumsal içerikler her zaman benim onayıma gelsin (yasaklanmaz)', sensitiveOwner),
      studioField('Tek Yayın + Takvim Onayı (video + tarih onayı, yükleme ve zamanlamayı birlikte kapsar)', singlePublish),
      k4Form.action
    );
    k4Card.append(k4Form.form);
    host.append(k4Card, renderTrustSection(), renderScorecardSection());

    // --- K14 Ev Dışından Telefon Erişimi (Tailscale / HTTPS) ---
    const remoteCard = element('article', '', 'studio-record');
    remoteCard.append(
      element('h3', 'K14 · Ev Dışından Telefon Erişimi'),
      element('p',
        'Tablet veya bilgisayar evde açıkken dışarıdan telefonla Atölye’yi yönetmek için Tailscale adresini ' +
        '(ör. https://matepad.tailnet.ts.net veya http://100.x.y.z:8766) bir kez kaydet; telefon eşleştirme QR kodu bu adresi otomatik üretir.',
        'sub'),
      element('p', 'Yerel ağ adresi: ' + (phoneRemote.lan || 'Yok') + ' · Kayıtlı uzak adres: ' + (phoneRemote.remote || 'Henüz ayarlanmadı'))
    );
    const remoteInput = studioControl('input', {
      type: 'url',
      value: (phoneRemote.remote || '').replace(/\/telefon$/, ''),
      placeholder: 'https://cihaz.tailnet.ts.net veya http://100.64.x.y:8766',
      maxLength: 280
    });
    const remoteForm = studioForm('Uzak telefon adresini kaydet', async () => {
      const saved = await api('/api/telefon-uzak', {remote_url: remoteInput.value.trim()});
      notify(saved.remote ? 'Uzak telefon adresi kalıcı olarak kaydedildi: ' + saved.remote : 'Uzak telefon adresi temizlendi.');
      await load();
    });
    remoteForm.form.append(studioField('Tailscale / Özel HTTPS adresi', remoteInput), remoteForm.action);
    remoteCard.append(
      remoteForm.form,
      studioButton('Telefon eşleştirme ve QR ekranını aç', () => {
        if (deskDialog.open) deskDialog.close();
        byId('pair-phone')?.click();
      })
    );
    host.append(remoteCard);

    // --- K5 Bilgisayar Köprüsü (Sakin, Ayarlar altında) ---
    const hasFfmpeg = (toolsData.tools || []).some(t => t.id === 'render_video' && t.available);
    const pcCard = element('details', '', 'studio-record');
    pcCard.append(
      element('summary', 'K5 · Cihaz Yeteneği & Bilgisayar Köprüsü (' + (hasFfmpeg ? 'Bilgisayar / FFmpeg hazır' : 'Tablet kipi · FFmpeg gerekmez') + ')'),
      element('p',
        hasFfmpeg
          ? 'Bu cihazda FFmpeg ve masaüstü medya araçları hazır. "Videoyu hazırla" komutu yüksek kaliteli MP4 üretir.'
          : 'MatePad üzerinde FFmpeg veya masaüstü araçları aranmaz; 2.5D Canlı Sahne Stüdyosu doğrudan tablette sesli video üretir. İleride bilgisayar kullandığında aynı kod tabanında FFmpeg otomatik devreye girer.',
        'sub')
    );
    host.append(pcCard);
  };

  load().catch(err => host.replaceChildren(element('p', err.message, 'studio-error')));
  return wrap;
}

async function showAutonomySettings() {
  const panel = studioSection('Otomasyon, Onay ve Uzak Telefon (K4 · K14)');
  panel.append(renderAutonomySettingsSection());
}

function renderMultiSocialSection(reload) {
  const wrap = element('section', '', 'studio-record multi-social-panel');
  wrap.append(
    element('h3', 'Çoklu Hesap, Oda Eşlemesi ve Tek Tıkla Kalıcı Bağlantı (K10 · K17)'),
    element('p',
      'Her platformda birden fazla hesap bağlayabilirsin (ör. Ana Meczup hesabı + oda bazlı hesaplar). ' +
      'Bir kez bağladığın hesaplar sen koparana kadar şifreli kasada kalıcı kalır ve süresi yaklaştığında arka planda yenilenir.',
      'sub')
  );
  const listHost = element('div', '', 'studio-list');
  const oauthHost = element('div', '', 'studio-list');
  wrap.append(listHost, oauthHost);

  const load = async () => {
    const data = await api('/api/sosyal-hesaplar');
    listHost.replaceChildren();
    oauthHost.replaceChildren();
    const items = data.items || [];
    if (!items.length) {
      listHost.append(element('p', 'Henüz çoklu hesap kaydı yok. Aşağıdan tek tıkla OAuth bağlayabilir veya oda hesabı ekleyebilirsin.', 'sub'));
    } else {
      for (const acc of items) {
        const card = element('div', '', 'studio-record');
        const roomLabel = acc.room ? (roomNames[acc.room] || acc.room) : 'Ana Meczup';
        card.append(
          element('strong', (SOCIAL_PROVIDER_LABELS[acc.provider] || acc.provider) + ' · ' + acc.label + (acc.handle ? ' (' + acc.handle + ')' : '')),
          element('p',
            'Kapsam: ' + roomLabel +
            (acc.is_primary ? ' · Ana hesap' : '') +
            (acc.remembered ? ' · Kalıcı (Şifreli Kasa)' : '') +
            (acc.has_refresh ? ' · Otomatik yenileme açık' : ''),
            'sub')
        );
        const roomSel = studioSelect([['', 'Ana Meczup (Genel)'], ...(data.rooms || []).map(r => [r, roomNames[r] || r])]);
        roomSel.value = acc.room || '';
        const row = element('div', '', 'studio-actions-row');
        row.append(
          roomSel,
          studioButton('Oda eşlemesini kaydet', async () => {
            await api('/api/sosyal-hesaplar', {action: 'bind', id: acc.id, room: roomSel.value});
            notify('Hesap oda eşlemesi güncellendi.');
            await load();
          }),
          studioButton('Ana hesap yap', async () => {
            await api('/api/sosyal-hesaplar', {action: 'bind', id: acc.id, is_primary: true});
            notify(acc.label + ' ana hesap yapıldı.');
            await load();
            if (reload) await reload();
          }),
          studioButton('Bağlantıyı kopar', async () => {
            await api('/api/sosyal-hesaplar', {action: 'remove', id: acc.id});
            notify('Hesap bağlantısı kaldırıldı.');
            await load();
            if (reload) await reload();
          })
        );
        card.append(row);
        listHost.append(card);
      }
    }

    // 1-Click OAuth Connect form
    const oauthBox = element('details');
    oauthBox.append(element('summary', '⚡ Tek Tıkla OAuth ile Kalıcı Hesap Bağla (YouTube · Instagram · X · TikTok)'));
    const provSel = studioSelect(Object.entries(SOCIAL_PROVIDER_LABELS));
    const roomSel = studioSelect([['', 'Ana Meczup (Genel)'], ...(data.rooms || []).map(r => [r, roomNames[r] || r])]);
    const cid = studioControl('input', {placeholder: 'Uygulama Client ID', maxLength: 300, required: true});
    const csec = studioControl('input', {type: 'password', placeholder: 'Client Secret (sağlayıcı istiyorsa)', maxLength: 300});
    const oauthOut = element('div', '', 'studio-message');
    const oauthForm = studioForm('Tarayıcıda tek tıkla bağlan', async () => {
      const started = await api('/api/sosyal-hesaplar', {
        action: 'oauth_start',
        provider: provSel.value,
        client_id: cid.value.trim(),
        client_secret: csec.value.trim(),
        room: roomSel.value,
        is_primary: !roomSel.value,
        remember: true
      });
      oauthOut.replaceChildren(
        element('p', 'Geri dönüş adresi hazır (' + (data.oauth_callback_url || 'http://127.0.0.1:8765/oauth/callback') + '). Aşağıdaki bağlantıyı açıp onay verdiğinde hesap otomatik bağlanır:'),
        studioLink((SOCIAL_PROVIDER_LABELS[provSel.value] || provSel.value) + ' izin ekranını aç', started.authorize_url)
      );
      window.open(started.authorize_url, '_blank', 'noopener');
    });
    oauthForm.form.append(
      studioField('Hesap platformu', provSel),
      studioField('Bağlanacak oda (veya Ana Meczup)', roomSel),
      studioField('OAuth İstemci Kimliği (Client ID)', cid),
      studioField('İstemci Sırrı (Client Secret · isteğe bağlı)', csec),
      oauthForm.action,
      oauthOut
    );
    oauthBox.append(oauthForm.form);

    // Quick manual multi-account add (for secondary room accounts)
    const addBox = element('details');
    addBox.append(element('summary', '+ Oda Hesabı / İkincil Hesap Ekle'));
    const mProv = studioSelect(Object.entries(SOCIAL_PROVIDER_LABELS));
    const mRoom = studioSelect([['', 'Ana Meczup'], ...(data.rooms || []).map(r => [r, roomNames[r] || r])]);
    const mId = studioControl('input', {required: true, maxLength: 100, placeholder: 'Kanal veya hesap kimliği'});
    const mLabel = studioControl('input', {required: true, maxLength: 100, placeholder: 'Örn. Meczup Müzik X'});
    const mHandle = studioControl('input', {maxLength: 100, placeholder: '@meczupmuzik'});
    const mToken = studioControl('input', {type: 'password', maxLength: 2000, placeholder: 'Erişim belirteci'});
    const mPrimary = studioControl('input', {type: 'checkbox', checked: false});
    const mForm = studioForm('Hesabı kalıcı olarak ekle', async () => {
      await api('/api/sosyal-hesaplar', {
        action: 'save', provider: mProv.value, account_id: mId.value.trim(),
        label: mLabel.value.trim(), handle: mHandle.value.trim(), room: mRoom.value,
        is_primary: mPrimary.checked, access_token: mToken.value.trim(), remember: true
      });
      mId.value = ''; mLabel.value = ''; mHandle.value = ''; mToken.value = '';
      notify('Hesap şifreli kasaya kalıcı olarak eklendi.');
      await load();
      if (reload) await reload();
    });
    mForm.form.append(
      studioField('İkincil hesap platformu', mProv), studioField('Oda', mRoom),
      studioField('Hesap / Kanal kimliği', mId), studioField('Görünen ad', mLabel),
      studioField('Kullanıcı adı (@)', mHandle), studioField('Erişim belirteci', mToken),
      studioField('Bu platformda ana hesap olsun', mPrimary), mForm.action
    );
    addBox.append(mForm.form);

    const refreshBtn = studioButton('Bağlı hesap belirteçlerini şimdi yenile', async () => {
      const res = await api('/api/sosyal-hesaplar', {action: 'refresh_now'});
      notify('Hesap yenileme tamamlandı (' + (res.refreshed || 0) + ' yenilendi).');
      await load();
    });
    oauthHost.append(oauthBox, addBox, refreshBtn);
  };
  load().catch(err => listHost.replaceChildren(element('p', err.message, 'studio-error')));
  return wrap;
}

function renderLivingAutomationSection(onReload) {
  const details = element('details', '', 'studio-record living-automation-section');
  const summary = element('summary', 'Otomatik Akış · Takvim, Gündem Araştırması ve Canlı Yorumlar');
  const host = element('div', '', 'studio-list');
  details.append(summary, host);

  const load = async () => {
    const [charData, commentData] = await Promise.all([
      api('/api/karakter-akisi'),
      api('/api/yorum-otomasyon')
    ]);
    if (!details.isConnected) return;
    const posts = charData.posts || [];
    const pendingPosts = posts.filter(p => p.state === 'pending_approval');
    const comments = commentData.comments || [];
    const pendingComments = commentData.pending_count || 0;
    const allDays = charData.special_days || charData.upcoming_days || [];
    const agendaFeeds = charData.agenda_feeds || [];
    const roomResearch = charData.room_research || [];
    const radarCfg = charData.radar_settings || {enabled: true, interval_minutes: 20, queries: ''};
    const radarLog = charData.radar_log || [];
    const freeModelInfo = charData.free_research_model || {};
    const pendingPitches = charData.pending_pitches || [];
    const activeRoomsResearch = roomResearch.filter(r => r.enabled).length;
    const totalLessonsLearned = roomResearch.reduce((acc, r) => acc + Number(r.lessons_count || 0), 0);
    const totalPendingBadge = pendingPosts.length + pendingComments + pendingPitches.length;
    summary.textContent =
      'Otomatik Akış · Takvim (' + allDays.length + '), Tasarı Radarı & 10 Oda Araştırması (' + activeRoomsResearch + ' aktif) ve Yorumlar' +
      (totalPendingBadge > 0 ? ' · ' + totalPendingBadge + ' onay bekliyor' : '');

    host.replaceChildren(
      element('p',
        'Normalde her şey otomatik akar: Tasarı Odası aktif radar olarak sürekli tarar, bulduklarını Meczup’a verir, Meczup ilgili odalara iletir ve o odalar anında detaylı araştırmaya çıkar. Süre değiştirmek, oda açıp kapatmak ya da anlık tarama başlatmak için Meczup’a veya doğrudan odaya/ajana tek cümle yazman yeterli; aşağıdaki ayarlar isteğe bağlı kontrol içindir.',
        'sub')
    );

    // 1. Tasarı Active Radar + 10-Room Periodic Open Research (1/3/5h) + Radar İz Defteri
    const agendaCard = element('details', '', 'studio-record');
    agendaCard.open = pendingPitches.length > 0 || activeRoomsResearch > 0;
    agendaCard.append(element('summary', 'Gündem Kaynakları ve Bağımsız Ajan Araştırmaları (' + activeRoomsResearch + '/' + (roomResearch.length || 10) + ' oda açık araştırma · ' + totalLessonsLearned + ' uzmanlık dersi · ' + pendingPitches.length + ' öneri bekliyor)'));
    agendaCard.append(
      element('p', 'Ücretsiz araştırma modeli: ' + (freeModelInfo.label || 'Yerel/Ücretsiz model → Gemini Flash-Lite (%99 frenli)'), 'sub')
    );

    // 1A. Tasarı Active Radar (20 min default -> Meczup -> Multi-room instant deep research)
    const radarBox = element('div', '', 'studio-record');
    const radarHead = element('div', '', 'studio-actions-row');
    radarHead.style.justifyContent = 'space-between';
    radarHead.style.alignItems = 'center';
    const radarChk = studioControl('input', {type: 'checkbox', checked: radarCfg.enabled !== false});
    radarChk.style.width = 'auto';
    const radarMinSel = studioSelect([['15', '15 dk'], ['20', '20 dk'], ['30', '30 dk'], ['60', '60 dk']]);
    radarMinSel.style.width = 'auto';
    radarMinSel.value = String(radarCfg.interval_minutes || 20);
    radarMinSel.setAttribute('aria-label', 'Tasarı radarı sıklığı');
    const saveRadarQuick = async () => {
      await api('/api/karakter-akisi', {
        action: 'radar_save',
        enabled: radarChk.checked,
        interval_minutes: Number(radarMinSel.value) || 20,
        queries: radarQInput.value.trim()
      });
      notify('Tasarı Aktif Radarı güncellendi (' + (radarChk.checked ? radarMinSel.value + ' dk' : 'kapalı') + ').');
      await load();
    };
    radarChk.addEventListener('change', () => studioAction(radarChk, saveRadarQuick));
    radarMinSel.addEventListener('change', () => studioAction(radarMinSel, saveRadarQuick));
    const radarLbl = element('label', '');
    radarLbl.style.display = 'inline-flex';
    radarLbl.style.alignItems = 'center';
    radarLbl.style.gap = '.5rem';
    radarLbl.style.margin = '0';
    radarLbl.style.flex = '1';
    radarLbl.append(
      radarChk,
      element('strong', 'Tasarı Aktif Radarı (Sürekli Tarama → Meczup → İlgili Odalar)'),
      element('span', ' · ' + Number(radarCfg.signals_found || 0) + ' sinyal · ' + Number(radarCfg.routed_count || 0) + ' yönlendirme', 'sub')
    );
    radarHead.append(
      radarLbl,
      radarMinSel,
      studioButton('Tasarı radarını şimdi çalıştır', async () => {
        const res = await api('/api/karakter-akisi', {action: 'radar_scan_now'});
        notify(
          'Tasarı radarı tamamlandı: ' + (res.signals || 0) + ' sinyal, ' +
          (res.routed || 0) + ' konu Meczup üzerinden odalara iletildi, ' +
          ((res.deep_dives || []).length) + ' derin oda araştırması yapıldı.'
        );
        await load();
        if (typeof refreshToday === 'function') refreshToday(true);
      })
    );
    const radarQRow = element('div', '', 'studio-actions-row');
    const radarQInput = studioControl('input', {value: radarCfg.queries || '', maxLength: 260, placeholder: 'Tasarı aktif radarı geniş arama konuları'});
    radarQInput.style.flex = '1';
    radarQRow.append(radarQInput, studioButton('Radar konularını kaydet', saveRadarQuick));
    radarBox.append(
      radarHead,
      element('p', 'Tasarı Odası belirlenen aralıkla geniş tarama yapar; yeni bir gelişme yakalayınca Meczup’a verir, Meczup ilgili bir veya birden fazla odayı anında o konu üzerine detaylı araştırmaya çıkarır.', 'sub'),
      radarQRow
    );
    agendaCard.append(radarBox);

    // 1B. Live Radar İz Defteri (right below Tasarı Radar for 1-glance transparency)
    const logBox = element('details', '', 'studio-record');
    logBox.open = radarLog.length > 0;
    logBox.append(element('summary', 'Radar İz Defteri (Tasarı → Meczup → Odalar · ' + radarLog.length + ' son hareket)'));
    if (!radarLog.length) {
      logBox.append(element('p', 'Henüz kaydedilmiş radar hareketi yok. Tasarı radarı veya odalar tarama yaptıkça hangi bilginin hangi odaya aktarıldığı burada görünür.', 'sub'));
    } else {
      const verdictTr = {routed: 'Meczup yönlendirdi', filtered: 'Meczup eledi', completed: 'Tamamlandı'};
      for (const lg of radarLog.slice(0, 15)) {
        const targetsTxt = (lg.target_rooms || []).map(r => roomNames[r] || r).join(', ');
        const rowP = element('p',
          '[' + (verdictTr[lg.meczup_verdict] || lg.meczup_verdict) + '] ' +
          (roomNames[lg.source_room] || lg.source_room) + ' → ' +
          (targetsTxt || 'Elendi') + ' · ' + lg.headline +
          (lg.findings_count ? ' (' + lg.findings_count + ' bulgu' + (lg.lessons_count ? ', ' + lg.lessons_count + ' ders' : '') + ')' : ''),
          'sub');
        logBox.append(rowP);
      }
    }
    agendaCard.append(logBox);

    // 1C. Multi-room instant scan controls (1, several, or all active rooms)
    const selectedForInstant = new Set();
    const scanBtnRow = element('div', '', 'studio-actions-row');
    scanBtnRow.append(
      studioButton('Seçili odaları şimdi tara', async () => {
        const picked = [...selectedForInstant];
        if (!picked.length) throw new Error('Önce taramaya çıkarmak istediğin en az bir odayı işaretle (veya doğrudan Meczup’a yaz).');
        const res = await api('/api/karakter-akisi', {action: 'room_research_scan_now', rooms: picked});
        notify(
          'Seçili ' + (res.rooms_scanned || 0) + ' oda tarandı: ' +
          (res.events || 0) + ' bulgu, ' + (res.lessons_created || 0) + ' uzmanlık dersi, ' +
          (res.posts_created || 0) + ' yayın paketi.'
        );
        await load();
        if (typeof refreshToday === 'function') refreshToday(true);
      }),
      studioButton('Tüm aktif odaları şimdi tara', async () => {
        const res = await api('/api/karakter-akisi', {action: 'room_research_scan_now'});
        notify(
          'Açık oda araştırması tamamlandı: ' + (res.rooms_scanned || 0) + ' oda, ' +
          (res.events || 0) + ' bulgu, ' + (res.lessons_created || 0) + ' uzmanlık dersi, ' +
          (res.posts_created || 0) + ' yayın paketi, ' + (res.pitches_created || 0) + ' fikir önerisi.'
        );
        await load();
        if (typeof refreshToday === 'function') refreshToday(true);
      })
    );
    agendaCard.append(scanBtnRow);

    for (const rr of roomResearch) {
      const rRow = element('div', '', 'studio-record');
      const headRow = element('div', '', 'studio-actions-row');
      headRow.style.justifyContent = 'space-between';
      headRow.style.alignItems = 'center';
      headRow.style.flexWrap = 'wrap';
      const chk = studioControl('input', {type: 'checkbox', checked: Boolean(rr.enabled)});
      chk.style.width = 'auto';
      const periodSel = studioSelect([['1', '1 saat'], ['3', '3 saat'], ['5', '5 saat']]);
      periodSel.style.width = 'auto';
      periodSel.value = String([1, 3, 5].includes(Number(rr.interval_hours)) ? rr.interval_hours : 3);
      periodSel.setAttribute('aria-label', (roomNames[rr.room] || rr.room) + ' tarama periyodu');
      chk.addEventListener('change', async () => {
        await api('/api/karakter-akisi', {action: 'room_research_save', room: rr.room, enabled: chk.checked, interval_hours: Number(periodSel.value) || 3});
        notify((roomNames[rr.room] || rr.room) + (chk.checked ? ' periyodik taraması açıldı.' : ' periyodik taraması kapatıldı.'));
        await load();
      });
      periodSel.addEventListener('change', async () => {
        await api('/api/karakter-akisi', {action: 'room_research_save', room: rr.room, enabled: chk.checked, interval_hours: Number(periodSel.value) || 3});
        notify((roomNames[rr.room] || rr.room) + ' → ' + periodSel.value + ' saatte bir taramaya ayarlandı.');
        await load();
      });
      const pickChk = studioControl('input', {type: 'checkbox', checked: false});
      pickChk.style.width = 'auto';
      pickChk.setAttribute('aria-label', (roomNames[rr.room] || rr.room) + ' anlık tarama için seç');
      pickChk.addEventListener('change', () => {
        if (pickChk.checked) selectedForInstant.add(rr.room);
        else selectedForInstant.delete(rr.room);
      });
      const pickLbl = element('label', '');
      pickLbl.style.display = 'inline-flex';
      pickLbl.style.alignItems = 'center';
      pickLbl.style.gap = '.3rem';
      pickLbl.style.margin = '0';
      pickLbl.append(pickChk, element('small', 'Seç'));

      const lbl = element('label', '');
      lbl.style.display = 'inline-flex';
      lbl.style.alignItems = 'center';
      lbl.style.gap = '.5rem';
      lbl.style.margin = '0';
      lbl.style.flex = '1';
      lbl.append(
        chk,
        element('strong', (roomNames[rr.room] || rr.room) + ' · ' + rr.agent),
        element('span', ' · ' + Number(rr.findings_count || 0) + ' bulgu · ' + Number(rr.lessons_count || 0) + ' uzmanlık dersi', 'sub')
      );
      headRow.append(
        lbl,
        periodSel,
        pickLbl,
        studioButton('Bu odayı tara', async () => {
          const res = await api('/api/karakter-akisi', {action: 'room_research_scan_now', room: rr.room});
          notify((roomNames[rr.room] || rr.room) + ' tarandı: ' + (res.events || 0) + ' bulgu, ' + (res.lessons_created || 0) + ' uzmanlık dersi.');
          await load();
          if (typeof refreshToday === 'function') refreshToday(true);
        })
      );
      const qRow = element('div', '', 'studio-actions-row');
      const qInput = studioControl('input', {value: rr.queries || '', maxLength: 240, placeholder: 'Açık web araştırma konuları (istediğin gibi düzenle)'});
      qInput.style.flex = '1';
      qRow.append(
        qInput,
        studioButton('Konuları kaydet', async () => {
          await api('/api/karakter-akisi', {
            action: 'room_research_save', room: rr.room,
            queries: qInput.value.trim(), enabled: chk.checked,
            interval_hours: Number(periodSel.value) || 3
          });
          notify((roomNames[rr.room] || rr.room) + ' araştırma konuları kaydedildi.');
          await load();
        })
      );
      rRow.append(headRow, qRow);
      agendaCard.append(rRow);
    }

    const rssBox = element('details', '', 'studio-record');
    rssBox.append(
      element('summary', 'Ek RSS / Atom Kaynakları (isteğe bağlı · ' + agendaFeeds.filter(f => f.enabled).length + '/' + agendaFeeds.length + ' aktif · 0 token)'),
      element('p', 'Açık oda araştırmalarına ek olarak istediğin özel RSS/Atom sitelerini de 0 tokenle bağlayabilirsin.', 'sub'),
      studioButton('RSS kaynaklarını şimdi tara', async () => {
        const res = await api('/api/karakter-akisi', {action: 'agenda_scan_now', include_rooms: false});
        notify('RSS tarandı: ' + (res.events || 0) + ' haber, ' + (res.posts_created || 0) + ' paylaşım taslağı, ' + (res.pitches_created || 0) + ' bağımsız araştırma önerisi.');
        await load();
        if (typeof refreshToday === 'function') refreshToday(true);
      })
    );
    const AGENDA_DOMAIN_LABELS = {
      edebiyat: 'Edebiyat & Şiir',
      muzik: 'Müzik & Beste',
      gorsel_sinema: 'Sinema & Görsel Sanatlar',
      ekonomi_kripto: 'Ekonomi & Piyasa',
      firsat_yarisma: 'Yarışma & Festival',
      yapay_zeka_teknoloji: 'Teknoloji & Yapay Zekâ',
      genel_gundem: 'Genel Kültür'
    };
    for (const f of agendaFeeds) {
      const fRow = element('div', '', 'studio-actions-row');
      fRow.style.justifyContent = 'space-between';
      fRow.style.alignItems = 'center';
      const chk = studioControl('input', {type: 'checkbox', checked: Boolean(f.enabled)});
      chk.style.width = 'auto';
      chk.addEventListener('change', async () => {
        await api('/api/karakter-akisi', {action: 'agenda_feed_save', id: f.id, enabled: chk.checked});
        notify(f.name + (chk.checked ? ' takibe açıldı.' : ' durduruldu.'));
        await load();
      });
      const lbl = element('label', '');
      lbl.style.display = 'inline-flex';
      lbl.style.alignItems = 'center';
      lbl.style.gap = '.5rem';
      lbl.style.margin = '0';
      lbl.style.flex = '1';
      lbl.append(chk, element('span', f.name + ' · ' + (AGENDA_DOMAIN_LABELS[f.domain] || f.domain) + (f.last_error ? ' · Son deneme: ' + f.last_error : '')));
      fRow.append(
        lbl,
        studioButton('Kaldır', async () => {
          await api('/api/karakter-akisi', {action: 'agenda_feed_delete', id: f.id});
          notify('Gündem kaynağı kaldırıldı.');
          await load();
        })
      );
      rssBox.append(fRow);
    }
    const fName = studioControl('input', {placeholder: 'Kaynak adı (ör. Kültür Sanat Bülteni)', maxLength: 100, required: true});
    const fUrl = studioControl('input', {type: 'url', placeholder: 'https://…/feed/', maxLength: 400, required: true});
    const fDom = studioSelect([
      ['edebiyat', 'Edebiyat & Şiir'],
      ['muzik', 'Müzik & Beste'],
      ['gorsel_sinema', 'Sinema & Görsel Sanatlar'],
      ['ekonomi_kripto', 'Ekonomi & Piyasa'],
      ['firsat_yarisma', 'Yarışma, Festival & Çağrı'],
      ['yapay_zeka_teknoloji', 'Teknoloji & Yapay Zekâ'],
      ['genel_gundem', 'Genel Kültür & Gündem']
    ]);
    const fForm = studioForm('Gündem kaynağı ekle', async () => {
      await api('/api/karakter-akisi', {action: 'agenda_feed_save', name: fName.value.trim(), url: fUrl.value.trim(), domain: fDom.value, enabled: true});
      fName.value = ''; fUrl.value = '';
      notify('Yeni gündem kaynağı eklendi.');
      await load();
    });
    fForm.form.append(studioField('Kaynak adı', fName), studioField('RSS / Atom HTTPS adresi', fUrl), studioField('Uzmanlık alanı', fDom), fForm.action);
    rssBox.append(fForm.form);
    agendaCard.append(rssBox);

    for (const pitch of pendingPitches.slice(0, 10)) {
      const pCard = element('article', '', 'studio-record');
      pCard.append(
        element('strong', pitch.title + ' · ' + (roomNames[pitch.room] || pitch.room) + ' / ' + pitch.agent),
        element('p', 'Kaynak ne diyor: ' + pitch.source_says, 'sub'),
        element('p', 'Ajanın bağımsız önerisi: ' + pitch.commentary),
        element('p', 'Onaylanırsa başlayacak çalışma: ' + pitch.option_a, 'sub')
      );
      const pRow = element('div', '', 'studio-actions-row');
      pRow.append(
        studioButton('✅ Onayla ve Odada Başlat', async () => {
          await api('/api/trend-radar-islem', {
            action: 'decide', work: pitch.work, id: pitch.id,
            decision: 'approved', create_job: true, confirmed: true, launch_chain: true
          });
          notify('Öneri onaylandı; ' + (roomNames[pitch.room] || pitch.room) + ' odasında çalışma başlatıldı.');
          await load();
          if (typeof refreshToday === 'function') refreshToday(true);
        }),
        studioButton('⏸ Ertele', async () => {
          await api('/api/trend-radar-islem', {action: 'decide', work: pitch.work, id: pitch.id, decision: 'deferred'});
          await load();
          if (typeof refreshToday === 'function') refreshToday(true);
        }),
        studioButton('✕ Reddet', async () => {
          await api('/api/trend-radar-islem', {action: 'decide', work: pitch.work, id: pitch.id, decision: 'rejected'});
          await load();
          if (typeof refreshToday === 'function') refreshToday(true);
        })
      );
      pCard.append(pRow);
      agendaCard.append(pCard);
    }
    host.append(agendaCard);

    // 2. Special Days, Religious/Official Holidays & Social Calendar
    const daysCard = element('details', '', 'studio-record');
    daysCard.open = true;
    const upcomingIds = new Set((charData.upcoming_days || []).map(d => d.month_day + ':' + d.title));
    daysCard.append(element('summary', 'Özel Günler, Dinî/Resmî Bayramlar ve Anma Takvimi (' + allDays.length + ' gün · ' + ((charData.upcoming_days || []).length) + ' yaklaşan)'));
    for (const d of allDays.slice(0, 30)) {
      const soon = upcomingIds.has(d.month_day + ':' + d.title) ? '🔔 Yaklaşan · ' : '';
      const sensTr = ({sensitive: 'hassas onay', political: 'siyasi / hassas'})[d.sensitivity] || d.sensitivity;
      daysCard.append(element('p', soon + d.month_day + ' · ' + d.title + ' (' + d.category + (d.sensitivity !== 'normal' ? ' · ' + sensTr : '') + ')'));
    }
    const dDate = studioControl('input', {placeholder: 'AA-GG veya YYYY-AA-GG (ör. 04-12)', maxLength: 10, required: true});
    const dTitle = studioControl('input', {placeholder: 'Dinî, resmî, kültürel veya toplumsal gün başlığı', maxLength: 120, required: true});
    const dCat = studioSelect([['dinî gün', 'Dinî Gün / Kandil / Bayram'], ['resmî gün', 'Resmî Gün / Bayram'], ['toplum', 'Toplumsal Gün / Anma'], ['kultur', 'Sanat / Kültür'], ['ozel', 'Kişisel / Eser yıldönümü']]);
    const dForm = studioForm('Takvime özel gün ekle', async () => {
      await api('/api/karakter-akisi', {action: 'special_day', month_day: dDate.value.trim(), title: dTitle.value.trim(), category: dCat.value});
      dDate.value = ''; dTitle.value = '';
      notify('Özel gün takvime eklendi.');
      await load();
    });
    dForm.form.append(studioField('Özel gün tarihi (AA-GG veya YYYY-AA-GG)', dDate), studioField('Özel gün başlığı', dTitle), studioField('Özel gün kategorisi', dCat), dForm.action);
    daysCard.append(dForm.form);
    host.append(daysCard);

    // 3. Specialist Suggestions (3+ recurring domain rule)
    const proposals = (charData.specialist_suggestions || []).filter(s => s.state === 'proposed');
    if (proposals.length) {
      const sugCard = element('article', '', 'studio-record');
      sugCard.append(element('h3', 'Meczup’un Yeni Uzman Ajan Önerileri (3+ Tekrar)'));
      for (const s of proposals) {
        const item = element('div', '', 'studio-record');
        item.append(
          element('strong', s.suggested_agent + ' (' + (roomNames[s.suggested_room] || s.suggested_room) + ')'),
          element('p', '"' + s.domain + '" konusu ' + s.count + ' kez uzman boşluğuna düştü. Son konu: ' + s.last_topic, 'sub')
        );
        const row = element('div', '', 'studio-actions-row');
        row.append(
          studioButton('Uzman önerisini onayla', async () => {
            await api('/api/karakter-akisi', {action: 'specialist_decision', id: s.id, decision: 'approved'});
            notify('Yeni uzman ajan önerisi onaylandı ve aktif edildi.');
            await load();
            if (typeof refreshToday === 'function') refreshToday(true);
          }),
          studioButton('Şimdilik kalsın', async () => {
            await api('/api/karakter-akisi', {action: 'specialist_decision', id: s.id, decision: 'dismissed'});
            await load();
            if (typeof refreshToday === 'function') refreshToday(true);
          })
        );
        item.append(row);
        sugCard.append(item);
      }
      host.append(sugCard);
    }

    // 4. Pending & Recent Automatic Character Posts
    const postsCard = element('details', '', 'studio-record');
    postsCard.open = pendingPosts.length > 0;
    postsCard.append(element('summary', 'Otomatik Paylaşım Taslakları (' + pendingPosts.length + ' onay bekliyor · toplam ' + posts.length + ')'));
    if (!posts.length) {
      postsCard.append(element('p', 'Henüz bekleyen otomatik paylaşım yok. Özel günler yaklaştığında veya gündem kaynaklarından yeni başlıklar geldiğinde taslaklar buraya ve Bugün → Onay bekliyor kutuna düşer.', 'sub'));
    }
    for (const p of posts.slice(0, 15)) {
      const item = element('article', '', 'studio-record');
      const triadNote = p.used_core_triad ? ' · Çekirdek Üçlü (Gündem Editörü + Araştırmacı + Yazar)' : '';
      const sensBadge = p.sensitivity !== 'normal' ? ' · Hassas (' + p.sensitivity + ')' : '';
      const stateTr = ({pending_approval: 'Onay bekliyor', approved: 'Onaylandı', meczup_approved: 'Meczup onaylı', rejected: 'Reddedildi'})[p.state] || p.state;
      item.append(
        element('strong', (SOCIAL_PROVIDER_LABELS[p.platform] || p.platform) + ' · ' + p.title + ' · ' + stateTr),
        element('p', 'Hazırlayan: ' + p.agent + triadNote + sensBadge, 'sub'),
        element('p', p.body)
      );
      if (p.state === 'pending_approval' && p.owner_reason) item.append(element('p', p.owner_reason, 'sub trust-reason'));
      if (p.state === 'meczup_approved') {
        const autoRow = element('p', '', 'sub trust-auto-item');
        autoRow.append(element('span', (p.auto_by_trust ? 'Güvenle gitti' : 'Meczup kuralıyla gitti') + ' · '),
          trustUndoButton('character_post', p.id, load));
        item.append(autoRow);
      }
      if (p.state === 'pending_approval') {
        const sched = studioControl('input', {type: 'datetime-local'});
        if (p.media_asset_id) {
          const isMp4 = p.media_kind === 'mp4';
          const fname = 'meczup-' + String(p.platform || 'kart').toLowerCase() + (isMp4 ? '-reels.mp4' : '-kart.svg');
          item.append(
            element('p', isMp4 ? '🎬 Kurgu 9:16 Reels MP4 otomatik hazırlandı.' : '🎨 Kurgu 9:16 Meczup görsel kartı otomatik hazırlandı (elle paylaşım için indir).', 'sub'),
            studioButton(isMp4 ? 'Reels MP4 indir' : '9:16 Kartı indir', () => downloadWorkAsset(p.media_asset_id, fname))
          );
        }
        const row = element('div', '', 'studio-actions-row');
        row.append(
          studioField('Zamanla (isteğe bağlı)', sched),
          studioButton('✅ Onayla ve Takvime Al', async () => {
            await api('/api/karakter-akisi', {
              action: 'decide', id: p.id, decision: 'approve',
              ...(sched.value ? {scheduled_for: new Date(sched.value).toISOString()} : {})
            });
            notify('Paylaşım onaylandı ve yayın takvimine alındı.');
            await load();
            if (onReload) await onReload();
            if (typeof refreshToday === 'function') refreshToday(true);
          }),
          studioButton('✕ Reddet', async () => {
            await api('/api/karakter-akisi', {action: 'decide', id: p.id, decision: 'reject'});
            await load();
            if (typeof refreshToday === 'function') refreshToday(true);
          })
        );
        item.append(row);
      }
      postsCard.append(item);
    }
    host.append(postsCard);

    // 5. Live Comments Automation
    const commCard = element('details', '', 'studio-record');
    commCard.open = pendingComments > 0;
    commCard.append(element('summary', 'Canlı Yorumlar (' + pendingComments + ' onay bekliyor · ' + (commentData.auto_replied_count || 0) + ' otomatik yanıtlandı)'));
    commCard.append(studioButton('Bağlı hesaplardan yeni yorumları şimdi tara', async () => {
      const res = await api('/api/yorum-otomasyon', {action: 'sync_now', send_live: true});
      notify('Yorum taraması bitti (' + (res.added || 0) + ' yeni yorum incelendi).');
      await load();
      if (typeof refreshToday === 'function') refreshToday(true);
    }));
    if (!comments.length) {
      commCard.append(element('p', 'Sosyal hesapların bağlıyken gelen yorumlar arka planda otomatik taranır; rutin övgüler K4 kuralına göre yanıtlanır, soru ve hassas yorumlar Bugün → Onay bekliyor kutuna düşer.', 'sub'));
    }
    for (const c of comments.slice(0, 15)) {
      const item = element('article', '', 'studio-record');
      item.append(
        element('strong', (SOCIAL_PROVIDER_LABELS[c.platform] || c.platform) + ' · ' + (c.author || 'İzleyici') + ' · ' + c.category + ' · ' + c.state),
        element('p', 'Yorum: ' + c.body),
        element('p', 'Meczup taslağı: ' + c.draft_reply, 'sub')
      );
      if (c.state === 'pending_approval' && c.owner_reason) item.append(element('p', c.owner_reason, 'sub trust-reason'));
      if (c.auto_by_trust && (c.state === 'meczup_approved' || c.state === 'replied')) {
        const autoRow = element('p', '', 'sub trust-auto-item');
        autoRow.append(element('span', (c.approved_by || 'Meczup') + ' · '), trustUndoButton('comment', c.id, load));
        item.append(autoRow);
      }
      if (c.state === 'pending_approval') {
        const editReply = studioControl('input', {value: c.draft_reply || '', maxLength: 600});
        const row = element('div', '', 'studio-actions-row');
        row.append(
          editReply,
          studioButton('Onayla ve Yanıtla', async () => {
            await api('/api/yorum-otomasyon', {action: 'decide', id: c.id, decision: 'approve', reply_text: editReply.value.trim(), send_live: true});
            notify('Yorum yanıtı onaylandı.');
            await load();
            if (typeof refreshToday === 'function') refreshToday(true);
          }),
          studioButton('Kapat', async () => {
            await api('/api/yorum-otomasyon', {action: 'decide', id: c.id, decision: 'dismiss'});
            await load();
            if (typeof refreshToday === 'function') refreshToday(true);
          })
        );
        item.append(row);
      }
      commCard.append(item);
    }
    host.append(commCard);

    // 6. Optional manual topic trigger (tucked inside collapsible details, never primary UI)
    const manualBox = element('details', '', 'studio-record');
    manualBox.append(element('summary', 'İsteğe bağlı: Belirli bir konu için anlık taslak üret'));
    const topic = studioControl('input', {required: true, maxLength: 300, placeholder: 'Örn. Yeni beste ipucu, edebiyat sözü, gündem notu…'});
    const plat = studioSelect([['x', 'X (Twitter)'], ['instagram', 'Instagram'], ['youtube', 'YouTube Topluluk / Shorts'], ['tiktok', 'TikTok']]);
    const fmt = studioSelect([['', 'Otomatik biçim'], ['kisa_fikir', 'Kısa fikir'], ['tartisma', 'Tartışma'], ['anket', 'Anket'], ['uzun_yazi', 'Uzun yazı']]);
    const useAi = studioControl('input', {type: 'checkbox', checked: false});
    const genForm = studioForm('Taslak oluştur', async () => {
      const res = await api('/api/karakter-akisi', {
        action: 'generate', topic: topic.value.trim(), platform: plat.value,
        format: fmt.value, use_ai: useAi.checked
      });
      topic.value = '';
      const post = res.post || {};
      notify('Taslak hazır (' + (post.agent || 'Meczup') + ' · ' + (post.state === 'meczup_approved' ? 'Meczup onayladı' : 'Onayını bekliyor') + ').');
      await load();
      if (typeof refreshToday === 'function') refreshToday(true);
    });
    genForm.form.append(
      studioField('Konu veya gündem', topic),
      studioField('Karakter platformu', plat),
      studioField('Paylaşım biçimi', fmt),
      studioField('Gemini ile zenginleştir (bağlıysa · otomatik kademe)', useAi),
      genForm.action
    );
    manualBox.append(genForm.form);
    host.append(manualBox);
  };

  load().catch(err => host.replaceChildren(element('p', err.message, 'studio-error')));
  return details;
}

async function openTodayCharacterPost(postId) {
  const charData = await api('/api/karakter-akisi');
  const post = (charData.posts || []).find(p => p.id === postId);
  if (!post) throw new Error('Paylaşım taslağı bulunamadı veya zaten işlendi.');
  const panel = studioSection('Otomatik Paylaşım Onayı · ' + (SOCIAL_PROVIDER_LABELS[post.platform] || post.platform));
  const triadNote = post.used_core_triad ? ' · Çekirdek Üçlü (Gündem Editörü + Araştırmacı + Yazar)' : '';
  const sensBadge = post.sensitivity !== 'normal' ? ' · Hassas (' + post.sensitivity + ')' : '';
  const card = element('article', '', 'studio-record');
  card.append(
    element('strong', post.title),
    element('p', 'Hazırlayan: ' + post.agent + triadNote + sensBadge, 'sub')
  );
  if (post.owner_reason) card.append(element('p', post.owner_reason, 'sub trust-reason'));
  if (post.source_evidence && post.source_evidence.includes('https://')) {
    card.append(element('p', 'Kaynak dayanağı: ' + post.source_evidence, 'sub'));
  }
  if (Array.isArray(post.pipeline_trace) && post.pipeline_trace.length) {
    const trail = element('details', '', 'studio-record');
    trail.open = true;
    const summarySteps = post.pipeline_trace.map(st => (st.step || '') + '. ' + (st.room || '')).join(' → ');
    trail.append(element('summary', 'Atölye Akışı: ' + summarySteps));
    for (const st of post.pipeline_trace) {
      trail.append(element('p', (st.step || '') + '. ' + (st.room || '') + ' (' + (st.agent || '') + ') · ' + (st.role || '') + ': ' + (st.note || ''), 'sub'));
    }
    card.append(trail);
  }
  if (post.media_asset_id) {
    const isMp4 = post.media_kind === 'mp4';
    const fname = 'meczup-' + String(post.platform || 'kart').toLowerCase() + (isMp4 ? '-reels.mp4' : '-kart.svg');
    card.append(
      element('p', isMp4
        ? '🎬 Kurgu ajanı 9:16 Reels MP4 videoyu otomatik hazırladı; onaylayınca doğrudan zamanlanabilir.'
        : '🎨 Kurgu ajanı 9:16 Meczup görsel kartını hazırladı (cihazda FFmpeg olmadığı için elle paylaşım olarak planlanır).', 'sub'),
      studioButton(isMp4 ? 'Reels MP4 indir' : '9:16 Meczup Kartını indir', () => downloadWorkAsset(post.media_asset_id, fname))
    );
  }
  const bodyEdit = studioControl('textarea', {rows: 6, maxLength: 3800, value: post.body || ''});
  const sched = studioControl('input', {type: 'datetime-local'});
  if (post.scheduled_for) {
    const dt = new Date(post.scheduled_for);
    if (!Number.isNaN(dt.getTime())) {
      dt.setMinutes(dt.getMinutes() - dt.getTimezoneOffset());
      sched.value = dt.toISOString().slice(0, 16);
    }
  }
  const revNote = studioControl('input', {maxLength: 1000, placeholder: 'Düzeltme notu (isteğe bağlı)'});
  const row = element('div', '', 'studio-actions-row');
  row.append(
    studioButton('✅ Onayla ve Takvime Al', async () => {
      await api('/api/karakter-akisi', {
        action: 'decide', id: post.id, decision: 'approve', body: bodyEdit.value.trim(),
        ...(sched.value ? {scheduled_for: new Date(sched.value).toISOString()} : {})
      });
      notify('Paylaşım onaylandı ve yayın takvimine alındı.');
      await refreshToday(true);
      if (deskDialog.open) deskDialog.close();
    }),
    studioButton('↩ Düzeltme İste', async () => {
      if (!revNote.value.trim()) throw new Error('Nasıl bir düzeltme istediğini yaz.');
      const changed = bodyEdit.value.trim() !== (post.body || '').trim();
      await api('/api/karakter-akisi', {
        action: 'decide', id: post.id, decision: 'revise', note: revNote.value.trim(),
        ...(changed ? {body: bodyEdit.value.trim()} : {})
      });
      notify('Düzeltme uygulandı.');
      await openTodayCharacterPost(post.id);
    }),
    studioButton('✕ Reddet', async () => {
      await api('/api/karakter-akisi', {action: 'decide', id: post.id, decision: 'reject', note: revNote.value.trim()});
      notify('Taslak reddedildi.');
      await refreshToday(true);
      if (deskDialog.open) deskDialog.close();
    })
  );
  card.append(
    studioField('Paylaşım metni (onay öncesi düzenleyebilirsin)', bodyEdit),
    studioField('Yayın zamanı (isteğe bağlı)', sched),
    studioField('Düzeltme / ret notu', revNote),
    row
  );
  panel.append(card);
}

async function openTodayResearchPitch(pitchId) {
  const radarData = await api('/api/trend-radar');
  const pitch = (radarData.pitches || []).find(p => p.id === pitchId);
  if (!pitch) throw new Error('Bağımsız araştırma önerisi bulunamadı veya zaten karara bağlandı.');
  const panel = studioSection('Bağımsız Araştırma ve Çalışma Önerisi');
  const card = element('article', '', 'studio-record');
  card.append(
    element('strong', pitch.title),
    element('p', 'Öneren uzman: ' + (roomNames[pitch.room] || pitch.room) + ' · ' + pitch.agent + (pitch.work_title ? ' · Eser: ' + pitch.work_title : ''), 'sub'),
    element('p', 'Kaynak ne diyor: ' + pitch.source_says),
    element('p', 'Uzman yorumu ve çalışma fikri: ' + pitch.commentary),
    element('p', 'Seçenek A (Onaylanırsa başlayacak çalışma): ' + pitch.option_a, 'sub'),
    element('p', 'Seçenek B: ' + pitch.option_b, 'sub')
  );
  for (const u of pitch.source_urls || []) {
    if (String(u).startsWith('https://')) card.append(studioLink('Kaynağı aç: ' + u, u));
  }
  const noteInput = studioControl('input', {maxLength: 500, placeholder: 'Not veya yönlendirme (isteğe bağlı)'});
  const row = element('div', '', 'studio-actions-row');
  row.append(
    studioButton('✅ Onayla ve Odada Başlat', async () => {
      await api('/api/trend-radar-islem', {
        action: 'decide', work: pitch.work, id: pitch.id, decision: 'approved',
        note: noteInput.value.trim(), create_job: true, confirmed: true, launch_chain: true
      });
      notify('Bağımsız çalışma onaylandı; ' + (roomNames[pitch.room] || pitch.room) + ' odası çalışmaya başladı.');
      await refreshToday(true);
      if (deskDialog.open) deskDialog.close();
    }),
    studioButton('⏸ Ertele', async () => {
      await api('/api/trend-radar-islem', {
        action: 'decide', work: pitch.work, id: pitch.id, decision: 'deferred', note: noteInput.value.trim()
      });
      notify('Öneri ertelendi.');
      await refreshToday(true);
      if (deskDialog.open) deskDialog.close();
    }),
    studioButton('✕ Reddet', async () => {
      await api('/api/trend-radar-islem', {
        action: 'decide', work: pitch.work, id: pitch.id, decision: 'rejected', note: noteInput.value.trim()
      });
      notify('Öneri kapatıldı.');
      await refreshToday(true);
      if (deskDialog.open) deskDialog.close();
    })
  );
  card.append(studioField('Karar notu', noteInput), row);
  panel.append(card);
}

async function openTodaySkillGrowth(candId) {
  const radarData = await api('/api/trend-radar');
  const cand = (radarData.skill_growth || []).find(c => c.id === candId);
  if (!cand) throw new Error('Beceri gelişim önerisi bulunamadı veya zaten işlendi.');
  const panel = studioSection('Ajan Beceri Gelişim Önerisi');
  const card = element('article', '', 'studio-record');
  card.append(
    element('strong', cand.skill_name + ' (' + (roomNames[cand.room] || cand.room) + ' · ' + cand.agent + ')'),
    element('p', cand.description),
    element('p', 'Gerekçe: ' + cand.rationale, 'sub'),
    element('pre', cand.proposed_instructions, 'studio-preview')
  );
  const row = element('div', '', 'studio-actions-row');
  row.append(
    studioButton('✅ Beceri Önerisini Onayla', async () => {
      await api('/api/ogrenme-gelisim', {
        action: 'decide', work: cand.work, id: cand.id, decision: 'approved', confirmed: true
      });
      notify('Ajan beceri gelişimi onaylandı.');
      await refreshToday(true);
      if (deskDialog.open) deskDialog.close();
    }),
    studioButton('✕ Reddet', async () => {
      await api('/api/ogrenme-gelisim', {
        action: 'decide', work: cand.work, id: cand.id, decision: 'rejected'
      });
      await refreshToday(true);
      if (deskDialog.open) deskDialog.close();
    })
  );
  card.append(row);
  panel.append(card);
}

async function openTodayComment(commentId) {
  const commentData = await api('/api/yorum-otomasyon');
  const c = (commentData.comments || []).find(item => item.id === commentId);
  if (!c) throw new Error('Yorum kaydı bulunamadı veya zaten yanıtlandı.');
  const panel = studioSection('Yorum Yanıtı Onayı · ' + (SOCIAL_PROVIDER_LABELS[c.platform] || c.platform));
  const card = element('article', '', 'studio-record');
  card.append(
    element('strong', (c.author || 'İzleyici') + ' · ' + c.category + (c.sensitivity !== 'normal' ? ' · ' + c.sensitivity : '')),
    element('p', 'Yorum: ' + c.body)
  );
  if (c.owner_reason) card.append(element('p', c.owner_reason, 'sub trust-reason'));
  const replyEdit = studioControl('textarea', {rows: 3, maxLength: 1000, value: c.draft_reply || ''});
  const row = element('div', '', 'studio-actions-row');
  row.append(
    studioButton('✅ Onayla ve Yanıtla', async () => {
      await api('/api/yorum-otomasyon', {action: 'decide', id: c.id, decision: 'approve', reply_text: replyEdit.value.trim(), send_live: true});
      notify('Yorum yanıtı onaylandı.');
      await refreshToday(true);
      if (deskDialog.open) deskDialog.close();
    }),
    studioButton('Kapat', async () => {
      await api('/api/yorum-otomasyon', {action: 'decide', id: c.id, decision: 'dismiss'});
      await refreshToday(true);
      if (deskDialog.open) deskDialog.close();
    })
  );
  card.append(studioField('Meczup yanıt taslağı', replyEdit), row);
  panel.append(card);
}

async function openTodaySpecialistSuggestion(sugId) {
  const charData = await api('/api/karakter-akisi');
  const s = (charData.specialist_suggestions || []).find(item => item.id === sugId);
  if (!s) throw new Error('Uzman önerisi bulunamadı.');
  const panel = studioSection('Yeni Uzman Ajan Önerisi');
  const card = element('article', '', 'studio-record');
  card.append(
    element('strong', s.suggested_agent + ' (' + (roomNames[s.suggested_room] || s.suggested_room) + ')'),
    element('p', '"' + s.domain + '" alanı ' + s.count + ' kez uzman boşluğuna düştü. Son konu: ' + s.last_topic)
  );
  const row = element('div', '', 'studio-actions-row');
  row.append(
    studioButton('✅ Uzman önerisini onayla', async () => {
      await api('/api/karakter-akisi', {action: 'specialist_decision', id: s.id, decision: 'approved'});
      notify('Yeni uzman ajan önerisi onaylandı ve aktif edildi.');
      await refreshToday(true);
      if (deskDialog.open) deskDialog.close();
    }),
    studioButton('Şimdilik kalsın', async () => {
      await api('/api/karakter-akisi', {action: 'specialist_decision', id: s.id, decision: 'dismissed'});
      await refreshToday(true);
      if (deskDialog.open) deskDialog.close();
    })
  );
  card.append(row);
  panel.append(card);
}

async function showLivingCharacterPanel() {
  const panel = studioSection('Otomatik Akış, Takvim, Gündem ve Yorumlar');
  const sec = renderLivingAutomationSection();
  sec.open = true;
  panel.append(sec);
}

function renderWorkAutomationCards(work, refresh) {
  const host = element('section', '', 'studio-list work-automation-cards');
  host.dataset.workTab = 'studio';

  // Card 1: Kitap metni · yapay zekâ erişimi (ücretli kanal) + yayın koruması (dize sınırı)
  const permCard = element('details', '', 'studio-record');
  permCard.append(element('summary', 'Kitap metni · Yapay zekâ erişimi ve yayın koruması'));
  const permBody = element('div');
  permCard.append(permBody);

  // Card 2: K11 Global Language & Dubbing Studio
  const dubCard = element('details', '', 'studio-record');
  dubCard.append(element('summary', 'K11 · Global Dil Stratejisi ve Sesli Dublaj Stüdyosu'));
  const dubBody = element('div');
  dubCard.append(dubBody);

  host.append(permCard, dubCard);

  Promise.all([
    api(queryPath('/api/otonomi-kurallari', {work: work.id})),
    api(queryPath('/api/dublaj', {work: work.id}))
  ]).then(([autoRes, dubRes]) => {
    if (!host.isConnected) return;
    const wp = autoRes.work_permission || {};
    const allowFull = studioControl('input', {type: 'checkbox', checked: Boolean(wp.allow_full_text_ai)});
    const shield = studioControl('input', {type: 'checkbox', checked: wp.sealed_book_shield !== false});
    const maxLines = studioControl('input', {type: 'number', min: 2, max: 40, value: String(wp.max_public_excerpt_lines || 8)});
    const permForm = studioForm('Eser ayarını elle kaydet', async () => {
      await api('/api/otonomi-kurallari', {
        action: 'work_permission', work: work.id,
        allow_full_text_ai: allowFull.checked,
        sealed_book_shield: shield.checked,
        max_public_excerpt_lines: Number(maxLines.value) || 8
      });
      notify('Eser ayarı elle kaydedildi; otomatik kural bu eserde artık uygulanmaz.');
      if (refresh) refresh();
    });
    const status = element('p', '', 'sub');
    const source = wp.source === 'manual' ? 'Elle ayarlandı' : 'Otomatik';
    status.textContent = source + ' · ' + (wp.scope_label || '') +
      (wp.paid_channel_only ? ' · Tam metin yalnız ücretli kanaldan ya da yerel modelden gider' +
        (autoRes.book_channel_ready ? '.' : ' — şu an ücretli anahtar ya da yerel model yok, metin gönderilmiyor.') : '.');
    permForm.form.append(
      element('p', 'Kitabın son hali (asıl nüsha) hiç değişmez. Yapay zekâ tam metni görür; kitap metni taşıyan eserlerde metin ücretsiz katmana gitmez. Kitap yayınlanana kadar kamuya açık metinde yalnız kısa kesit çıkar.', 'sub'),
      status,
      studioField('Tam metin yapay zekâya gönderilebilir', allowFull),
      studioField('Yayın koruması: kamuya açık metinde dize sınırı', shield),
      studioField('Kamuya açık metinde en fazla dize', maxLines),
      permForm.action
    );
    const undo = element('div', '', 'studio-actions');
    if (wp.source === 'auto' && wp.scope !== 'none') {
      undo.append(studioButton('Eski kalkana dön (tam metin kapalı)', async () => {
        await api('/api/otonomi-kurallari', {action: 'text_policy_revert', work: work.id});
        notify('Bu eserde tam metin yeniden kapalı; elle ayar olarak saklandı.');
        if (refresh) refresh();
      }));
    }
    if (wp.source === 'manual') {
      undo.append(studioButton('Otomatik kurala dön', async () => {
        await api('/api/otonomi-kurallari', {action: 'text_policy_auto', work: work.id});
        notify('Eser otomatik kitap kuralına döndü.');
        if (refresh) refresh();
      }));
    }
    permBody.replaceChildren(permForm.form, undo);

    const rec = dubRes.recommended || {};
    const stratLabel = rec.strategy === 'dub_and_subtitle'
      ? 'Önerilen strateji: Global Sesli Dublaj + Çok Dilli Altyazı (İz ve Gölge / sohbet-inceleme)'
      : 'Önerilen strateji: Saf Türkçe Özgün Ses & Tipografi + Çok Dilli Altyazı (Şiir / Şarkı — otomatik mekanik dublaj kapalı)';
    dubBody.replaceChildren(
      element('strong', stratLabel),
      element('p', rec.reason || '', 'sub')
    );
    const langSel = studioSelect([['en', 'İngilizce (en)'], ['es', 'İspanyolca (es)'], ['de', 'Almanca (de)'], ['fr', 'Fransızca (fr)'], ['ar', 'Arapça (ar)']]);
    const voiceSel = studioSelect([['Orus', 'Orus (Sakin / Derin)'], ['Kore', 'Kore (Dengeli)'], ['Puck', 'Puck (Canlı)'], ['Fenrir', 'Fenrir (Tok)']]);
    const dubText = studioControl('textarea', {rows: 3, maxLength: 4000, placeholder: 'Dublajı üretilecek çevrilmiş konuşma metnini gir…', required: true});
    const dubForm = studioForm('Global dublaj ses kaydı üret (WAV)', async () => {
      const res = await api('/api/dublaj', {
        work: work.id, language: langSel.value, voice_name: voiceSel.value,
        text: dubText.value.trim(), strategy: rec.strategy || 'dub_and_subtitle'
      });
      dubText.value = '';
      notify('Dublaj kaydı üretildi ve eser dosyalarına eklendi.');
      if (refresh) await refresh();
    });
    dubForm.form.append(
      studioField('Hedef dil', langSel),
      studioField('Ses karakteri', voiceSel),
      studioField('Dublaj metni', dubText),
      dubForm.action
    );
    dubBody.append(dubForm.form);
    for (const d of dubRes.dubs || []) {
      const row = element('div', '', 'studio-actions-row');
      row.append(element('small', d.language.toUpperCase() + ' · ' + d.voice_name + ' · ' + d.state + (d.duration_ms ? ' · ' + (d.duration_ms / 1000).toFixed(1) + ' sn' : '')));
      if (d.asset_id) row.append(studioButton('WAV indir', () => downloadWorkAsset(d.asset_id, 'dublaj-' + d.language + '.wav')));
      dubBody.append(row);
    }
  }).catch(() => {});

  return host;
}

let phoneSummaryBusy = false;
let phoneSummaryPending = false;
async function refreshUnifiedPhoneView() {
  if (!isPhone || !connected) return;
  if (phoneSummaryBusy) { phoneSummaryPending = true; return; }
  const host = byId('phone-unified-host');
  if (!host) return;
  phoneSummaryBusy = true;
  phoneSummaryPending = false;
  try {
    const data = await api('/api/telefon-ozet');
    const st = data.status || {};
    const pendingBadge = byId('phone-count');
    if (pendingBadge) pendingBadge.textContent = String(st.pending_total || 0);
    const todaySum = byId('phone-today-summary');
    if (todaySum) {
      todaySum.textContent =
        (st.gemini ? 'Gemini Pro hazır' : 'Yerel kip') +
        ' · ' + (st.connected_accounts || 0) + ' bağlı hesap' +
        ' · ' + (st.active_chains || 0) + ' çalışan zincir' +
        ' · ' + (st.pending_total || 0) + ' bekleyen onay';
    }
    host.replaceChildren();

    if (phoneTab === 'instruction') {
      const quickCard = element('article', '', 'studio-record');
      quickCard.append(element('h3', 'Hızlı Talimat (Meczup veya Doğrudan Oda)'));
      const workSel = studioSelect([['', 'Meczup seçsin (adı geçen / son konuşulan / odak)'], ...(data.works || []).map(w => [w.id, w.title])]);
      const routeSel = studioSelect([['meczup', 'Meczup yönetsin (Pro · odalar 0 token otomatik)'], ['room', 'Doğrudan tek odaya ver']]);
      const roomSel = studioSelect((data.rooms || []).map(r => [r, roomNames[r] || r]));
      const modelSel = studioSelect([
        ['auto', 'Otomatik (0 token · işe göre en verimli model)'],
        ['pro', 'Gemini Pro · En güçlü'],
        ['flash', 'Gemini Flash · Dengeli'],
        ['lite', 'Gemini Flash-Lite · En düşük token']
      ]);
      const roomWrap = studioField('Hedef oda', roomSel);
      const modelWrap = studioField('Oda modeli', modelSel);
      roomWrap.hidden = true;
      modelWrap.hidden = true;
      routeSel.addEventListener('change', () => {
        const direct = routeSel.value === 'room';
        roomWrap.hidden = !direct;
        modelWrap.hidden = !direct;
      });
      const goalInput = studioControl('textarea', {rows: 3, maxLength: 4000, required: true, placeholder: 'Dışarıdan talimatını yaz; Atölye hemen çalışmaya başlar…'});
      const sendPhone = async (extra = {}) => {
        let res;
        try {
          res = await api('/api/telefon-talimat', {
            work: workSel.value, route: routeSel.value,
            target_room: routeSel.value === 'room' ? roomSel.value : '',
            model_choice: routeSel.value === 'room' ? modelSel.value : 'auto',
            goal: goalInput.value.trim(), focus: window.activeFocusWork || '', ...extra
          });
        } catch (error) {
          if (!error.data?.work_choice) throw error;
          // S25-a: eser belirsiz — tek satır soru; sessizce son esere bağlanmaz.
          qForm.form.querySelector('.work-choice')?.remove();
          qForm.form.append(workChoiceLine(error.data.work_choice, sendPhone));
          return;
        }
        qForm.form.querySelector('.work-choice')?.remove();
        goalInput.value = '';
        notify('Talimat Atölye’ye iletildi (' + (res.supervisor || 'Meczup') + ').');
        setPhoneTab('status');
      };
      const qForm = studioForm('🚀 Talimatı Atölye’ye Gönder', () => sendPhone());
      qForm.form.append(studioField('Eser', workSel), studioField('Yönlendirme', routeSel), roomWrap, modelWrap, studioField('Talimat', goalInput), qForm.action);
      quickCard.append(qForm.form);
      host.append(quickCard);
      return;
    }

    if (phoneTab === 'status') {
      const chains = data.active_chains || [];
      const card = element('article', '', 'studio-record');
      card.append(element('h3', 'Çalışan Atölye Zincirleri (' + chains.length + ')'));
      if (!chains.length) card.append(element('p', 'Şu an aktif çalışan zincir yok.', 'sub'));
      for (const ch of chains) {
        card.append(element('p', ch.title + ' · Denetleyen: ' + ch.supervisor + ' · ' + ch.state));
      }
      host.append(card);
      return;
    }

    // phoneTab === 'approvals': Unified Approvals Inbox (K1 + K4 + K9 + K14)
    const totalPending =
      (data.hierarchy_approvals || []).length +
      (data.research_pitches || []).length +
      (data.character_posts || []).length +
      (data.comments || []).length +
      (data.specialist_suggestions || []).length +
      (data.skill_growth_candidates || []).length +
      (data.trust_suggestions || []).length;
    if (!totalPending) {
      host.append(element('p', 'Birleşik onay kutusunda bekleyen paket, araştırma önerisi, paylaşım veya hassas yorum yok.', 'sub'));
    }

    for (const ch of data.hierarchy_approvals || []) {
      const card = element('article', '', 'studio-record');
      const isDirect = ch.meczup_cc && ch.supervisor !== 'Meczup';
      card.append(
        element('strong', (isDirect ? 'Doğrudan Oda Teslimi · ' : 'Meczup Onay Paketi · ') + ch.title),
        element('p', 'Denetleyen: ' + ch.supervisor + (ch.meczup_cc ? ' (Meczup bilgide)' : ''), 'sub')
      );
      if (ch.owner_package?.meczup_note) card.append(element('p', ch.owner_package.meczup_note));
      const pubAt = studioControl('input', {type: 'datetime-local'});
      const revNote = studioControl('input', {placeholder: 'Düzeltme notu (isteğe bağlı)', maxLength: 1000});
      const row = element('div', '', 'studio-actions-row');
      row.append(
        studioButton('✅ Onayla', async () => {
          await api('/api/telefon-karar', {
            kind: 'hierarchy', work: ch.work, chain: ch.id, decision: 'approve', confirmed: true,
            ...(pubAt.value ? {publish_at: new Date(pubAt.value).toISOString(), schedule_publications: true} : {})
          });
          notify('Onay paketi kabul edildi.');
          await refreshUnifiedPhoneView();
        }),
        studioButton('↩ Düzeltme iste', async () => {
          if (!revNote.value.trim()) throw new Error('Düzeltme notunu yaz.');
          await api('/api/telefon-karar', {
            kind: 'hierarchy', work: ch.work, chain: ch.id, decision: 'revise',
            feedback: revNote.value.trim(), request_id: newRequestId()
          });
          notify('Düzeltme ilgili odaya iletildi.');
          await refreshUnifiedPhoneView();
        })
      );
      card.append(studioField('Tek onayla yayın zamanla (isteğe bağlı)', pubAt), revNote, row);
      host.append(card);
    }

    for (const pitch of data.research_pitches || []) {
      const card = element('article', '', 'studio-record');
      card.append(
        element('strong', 'Bağımsız Araştırma Önerisi · ' + pitch.title),
        element('p', (roomNames[pitch.room] || pitch.room) + ' / ' + pitch.agent + ' — ' + pitch.commentary),
        element('p', 'Kaynak: ' + pitch.source_says, 'sub')
      );
      const row = element('div', '', 'studio-actions-row');
      row.append(
        studioButton('✅ Onayla ve Başlat', async () => {
          await api('/api/telefon-karar', {kind: 'research_pitch', id: pitch.id, decision: 'approved', launch_chain: true});
          notify('Araştırma önerisi onaylandı; ilgili oda çalışmaya başladı.');
          await refreshUnifiedPhoneView();
        }),
        studioButton('⏸ Ertele', async () => {
          await api('/api/telefon-karar', {kind: 'research_pitch', id: pitch.id, decision: 'deferred'});
          await refreshUnifiedPhoneView();
        }),
        studioButton('✕ Reddet', async () => {
          await api('/api/telefon-karar', {kind: 'research_pitch', id: pitch.id, decision: 'rejected'});
          await refreshUnifiedPhoneView();
        })
      );
      card.append(row);
      host.append(card);
    }

    for (const post of data.character_posts || []) {
      const card = element('article', '', 'studio-record');
      const traceLine = Array.isArray(post.pipeline_trace) && post.pipeline_trace.length
        ? 'Atölye Akışı: ' + post.pipeline_trace.map(st => st.room).join(' → ')
        : '';
      card.append(
        element('strong', 'Karakter Paylaşımı · ' + (SOCIAL_PROVIDER_LABELS[post.platform] || post.platform) + ' · ' + post.title),
        ...(traceLine ? [element('p', traceLine, 'sub')] : []),
        element('p', post.body)
      );
      const row = element('div', '', 'studio-actions-row');
      row.append(
        studioButton('✅ Onayla', async () => {
          await api('/api/telefon-karar', {kind: 'character_post', id: post.id, decision: 'approve'});
          notify('Paylaşım onaylandı.');
          await refreshUnifiedPhoneView();
        }),
        studioButton('✕ Reddet', async () => {
          await api('/api/telefon-karar', {kind: 'character_post', id: post.id, decision: 'reject'});
          await refreshUnifiedPhoneView();
        })
      );
      card.append(row);
      host.append(card);
    }

    for (const c of data.comments || []) {
      const card = element('article', '', 'studio-record');
      card.append(
        element('strong', 'Hassas / Soru Yorumu · ' + (SOCIAL_PROVIDER_LABELS[c.platform] || c.platform) + ' · ' + (c.author || 'İzleyici')),
        element('p', c.body),
        element('p', 'Önerilen yanıt: ' + c.draft_reply, 'sub')
      );
      const replyEdit = studioControl('input', {value: c.draft_reply || '', maxLength: 600});
      const row = element('div', '', 'studio-actions-row');
      row.append(
        studioButton('✅ Yanıtla', async () => {
          await api('/api/telefon-karar', {kind: 'comment', id: c.id, decision: 'approve', reply_text: replyEdit.value.trim(), send_live: true});
          notify('Yorum yanıtı onaylandı.');
          await refreshUnifiedPhoneView();
        }),
        studioButton('Kapat', async () => {
          await api('/api/telefon-karar', {kind: 'comment', id: c.id, decision: 'dismiss'});
          await refreshUnifiedPhoneView();
        })
      );
      card.append(replyEdit, row);
      host.append(card);
    }

    for (const s of data.specialist_suggestions || []) {
      const card = element('article', '', 'studio-record');
      card.append(
        element('strong', 'Yeni Uzman Önerisi · ' + s.suggested_agent),
        element('p', '"' + s.domain + '" alanı ' + s.count + ' kez uzman boşluğuna düştü.')
      );
      const row = element('div', '', 'studio-actions-row');
      row.append(
        studioButton('Onayla', async () => {
          await api('/api/telefon-karar', {kind: 'specialist_suggestion', id: s.id, decision: 'approved'});
          notify('Uzman önerisi onaylandı ve aktif edildi.');
          await refreshUnifiedPhoneView();
        }),
        studioButton('Kapat', async () => {
          await api('/api/telefon-karar', {kind: 'specialist_suggestion', id: s.id, decision: 'dismissed'});
          await refreshUnifiedPhoneView();
        })
      );
      card.append(row);
      host.append(card);
    }

    for (const cand of data.skill_growth_candidates || []) {
      const card = element('article', '', 'studio-record');
      card.append(
        element('strong', 'Beceri Gelişimi · ' + cand.skill_name),
        element('p', cand.agent + ': ' + cand.description)
      );
      const row = element('div', '', 'studio-actions-row');
      row.append(
        studioButton('✅ Onayla', async () => {
          await api('/api/telefon-karar', {kind: 'skill_growth', id: cand.id, decision: 'approved'});
          notify('Ajan beceri önerisi onaylandı.');
          await refreshUnifiedPhoneView();
        }),
        studioButton('✕ Reddet', async () => {
          await api('/api/telefon-karar', {kind: 'skill_growth', id: cand.id, decision: 'rejected'});
          await refreshUnifiedPhoneView();
        })
      );
      card.append(row);
      host.append(card);
    }

    for (const t of data.trust_suggestions || []) {
      const card = element('article', '', 'studio-record trust-suggestion');
      card.append(
        element('strong', 'Güven önerisi · ' + t.label),
        element('p', t.clean_streak + ' taslağı düzeltmeden onayladın. Güvenirsen Meczup bu türü onaylar; tek dokunuşla geri alınır.', 'sub')
      );
      const row = element('div', '', 'studio-actions-row');
      row.append(
        studioButton('Güven ver', async () => {
          await api('/api/telefon-karar', {kind: 'trust_suggestion', id: t.unit, decision: 'grant'});
          notify(t.label + ' artık Meczup onayıyla ilerler.');
          await refreshUnifiedPhoneView();
        }),
        studioButton('Şimdilik değil', async () => {
          await api('/api/telefon-karar', {kind: 'trust_suggestion', id: t.unit, decision: 'decline'});
          await refreshUnifiedPhoneView();
        })
      );
      card.append(row);
      host.append(card);
    }
  } catch (_err) {
    // Polling errors handled quietly when offline/reconnecting
  } finally {
    phoneSummaryBusy = false;
    if (phoneSummaryPending) {
      phoneSummaryPending = false;
      refreshUnifiedPhoneView();
    }
  }
}

// K7: No extra top-level dock or settings buttons — autonomy lives inside Yönetim ve bütçe,
// calendar/agenda/comments live inside Yayın takvimi, and pending automatic approvals land directly in Bugün -> Onay bekliyor.

// S1 + S2: güven birimleri (tür × platform), her zaman onay listesi, kalıp yorumlar,
// güvenle giden işlerin tek dokunuşla geri alınması.
const TRUST_STATE_LABELS = {trusted: 'Güveniyorsun', suggested: 'Öneri bekliyor', ask: 'Onay sende'};

function trustUndoButton(kind, id, reload) {
  const path = kind === 'comment' ? '/api/yorum-otomasyon' : '/api/karakter-akisi';
  return studioButton('Geri al', async () => {
    const res = await api(path, {action: 'decide', id, decision: 'undo'});
    notify((res.undo && res.undo.message) || 'Geri alındı.');
    if (reload) await reload();
    if (typeof refreshToday === 'function') refreshToday(true);
  });
}

function renderTrustSection(onChange) {
  const wrap = element('details', '', 'studio-record trust-section');
  const summary = element('summary', 'S1 · Güven ve her zaman onay');
  const host = element('div', '', 'studio-list');
  wrap.append(summary, host);
  const load = async () => {
    const data = await api('/api/guven');
    if (!wrap.isConnected) return;
    const trusted = data.units.filter(u => u.state === 'trusted');
    summary.textContent = 'S1 · Güven ve her zaman onay · ' + trusted.length + ' güvenilen tür' +
      (data.suggestions.length ? ' · ' + data.suggestions.length + ' öneri bekliyor' : '');
    wrap.open = wrap.open || data.suggestions.length > 0;
    host.replaceChildren(element('p',
      'Bir türü (ör. “X · Özel gün”) art arda ' + data.threshold + ' kez düzeltmeden onaylarsan Atölye sana güvenmek isteyip ' +
      'istemediğini sorar. Güvendiğin türde Meczup onaylar ve takvime alır; her iş tek dokunuşla geri alınır. ' +
      'Geri aldığın ya da izleyicinin olumsuz tepki verdiği türde onay kendiliğinden sana döner.', 'sub'));

    const list = element('ul', '', 'trust-units');
    for (const u of data.units) {
      const row = element('li', '', 'trust-unit trust-' + u.state);
      row.dataset.unit = u.unit;
      const meta = u.state === 'trusted'
        ? (u.origin || 'Sen') + ' · ' + u.auto_total + ' otomatik iş'
        : u.clean_streak + '/' + data.threshold + ' düzeltmesiz onay' + (u.revoke_reason ? ' · ' + u.revoke_reason : '');
      row.append(element('strong', u.label), element('span', ' · ' + TRUST_STATE_LABELS[u.state] + ' · ' + meta, 'sub'));
      const actions = element('div', '', 'studio-actions');
      if (u.state === 'suggested') {
        actions.append(
          studioButton('Güven ver', async () => { await api('/api/guven', {action: 'grant', unit: u.unit}); await load(); onChange?.(); }),
          studioButton('Tüm platformlar', async () => { await api('/api/guven', {action: 'grant', unit: u.unit, scope: 'all'}); await load(); onChange?.(); }),
          studioButton('Şimdilik değil', async () => { await api('/api/guven', {action: 'decline', unit: u.unit}); await load(); onChange?.(); }));
      } else if (u.state === 'trusted' || u.effective) {
        actions.append(studioButton('Güveni geri çek', async () => {
          await api('/api/guven', {action: 'revoke', unit: u.unit});
          notify(u.label + ' için onay yeniden sende.');
          await load();
        }));
      } else if (u.content_type !== 'yorum_hassas' && u.revoked_at) {
        actions.append(studioButton('Yeniden güven', async () => { await api('/api/guven', {action: 'grant', unit: u.unit}); await load(); }));
      }
      if (actions.childElementCount) row.append(actions);
      list.append(row);
    }
    if (!data.units.length) list.append(element('li', 'Henüz ölçülen tür yok; onayladığın her paylaşım ve yanıt buraya sayılır.', 'sub'));
    host.append(list);

    if (data.recent_auto.length) {
      const recent = element('details', '', 'studio-record trust-recent');
      recent.append(element('summary', 'Meczup onayıyla giden son işler (' + data.recent_auto.length + ')'));
      for (const item of data.recent_auto) {
        const row = element('p', '', 'trust-auto-item');
        row.append(element('span', (item.unit_label || item.platform) + ' · ' + (item.title || '').slice(0, 80) + ' '));
        if (item.undoable) row.append(trustUndoButton(item.kind, item.id, load));
        recent.append(row);
      }
      host.append(recent);
    }

    const always = element('details', '', 'studio-record trust-always');
    always.append(element('summary', 'S2 · Güven verilse bile her zaman sana gelenler'));
    const ul = element('ul');
    for (const a of data.always) ul.append(element('li', a.label + ' — ' + a.examples));
    always.append(ul, element('p', 'Denetim cihazda, sıfır token ile yapılır; şüphede sana sorar. Gerekçe kartta tek satırla görünür.', 'sub'));
    host.append(always);

    const patterns = element('details', '', 'studio-record trust-patterns');
    patterns.append(element('summary', 'Kalıp yorumlar (' + data.patterns.length + ') · onay istemeden yanıtlanır'));
    for (const phrase of data.patterns) {
      const row = element('p');
      row.append(element('span', '“' + phrase + '” '), studioButton('Kaldır', async () => {
        await api('/api/guven', {action: 'pattern_remove', phrase});
        await load();
      }));
      patterns.append(row);
    }
    const phrase = studioControl('input', {maxLength: 80, placeholder: 'ör. kolay gelsin'});
    const add = studioForm('Kalıp ekle', async () => {
      await api('/api/guven', {action: 'pattern_add', phrase: phrase.value.trim()});
      phrase.value = '';
      await load();
    });
    add.form.append(studioField('Rutin sayılacak kısa yorum kalıbı', phrase), add.action);
    patterns.append(element('p', 'Soru, eleştiri, iş teklifi ve hassas yorumlar kalıba uysa bile sana gelir.', 'sub'), add.form);
    host.append(patterns);

    const limit = studioControl('input', {type: 'number', min: 3, max: 20, step: 1, value: String(data.threshold)});
    const limitForm = studioForm('Eşiği kaydet', async () => {
      await api('/api/guven', {action: 'threshold', value: Number(limit.value)});
      notify('Güven önerisi eşiği kaydedildi.');
      await load();
    });
    limitForm.form.append(studioField('Kaç düzeltmesiz onaydan sonra önerilsin (3–20)', limit), limitForm.action);
    host.append(limitForm.form);
  };
  load().catch(err => host.replaceChildren(element('p', err.message, 'studio-error')));
  return wrap;
}

// S18: oda/ajan karnesi — onay oranı, düzeltme, süre, maliyet.
function renderScorecardSection() {
  const wrap = element('details', '', 'studio-record scorecard-section');
  const summary = element('summary', 'S18 · Oda karnesi');
  const host = element('div', '', 'studio-list');
  const period = studioSelect([['30', 'Son 30 gün'], ['7', 'Son 7 gün'], ['90', 'Son 90 gün'], ['0', 'Tümü']]);
  wrap.append(summary, studioField('Dönem', period), host);
  const pct = value => value === null || value === undefined ? '—' : '%' + Math.round(value * 100);
  const mins = value => value === null || value === undefined ? '—' :
    value >= 1440 ? Math.round(value / 1440) + ' gün' : value >= 60 ? Math.round(value / 60) + ' sa' : value + ' dk';
  const load = async () => {
    const data = await api(queryPath('/api/oda-karnesi', {days: period.value}));
    if (!wrap.isConnected) return;
    summary.textContent = 'S18 · Oda karnesi · ' + data.rooms.length + ' oda · ' + data.agents.length + ' ajan';
    host.replaceChildren();
    if (!data.agents.length) {
      host.append(element('p', 'Bu dönemde karara bağlanan iş yok. Onayladığın, düzelttiğin ya da reddettiğin her iş burada sayılır.', 'sub'));
      return;
    }
    const table = element('table', '', 'scorecard-table');
    const head = element('tr');
    for (const h of ['Oda · ajan', 'Karar', 'Onay', 'Düzeltmesiz', 'Düzeltme', 'Ret', 'Otomatik', 'Ort. süre', 'Maliyet'])
      head.append(element('th', h));
    table.append(head);
    for (const room of data.rooms) {
      const roomRow = element('tr', '', 'scorecard-room');
      roomRow.append(element('th', roomNames[room.room] || room.room), element('td', String(room.decided)),
        element('td', pct(room.approval_rate)), element('td', pct(room.clean_rate)),
        element('td', String(room.corrections)), element('td', String(room.rejected)),
        element('td', String(room.auto)), element('td', '—'), element('td', '$' + room.cost_usd.toFixed(2)));
      table.append(roomRow);
      for (const a of data.agents.filter(x => x.room === room.room)) {
        const tr = element('tr', '', 'scorecard-agent');
        tr.append(element('td', a.agent || '—'), element('td', String(a.decided)), element('td', pct(a.approval_rate)),
          element('td', pct(a.clean_rate)), element('td', String(a.corrections)), element('td', String(a.rejected)),
          element('td', String(a.auto)), element('td', mins(a.avg_minutes)), element('td', '$' + a.cost_usd.toFixed(2)));
        table.append(tr);
      }
    }
    const scroll = element('div', '', 'scorecard-scroll');
    scroll.append(table);
    host.append(scroll, element('p', data.note, 'sub'));
  };
  period.addEventListener('change', () => load().catch(err => notify(err.message, true)));
  load().catch(err => host.replaceChildren(element('p', err.message, 'studio-error')));
  return wrap;
}

async function openTodayTrustSuggestion(unit) {
  const s = await api(queryPath('/api/guven', {unit}));
  const panel = studioSection('Güven önerisi · ' + s.label);
  const card = element('article', '', 'studio-record trust-suggestion');
  card.append(
    element('strong', s.label + ' · güvenmek ister misin?'),
    element('p', 'Bu türde son ' + s.clean_streak + ' taslağı düzeltmeden onayladın. Güvenirsen Meczup bu türü onaylayıp ' +
      'takvime alır; her işi tek dokunuşla geri alabilir, güveni istediğin an geri çekebilirsin. Olumsuz tepki gelirse onay sana döner.'),
    element('p', 'Güvensen bile sana gelmeye devam edenler: ' + s.always.join(' · ') + '.', 'sub'));
  const row = element('div', '', 'studio-actions-row');
  const done = async message => {
    notify(message);
    await refreshToday(true);
    if (deskDialog.open) deskDialog.close();
  };
  row.append(
    studioButton('Yalnız ' + s.platform_label + ' için güven', async () => {
      await api('/api/guven', {action: 'grant', unit: s.unit});
      await done(s.label + ' artık Meczup onayıyla ilerler.');
    }),
    studioButton('Tüm platformlarda güven', async () => {
      await api('/api/guven', {action: 'grant', unit: s.unit, scope: 'all'});
      await done('Tüm platformlar · ' + s.type_label + ' artık Meczup onayıyla ilerler.');
    }),
    studioButton('Şimdilik onay bende kalsın', async () => {
      await api('/api/guven', {action: 'decline', unit: s.unit});
      await done('Onay sende kaldı; yeni bir düzeltmesiz dizi dolunca yeniden sorulur.');
    }));
  card.append(row);
  panel.append(card);
}
