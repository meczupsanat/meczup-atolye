// Atölye'nin çizgi simgeleri (Tur 6, Ö3). Tek kalem: 24 birimlik kare, 1,7 çizgi, yuvarlak uç; rengi yazının rengidir. Harf ya da yazı
// tipi işareti kullanılmaz: aynı işaret her tablette başka görünüyor, bir kısmından odanın ne yaptığı anlaşılmıyordu.
const SIMGE = {
  kopyala: '<rect x="8" y="8" width="11" height="12" rx="2"/><path d="M5 15V6a2 2 0 0 1 2-2h8"/>',
  seslendir: '<path d="M4 10v4h3.5L12 18V6L7.5 10z"/><path d="M15.5 9.5a4 4 0 0 1 0 5M18 7a7.5 7.5 0 0 1 0 10"/>',
  durdur: '<rect x="7" y="7" width="10" height="10" rx="1.5"/>',
  talimat: '<path d="M4 7h9M4 12h6M4 17h5"/><path d="M13 16.5h7M17 13l3.5 3.5L17 20"/>',
  sec: '<rect x="4.5" y="4.5" width="15" height="15" rx="3"/>',
  secili: '<rect x="4.5" y="4.5" width="15" height="15" rx="3"/><path d="M8.5 12.2l2.5 2.5 4.8-5.4"/>',
  dosya: '<path d="M18.5 11.5l-6.6 6.6a4 4 0 0 1-5.7-5.7l7.3-7.3a2.7 2.7 0 0 1 3.8 3.8l-7.2 7.2a1.3 1.3 0 0 1-1.9-1.9l6.2-6.2"/>',
  ayar: '<path d="M4 7h9M18 7h2M4 17h2M11 17h9"/><circle cx="15.5" cy="7" r="2.3"/><circle cx="8.5" cy="17" r="2.3"/>',
  mikrofon: '<rect x="9" y="3.5" width="6" height="11" rx="3"/><path d="M5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v3"/>',
  harita: '<circle cx="12" cy="12" r="2.6"/><circle cx="5" cy="6" r="1.7"/><circle cx="19" cy="6" r="1.7"/><circle cx="5" cy="18" r="1.7"/><circle cx="19" cy="18" r="1.7"/><path d="M10 10.2L6.3 7.1M14 10.2l3.7-3.1M10 13.8l-3.7 3.1M14 13.8l3.7 3.1"/>',
  // Odalar, ajanlar ve eser türleri
  yazi: '<path d="M20 4c-7 .6-12 5-13.4 12.6L6 20"/><path d="M20 4c.4 6.4-3.4 11.3-10.6 12.2M6.6 16.6L14 10"/>',
  muzik: '<circle cx="7" cy="17.5" r="2.5"/><circle cx="17" cy="15.5" r="2.5"/><path d="M9.5 17.5V6.5l10-2v11M9.5 10l10-2"/>',
  kurgu: '<rect x="3.5" y="9" width="17" height="11" rx="1.8"/><path d="M3.7 8.8l-.6-2.4 15.8-4.2.6 2.4zM8 5.1l1.7 2.1M13 3.8l1.7 2.1"/><path d="M10.5 12.2v4.6l4-2.3z"/>',
  tasari: '<circle cx="12" cy="5" r="1.8"/><path d="M11.2 6.7L5.5 20M12.8 6.7L18.5 20M7.6 15.2c2.8 1.7 6 1.7 8.8 0"/>',
  sosyal: '<path d="M4 5h11a1.5 1.5 0 0 1 1.5 1.5v6A1.5 1.5 0 0 1 15 14H9l-3.5 3v-3H4a1.5 1.5 0 0 1-1.5-1.5v-6A1.5 1.5 0 0 1 4 5z"/><path d="M19 9h1a1.5 1.5 0 0 1 1.5 1.5V16a1.5 1.5 0 0 1-1.5 1.5h-1V20l-3-2.5h-3.5"/>',
  pazarlama: '<path d="M4 10v4h3.5L17 18.5v-13L7.5 10z"/><path d="M7.5 14l1.3 5.5h2.4L10 15.2M20 10v4"/>',
  posta: '<rect x="3.5" y="5.5" width="17" height="13" rx="1.8"/><path d="M4 7l8 6.2L20 7"/>',
  muhasebe: '<path d="M6 3.5h12v17l-2-1.4-2 1.4-2-1.4-2 1.4-2-1.4-2 1.4z"/><path d="M9 8h6M9 11.5h6M9 15h3.5"/>',
  finans: '<path d="M3.5 17l5.5-5.5 3.5 3.5L20 7.5"/><path d="M15 7h5.5v5.5"/>',
  analiz: '<path d="M4 20h16M7 20v-6M12 20V6M17 20v-9"/>',
  dize: '<path d="M5 6h9M5 10h13M5 14h7M5 18h10"/>',
  kitap: '<path d="M12 6.5C10 5 7 4.5 3.5 5v13.5c3.5-.5 6.5 0 8.5 1.5 2-1.5 5-2 8.5-1.5V5C17 4.5 14 5 12 6.5zM12 6.5V20"/>',
  kalem: '<path d="M4 20l1-4.2L16.2 4.6a1.8 1.8 0 0 1 2.6 0l.6.6a1.8 1.8 0 0 1 0 2.6L8.2 19z"/><path d="M14.5 6.3l3.2 3.2"/>',
  denetle: '<path d="M4 6h10M4 10.5h7M4 15h5"/><path d="M12 16.5l3 3 6-7"/>',
  sayfa: '<rect x="4" y="3.5" width="16" height="17" rx="1.6"/><path d="M4 8h16M10 8v12.5"/>',
  mikser: '<path d="M6 4v9M6 17v3M12 4v3M12 11v9M18 4v10M18 18v2"/><circle cx="6" cy="15" r="2"/><circle cx="12" cy="9" r="2"/><circle cx="18" cy="16" r="2"/>',
  dalga: '<path d="M3.5 11v2M7 8v8M10.5 4.5v15M14 8.5v7M17.5 6v12M21 11v2"/>',
  plak: '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="2.2"/><path d="M12 6.5a5.5 5.5 0 0 1 5.5 5.5"/>',
  palet: '<path d="M12 3.5a8.5 8.5 0 1 0 0 17c1.5 0 2-1 1.6-2.2-.5-1.5.4-2.8 2-2.8h2A2.9 2.9 0 0 0 20.5 12c0-4.7-3.8-8.5-8.5-8.5z"/><path d="M8 9.5h.01M12 7.5h.01M16 9.5h.01M7.3 13.5h.01" stroke-width="2.4"/>',
  goz: '<path d="M4 8V5.5A1.5 1.5 0 0 1 5.5 4H8M16 4h2.5A1.5 1.5 0 0 1 20 5.5V8M20 16v2.5a1.5 1.5 0 0 1-1.5 1.5H16M8 20H5.5A1.5 1.5 0 0 1 4 18.5V16"/><path d="M6.5 12c3-4.3 8-4.3 11 0-3 4.3-8 4.3-11 0z"/><circle cx="12" cy="12" r="1.4"/>',
  makas: '<circle cx="6" cy="6.5" r="2.5"/><circle cx="6" cy="17.5" r="2.5"/><path d="M8.1 7.9L20 17M8.1 16.1L20 7"/>',
  liste: '<path d="M4 6.5l1.5 1.5L8 5M4 12.5l1.5 1.5L8 11M4 18.5L5.5 20 8 17M11.5 6.5H20M11.5 12.5H20M11.5 18.5H20"/>',
  ara: '<circle cx="10.5" cy="10.5" r="6"/><path d="M15 15l5.5 5.5"/>',
  agac: '<circle cx="12" cy="5" r="2"/><circle cx="5" cy="18.5" r="2"/><circle cx="12" cy="18.5" r="2"/><circle cx="19" cy="18.5" r="2"/><path d="M12 7v9.5M5 16.5V12h14v4.5"/>',
  oynat: '<rect x="3" y="5.5" width="18" height="13" rx="3.5"/><path d="M10.3 9.3v5.4l4.5-2.7z"/>',
  kamera: '<rect x="4" y="4" width="16" height="16" rx="4.5"/><circle cx="12" cy="12" r="3.7"/><path d="M16.6 7.4h.01" stroke-width="2.4"/>',
  nota: '<circle cx="9.5" cy="17" r="3"/><path d="M12.5 17V4c.4 2.9 2.3 4.7 5 4.9"/>',
  iks: '<path d="M5 4.5l14 15M19 4.5l-14 15"/>',
  gelen: '<path d="M3.5 13.5L6.5 5h11l3 8.5V18a1.5 1.5 0 0 1-1.5 1.5H5A1.5 1.5 0 0 1 3.5 18z"/><path d="M3.5 13.5h5l1.2 2.2h4.6l1.2-2.2h5"/>',
  halka: '<circle cx="9" cy="12" r="5.5"/><circle cx="15" cy="12" r="5.5"/>',
  lira: '<circle cx="12" cy="12" r="8.5"/><path d="M10.5 7v10c3 0 5-1.7 5.2-4.5M8.3 11.7l5-2.2M8.3 14.2l5-2.2"/>',
  bayrak: '<path d="M5.5 21V4M5.5 5c4-2 7 2 12.5 0v8.5c-5.5 2-8.5-2-12.5 0"/>',
  kure: '<circle cx="12" cy="12" r="8.5"/><path d="M3.5 12h17M12 3.5c5 5 5 12 0 17-5-5-5-12 0-17z"/>',
  hedef: '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="4.7"/><path d="M12 12h.01" stroke-width="2.6"/>',
  kese: '<path d="M9 7L7.5 3.5h9L15 7M9 7h6c3.5 3 5 6 5 9a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4c0-3 1.5-6 5-9z"/><path d="M9.5 14.5l2 2 3.5-4"/>',
  pusula: '<circle cx="12" cy="12" r="8.5"/><path d="M15.5 8.5l-2 5-5 2 2-5z"/>',
  gosterge: '<path d="M4 17.5a8.7 8.7 0 1 1 16 0zM12 14.5l3.5-4.5"/>',
  yildiz: '<path d="M12 3.5l2.3 5.9 6.2 2.6-6.2 2.6L12 20.5l-2.3-5.9L3.5 12l6.2-2.6z"/>',
  gunes: '<circle cx="12" cy="12" r="4"/><path d="M12 3v2.2M12 18.8V21M3 12h2.2M18.8 12H21M5.6 5.6l1.6 1.6M16.8 16.8l1.6 1.6M18.4 5.6l-1.6 1.6M7.2 16.8l-1.6 1.6"/>',
  disli: '<circle cx="12" cy="12" r="3"/><path d="M10.3 3.5h3.4l.5 2.5 1.9 1.1 2.4-.8 1.7 2.9-1.9 1.7v2.2l1.9 1.7-1.7 2.9-2.4-.8-1.9 1.1-.5 2.5h-3.4l-.5-2.5-1.9-1.1-2.4.8-1.7-2.9 1.9-1.7v-2.2L3.8 9.2l1.7-2.9 2.4.8L9.8 6z"/>',
  kutu: '<path d="M4 8l8-4 8 4v8.5l-8 4-8-4zM4 8l8 4 8-4M12 12v8.5"/>',
  film: '<rect x="4" y="5" width="16" height="14" rx="1.5"/><path d="M8 5v14M16 5v14M4 9.7h4M4 14.3h4M16 9.7h4M16 14.3h4"/>',
  kalp: '<path d="M12 19.5C5 15 3.5 11.5 4.3 8.7 5.2 5.6 9.5 5 12 8.5c2.5-3.5 6.8-2.9 7.7.2.8 2.8-.7 6.3-7.7 10.8z"/>',
  duraklat: '<path d="M9 6v12M15 6v12"/>',
  asagi: '<path d="M6 9.5l6 6 6-6"/>',
  takas: '<path d="M4 9h15M15.5 5.5L19 9l-3.5 3.5M20 16H5M8.5 12.5L5 16l3.5 3.5"/>'
};
const ODA_SIMGE = {Redaktör:'yazi', Müzisyen:'muzik', Kurgu:'kurgu', Tasarı:'tasari', social:'sosyal', marketing:'pazarlama',
  mail:'posta', ledger:'muhasebe', finance:'finans', analysis:'analiz'};
