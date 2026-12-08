'use strict';

if (!isPhone) {
  const device = window.AtolyeDevice;
  if (typeof device?.postMessage === 'function') {
    const backup = byId('device-backup');
    const stop = byId('device-stop');
    byId('device-controls').hidden = false;
    backup.addEventListener('click', () => device.postMessage('backup'));
    stop.addEventListener('click', () => device.postMessage('stop'));
    window.atolyeDeviceState = (busy, message) => {
      backup.disabled = stop.disabled = busy;
      const status = byId('device-status');
      if (status.textContent !== message) status.textContent = message;
    };
  }
  const rails = ['open-today', 'open-settings'].map(byId);
  const compactDesk = matchMedia('(max-width: 1120px)');
  function setRail(control, open) {
    control.setAttribute('aria-expanded', String(open));
    control.parentElement.classList.toggle('is-open', open);
    const panel = byId(control.getAttribute('aria-controls'));
    if (!open && panel.contains(document.activeElement)) control.focus();
    panel.inert = !open;
    if (open && control.id === 'open-today') refreshToday(true);
  }
  for (const control of rails) {
    control.addEventListener('click', () => {
      const open = control.getAttribute('aria-expanded') === 'false';
      if (open && compactDesk.matches) {
        for (const other of rails.filter(item => item !== control)) setRail(other, false);
      }
      setRail(control, open);
    });
  }
  compactDesk.addEventListener('change', () => {
    if (compactDesk.matches && rails.every(item => item.getAttribute('aria-expanded') === 'true')) {
      setRail(rails[1], false);
    }
  });

  const tabPanels = {brief: 'bottom-brief', flow: 'bottom-flow', notes: 'bottom-notes'};
  const tabs = [...document.querySelectorAll('[data-desk-tab]')];
  for (const tab of tabs) {
    tab.setAttribute('aria-controls', tabPanels[tab.dataset.deskTab]);
    tab.addEventListener('click', () => {
      for (const other of tabs) {
        other.setAttribute('aria-pressed', String(other === tab));
        byId(tabPanels[other.dataset.deskTab]).hidden = other !== tab;
      }
      byId('chat-dock-slot').hidden = tab.dataset.deskTab !== 'brief';
      if (tab.dataset.deskTab === 'brief') {
        if (chatWorkspace.find('meczup')) byId('bottom-brief').hidden = true;
        else studioAction(tab, () => showMeczupChat());
      }
      if (tab.dataset.deskTab === 'flow') refreshBottomFlow();
      if (tab.dataset.deskTab === 'notes') studioAction(tab, refreshNotes);
    });
  }

  byId('bottom-brief').addEventListener('submit', event => {
    event.preventDefault();
    const brief = byId('quick-brief').value.trim();
    if (!brief) return;
    meczupChatDraft = brief;
    studioAction(byId('bottom-brief').querySelector('[type="submit"]'), () => showMeczupChat(brief));
  });
  byId('task-form').addEventListener('reset', () => { byId('quick-brief').value = ''; });

  byId('bottom-file').addEventListener('click', event => studioAction(event.currentTarget, async () => {
    const {works} = await api('/api/eserler');
    const panel = studioSection('Meczup’a dosya bırak');
    panel.append(element('p', 'Bıraktığın dosyalar Meczup Ortak Havuzu’na alınır; Meczup dosya türünü (güfte, şarkı, boyalı kare, Flow klibi, kitap metni) tanır ve ilgili odalarla ajanları koordine eder.', 'studio-message'));
    const work = studioSelect([['__auto__', 'Otomatik yeni eser oluştur (Meczup odaları seçsin)'], ...works.map(item => [item.id, item.title])]);
    if (window.activeFocusWork && works.some(w => w.id === window.activeFocusWork)) work.value = window.activeFocusWork;
    else if (works.length) work.value = works[0].id;
    const file = studioControl('input', {type:'file', multiple:true, required:true});
    const note = studioControl('textarea', {rows:2, maxLength:800, placeholder:'Kısaca ne yapmak istiyorsun? (örn: Güfteyi bestele, 2.5D klip planla ve yayın takvimini çıkar)'});
    const actionHost = element('div', '', 'studio-list');
    const inferFromFile = name => {
      const lower = String(name || '').toLocaleLowerCase('tr');
      if (/\.(wav|mp3|flac|m4a|ogg)$/i.test(lower)) return {kind:'Şarkı', rooms:['Müzisyen', 'Kurgu', 'Redaktör', 'Tasarı', 'social', 'marketing', 'analysis', 'ledger']};
      if (/\.(mp4|mov|webm|mkv|png|jpg|jpeg|webp)$/i.test(lower)) return {kind:'Video', rooms:['Kurgu', 'Müzisyen', 'Redaktör', 'Tasarı', 'social', 'marketing', 'analysis', 'ledger']};
      if (/\.(docx|txt|md|pdf|rtf)$/i.test(lower)) return {kind:'Kitap', rooms:['Redaktör', 'Müzisyen', 'Tasarı', 'Kurgu', 'marketing', 'social', 'analysis', 'mail']};
      return {kind:'Diğer', rooms:['Tasarı', 'Redaktör', 'Kurgu', 'analysis', 'social']};
    };
    const upload = studioForm('Dosyayı Meczup Havuzuna Bırak', async () => {
      const picked = [...file.files];
      if (!picked.length) throw new Error('Önce en az bir dosya seç.');
      let targetWorkId = work.value;
      let targetTitle = works.find(item => item.id === targetWorkId)?.title || '';
      if (!targetWorkId || targetWorkId === '__auto__') {
        const first = picked[0].name;
        const guess = inferFromFile(first);
        targetTitle = first.replace(/\.[^.]+$/, '').slice(0, 90) || 'Yeni eser';
        const created = await api('/api/eser', {title:targetTitle, kind:guess.kind, rooms:guess.rooms});
        targetWorkId = created.id;
      }
      const assetIds = [];
      for (const item of picked) {
        const uploaded = await uploadWorkAsset(targetWorkId, item);
        if (uploaded?.id) assetIds.push(uploaded.id);
      }
      const inspected = await api('/api/hiyerarsi-islem', {
        action:'inspect_files', work:targetWorkId, asset_ids:assetIds
      });
      actionHost.replaceChildren();
      const card = element('section', '', 'studio-record hierarchy-card');
      card.append(
        element('strong', 'Meczup Havuzu · ' + targetTitle + ' (' + picked.length + ' dosya tanındı)'),
        element('p', 'Dosyalar Meczup Ortak Havuzu’na alındı; ilgili odalar ve ajanlarla tek tıkla başlatabilirsin:')
      );
      for (const line of inspected.detected || []) {
        card.append(element('p', '• ' + line, 'sub'));
      }
      const defaultBrief = note.value.trim() || (inspected.suggestions?.[0]?.goal) || ('Eklenen dosyaları (' + picked.map(i => i.name).join(', ') + ') işle ve uçtan uca hazırla.');
      const btns = element('div', '', 'studio-actions-row');
      for (const sug of inspected.suggestions || []) {
        if (sug.action === 'open_cinecode') {
          btns.append(studioButton('🎬 ' + sug.label, async () => {
            const latestWorks = (await api('/api/eserler')).works;
            const wObj = latestWorks.find(w => w.id === targetWorkId);
            if (wObj && typeof showEpisodeStudio === 'function') await showEpisodeStudio(wObj, 'cinecode');
            else if (wObj && typeof showProjectCenter === 'function') await showProjectCenter(wObj);
          }));
        } else if (sug.template) {
          btns.append(studioButton('🚀 ' + sug.label, async () => {
            const briefText = note.value.trim() || sug.goal || defaultBrief;
            const launched = await api('/api/hiyerarsi-islem', {
              action:'launch', request_id:newRequestId(), work:targetWorkId,
              template:sug.template, title:(targetTitle + ' · ' + sug.label).slice(0, 90),
              brief:briefText, route:'meczup', asset_ids:assetIds
            });
            notify('Meczup zinciri başlatıldı: ' + (launched.stages || []).map(s => (roomNames[s.room] || s.room)).join(' → '));
            await showPersonalStudio(targetWorkId);
          }));
        }
      }
      if (!(inspected.suggestions || []).some(s => s.template)) {
        btns.append(studioButton('🚀 Meczup Yönetsin: Uçtan Uca Başlat', async () => {
          const launched = await api('/api/hiyerarsi-islem', {
            action:'launch', request_id:newRequestId(), work:targetWorkId,
            title:(targetTitle + ' · ' + defaultBrief).slice(0, 90),
            brief:defaultBrief, route:'meczup', asset_ids:assetIds
          });
          notify('Meczup zinciri başlatıldı: ' + (launched.stages || []).map(s => (roomNames[s.room] || s.room)).join(' → '));
          await showPersonalStudio(targetWorkId);
        }));
      }
      btns.append(
        studioButton('💬 Meczup’la Sohbette Konuş', async () => {
          if (deskDialog.open) deskDialog.close();
          await showMeczupChat('Eklediğim dosya (' + targetTitle + '): ' + picked.map(i => i.name).join(', ') + '.\n' + defaultBrief);
        }),
        studioButton('📂 Eser Merkezini Aç', async () => {
          const latestWorks = (await api('/api/eserler')).works;
          const wObj = latestWorks.find(w => w.id === targetWorkId);
          if (wObj && typeof showProjectCenter === 'function') await showProjectCenter(wObj);
        })
      );
      card.append(btns);
      actionHost.append(card);
      notify('Dosyalar Meczup Havuzu’na alındı (' + targetTitle + ').');
    });
    upload.form.append(
      studioField('Cihazdan dosya seç', file),
      studioField('Meczup’a kısa not (isteğe bağlı)', note),
      studioField('Bağlanacak eser', work),
      upload.action
    );
    panel.append(upload.form, actionHost);
  }));

  let flowSnapshot = '';
  let flowRequest = false;
  async function refreshBottomFlow() {
    if (flowRequest || !connected || document.hidden || byId('bottom-flow').hidden || deskDialog.open) return;
    flowRequest = true;
    try {
      const {items} = await api('/api/bugun');
      const recent = items.slice(0, 5);
      const snapshot = JSON.stringify(recent);
      const target = byId('bottom-flow-items');
      if (snapshot === flowSnapshot || target.contains(document.activeElement)) return;
      target.replaceChildren(...(recent.length
        ? recent.map(item => studioButton(item.title + ' · ' + item.status, () => openTodayItem(item)))
        : [element('span', 'Bekleyen iş yok.')]));
      flowSnapshot = snapshot;
    } catch (error) {
      byId('bottom-flow-items').textContent = error.message;
      flowSnapshot = '';
    } finally { flowRequest = false; }
  }
  degisinceCalistir(refreshBottomFlow);  // M13: 5 sn yoklama yerine olay
  deskDialog.addEventListener('close', refreshBottomFlow);
  byId('open-workflows').addEventListener('click', event => studioAction(event.currentTarget, async () => {
    const {works} = await api('/api/eserler');
    const panel = studioSection('Ekip akışları');
    if (!works.length) panel.append(studioButton('Eser ekle', showWorks));
    for (const work of works) panel.append(studioButton(work.title, async () => {
      const {assets} = await api(queryPath('/api/eser', {work:work.id}));
      await showCompany(work, assets);
    }));
  }));

  async function refreshNotes() {
    const {notes} = await api('/api/masa-notlari');
    byId('note-list').replaceChildren(...notes.map(note => {
      const row = element('li');
      const remove = studioButton('Sil', async () => {
        if (!await askInline('Bu çalışma notu silinsin mi?', remove, 'Sil', 'Vazgeç')) return;  // M8: sayfa içi onay
        await api('/api/masa-notlari', {action:'delete', id:note.id});
        await refreshNotes();
      });
      remove.setAttribute('aria-label', 'Notu sil: ' + note.text.slice(0, 48));
      row.append(element('span', note.text), remove);
      return row;
    }));
  }
  byId('note-form').addEventListener('submit', event => {
    event.preventDefault();
    const field = byId('note-text');
    const button = event.currentTarget.querySelector('button');
    studioAction(button, async () => {
      await api('/api/masa-notlari', {action:'save', text:field.value});
      field.value = '';
      await refreshNotes();
      field.focus();
    });
  });
}
