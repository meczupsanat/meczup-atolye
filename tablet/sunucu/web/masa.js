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
    const panel = studioSection('Esere dosya ekle');
    if (!works.length) {
      panel.append(studioButton('Eser ekle', showWorks));
      return;
    }
    const work = studioSelect(works.map(item => [item.id, item.title]));
    const file = studioControl('input', {type:'file', required:true});
    const upload = studioForm('Dosyayı kaydet', async () => {
      const picked = file.files[0];
      await uploadWorkAsset(work.value, picked);
      await showWork(work.value);
      notify('Dosya esere eklendi.');
    });
    upload.form.append(studioField('Eser', work), studioField('Cihazdan dosya seç', file), upload.action);
    panel.append(upload.form);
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
  setInterval(refreshBottomFlow, 5000);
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
        if (!window.confirm('Bu çalışma notu silinsin mi?')) return;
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
