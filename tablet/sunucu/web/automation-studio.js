'use strict';
// GEL-025: Living Automation UI (K1, K4, K5, K6, K9, K10, K11, K13, K14, K17)

const SOCIAL_PROVIDER_LABELS = {
  youtube: 'YouTube',
  instagram: 'Instagram',
  x: 'X (Twitter)',
  tiktok: 'TikTok',
  threads: 'Threads'
};

function renderAutonomySettingsSection(onReload) {
  const wrap = element('section', '', 'studio-list autonomy-settings-section');
  const host = element('div', '', 'studio-list');
  wrap.append(host);

  const load = async () => {
    const autoData = await api('/api/otonomi-kurallari');
    if (!wrap.isConnected) return;
    const pol = autoData.policy || {};
    host.replaceChildren();

    // --- K4 3-Katmanlı Otonomi & Bütçe Kuralları ---
    const k4Card = element('article', '', 'studio-record');
    k4Card.append(
      element('h3', 'Kurallar ve bütçe'),
      element('p', 'İç işler, taslaklar ve bütçe içindeki üretim kendiliğinden yürür. Eserin yayını, dış yazışma, bütçe aşımı ' +
        've kitabın asıl nüshası her zaman sana gelir.', 'sub')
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
      // L5 (Ö45): aşım formu kalktı; bütçe dolunca Meczup sohbette, Bugün'de ve Onay'da sorar.
    }

    const layer1Auto = studioControl('input', {type: 'checkbox', checked: pol.layer1_auto !== false});
    const monthlyCap = studioControl('input', {
      type: 'number', min: 0, step: '0.5',
      value: String(((pol.layer2_monthly_cap_micros || 0) / 1000000).toFixed(2))
    });
    const routineComments = studioControl('input', {type: 'checkbox', checked: pol.auto_reply_routine_comments !== false});
    const routinePosts = studioControl('input', {type: 'checkbox', checked: Boolean(pol.auto_publish_routine_posts)});
    const sensitiveOwner = studioControl('input', {type: 'checkbox', checked: pol.require_owner_political_sensitive !== false});
    const singlePublish = studioControl('input', {type: 'checkbox', checked: pol.single_publish_schedule_approval !== false});

    const k4Form = studioForm('Kuralları kaydet', async () => {
      await api('/api/otonomi-kurallari', {
        action: 'policy',
        layer1_auto: layer1Auto.checked,
        layer2_monthly_cap_micros: Math.round(Math.max(0, Number(monthlyCap.value) || 0) * 1000000),
        auto_reply_routine_comments: routineComments.checked,
        auto_publish_routine_posts: routinePosts.checked,
        require_owner_political_sensitive: sensitiveOwner.checked,
        single_publish_schedule_approval: singlePublish.checked
      });
      notify('Kurallar kaydedildi.');
      await load();
    });
    k4Form.form.append(
      studioField('İç işlerde ve sohbette sormadan ilerle', layer1Auto),
      studioField('Aylık model bütçesi ($) · odalar %80’inde durur, aşmak gerekirse Meczup sorar', monthlyCap),
      studioField('Övgü yorumlarını Meczup yanıtlasın', routineComments),
      studioField('Günlük paylaşımları Meczup onaylasın', routinePosts),
      studioField('Siyasi ve hassas konular her zaman bana gelsin', sensitiveOwner),
      studioField('Videoyu ve yayın saatini tek onayla geçireyim', singlePublish),
      k4Form.action
    );
    k4Card.append(k4Form.form);
    host.append(k4Card, renderTrustSection());  // M3b-5b: oda karnesi rapor; Gelişim'de

    // L20 (Ö57): ev dışından telefon adresi yalnız "Telefonu eşleştir" penceresinde; cihaz yeteneği bilgisi MP4 istasyonunda.
  };

  load().catch(err => host.replaceChildren(element('p', err.message, 'studio-error')));
  return wrap;
}

// M3b-5b: kurallar tek yerde (Ayarlar → Kurallar ve kurulum); eski giriş oraya açılır.
async function showAutonomySettings() {
  await showSetup();
}

// L19 (Ö41): çoklu hesap bağlantıları Bağlantılar'da platform satırının içinde. Tek yol "Bağla" (OAuth);
// ham belirteçle hesap ekleme ve istemci kimliği formu yalnız "elle yap"ta (socialManualForms).
function socialAccountCard(acc, rooms, reload) {
  const card = element('div', '', 'studio-record');
  const roomLabel = acc.room ? (roomNames[acc.room] || acc.room) : 'Ana Meczup';
  card.append(element('strong', acc.label + (acc.handle && acc.handle !== acc.label ? ' (' + acc.handle + ')' : '')),
    element('p', roomLabel + (acc.primary ? ' · ana hesap' : ''), 'sub'));
  if (acc.error) card.append(element('p', acc.error, 'studio-error'));
  const roomSel = studioSelect([['', 'Ana Meczup (Genel)'], ...rooms.map(r => [r, roomNames[r] || r])]);
  roomSel.value = acc.room || '';
  roomSel.setAttribute('aria-label', acc.label + ' · oda eşlemesi');
  // M17-c6: kaydet düğmesi yok; oda seçimi değişince kendisi kaydedilir.
  roomSel.addEventListener('change', () => studioAction(roomSel, async () => {
    await api('/api/sosyal-hesaplar', {action: 'bind', id: acc.id, room: roomSel.value});
    notify('Hesap oda eşlemesi güncellendi.');
    await reload();
  }));
  const row = element('div', '', 'studio-actions-row');
  row.append(roomSel);
  if (!acc.primary) row.append(studioButton('Ana hesap yap', async () => {
    await api('/api/sosyal-hesaplar', {action: 'bind', id: acc.id, is_primary: true});
    notify(acc.label + ' ana hesap yapıldı.');
    await reload();
  }));
  row.append(studioButton('Bağlantıyı kopar', async () => {
    await api('/api/sosyal-hesaplar', {action: 'remove', id: acc.id});
    notify('Hesap bağlantısı kaldırıldı.');
    await reload();
  }));
  card.append(row);
  return card;
}

