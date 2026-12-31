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
    if (open) chatWorkspace.raise(control.parentElement);  // açık oda sohbeti panelin üstünü kapatmaz
    else control.parentElement.style.zIndex = '';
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

  // Android'in geri hareketi (19, ADR-055): en üstte açık olanı kapatır, kapattıysa true. Hiçbir şey açık değilse uygulama
  // arkaya gider. Kendi kapatma yollarını kullanır; onay sorusu "hayır" sayılır, yazılan söz kutusunda kalır.
  window.atolyeBack = () => {
    const shown = selector => [...document.querySelectorAll(selector)].filter(node => node.getClientRects().length).pop();
    const click = selector => { const node = shown(selector); node?.click(); return Boolean(node); };
    if (click('.result-video-screen button')) return true;
    const question = shown('.inline-confirm');
    if (question) { question.dispatchEvent(new Event('inline-cancel')); return true; }
    const modal = shown('dialog[open]:not(#desk-dialog)');
    if (modal) { modal.close(); return true; }
    const menu = shown('.chat-context-menu, .chat-selection-menu, .chat-context-choice');
    if (menu) {
      if (menu.matches('.chat-context-choice')) menu.closest('form').querySelector('.chat-context-chip').click();
      else menu.hidden = true;
      return true;
    }
    if (click('[aria-label="Seçimi bırak"]')) return true;
    const top = [...document.querySelectorAll('#desk-dialog[open], #desk-bottom.is-open, .chat-frame:not(.is-docked, .is-minimized)')]
      .sort((a, b) => Number(a.style.zIndex) - Number(b.style.zIndex)).pop();
    if (top) {
      const settings = top.querySelector('.chat-settings[open]');
      if (settings) settings.open = false;
      else if (top === chatBox) chatWorkspace.meczupWindow(false);
      else if (top === deskDialog) (shown('#desk-content > :not([hidden]) > .studio-back-btn') || byId('desk-close')).click();
      else top.querySelector('.chat-window-controls button:last-child').click();
      return true;
    }
    const rail = [...rails].reverse().find(item => item.getAttribute('aria-expanded') === 'true');
    if (rail) { setRail(rail, false); return true; }
    if (chosenAgent) { closeAgent(true); return true; }
    if (selectedRoom !== 'Meczup') { selectRoom('Meczup', true); return true; }
    return click('#acceptance-pill[aria-expanded="true"]');
  };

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
