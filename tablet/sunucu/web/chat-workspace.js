'use strict';

// Each conversation owns its DOM, draft and pending requests independently.
const chatWorkspace = (() => {
  const entries = new Map();
  let zIndex = 40;
  const layer = element('div', '', 'chat-window-layer');
  layer.id = 'chat-window-layer';
  document.body.append(layer);

  // S9: telefonda Meczup sohbeti masadaki aynı bileşen; yalnız yeri telefonun sohbet alanı.
  const dockSlot = () => (typeof isPhone !== 'undefined' && isPhone && byId('phone-chat-host')) || byId('chat-dock-slot');

  function focus(entry, autoFocus = true) {
    if (entry.docked && !(typeof isPhone !== 'undefined' && isPhone)) {
      byId('chat-dock-slot').hidden = false;
      byId('bottom-brief').hidden = true;
      byId('bottom-flow').hidden = true;
      byId('bottom-notes').hidden = true;
      for (const tab of document.querySelectorAll('[data-desk-tab]')) {
        tab.setAttribute('aria-pressed', String(tab.dataset.deskTab === 'brief'));
      }
    }
    entry.frame.style.zIndex = String(++zIndex);
    entry.body.hidden = false;
    entry.frame.classList.remove('is-minimized');
    entry.tab.setAttribute('aria-pressed', 'true');
    if (autoFocus) entry.frame.querySelector('textarea[data-chat-input]')?.focus({preventScroll:true});
  }

  function find(key, seed = '', autoFocus = true) {
    const entry = entries.get(key);
    if (!entry) return null;
    focus(entry, autoFocus);
    if (seed) {
      const input = entry.frame.querySelector('textarea[data-chat-input]');
      if (input) {
        input.value = seed;
        input.dispatchEvent(new Event('input', {bubbles:true}));
      }
    }
    return entry;
  }

  function begin(key, title, docked = false, activate = true, autoFocus = true) {
    let entry = entries.get(key);
    if (!entry) {
      const frame = element('section', '', 'chat-frame' + (docked ? ' is-docked' : ''));
      frame.dataset.conversationKey = key;
      frame.setAttribute('role', 'dialog');
      frame.setAttribute('aria-label', title + ' sohbeti');
      frame.setAttribute('aria-modal', 'false');
      const titlebar = element('header', '', 'window-titlebar');
      const label = element('h2', title);
      const controls = element('div', '', 'chat-window-controls');
      const minimize = button('−', () => {
        const minimized = !body.hidden;
        body.hidden = minimized;
        frame.classList.toggle('is-minimized', minimized);
        tab.setAttribute('aria-pressed', String(!minimized));
      });
      minimize.setAttribute('aria-label', title + ' sohbetini küçült');
      const syncSessionTabs = () => {
        const tabsBar = byId('chat-session-tabs');
        if (tabsBar) tabsBar.classList.toggle('has-multiple', entries.size > 1);
      };
      const close = button('×', () => {
        entries.delete(key);
        frame.remove();
        tab.remove();
        syncSessionTabs();
        if (docked) byId('bottom-brief').hidden = false;
      });
      close.setAttribute('aria-label', title + ' sohbetini kapat');
      controls.append(minimize, close);
      titlebar.append(label, controls);
      const body = element('div', '', 'chat-window-body');
      const tab = button(title, () => focus(entry));
      tab.className = 'chat-session-tab';
      tab.setAttribute('aria-pressed', 'true');
      byId('chat-session-tabs').append(tab);
      entry = {frame, body, tab, titlebar, docked};
      entries.set(key, entry);
      syncSessionTabs();
      frame.append(titlebar, body);
      frame.addEventListener('pointerdown', () => { frame.style.zIndex = String(++zIndex); });
      if (docked && dockSlot() !== byId('chat-dock-slot')) {
        dockSlot().append(frame);
      } else if (docked) {
        byId('chat-dock-slot').append(frame);
        byId('bottom-brief').hidden = true;
        installDockResize(frame);
      } else {
        layer.append(frame);
        const offset = (entries.size % 5) * 24;
        frame.style.setProperty('--chat-start-left', Math.max(8, window.innerWidth - Math.min(560, window.innerWidth - 16) - 24 - offset) + 'px');
        frame.style.setProperty('--chat-start-top', (80 + offset) + 'px');
        entry.geometry = adjustableWindow(frame, {
          titlebar, namespace:'conversation-' + key, minimum:{width:300, height:280}
        });
        entry.geometry.use('conversation');
      }
    }
    if (activate) focus(entry, autoFocus);
    const panel = element('section', '', 'chat-panel');
    // Existing conversation code moves this heading into its settings header.
    const heading = element('h2', title);
    heading.hidden = true;
    panel.append(heading);
    entry.body.replaceChildren(panel);
    return panel;
  }

  function installDockResize(frame) {
    const handle = element('div', '', 'chat-dock-resize');
    handle.tabIndex = 0;
    handle.setAttribute('role', 'separator');
    handle.setAttribute('aria-label', 'Meczup sohbet alanının yüksekliği');
    handle.setAttribute('aria-orientation', 'horizontal');
    frame.prepend(handle);
    let gesture = null;
    const paint = value => {
      const height = Math.max(118, Math.min(value, window.innerHeight * 0.65));
      frame.style.setProperty('--chat-dock-height', height + 'px');
      handle.setAttribute('aria-valuenow', String(Math.round(height)));
    };
    try {
      const saved = Number(localStorage.getItem('meczup-chat-dock-height'));
      if (saved > 0) paint(saved);
    } catch {}
    const save = () => {
      try { localStorage.setItem('meczup-chat-dock-height', String(frame.offsetHeight)); } catch {}
    };
    handle.addEventListener('pointerdown', event => {
      if (event.button !== 0) return;
      event.preventDefault();
      gesture = {id:event.pointerId, y:event.clientY, height:frame.offsetHeight};
      frame.classList.add('user-sized');  // S12 (a): elle boyutlandırma boş sohbet daralmasını geçersiz kılar
      frame.classList.remove('is-minimized');
      frame.querySelector('.chat-window-body').hidden = false;
      handle.setPointerCapture(event.pointerId);
    });
    handle.addEventListener('pointermove', event => {
      if (gesture?.id === event.pointerId) paint(gesture.height + gesture.y - event.clientY);
    });
    for (const name of ['pointerup', 'pointercancel', 'lostpointercapture']) {
      handle.addEventListener(name, () => { if (gesture) save(); gesture = null; });
    }
    handle.addEventListener('keydown', event => {
      if (!['ArrowUp', 'ArrowDown'].includes(event.key)) return;
      event.preventDefault();
      frame.classList.add('user-sized');
      paint(frame.offsetHeight + (event.key === 'ArrowUp' ? 32 : -32));
      save();
    });
    window.addEventListener('resize', () => {
      // Boş ve elle boyutlanmamış sohbetin dar yüksekliği kaydedilmez; ilk mesajdan sonra normal boy döner.
      const autoEmpty = frame.classList.contains('is-empty') && !frame.classList.contains('user-sized');
      if (!frame.classList.contains('is-minimized') && !autoEmpty) paint(frame.offsetHeight);
    });
  }

  return {find, begin, has:key => entries.has(key), raise:node => { node.style.zIndex = String(++zIndex); }};
})();