// İstemci kimliğiyle bağlamanın ayrı formu yok: Bağlantılar'daki "Bağla" kimliği bir kez sorar, odaya hesap da
// aynı düğmeyle. Burada yalnız belirteci başka yerden alınmış hesabı eklemek kalır.
function socialManualForms(rooms, reload) {
  const roomOptions = first => [['', first], ...rooms.map(r => [r, roomNames[r] || r])];
  // Belirteçle hesap ekleme (ör. oda hesabı; belirteç başka yerden alınmışsa).
  const addBox = element('details');
  addBox.append(element('summary', 'Belirteçle hesap ekle (oda hesabı)'));
  const mProv = studioSelect(Object.entries(SOCIAL_PROVIDER_LABELS));
  const mRoom = studioSelect(roomOptions('Ana Meczup'));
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
    await reload();
  });
  mForm.form.append(
    studioField('İkincil hesap platformu', mProv), studioField('Oda', mRoom),
    studioField('Hesap / Kanal kimliği', mId), studioField('Görünen ad', mLabel),
    studioField('Kullanıcı adı (@)', mHandle), studioField('Erişim belirteci', mToken),
    studioField('Bu platformda ana hesap olsun', mPrimary), mForm.action
  );
  addBox.append(mForm.form);
  return [addBox];
}

