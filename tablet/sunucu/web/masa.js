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

  // L20: ana ekran oda haritası. Altında tek satır yazma alanı durur; sohbet, sahip açınca haritanın üstünde pencere olur.
  const tabs = [...document.querySelectorAll('[data-desk-tab]')];
  for (const tab of tabs) {
    tab.setAttribute('aria-controls', tab.dataset.deskTab === 'brief' ? 'chat-dock-slot' : 'bottom-notes');
    tab.addEventListener('click', () => {
      const brief = tab.dataset.deskTab === 'brief';
      for (const other of tabs) other.setAttribute('aria-pressed', String(other === tab));
      byId('chat-dock-slot').hidden = !brief;
      byId('bottom-notes').hidden = brief;
      if (brief) { if (!chatWorkspace.find('meczup', '', false)) studioAction(tab, () => showMeczupChat()); }
      else studioAction(tab, refreshNotes);
    });
  }

  const chatBox = byId('desk-bottom');
  adjustableWindow(chatBox, {
    titlebar: chatBox.querySelector('.window-titlebar'), namespace: 'meczup-sohbet', minimum: {width: 340, height: 320}
  }).use('acik');
  byId('meczup-peek').addEventListener('click', () => { byId('meczup-peek').blur(); chatWorkspace.meczupWindow(true); });
  byId('meczup-close').addEventListener('click', () => chatWorkspace.meczupWindow(false));
  chatBox.addEventListener('keydown', event => {
    if (event.key !== 'Escape' || event.defaultPrevented || !chatBox.classList.contains('is-open')) return;
    if (chatBox.querySelector('.inline-confirm, .is-picked, .chat-settings[open]')) return;  // Esc önce seçimi ve ayarı bırakır
    event.stopPropagation();
    chatWorkspace.meczupWindow(false);
    byId('meczup-peek').focus({preventScroll: true});
  });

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