// Mesajdan talimata (S12 devamı, 3 Aralık kullanıcı kararı): fazladan kalıcı düğme yok.
// * Her mesajın altında soluk ama hep görünür sıra: Kopyala · Seslendir · Talimata çevir · Seç ("⋯" yerine).
// * Tek mesaj: "Talimata çevir" tek dokunuşla başlatır; altına "Geri al" düşer.
// * Çok mesaj: dokunmatikte "Seç" ya da uzun basma; fare/klavyede Ctrl+tık tek tek, Shift+tık aralık; Esc bırakır.
//   En az biri seçilince geçici şerit: "N mesaj · Derle · Talimata çevir"; seçim bitince kaybolur.
// * Mesaj içinden parça: dokunmatikte metni seçince "Parçaya ekle"; klavyede Ctrl ile sürükleyerek seçim.
//   Parçalar altınla işaretlenir; şerit "N parça · Derle · Talimata çevir".
// * Sağ tık: Talimata çevir / Derle / Kopyala.
const chatTools = (() => {
  const registry = new WeakMap();
  let active = null;
  let lastPointer = 'mouse';
  const menu = element('div', '', 'chat-context-menu');
  menu.setAttribute('role', 'menu');
  menu.setAttribute('aria-label', 'Mesaj işlemleri');
  menu.hidden = true;
  const textBar = element('div', '', 'chat-selection-menu');
  textBar.setAttribute('role', 'toolbar');
  textBar.setAttribute('aria-label', 'Seçili sohbet metni');
  textBar.hidden = true;
  document.body.append(menu, textBar);

  function place(node, x, y) {
    node.hidden = false;
    const rect = node.getBoundingClientRect();
    node.style.left = Math.max(8, Math.min(x, window.innerWidth - rect.width - 8)) + 'px';
    node.style.top = Math.max(8, Math.min(y, window.innerHeight - rect.height - 8)) + 'px';
  }

  function fill(node, actions, role) {
    node.replaceChildren();
    for (const action of actions) {
      const control = studioButton(action.label, async () => {
        node.hidden = true;
        await action.run();
      });
      if (role) control.setAttribute('role', role);
      node.append(control);
    }
  }

  async function copyText(text) {
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      const area = element('textarea');
      area.value = text;
      area.setAttribute('readonly', '');
      area.style.position = 'fixed';
      area.style.opacity = '0';
      document.body.append(area);
      area.select();
      document.execCommand('copy');
      area.remove();
    }
    notify('Kopyalandı.');
  }

  let speaking = null;
  function speak(text, control) {
    if (!('speechSynthesis' in window)) throw new Error('Bu cihazda seslendirme kullanılamıyor.');
    const wasMine = speaking === control;
    window.speechSynthesis.cancel();
    if (speaking) speaking.textContent = 'Seslendir';
    speaking = null;
    if (wasMine) return;
    const utterance = new SpeechSynthesisUtterance(text.slice(0, 4000));
    utterance.lang = 'tr-TR';
    utterance.onend = utterance.onerror = () => {
      if (speaking === control) { control.textContent = 'Seslendir'; speaking = null; }
    };
    window.speechSynthesis.speak(utterance);
    control.textContent = 'Durdur';
    speaking = control;
  }

  function selectedTextIn(node) {
    const selection = window.getSelection();
    if (!selection || !selection.rangeCount || selection.isCollapsed) return null;
    if (!node.contains(selection.anchorNode) || !node.contains(selection.focusNode)) return null;
    const text = selection.toString().trim();
    return text ? {text:text.slice(0, 4000), range:selection.getRangeAt(0).cloneRange()} : null;
  }

  function conversation(options) {
    const messages = [];
    const picked = new Map();
    const parts = [];
    let anchor = -1;
    let selecting = false;
    const strip = element('div', '', 'chat-select-strip');
    strip.setAttribute('role', 'region');
    strip.setAttribute('aria-label', 'Seçili mesajlar');
    strip.hidden = true;
    const stripLabel = element('span', '', 'chat-select-count');
    stripLabel.setAttribute('aria-live', 'polite');
    const extra = element('div', '', 'chat-select-extra');
    const draft = element('section', '', 'chat-compile');
    draft.setAttribute('aria-label', 'Derlenen talimat');
    draft.hidden = true;
    const conv = {strip, draft, items, clear, message, convert:run, compile, askWork, addPart, setParts, setPicked};

    function idOf(meta) { return meta.key || meta.turn + '|' + meta.side; }

    function items() {
      return [...picked.values()].map(m => ({turn:m.turn, side:m.side, text:m.text}))
        .concat(parts.map(part => ({turn:part.turn, side:part.side, text:part.text})));
    }

    function paint() {
      for (const entry of messages) {
        const on = picked.has(idOf(entry));
        entry.container.classList.toggle('is-picked', on);
        entry.pick.setAttribute('aria-pressed', String(on));
        entry.pick.textContent = on ? 'Seçildi' : 'Seç';
      }
      const count = picked.size, pieces = parts.length;
      strip.hidden = !(count || pieces);
      if (!count && !pieces) {
        selecting = false;
        extra.replaceChildren();
      }
      stripLabel.textContent = [count ? count + ' mesaj' : '', pieces ? pieces + ' parça' : ''].filter(Boolean).join(' · ');
      for (const entry of messages) entry.container.classList.toggle('is-selecting', selecting);
      options.onPartsChange?.(parts.map(part => ({...part})));
      options.onPickedChange?.([...picked.keys()]);
    }

    function toggle(entry, force) {
      const key = idOf(entry);
      const on = force ?? !picked.has(key);
      if (on) {
        if (picked.size + parts.length >= 16 && !picked.has(key)) { notify('En fazla 16 mesaj ya da parça seç.', true); return; }
        picked.set(key, entry);
      } else picked.delete(key);
      anchor = messages.indexOf(entry);
      active = conv;
      paint();
    }

    function range(entry) {
      const end = messages.indexOf(entry);
      const start = anchor < 0 ? end : anchor;
      const [from, to] = start <= end ? [start, end] : [end, start];
      for (const item of messages.slice(from, to + 1)) {
        if (picked.size + parts.length >= 16) break;
        picked.set(idOf(item), item);
      }
      active = conv;
      paint();
    }

    function unmark(part) {
      const mark = part.mark;
      if (mark?.isConnected) {
        mark.replaceWith(...mark.childNodes);
        mark.parentNode?.normalize?.();
      }
    }

    function addPart(entry, text, rangeObject = null) {
      if (!text) return;
      if (parts.some(part => part.turn === entry.turn && part.side === entry.side && part.text === text)) return;
      if (picked.size + parts.length >= 16) { notify('En fazla 16 mesaj ya da parça seç.', true); return; }
      let mark = null;
      if (rangeObject) {
        try {
          mark = element('mark', '', 'chat-part');
          rangeObject.surroundContents(mark);
        } catch { mark = null; }
      }
      parts.push({turn:entry.turn, side:entry.side, text, mark});
      window.getSelection()?.removeAllRanges();
      textBar.hidden = true;
      active = conv;
      paint();
    }

    // Sohbet yeniden çizilince (yeni haber, gönderim sonu) seçili mesajlar da parçalar gibi geri gelir.
    function setPicked(keys) {
      for (const entry of messages) if (keys.includes(idOf(entry))) picked.set(idOf(entry), entry);
      paint();
    }

    function setParts(saved) {
      for (const part of parts) unmark(part);
      parts.length = 0;
      for (const part of saved || []) {
        const entry = messages.find(item => item.turn === part.turn && (!part.side || item.side === part.side) &&
          item.text.includes(part.text));
        if (!entry) continue;
        let mark = null;
        const textNode = [...entry.node.childNodes].find(child => child.nodeType === 3 && child.data.includes(part.text));
        if (textNode) {
          const r = document.createRange();
          const at = textNode.data.indexOf(part.text);
          r.setStart(textNode, at);
          r.setEnd(textNode, at + part.text.length);
          mark = element('mark', '', 'chat-part');
          try { r.surroundContents(mark); } catch { mark = null; }
        }
        parts.push({turn:entry.turn, side:entry.side, text:part.text, mark});
      }
      paint();
    }

    function clear() {
      picked.clear();
      for (const part of parts) unmark(part);
      parts.length = 0;
      anchor = -1;
      selecting = false;
      paint();
    }

    async function run(chosen, more = {}) {
      if (!chosen.length) throw new Error('Önce bir mesaj seç.');
      await options.convert(chosen, more);
      draft.hidden = true;
      draft.replaceChildren();
      clear();
    }

    async function compile(chosen) {
      if (!chosen.length) throw new Error('Önce bir mesaj seç.');
      const result = await options.compile(chosen);
      const text = studioControl('textarea', {rows:4, maxLength:4000, value:result.draft});
      text.setAttribute('aria-label', 'Derlenen talimat');
      const children = [];
      if (result.note) children.push(element('p', result.note, 'chat-compile-note'));
      children.push(element('p', result.method + ' · düzeltip çalıştır.', 'chat-compile-method'), text);
      const actions = element('div', '', 'chat-compile-actions');
      const go = studioButton('Çalıştır', () => run(chosen, {text:text.value}));
      go.classList.add('primary');
      actions.append(go, ...(options.draftActions?.(chosen, () => text.value) || []),
        studioButton('Vazgeç', () => { draft.hidden = true; draft.replaceChildren(); }));
      children.push(actions);
      draft.replaceChildren(...children);
      draft.hidden = false;
      text.focus();
    }

    // Eseri çıkarılamayan talimat: şeritte tek satır soru (son eser · başka eser · yeni eser / araştırma).
    // ``choice`` sunucunun work_choice yanıtı ya da eski biçimde eser listesi; done({work}|{work_choice}).
    function askWork(choice, done) {
      const normalized = Array.isArray(choice) ? {works:choice, last:null} : choice;
      const line = workChoiceLine(normalized, picked => done(picked));
      extra.replaceChildren(line);
      strip.hidden = false;
      if (!picked.size && !parts.length) stripLabel.textContent = 'Eser seç';
    }

    function targets(entry) {
      const chosen = items();
      if (chosen.length && (picked.has(idOf(entry)) || parts.some(part => part.turn === entry.turn))) return chosen;
      const inside = selectedTextIn(entry.node);
      return [{turn:entry.turn, side:entry.side, text:inside ? inside.text : entry.text}];
    }

    function message(node, meta, container = node.parentElement) {
      const entry = {...meta, node, container};
      registry.set(node, {conv, entry});
      node.classList.add('chat-selectable');
      const row = element('div', '', 'chat-tools');
      row.setAttribute('role', 'group');
      row.setAttribute('aria-label', (meta.speaker || 'Mesaj') + ' mesajı araçları');
      const copy = studioButton('Kopyala', () => copyText(entry.text));
      const say = studioButton('Seslendir', () => speak(entry.text, say));
      const convert = studioButton('Talimata çevir', () => run([{turn:entry.turn, side:entry.side, text:entry.text}]));
      const pick = studioButton('Seç', () => { selecting = true; toggle(entry); });
      pick.setAttribute('aria-pressed', 'false');
      entry.pick = pick;
      row.append(copy, say, convert, pick);
      messages.push(entry);

      container.addEventListener('mousedown', event => {
        if (event.shiftKey && event.button === 0) event.preventDefault();  // Shift+tık metin seçimini uzatmasın
      });
      container.addEventListener('click', event => {
        if (event.target.closest('button, a, select, textarea, input, summary')) return;
        if (entry.suppressClick) { entry.suppressClick = false; return; }
        if (event.shiftKey) { event.preventDefault(); range(entry); return; }
        if (event.ctrlKey || event.metaKey) {
          const inside = selectedTextIn(node);
          if (inside) addPart(entry, inside.text, inside.range);  // Ctrl + sürükleme = parça
          else toggle(entry);
          return;
        }
        if (selecting && !selectedTextIn(node)) toggle(entry);
      });
      // Dokunmatik: uzun basma mesajı seçer (metin seçimi başladıysa ona dokunmaz).
      let hold = null, origin = null;
      container.addEventListener('pointerdown', event => {
        lastPointer = event.pointerType;
        if (event.pointerType !== 'touch' || event.target.closest('button, a, select, textarea, input')) return;
        origin = {x:event.clientX, y:event.clientY};
        hold = setTimeout(() => {
          hold = null;
          if (selectedTextIn(node)) return;
          selecting = true;
          entry.suppressClick = true;
          toggle(entry, true);
          navigator.vibrate?.(12);
        }, 550);
      });
      const cancel = () => { if (hold) clearTimeout(hold); hold = null; };
      container.addEventListener('pointermove', event => {
        if (hold && origin && Math.hypot(event.clientX - origin.x, event.clientY - origin.y) > 10) cancel();
      });
      for (const name of ['pointerup', 'pointercancel', 'pointerleave']) container.addEventListener(name, cancel);
      node.addEventListener('contextmenu', event => {
        event.preventDefault();
        if (lastPointer === 'touch') return;  // uzun basma yukarıda seçim yapar
        const chosen = targets(entry);
        fill(menu, [
          {label:'Talimata çevir', run:() => run(chosen)},
          {label:'Derle', run:() => compile(chosen)},
          {label:'Kopyala', run:() => copyText(chosen.map(item => item.text).join('\n\n'))}
        ], 'menuitem');
        place(menu, event.clientX, event.clientY);
        menu.querySelector('button')?.focus();
      });
      return row;
    }

    const derle = studioButton('Derle', () => compile(items()));
    const convertAll = studioButton('Talimata çevir', () => run(items()));
    convertAll.classList.add('primary');
    const release = studioButton('Bırak', () => clear());
    release.setAttribute('aria-label', 'Seçimi bırak');
    strip.append(stripLabel, derle, convertAll, release, extra);
    return conv;
  }

  document.addEventListener('selectionchange', () => {
    const selection = window.getSelection();
    const node = selection?.anchorNode?.parentElement?.closest('.chat-selectable');
    const found = node && registry.get(node);
    if (!found) return;
    const inside = selectedTextIn(node);
    if (!inside) return;
    const {conv, entry} = found;
    const rect = inside.range.getBoundingClientRect();
    fill(textBar, [
      {label:'Parçaya ekle', run:() => {
        const again = selectedTextIn(node);
        conv.addPart(entry, again ? again.text : inside.text, again ? again.range : null);
      }},
      {label:'Talimata çevir', run:() => conv.convert([{turn:entry.turn, side:entry.side, text:inside.text}])}
    ]);
    place(textBar, rect.left, rect.bottom + 6);
  });
  document.addEventListener('pointerdown', event => {
    if (!menu.contains(event.target)) menu.hidden = true;
    if (!textBar.contains(event.target)) textBar.hidden = true;
  });
  document.addEventListener('keydown', event => {
    if (event.key !== 'Escape') return;
    menu.hidden = true;
    textBar.hidden = true;
    if (active && active.items().length) active.clear();
  });

  return {conversation, copyText};
})();