// M3b-5b: part='setup' yalnız bir kez kurulanlar (radar, oda araştırma konuları, RSS, özel günler) → Ayarlar → Kurallar ve kurulum;
// part='flow' yalnız akış (araştırma önerileri, uzman önerileri, paylaşım taslakları, yorumlar) → Yayın takvimi.
function renderLivingAutomationSection(onReload, part = 'all') {
  const setup = part !== 'flow', flow = part !== 'setup';
  const details = element('details', '', 'living-automation-section' + (part === 'setup' ? '' : ' studio-record'));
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
    const pendingPosts = charData.cards || [];
    const comments = commentData.comments || [];
    const pendingComments = commentData.pending_count || 0;
    const allDays = charData.special_days || charData.upcoming_days || [];
    const agendaFeeds = charData.agenda_feeds || [];
    const radarCfg = charData.radar_settings || {enabled: true, interval_minutes: 20, queries: ''};
    const radarLog = charData.radar_log || [];
    const pendingPitches = charData.pending_pitches || [];
    const totalPendingBadge = pendingPosts.length + pendingComments + pendingPitches.length;
    summary.textContent = part === 'setup'
      ? 'Gündem kaynakları ve özel günler'
      : part === 'flow'
        ? 'Taslaklar, öneriler ve yorumlar' + (totalPendingBadge > 0 ? ' · ' + totalPendingBadge + ' onay bekliyor' : '')
        : 'Otomatik Akış · Takvim (' + allDays.length + '), Araştırmacı’nın taraması ve Yorumlar' +
          (totalPendingBadge > 0 ? ' · ' + totalPendingBadge + ' onay bekliyor' : '');

    host.replaceChildren(
      ...(part === 'flow' ? [] : [element('p', 'Araştırmacı açık işlerine ve genel gündeme bakar; Meczup süzer, işe yarayanı ilgili oda derinleştirir. Odalar sürekli taramaz; bir işte gerekince arar.', 'sub')])
    );

    // 1. Tasarı Active Radar + 10-Room Periodic Open Research (1/3/5h) + Radar İz Defteri
    const agendaCard = element('section', '', 'studio-list');
    // 1A. Tasarı Active Radar (20 min default -> Meczup -> Multi-room instant deep research)
    const radarBox = element('div');
    const radarHead = element('div', '', 'studio-actions-row');
    radarHead.style.justifyContent = 'space-between';
    radarHead.style.alignItems = 'center';
    const radarChk = studioControl('input', {type: 'checkbox', checked: radarCfg.enabled !== false});
    radarChk.style.width = 'auto';
    const radarMinSel = studioSelect([['15', '15 dk'], ['20', '20 dk'], ['30', '30 dk'], ['60', '60 dk']]);
    radarMinSel.style.width = 'auto';
    radarMinSel.value = String(radarCfg.interval_minutes || 20);
    radarMinSel.setAttribute('aria-label', 'Araştırmacı’nın tarama sıklığı');
    const saveRadarQuick = async () => {
      await api('/api/karakter-akisi', {
        action: 'radar_save',
        enabled: radarChk.checked,
        interval_minutes: Number(radarMinSel.value) || 20,
        queries: radarQInput.value.trim()
      });
      notify('Araştırmacı’nın taraması güncellendi (' + (radarChk.checked ? radarMinSel.value + ' dk' : 'kapalı') + ').');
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
      element('strong', 'Araştırmacı’nın taraması'),
      element('span', ' · ' + Number(radarCfg.signals_found || 0) + ' haber · ' + Number(radarCfg.routed_count || 0) + ' derinleştirme', 'sub')
    );
    radarHead.append(
      radarLbl,
      radarMinSel
    );
    const radarQRow = element('div', '', 'studio-actions-row');
    const radarQInput = studioControl('input', {value: radarCfg.queries || '', maxLength: 260, placeholder: 'Ek konu (isteğe bağlı; açık işler ve genel gündem zaten taranır)'});
    radarQInput.style.flex = '1';
    // M3b-5b: ayrı "kaydet" düğmesi yok; alan bırakılınca (ya da Enter) kendiliğinden kaydedilir.
    radarQInput.setAttribute('aria-label', 'Araştırmacı’nın ek konusu');
    radarQInput.addEventListener('change', () => studioAction(radarQInput, saveRadarQuick));
    radarQRow.append(radarQInput);
    radarBox.append(
      radarHead,
      radarQRow
    );
    agendaCard.append(radarBox);

    // 1B. Live Radar İz Defteri (right below Tasarı Radar for 1-glance transparency)
    const logBox = element('details');
    logBox.append(element('summary', 'Tarama izi · ' + radarLog.length));
    if (!radarLog.length) {
      logBox.append(element('p', 'Henüz tarama izi yok. Araştırmacı taradıkça hangi haberin elendiği, hangisinin hangi odaya gittiği burada görünür.', 'sub'));
    } else {
      const verdictTr = {routed: 'Oda derinleştirdi', filtered: 'Meczup eledi', completed: 'Tamamlandı'};
      for (const lg of radarLog.slice(0, 15)) {
        const targetsTxt = (lg.target_rooms || []).map(r => roomNames[r] || r).join(', ');
        const rowP = element('p', lg.headline + ' · ' + (targetsTxt || verdictTr[lg.meczup_verdict] || 'Elendi'), 'sub');
        logBox.append(rowP);
      }
    }
    agendaCard.append(logBox);

    const rssBox = element('details');
    rssBox.append(
      element('summary', 'Gündem kaynakları (' + agendaFeeds.filter(f => f.enabled).length + '/' + agendaFeeds.length + ' açık)')
    );
    const AGENDA_DOMAIN_LABELS = {
      edebiyat: 'Edebiyat & Şiir',
      muzik: 'Müzik & Beste',
      gorsel_sinema: 'Sinema & Görsel Sanatlar',
      ekonomi_kripto: 'Ekonomi & Piyasa',
      firsat_yarisma: 'Yarışma & Festival',
      yapay_zeka_teknoloji: 'Teknoloji & Yapay Zekâ',
      genel_gundem: 'Genel gündem'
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
      ['genel_gundem', 'Genel gündem']
    ]);
    const fForm = studioForm('Gündem kaynağı ekle', async () => {
      await api('/api/karakter-akisi', {action: 'agenda_feed_save', name: fName.value.trim(), url: fUrl.value.trim(), domain: fDom.value, enabled: true});
      fName.value = ''; fUrl.value = '';
      notify('Yeni gündem kaynağı eklendi.');
      await load();
    });
    fForm.form.append(studioField('Kaynak adı', fName), studioField('Haber akışının adresi (RSS)', fUrl), studioField('Konu', fDom), fForm.action);
    rssBox.append(elleSecenekler(fForm.form));
    agendaCard.append(rssBox);

    const pitchHost = part === 'flow' ? element('article', '', 'studio-record') : agendaCard;
    if (part === 'flow') pitchHost.append(element('h3', 'Araştırma önerileri'));
    for (const pitch of (flow ? pendingPitches : []).slice(0, 10)) {
      const pCard = element('article', '', 'studio-record');
      pCard.append(
        element('strong', pitch.title + ' · ' + (roomNames[pitch.room] || pitch.room) + ' / ' + pitch.agent),
        element('p', 'Kaynak ne diyor: ' + studioSourceText(pitch.source_says), 'sub'),
        element('p', 'Ajanın bağımsız önerisi: ' + pitch.commentary),
        element('p', 'Onaylanırsa başlayacak çalışma: ' + pitch.option_a, 'sub')
      );
      const pRow = element('div', '', 'studio-actions-row');
      pRow.append(
        studioButton('Onayla ve Odada Başlat', async () => {
          await api('/api/trend-radar-islem', {
            action: 'decide', work: pitch.work, id: pitch.id,
            decision: 'approved', create_job: true, confirmed: true, launch_chain: true
          });
          notify('Öneri onaylandı; ' + (roomNames[pitch.room] || pitch.room) + ' odasında çalışma başlatıldı.');
          await load();
          if (typeof refreshToday === 'function') refreshToday(true);
        }),
        studioButton('Ertele', async () => {
          await api('/api/trend-radar-islem', {action: 'decide', work: pitch.work, id: pitch.id, decision: 'deferred'});
          await load();
          if (typeof refreshToday === 'function') refreshToday(true);
        }),
        studioButton('Reddet', async () => {
          await api('/api/trend-radar-islem', {action: 'decide', work: pitch.work, id: pitch.id, decision: 'rejected'});
          await load();
          if (typeof refreshToday === 'function') refreshToday(true);
        })
      );
      pCard.append(pRow);
      pitchHost.append(pCard);
    }
    if (setup) host.append(agendaCard);
    else if (pendingPitches.length) host.append(pitchHost);

    // 2. Special Days, Religious/Official Holidays & Social Calendar
    // L20 (Ö57): günler takvim sırasıyla, önce en yakını; geçmişte kalan tek seferlik günler görünmez.
    const daysCard = element('details');
    const midnight = new Date(); midnight.setHours(0, 0, 0, 0);
    const nextOccurrence = value => {
      const parts = String(value).split('-').map(Number);
      if (parts.length === 3) return new Date(parts[0], parts[1] - 1, parts[2]);
      const date = new Date(midnight.getFullYear(), parts[0] - 1, parts[1]);
      return date < midnight ? new Date(midnight.getFullYear() + 1, parts[0] - 1, parts[1]) : date;
    };
    const dated = allDays.map(d => ({...d, date: nextOccurrence(d.month_day)})).filter(d => d.date >= midnight)
      .sort((a, b) => a.date - b.date);
    daysCard.append(element('summary', 'Özel günler · ' + dated.length));
    for (const d of dated) daysCard.append(element('p', d.date.toLocaleDateString(ekranYereli(),
      {day: 'numeric', month: 'long', ...(d.date.getFullYear() === midnight.getFullYear() ? {} : {year: 'numeric'})}) + ' · ' + d.title));
    const dDate = studioControl('input', {placeholder: 'AA-GG veya YYYY-AA-GG (ör. 04-12)', maxLength: 10, required: true});
    const dTitle = studioControl('input', {placeholder: 'Dinî, resmî, kültürel veya toplumsal gün başlığı', maxLength: 120, required: true});
    const dCat = studioSelect([['dinî gün', 'Dinî Gün / Kandil / Bayram'], ['resmî gün', 'Resmî Gün / Bayram'], ['toplum', 'Toplumsal Gün / Anma'], ['kultur', 'Sanat / Kültür'], ['ozel', 'Kişisel / Eser yıldönümü']]);
    const dForm = studioForm('Takvime özel gün ekle', async () => {
      await api('/api/karakter-akisi', {action: 'special_day', month_day: dDate.value.trim(), title: dTitle.value.trim(), category: dCat.value});
      dDate.value = ''; dTitle.value = '';
      notify('Özel gün takvime eklendi.');
      await load();
    });
    dForm.form.append(studioField('Tarih (her yıl için AA-GG, bir kez için YYYY-AA-GG)', dDate), studioField('Günün adı', dTitle), studioField('Tür', dCat), dForm.action);
    daysCard.append(elleSecenekler(dForm.form));
    if (setup) host.append(daysCard);

    // 3. Specialist Suggestions (3+ recurring domain rule)
    const proposals = (charData.specialist_suggestions || []).filter(s => s.state === 'proposed');
    if (flow && proposals.length) {
      const sugCard = element('article', '', 'studio-record');
      sugCard.append(element('h3', 'Yeni uzman önerileri'));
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
    postsCard.append(element('summary', 'Paylaşım taslakları · ' + pendingPosts.length + ' onay bekliyor'));
    if (!posts.length) {
      postsCard.append(element('p', 'Henüz bekleyen otomatik paylaşım yok. Özel günler yaklaştığında veya gündem kaynaklarından yeni başlıklar geldiğinde taslaklar buraya ve Bugün → Onay bekliyor kutuna düşer.', 'sub'));
    }
    for (const card of pendingPosts) {
      // ADR-041: haber başına tek kart; metinler ve karar tek yerde açılır (Bugün'deki kartın aynısı).
      const item = element('article', '', 'studio-record');
      item.dataset.card = 'paylasim-onayi';  // M4: S28 dokunuşu → güven (S1)
      item.append(element('strong', card.platforms.join(', ') + ' · ' + card.title + ' · Onay bekliyor'));
      if (card.why) item.append(element('p', card.why, 'sub'));
      item.append(studioButton('Aç', () => openTodayCharacterPost(card.id)));
      postsCard.append(item);
    }
    for (const p of posts.filter(row => row.state !== 'pending_approval').slice(0, 15)) {
      const item = element('article', '', 'studio-record');
      const stateTr = ({approved: 'Onaylandı', meczup_approved: 'Meczup onaylı', rejected: 'Reddedildi'})[p.state] || p.state;
      item.append(
        element('strong', (SOCIAL_PROVIDER_LABELS[p.platform] || p.platform) + ' · ' + p.title + ' · ' + stateTr),
        element('p', 'Hazırlayan: ' + p.agent + (p.sensitivity !== 'normal' ? ' · Hassas' : ''), 'sub'),
        element('p', p.body)
      );
      if (p.state === 'meczup_approved') {
        const autoRow = element('p', '', 'sub trust-auto-item');
        autoRow.append(element('span', (p.auto_by_trust ? 'Güvenle gitti' : 'Meczup kuralıyla gitti') + ' · '),
          trustUndoButton('character_post', p.id, load));
        item.append(autoRow);
      }
      postsCard.append(item);
    }
    if (flow) host.append(postsCard);

    // 5. Live Comments Automation
    const commCard = element('details', '', 'studio-record');
    commCard.open = pendingComments > 0;
    commCard.append(element('summary', 'Yorumlar · ' + pendingComments + ' onay bekliyor · ' + (commentData.auto_replied_count || 0) + ' yanıtlandı'));
    if (!comments.length) {
      commCard.append(element('p', 'Sosyal hesapların bağlıyken gelen yorumlar arka planda otomatik taranır; övgüler yanıtlanır, soru ve hassas yorumlar Bugün → Onay bekliyor kutuna düşer.', 'sub'));
    }
    for (const c of comments.slice(0, 15)) {
      const item = element('article', '', 'studio-record');
      if (c.state === 'pending_approval') item.dataset.card = 'yorum-onayi';  // M4: S28 dokunuşu → güven / rutin yorum
      item.append(
        element('strong', (SOCIAL_PROVIDER_LABELS[c.platform] || c.platform) + ' · ' + (c.author || 'İzleyici') + ' · ' + c.category + ' · ' + c.state),
        element('p', 'Yorum: ' + c.body),
        element('p', c.state === 'waiting_model' ? 'Modele ulaşamadım; yanıtı ulaşınca yazacağım.'
          : c.draft_reply ? 'Meczup taslağı: ' + c.draft_reply : 'Taslak yok; yanıtı sen yaz.', 'sub')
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
    if (flow) host.append(commCard);

    // 6. Optional manual topic trigger (tucked inside collapsible details, never primary UI)
    const manualBox = element('details');
    // M17-c6: gündem ve rutin yorumlar için taslaklar kendiliğinden yazılır; belirli bir konu sahibin seçimi.
    manualBox.append(element('summary', elleLabel(manualBox, 'Elle seçenekler · belirli bir konu için taslak')));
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
    if (flow) host.append(manualBox);
  };

  load().catch(err => host.replaceChildren(element('p', err.message, 'studio-error')));
  return details;
}

// ADR-041: bir haberin bütün metinleri tek kartta, tek onay. Her platformun kutusu düzenlenir; işareti kalkan platforma gitmez.
function paylasimMetinleri(card) {
  const box = element('div', '', 'paylasim-metinleri');
  const rows = card.posts.map(post => {
    const name = SOCIAL_PROVIDER_LABELS[post.platform] || post.platform;
    const body = studioControl('textarea', {rows: 2, maxLength: 3800, value: studioWithoutInternalNote(post.body)});
    body.setAttribute('aria-label', name + ' metni');
    const row = element('div', '', 'paylasim-metni');
    const check = studioControl('input', {type: 'checkbox', checked: true});
    const head = element(card.posts.length > 1 ? 'label' : 'div', '', 'paylasim-yer');
    if (card.posts.length > 1) {
      check.addEventListener('change', () => { body.disabled = !check.checked; row.classList.toggle('cikti', !check.checked); });
      head.append(check);
    }
    head.append(element('strong', name));
    if (post.bicim_etiketi) head.append(element('span', post.bicim_etiketi, 'sub paylasim-bicim'));
    row.append(head, body);
    if (post.media_asset_id && !document.body.classList.contains('phone')) {
      const isMp4 = post.media_kind === 'mp4', isJpeg = post.media_kind === 'jpeg';
      const fname = 'meczup-' + String(post.platform || 'kart').toLowerCase() + (isMp4 ? '-reels.mp4' : isJpeg ? '-kart.jpg' : '-kart.svg');
      const media = element('div', '', 'paylasim-gorsel');
      if (isJpeg) media.append(resultImages([{asset: post.media_asset_id, name: fname}]));
      media.append(studioButton(isMp4 ? 'Reels MP4 indir' : 'Meczup kartını indir', () => downloadWorkAsset(post.media_asset_id, fname)));
      row.append(media);
    }
    box.append(row);
    return {post, body, check};
  });
  return {box, karar: () => ({
    texts: Object.fromEntries(rows.filter(r => r.check.checked).map(r => [r.post.id, r.body.value.trim()])),
    cikar: rows.filter(r => !r.check.checked).map(r => r.post.id)
  })};
}

// ADR-081: önce ne dediği okunur: başlık, neden, metinler. Karar altta hep görünür; kalan her şey "Ayrıntı"da.
async function openTodayCharacterPost(cardId) {
  const charData = await api('/api/karakter-akisi');
  const post = (charData.cards || []).find(c => c.id === cardId);
  if (!post) throw new Error('Paylaşım taslağı bulunamadı veya zaten işlendi.');
  const panel = studioSection(post.title);
  panel.classList.add('paylasim-panel');
  const card = element('article', '', 'paylasim-karti');
  card.dataset.card = 'paylasim-onayi';  // M4
  panel.append(card);
  if (post.why) card.append(element('p', post.why, 'paylasim-neden'));
  if (post.sensitivity !== 'normal') card.append(element('p', ['Hassas konu', post.owner_reason].filter(Boolean).join(' · '), 'sub trust-reason'));
  const revision = post.posts.map(p => p.revision_note).find(Boolean);
  if (revision) card.append(element('p', 'Düzeltme isteğin: ' + revision, 'sub'));
  const metinler = paylasimMetinleri(post);
  card.append(metinler.box);

  const detail = element('details', '', 'paylasim-ayrinti');
  detail.append(element('summary', 'Ayrıntı: kaynak ve hazırlanışı'),
    element('p', 'Hazırlayan: ' + post.agent + (post.used_core_triad ? ' · Araştırmacı ve Yazar birlikte' : ''), 'sub'));
  if (post.gone.length) detail.append(element('p', 'Güvenle gitti: ' + post.gone.join(', '), 'sub'));
  if (post.sensitivity === 'normal' && post.owner_reason) detail.append(element('p', post.owner_reason, 'sub trust-reason'));
  const evidenceUrls = studioSourceUrls(post.source_evidence);
  if (evidenceUrls.length) detail.append(studioSourceLine('Kaynak', evidenceUrls));
  for (const st of Array.isArray(post.pipeline_trace) ? post.pipeline_trace : []) {
    detail.append(element('p', (st.step || '') + '. ' + (st.room || '') + ' (' + (st.agent || '') + ') · ' + (st.role || '') + ': ' + (st.note || ''), 'sub'));
  }
  card.append(detail);

  const sched = studioControl('input', {type: 'datetime-local'});
  if (post.scheduled_for) {
    const dt = new Date(post.scheduled_for);
    if (!Number.isNaN(dt.getTime())) {
      dt.setMinutes(dt.getMinutes() - dt.getTimezoneOffset());
      sched.value = dt.toISOString().slice(0, 16);
    }
  }
  const revNote = studioControl('input', {maxLength: 1000, placeholder: 'Neyi değiştirsin ya da neden olmasın?'});
  const bitir = async message => {
    notify(message);
    await refreshToday(true);
    if (deskDialog.open) deskDialog.close();
  };
  const fix = element('div', '', 'paylasim-duzelt');
  fix.append(studioField('Düzeltme / ret notu', revNote), studioButton('Düzeltme İste', async () => {
    if (!revNote.value.trim()) throw new Error('Nasıl bir düzeltme istediğini yaz.');
    const revised = await api('/api/karakter-akisi', {
      action: 'decide', id: post.id, decision: 'revise', note: revNote.value.trim(), texts: metinler.karar().texts
    });
    notify(revised && revised.rewritten === false
      ? 'Düzeltme notun kaydedildi; metin bu kez kendiliğinden yeniden yazılamadı.'
      : 'Düzeltme uygulandı.');
    await openTodayCharacterPost(post.id);
  }));
  const ok = studioButton('Onayla ve Takvime Al', async () => {
    await api('/api/karakter-akisi', {
      action: 'decide', id: post.id, decision: 'approve', ...metinler.karar(),
      ...(sched.value ? {scheduled_for: new Date(sched.value).toISOString()} : {})
    });
    await bitir('Paylaşım onaylandı ve yayın takvimine alındı.');
  });
  ok.classList.add('primary');
  const decide = element('div', '', 'paylasim-karar');
  decide.append(studioField('Yayın zamanı (isteğe bağlı)', sched), studioButton('Reddet', async () => {
    await api('/api/karakter-akisi', {action: 'decide', id: post.id, decision: 'reject', note: revNote.value.trim()});
    await bitir('Taslak reddedildi.');
  }), ok);
  const bar = element('div', '', 'paylasim-alt');
  bar.append(fix, decide);
  card.append(bar);
}

async function openTodayResearchPitch(pitchId) {
  const radarData = await api('/api/trend-radar');
  const pitch = (radarData.pitches || []).find(p => p.id === pitchId);
  if (!pitch) throw new Error('Bağımsız araştırma önerisi bulunamadı veya zaten karara bağlandı.');
  const panel = studioSection('Bağımsız Araştırma ve Çalışma Önerisi');
  const card = element('article', '', 'studio-record');
  card.append(
    element('strong', pitch.title),
    element('p', 'Öneren uzman: ' + (roomNames[pitch.room] || pitch.room) + ' · ' + pitch.agent + (pitch.work_title ? ' · Eser: ' + pitch.work_title : ' · Onaylarsan yeni bir araştırma eseri olarak açılır'), 'sub'),
    element('p', 'Kaynak ne diyor: ' + studioSourceText(pitch.source_says)),
    element('p', 'Uzman yorumu ve çalışma fikri: ' + pitch.commentary),
    element('p', 'Seçenek A (Onaylanırsa başlayacak çalışma): ' + pitch.option_a, 'sub'),
    element('p', 'Seçenek B: ' + pitch.option_b, 'sub')
  );
  const pitchUrls = (pitch.source_urls || []).filter(u => String(u).startsWith('https://'));
  if (pitchUrls.length) card.append(studioSourceLine('Kaynak', pitchUrls));
  const noteInput = studioControl('input', {maxLength: 500, placeholder: 'Not veya yönlendirme (isteğe bağlı)'});
  const row = element('div', '', 'studio-actions-row');
  row.append(
    studioButton('Onayla ve Odada Başlat', async () => {
      await api('/api/trend-radar-islem', {
        action: 'decide', work: pitch.work, id: pitch.id, decision: 'approved',
        note: noteInput.value.trim(), create_job: true, confirmed: true, launch_chain: true
      });
      notify('Bağımsız çalışma onaylandı; ' + (roomNames[pitch.room] || pitch.room) + ' odası çalışmaya başladı.');
      await refreshToday(true);
      if (deskDialog.open) deskDialog.close();
    }),
    studioButton('Ertele', async () => {
      await api('/api/trend-radar-islem', {
        action: 'decide', work: pitch.work, id: pitch.id, decision: 'deferred', note: noteInput.value.trim()
      });
      notify('Öneri ertelendi.');
      await refreshToday(true);
      if (deskDialog.open) deskDialog.close();
    }),
    studioButton('Reddet', async () => {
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
    studioButton('Beceri Önerisini Onayla', async () => {
      await api('/api/ogrenme-gelisim', {
        action: 'decide', work: cand.work, id: cand.id, decision: 'approved', confirmed: true
      });
      notify('Ajan beceri gelişimi onaylandı.');
      await refreshToday(true);
      if (deskDialog.open) deskDialog.close();
    }),
    studioButton('Reddet', async () => {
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
  card.dataset.card = 'yorum-onayi';  // M4
  card.append(
    element('strong', (c.author || 'İzleyici') + ' · ' + c.category + (c.sensitivity !== 'normal' ? ' · Hassas' : '')),
    element('p', 'Yorum: ' + c.body)
  );
  if (c.owner_reason) card.append(element('p', c.owner_reason, 'sub trust-reason'));
  const replyEdit = studioControl('textarea', {rows: 3, maxLength: 1000, value: c.draft_reply || ''});
  const row = element('div', '', 'studio-actions-row');
  row.append(
    studioButton('Onayla ve Yanıtla', async () => {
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
    studioButton('Uzman önerisini onayla', async () => {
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
  permCard.append(element('summary', 'Kitap metni · kim okuyabilir, ne kadarı yayımlanır'));
  const permBody = element('div');
  permCard.append(permBody);

  // Card 2: K11 Global Language & Dubbing Studio
  const dubCard = element('details', '', 'studio-record');
  dubCard.append(element('summary', 'Dil ve dublaj'));
  const dubBody = element('div');
  dubCard.append(dubBody);

  // L20 (Ö37): kitap metni kartı yalnız kitapta (ya da metni zaten korunan eserde) görünür.
  permCard.hidden = work.kind !== 'Kitap';
  host.append(permCard, dubCard);

  Promise.all([
    api(queryPath('/api/otonomi-kurallari', {work: work.id})),
    api(queryPath('/api/dublaj', {work: work.id}))
  ]).then(([autoRes, dubRes]) => {
    if (!host.isConnected) return;
    const wp = autoRes.work_permission || {};
    if (wp.scope && wp.scope !== 'none') permCard.hidden = false;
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
      if (refresh) await refresh();
    });
    const status = element('p', '', 'sub');
    const source = wp.source === 'manual' ? 'Elle ayarlandı' : 'Otomatik';
    status.textContent = source + ' · ' + (wp.scope_label || '') +
      (wp.paid_channel_only ? ' · Metnin tamamı yalnız ücretli kanaldan ya da yerel modelden gider' +
        (autoRes.book_channel_ready ? '.' : ' — şu an ücretli anahtar ya da yerel model yok, metin gönderilmiyor.') : '.');
    permForm.form.append(
      element('p', 'Kitabın son hali (asıl nüsha) hiç değişmez. Yapay zekâ tam metni görür; ücretsiz modele kitaptan yalnız beş dizede bir dize gider, tamamı gitmez. Kitap yayınlanana kadar kamuya açık metinde yalnız kısa kesit çıkar.', 'sub'),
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
        if (refresh) await refresh();
      }));
    }
    if (wp.source === 'manual') {
      undo.append(studioButton('Otomatik kurala dön', async () => {
        await api('/api/otonomi-kurallari', {action: 'text_policy_auto', work: work.id});
        notify('Eser otomatik kitap kuralına döndü.');
        if (refresh) await refresh();
      }));
    }
    permBody.replaceChildren(permForm.form, undo);

    // S11: dublaj proje başına seçilebilir ayar (varsayılan: İz ve Gölge açık; Eşik / Ses ve Yankı kapalı).
    const dubSetting = dubRes.setting || {};
    const changeDub = async enabled => {
      const r = await api('/api/dublaj', {action: 'setting', work: work.id, enabled});
      notify(r.notice);
      if (refresh) await refresh();
    };
    const dubControls = element('div', '', 'studio-actions');
    dubControls.append(studioButton(dubSetting.enabled ? 'Dublajı kapat' : 'Dublajı aç', () => changeDub(!dubSetting.enabled)));
    if (dubSetting.origin === 'sahip') dubControls.append(studioButton('Varsayılana dön', () => changeDub(dubSetting.default)));
    dubBody.replaceChildren(
      element('strong', dubSetting.line || ''),
      element('p', dubSetting.reason || '', 'sub'),
      element('p', (dubRes.recommended || {}).reason || '', 'sub'),
      dubControls
    );
    if (dubSetting.enabled) {
      // L17 (Ö35): dublaj onaylanan bölüm çevirisinden kendiliğinden üretilir; elle metin formu yok.
      const auto = dubRes.bolum || {};
      if (!(auto.items || []).length) dubBody.append(element('p', 'Bölüm çevirisi onaylanınca dublajı kendim üretirim.', 'sub'));
      const seen = new Set();
      for (const item of auto.items || []) {
        if (seen.has(item.language)) continue;
        seen.add(item.language);
        const voice = studioSelect((auto.voices || []).map(name => [name, name]));
        voice.value = item.voice;
        voice.addEventListener('change', async () => {
          try {
            const r = await api('/api/dublaj', {action: 'voice', work: work.id, language: item.language, voice_name: voice.value});
            notify(r.notice);
            if (refresh) await refresh();
          } catch (error) { voice.value = item.voice; notify(error.message, true); }
        });
        dubBody.append(element('p', item.line), studioField('Dublajın sesi · ' + item.language, voice));
      }
    }
    for (const d of dubRes.dubs || []) {
      const row = element('div', '', 'studio-actions-row');
      row.append(element('small', d.language.toUpperCase() + ' · ' + d.voice_name + ' · ' + d.state + (d.duration_ms ? ' · ' + (d.duration_ms / 1000).toFixed(1) + ' sn' : '') + (d.model ? ' · ' + d.model : '')));
      if (d.asset_id) row.append(studioButton('WAV indir', () => downloadWorkAsset(d.asset_id, 'dublaj-' + d.language + '.wav')));
      dubBody.append(row);
    }
  }).catch(() => {});

  return host;
}

// S9: telefon görünümü (Meczup sohbeti + Onay) telefon.js içinde; masadaki bileşenleri kullanır.

// K7: No extra top-level dock or settings buttons — autonomy lives inside Ayarlar → Kurallar ve kurulum (M3b-5b),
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
  const summary = element('summary', 'Güven ve her zaman onay');
  const host = element('div', '', 'studio-list');
  wrap.append(summary, host);
  const load = async () => {
    const data = await api('/api/guven');
    if (!wrap.isConnected) return;
    const trusted = data.units.filter(u => u.state === 'trusted');
    summary.textContent = 'Güven ve her zaman onay · ' + trusted.length + ' güvenilen tür' +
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
        // M4: "Güven ver / Hayır" Bugün'de tek dokunuş (kararını bekleyenler); burada yalnız tüm platformlara genişletme.
        row.append(element('span', ' · kararın Bugün’de', 'sub'));
        actions.append(
          studioButton('Tüm platformlarda güven', async () => { await api('/api/guven', {action: 'grant', unit: u.unit, scope: 'all'}); await load(); onChange?.(); }));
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
    always.append(element('summary', 'Güven verilse bile her zaman sana gelenler'));
    const ul = element('ul');
    for (const a of data.always) ul.append(element('li', a.label + ' — ' + a.examples));
    always.append(ul, element('p', 'Şüphede sana sorar; gerekçesi kartta yazar.', 'sub'));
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
  const summary = element('summary', 'Oda karnesi');
  const host = element('div', '', 'studio-list');
  const period = studioSelect([['30', 'Son 30 gün'], ['7', 'Son 7 gün'], ['90', 'Son 90 gün'], ['0', 'Tümü']]);
  wrap.append(summary, studioField('Dönem', period), host);
  const pct = value => value === null || value === undefined ? '—' : '%' + Math.round(value * 100);
  const mins = value => value === null || value === undefined ? '—' :
    value >= 1440 ? Math.round(value / 1440) + ' gün' : value >= 60 ? Math.round(value / 60) + ' sa' : value + ' dk';
  const load = async () => {
    const data = await api(queryPath('/api/oda-karnesi', {days: period.value}));
    if (!wrap.isConnected) return;
    summary.textContent = 'Oda karnesi · ' + data.rooms.length + ' oda · ' + data.agents.length + ' ajan';
    host.replaceChildren();
    // S10: Finans isabet karnesi aynı defterden (öngörü hit/miss); dönemden bağımsız toplam.
    const forecastLine = data.forecast ? element('p', 'Finans · ' + data.forecast.line, 'sub scorecard-forecast') : null;
    if (forecastLine) host.append(forecastLine);
    // S28: sahip dokunuşu — oda ve kategori başına sayı (içerik yok); korunan onaylar ayrı.
    const touch = data.owner_touch;
    if (touch) {
      const touchBox = element('div', '', 'scorecard-touch');
      touchBox.append(element('p', touch.line, 'sub scorecard-touch-line'));
      const labels = {onay: 'onay', duzeltme: 'düzeltme', elle: 'elle', baglanti: 'bağlantı', yeniden: 'yeniden deneme',
        talimat: 'talimat', gezinme: 'gezinme', ayar: 'ayar', diger: 'diğer'};
      for (const r of (touch.rooms || []).slice(0, 10)) {
        const parts = Object.entries(r.categories).sort((a, b) => b[1] - a[1])
          .map(([key, n]) => (labels[key] || key) + ' ' + n).join(' · ');
        touchBox.append(element('p', (roomNames[r.room] || r.room) + ': ' + r.total + ' dokunuş — ' + parts, 'sub'));
      }
      host.append(touchBox);
    }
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
