'use strict';
// S28 sahip dokunuşu: sahibin her dokunuşu 0 token ile sayılır — nerede (ekran, kart türü), ne için
// (sunucu düğme adından sınıflar; ad saklanmaz), hangi eser/oda/ajan. Yazılan metin, alan değeri ya da
// eser içeriği gitmez. Kabul sihirbazının kendi düğmeleri sayılmaz (ölçümün kendisi).

// M23: onay ve elle iş kartlarının S28 adları tek yerde (masa Bugün, telefon Onay, bildirim satırları aynı adı verir).
// owner_touch.CARD_LABELS ekrandaki karşılıklarını tutar; yeni kart türü ikisine birden eklenir (test denetler).
const S28_CARDS = {
  // Bugün satırı türü (today_queue item.kind)
  team:'oda-teslimi', agent:'ajan-teslimi', publication:'yayin-onayi', production:'uretim-teklifi',
  hierarchy:'son-paket', character_post:'paylasim-onayi', comment:'yorum-onayi', specialist_suggestion:'uzman-onerisi',
  research_pitch:'arastirma-onerisi', skill_growth:'beceri-onerisi', owner_action:'otomasyon-onerisi',
  chat_offer:'sohbet-sorusu', plan_wait:'plan-bekliyor', owner_need:'ajan-ihtiyaci',
  // Telefon Onay kartının anahtar öneki
  paket:'son-paket', soru:'sohbet-sorusu', durdu:'duran-is', teslim:'oda-teslimi', yayin:'yayin-onayi',
  paylasim:'paylasim-onayi', yorum:'yorum-onayi', arastirma:'arastirma-onerisi', uzman:'uzman-onerisi',
  beceri:'beceri-onerisi', ihtiyac:'ajan-ihtiyaci',
};
// Meczup özetindeki bildirim satırı (model_notices kind)
const S28_NOTICES = {price_offer:'fiyat-onerisi', character:'karakter-onerisi', learning:'ogrenme-inisi',
  owner_action:'otomasyon-onerisi', migrated:'model-gecisi'};
const s28Notice = kind => S28_NOTICES[kind] || 'model-bildirimi';

const ownerTouches = [];
let ownerTouchTimer = null;

function ownerTouchCard(target) {
  const card = target.closest('article, li, .today-card, .studio-record, .phone-card, [data-card]');
  if (!card) return {card: '', reason: '', room: '', work: '', agent: '', job: ''};
  const kind = card.dataset.card || [...card.classList].find(c => c !== 'studio-record' && c !== 'sub') ||
    card.tagName.toLowerCase();
  const reason = card.querySelector('.trust-reason');
  const from = [...card.querySelectorAll('p, span, small, strong')].map(n => n.textContent || '')
    .find(text => / → Meczup/.test(text)) || '';
  let room = (card.closest('[data-room]') || {}).dataset?.room || '';
  if (!room && from && typeof roomNames === 'object') {
    const name = from.split(' → ')[0].replace(/\s*\(.*\)\s*$/, '').trim();
    room = Object.keys(roomNames).find(key => roomNames[key] === name) || '';
  }
  return {
    card: String(kind).slice(0, 40),
    reason: reason && /^Her zaman onay/.test(reason.textContent || '') ? 'Her zaman onay' : '',
    room, work: (card.closest('[data-work]') || {}).dataset?.work || '',
    agent: (card.closest('[data-agent]') || {}).dataset?.agent || '',
    job: (card.closest('[data-job]') || {}).dataset?.job || '',
  };
}

function flushOwnerTouches(keepalive) {
  if (ownerTouchTimer) { clearTimeout(ownerTouchTimer); ownerTouchTimer = null; }
  if (typeof arayuzTuruKipi !== 'undefined' && arayuzTuruKipi) { ownerTouches.length = 0; return; }  // tur dokunuşu sahibinki değil
  if (!ownerTouches.length || typeof token === 'undefined' || !token) return;
  const now = Date.now();
  const batch = ownerTouches.splice(0, 200).map(item => ({...item, ago_ms: now - item.at, at: undefined}));
  const headers = {Authorization: 'Bearer ' + token, 'Content-Type': 'application/json'};
  if (isPhone) headers['X-Meczup-Device'] = 'phone';
  fetch('/api/sahip-dokunusu', {method: 'POST', headers, keepalive: !!keepalive,
    body: JSON.stringify({touches: batch})}).catch(() => {});
}

document.addEventListener('click', event => {
  const target = event.target && event.target.closest &&
    event.target.closest('button, summary, a, [role="tab"], [data-tab], input[type="checkbox"], input[type="radio"]');
  if (!target || !event.isTrusted || target.closest('#acceptance-dock')) return;
  const tag = target.matches('[role="tab"], [data-tab]') ? 'tab' : target.tagName.toLowerCase();
  const asli = window.MeczupDil ? MeczupDil.asli : (el, name) => name ? el.getAttribute(name) : el.textContent;
  const label = (asli(target, 'aria-label') || target.dataset.tab || asli(target) || asli(target, 'title') || '')
    .replace(/\s+/g, ' ').trim().slice(0, 60);
  const nav = !!target.closest('nav, .rail, .desk-rail, #room-graph, .phone-tabs');
  const card = ownerTouchCard(target);
  let room = card.room;
  if (!room && typeof selectedRoom === 'string' && selectedRoom !== 'Meczup' &&
      document.getElementById('desk-dialog')?.open) room = selectedRoom;
  ownerTouches.push({at: Date.now(), tag, label, nav, screen: atelierScreenName(), ...card, room});
  if (ownerTouches.length >= 40) flushOwnerTouches(false);
  else if (!ownerTouchTimer) ownerTouchTimer = setTimeout(() => flushOwnerTouches(false), 20000);
}, true);

document.addEventListener('visibilitychange', () => {
  if (document.visibilityState === 'hidden') flushOwnerTouches(true);
});
