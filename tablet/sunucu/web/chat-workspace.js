'use strict';

// Each conversation owns its DOM, draft and pending requests independently.
const chatWorkspace = (() => {
  const entries = new Map();
  let zIndex = 40;
  const layer = element('div', '', 'chat-window-layer');
  layer.id = 'chat-window-layer';
  document.body.append(layer);

  function focus(entry, autoFocus = true) {
    if (entry.docked) {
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
      if (docked) {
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

// Selection actions keep the exact chosen text even after focus moves to a menu.
const chatSelection = (() => {
  const sources = new WeakMap();
  const toolbar = element('div', '', 'chat-selection-menu');
  toolbar.setAttribute('role', 'toolbar');
  toolbar.setAttribute('aria-label', 'Seçili sohbet metni');
  toolbar.hidden = true;
  document.body.append(toolbar);

  function open(actions, text, x, y) {
    toolbar.replaceChildren();
    for (const action of actions) {
      const control = studioButton(action.label, async () => {
        await action.run(text);
        toolbar.hidden = true;
      });
      toolbar.append(control);
    }
    toolbar.hidden = false;
    const rect = toolbar.getBoundingClientRect();
    toolbar.style.left = Math.max(8, Math.min(x, window.innerWidth - rect.width - 8)) + 'px';
    toolbar.style.top = Math.max(8, Math.min(y, window.innerHeight - rect.height - 8)) + 'px';
  }

  document.addEventListener('selectionchange', () => {
    const selection = window.getSelection();
    const text = selection?.toString().trim();
    const node = selection?.anchorNode?.parentElement?.closest('.chat-selectable');
    if (!text || !node || !node.contains(selection.focusNode) || !sources.has(node)) return;
    const rect = selection.getRangeAt(0).getBoundingClientRect();
    open(sources.get(node), text.slice(0,4000), rect.left, rect.bottom + 6);
  });
  document.addEventListener('pointerdown', event => {
    if (!toolbar.contains(event.target)) toolbar.hidden = true;
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape') toolbar.hidden = true;
  });

  return (node, actions) => {
    node.classList.add('chat-selectable');
    sources.set(node, actions);
    node.addEventListener('contextmenu', event => {
      event.preventDefault();
      open(actions, chosenTextFrom(node, node.textContent), event.clientX, event.clientY);
    });
    const menu = element('details', '', 'chat-message-menu');
    const summary = element('summary', '⋯');
    summary.setAttribute('aria-label', 'Mesaj seçenekleri');
    menu.append(summary);
    for (const action of actions) menu.append(studioButton(action.label, () =>
      action.run(chosenTextFrom(node, node.textContent))));
    return menu;
  };
})();