const AJAN_SIMGE = {
  'Şair':'dize', 'Yazar':'kitap', 'Editör':'kalem', 'Redaktör':'denetle', 'Mizanpajcı':'sayfa',
  'Müzisyen':'muzik', 'Aranjör':'mikser', 'Ses Prodüktörü':'dalga', 'Müzik Yayıncısı':'plak',
  'Ressam':'palet', 'Görsel Yönetmen':'goz', 'Video Kurgucusu':'makas',
  'Proje Yürütücüsü':'liste', 'Araştırmacı':'ara',
  'Sosyal Medya Koordinatörü':'agac', 'YouTube':'oynat', 'Instagram':'kamera', 'TikTok':'nota', 'X':'iks',
  'Gelen Kutusu Sorumlusu':'gelen', 'İş Birliği Sorumlusu':'halka', 'Bütçe Takipçisi':'lira',
  'Kampanya Stratejisti':'bayrak', 'SEO ve GEO Uzmanı':'ara', 'Reklam ve Bütçe Uzmanı':'hedef', 'AdSense ve Gelir Uzmanı':'kese',
  'Makro Analist':'kure', 'Strateji Araştırmacısı':'pusula', 'Performans Analisti':'gosterge', 'Fırsat Takipçisi':'yildiz'
};
const TUR_SIMGE = {'Kitap':'kitap', 'Şarkı':'muzik', 'Video':'film', 'Araştırma':'ara', 'Diğer':'kutu'};
// Meczup ile oda arasındaki dalın işaretleri: '#' ile başlayan simge, ötekisi harf.
const DAL_ISARET = {
  Redaktör:['A', 'a', 'e', 'z', 'A', 'a', 'e'], Müzisyen:['#nota', '#muzik', '#nota', '#muzik'], Kurgu:['#oynat', '#film', '#oynat', '#film'],
  Tasarı:['#kalem', '#liste', '#kalem'], social:['#sosyal', '#kalp', '#sosyal'], marketing:['#yildiz', '#pazarlama', '#yildiz'],
  mail:['#posta', '#posta', '#posta'], ledger:['₺', '₺', '₺'], finance:['#finans', '#finans', '#finans'], analysis:['#ara', '#analiz', '#ara']
};

function simge(name, size = 20) {
  const template = document.createElement('template');
  template.innerHTML = '<svg viewBox="0 0 24 24" width="' + size + '" height="' + size + '" fill="none" stroke="currentColor" stroke-width="1.7" ' +
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + (SIMGE[name] || SIMGE.kutu) + '</svg>';
  return template.content.firstChild;
}

// L20 (Ö10): mesaj ve yazma satırı düğmeleri yazı yerine simge taşır; adı aria-label ve ipucunda kalır.
function simgeli(node, name, label = node.textContent) {
  node.replaceChildren(simge(name));
  node.setAttribute('aria-label', label);
  node.title = label;
  node.classList.add('simge');
  return node;
}

// Simgeyi taşıyan, yazısız kutu (harita düğümü, eser kapağı, dal işareti).
function simgeKutusu(name, className, size) {
  const node = document.createElement('span');
  if (className) node.className = className;
  node.setAttribute('aria-hidden', 'true');
  node.append(simge(name, size));
  return node;
}

document.addEventListener('DOMContentLoaded', () => {
  for (const node of document.querySelectorAll('.rail-icon[data-simge]')) node.replaceChildren(simge(node.dataset.simge, 24));
});
