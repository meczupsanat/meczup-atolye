// C8 (ADR-046): Ressam'ın çizdiği yer. Sunucunun verdiği parça listesini Three.js ile çizer, başlığı basar, JPEG verir.
// Ağdan hiçbir şey istemez; görsel varsa çağıran indirir. Bilinmeyen parça atlanır, hiçbir metin kod sayılmaz.
import * as THREE from '/three.module.js';

const YAZI = '"Cormorant Garamond", "Cormorant", Georgia, serif', DUZ = '"DejaVu Sans", Roboto, "Noto Sans", sans-serif';
const rad = THREE.MathUtils.degToRad;

function sekil(p) {
  switch (p.s) {
    case 'kure': return new THREE.SphereGeometry(p.r, 40, 28);
    case 'kutu': return new THREE.BoxGeometry(...p.b);
    case 'silindir': return new THREE.CylinderGeometry(p.r1, p.r2, p.h, p.kenar || 44);
    case 'halka': return new THREE.TorusGeometry(p.r, p.kalin, 18, 64);
    case 'torna': return new THREE.LatheGeometry(p.n.map(([r, y]) => new THREE.Vector2(Math.max(0, r), y)), 64);
    case 'tup': return new THREE.TubeGeometry(new THREE.CatmullRomCurve3(p.n.map(n => new THREE.Vector3(...n))), 60, p.r, 12);
    case 'yaprak': { const g = new THREE.SphereGeometry(.5, 24, 14); g.scale(p.b[0], p.b[1], Math.min(p.b[0], p.b[1]) * .28); return g; }
    case 'ucgen': { const s = new THREE.Shape(p.n.map(([x, y]) => new THREE.Vector2(x, y))); return new THREE.ExtrudeGeometry(s, {depth: .02, bevelEnabled: false}); }
    case 'su': {
      const g = new THREE.PlaneGeometry(p.b[0], p.b[1], 400, 60), a = g.attributes.position;
      g.rotateX(-Math.PI / 2);
      for (let i = 0; i < a.count; i++) { const x = a.getX(i), z = a.getZ(i); a.setY(i, .045 * Math.sin(x * 3.1 + z * 1.3) + .035 * Math.sin(z * 5.2 - x)); }
      g.computeVertexNormals();
      return g;
    }
  }
  return null;
}

function malzeme(p, palet) {
  const renk = new THREE.Color(p.renk === 'vurgu' ? palet.vurgu : p.renk), parlak = p.parlak || 0;
  return new THREE.MeshPhysicalMaterial({color: renk, roughness: p.kaba ? 1 : .82 - .62 * parlak, clearcoat: parlak, clearcoatRoughness: .25, flatShading: (p.kenar || 99) < 9,
    emissive: p.isik ? renk : 0x000000, emissiveIntensity: p.isik || 0, transparent: p.saydam < 1, opacity: p.saydam ?? 1, side: ['torna', 'ucgen'].includes(p.s) ? THREE.DoubleSide : THREE.FrontSide});
}

// Nesneyi verilen bölgeye (0–1) sığdırıp saydam zemine çizer.
function nesne(kare, bolge) {
  const {en, boy, palet, parcalar} = kare;
  const canvas = document.createElement('canvas');
  canvas.width = en; canvas.height = boy;
  const cizici = new THREE.WebGLRenderer({canvas, antialias: true, alpha: true, preserveDrawingBuffer: true});
  const atilacak = [];
  try {
    cizici.setPixelRatio(1);
    cizici.setSize(en, boy, false);
    cizici.shadowMap.enabled = true;
    cizici.shadowMap.type = THREE.PCFShadowMap;
    const sahne = new THREE.Scene(), kutu = new THREE.Box3();
    for (const p of parcalar) {
      const g = sekil(p);
      if (!g) continue;
      const m = malzeme(p, palet), ag = new THREE.Mesh(g, m);
      atilacak.push(g, m);
      ag.position.set(...p.k);
      if (p.d) ag.rotation.set(...p.d.map(rad));
      if (p.o) ag.scale.set(...p.o);
      ag.castShadow = !(p.saydam < 1) && !p.isik && p.s !== 'su';
      ag.receiveShadow = true;
      sahne.add(ag);
      ag.updateMatrixWorld();
      if (p.s !== 'su' && !(p.isik && p.s === 'kure' && p.r < .06)) kutu.expandByObject(ag);
    }
    if (kutu.isEmpty()) return null;
    const deniz = parcalar.some(p => p.s === 'su');
    if (!deniz) {
      const g = new THREE.PlaneGeometry(60, 60), m = new THREE.ShadowMaterial({opacity: .24});
      atilacak.push(g, m);
      const yer = new THREE.Mesh(g, m);
      yer.rotation.x = -Math.PI / 2; yer.position.y = Math.min(0, kutu.min.y) - .002; yer.receiveShadow = true;
      sahne.add(yer);
    }
    sahne.add(new THREE.HemisphereLight(0xffffff, new THREE.Color(palet.yer), 1.7));
    const gunes = new THREE.DirectionalLight(0xfff3e0, 2.6);
    gunes.position.set(-4, 7, 5); gunes.castShadow = true;
    gunes.shadow.mapSize.set(2048, 2048); gunes.shadow.radius = 6; gunes.shadow.normalBias = .03; gunes.shadow.bias = -.0006;
    Object.assign(gunes.shadow.camera, {left: -6, right: 6, top: 6, bottom: -6, near: .5, far: 24});
    sahne.add(gunes);
    const dolgu = new THREE.DirectionalLight(0xdfeaff, .7);
    dolgu.position.set(5, 3, 3);
    sahne.add(dolgu);
    const orta = kutu.getCenter(new THREE.Vector3()), olcu = kutu.getSize(new THREE.Vector3());
    const kamera = new THREE.PerspectiveCamera(30, en / boy, .1, 120);
    const sapma = deniz ? 0 : rad(((kare.tohum % 5) - 2) * 7), egim = rad(13), tan = Math.tan(rad(15));
    const yukseklik = olcu.y * 1.12 + olcu.z * .3, genislik = Math.hypot(olcu.x, olcu.z * .5) * 1.08;
    const uzak = Math.max(yukseklik / (2 * tan * bolge.h), genislik / (2 * tan * (en / boy) * bolge.w)) + olcu.z / 2;
    kamera.position.set(orta.x + uzak * Math.sin(sapma) * Math.cos(egim), orta.y + uzak * Math.sin(egim), orta.z + uzak * Math.cos(sapma) * Math.cos(egim));
    kamera.lookAt(orta);
    kamera.setViewOffset(en, boy, Math.round((.5 - bolge.x - bolge.w / 2) * en), Math.round((.5 - bolge.y - bolge.h / 2) * boy), en, boy);
    cizici.render(sahne, kamera);
    const kopya = document.createElement('canvas');
    kopya.width = en; kopya.height = boy;
    kopya.getContext('2d').drawImage(canvas, 0, 0);
    return kopya;
  } finally {
    atilacak.forEach(x => x.dispose());
    cizici.dispose();
    cizici.forceContextLoss();
  }
}

function satirla(c, metin, genislik) {
  const out = [];
  let satir = '';
  for (const kelime of String(metin).split(/\s+/).filter(Boolean)) {
    const deneme = satir ? satir + ' ' + kelime : kelime;
    if (satir && c.measureText(deneme).width > genislik) { out.push(satir); satir = kelime; } else satir = deneme;
  }
  if (satir) out.push(satir);
  return out;
}

// Kutunun içine sığan en büyük puntoyla yazar; döner: kullanılan yükseklik.
function yaz(c, metin, {x, y, w, h, punto, font, renk, agir = 600, satir = 1.08, dip = false}) {
  let boy = punto, satirlar;
  for (;; boy *= .93) {
    c.font = `${agir} ${boy}px ${font}`;
    satirlar = satirla(c, metin, w);
    if (boy < 16 || satirlar.length * boy * satir <= h && satirlar.every(s => c.measureText(s).width <= w)) break;
  }
  const yuksek = satirlar.length * boy * satir, bas = dip ? y + h - yuksek : y;
  c.fillStyle = renk; c.textBaseline = 'alphabetic';
  satirlar.forEach((s, i) => c.fillText(s, x, bas + boy * .86 + i * boy * satir));
  return {bas, yuksek};
}

function doldur(c, img, en, boy, {x = 0, y = 0} = {}) {
  const o = Math.max(en / img.width, boy / img.height), w = img.width * o, h = img.height * o;
  c.drawImage(img, x + (en - w) / 2, y + (boy - h) / 2, w, h);
}

const seffaf = (hex, a) => hex + Math.round(a * 255).toString(16).padStart(2, '0');

function zemin(c, {en, boy, palet}) {
  const g = c.createLinearGradient(0, 0, en * .25, boy);
  g.addColorStop(0, palet.ust); g.addColorStop(1, palet.alt);
  c.fillStyle = g; c.fillRect(0, 0, en, boy);
  const r = c.createRadialGradient(en * .7, boy * .35, 0, en * .7, boy * .35, Math.max(en, boy) * .6);
  r.addColorStop(0, 'rgba(255,255,255,.16)'); r.addColorStop(1, 'rgba(255,255,255,0)');
  c.fillStyle = r; c.fillRect(0, 0, en, boy);
}

function kapak(c, kare, img) {
  const {en, boy, palet, baslik, punto = 1} = kare, yatay = en > boy * 1.15, kenar = Math.round(Math.min(en, boy) * .075);
  zemin(c, kare);
  if (img) {
    doldur(c, img, en, boy);
    const g = c.createLinearGradient(0, boy * (yatay ? .25 : .4), 0, boy);
    g.addColorStop(0, seffaf(palet.ust, 0)); g.addColorStop(.75, seffaf(palet.ust, .82)); g.addColorStop(1, seffaf(palet.ust, .95));
    if (baslik) { c.fillStyle = g; c.fillRect(0, 0, en, boy); }
  } else {
    const bolge = !baslik ? {x: .1, y: .1, w: .8, h: .8} : yatay ? {x: .46, y: .1, w: .5, h: .8} : {x: .1, y: .07, w: .8, h: .56};
    const cizim = nesne(kare, bolge);
    if (cizim) c.drawImage(cizim, 0, 0);
  }
  if (!baslik) return;
  const alan = img ? {x: kenar, y: boy * .5, w: en - 2 * kenar, h: boy * .5 - kenar, punto: boy * .15 * punto, dip: true}
    : yatay ? {x: kenar, y: boy * .2, w: en * .42 - kenar, h: boy * .6, punto: boy * .15 * punto} : {x: kenar, y: boy * .7, w: en - 2 * kenar, h: boy * .3 - kenar, punto: en * .125 * punto};
  if (yatay && !img) {  // düşeyde ortala
    c.font = `600 ${alan.punto}px ${YAZI}`;
    const kaba = Math.min(alan.h, satirla(c, baslik, alan.w).length * alan.punto * 1.08);
    alan.y = kare.parcalar.some(p => p.s === 'su') ? boy * .14 : (boy - kaba) / 2;  // denizde yazı gökyüzünde kalır
  }
  const suUstu = !img && !yatay && kare.parcalar.some(p => p.s === 'su');
  const yazilan = yaz(c, baslik, {...alan, font: YAZI, renk: suUstu ? '#f6f2ea' : palet.yazi});
  c.fillStyle = palet.vurgu;
  c.fillRect(kenar, yazilan.bas - boy * .035, en * .07, Math.max(4, boy * .008));
}

function kart(c, kare, img) {
  const {en, boy, palet, kart: k} = kare;
  zemin(c, kare);
  const kisa = boy < 1900;  // akış gönderisi (4:5): platform yazısına pay kalmaz
  const gorselAlt = kisa ? 480 : 660, alt = kisa ? boy - 130 : 1440;
  let ust = kisa ? 200 : 390;
  if (img || kare.parcalar.length) {
    if (img) {
      c.save(); c.beginPath(); c.rect(0, 0, en, gorselAlt); c.clip(); doldur(c, img, en, gorselAlt); c.restore();
      const g = c.createLinearGradient(0, gorselAlt - 280, 0, gorselAlt + 2);
      g.addColorStop(0, seffaf(palet.ust, 0)); g.addColorStop(1, palet.ust);
      c.fillStyle = g; c.fillRect(0, gorselAlt - 280, en, 282);
    } else {
      const cizim = nesne(kare, {x: .16, y: .06, w: .68, h: .25});
      if (cizim) c.drawImage(cizim, 0, 0);
    }
    ust = gorselAlt + 40;
  }
  if (k.yalin) {  // ADR-078: takipçinin göreceği görsel: yalnız söz ve imza
    const h = alt - 60 - ust, olcu = {x: 110, w: 860, h, punto: 92, font: YAZI, renk: '#f3eee6', agir: 600, satir: 1.22};
    const {yuksek} = yaz(document.createElement('canvas').getContext('2d'), k.metin, {...olcu, y: 0});
    const bas = ust + Math.max(0, (h - yuksek) / 2);
    c.fillStyle = palet.vurgu; c.fillRect(110, bas - 46, 140, 6);
    yaz(c, k.metin, {...olcu, y: bas});
    c.fillStyle = palet.vurgu; c.font = `600 40px ${YAZI}`; c.fillText('Meczup', 110, alt + 40);
    return;
  }
  c.fillStyle = palet.vurgu; c.font = `600 28px ${DUZ}`;
  if ('letterSpacing' in c) c.letterSpacing = '4px';
  c.fillText(k.ad, 110, ust - 26);
  if ('letterSpacing' in c) c.letterSpacing = '0px';
  c.fillRect(110, ust, 140, 6);
  // Alttan yüzde yirmi, platformların kendi yazısına kalır (GEL-026-C5).
  const baslik = yaz(c, k.baslik, {x: 110, y: ust + 50, w: 860, h: kisa ? 240 : 300, punto: kisa ? 72 : 84, font: YAZI, renk: '#f3eee6', agir: 700});
  const metinUst = ust + 50 + baslik.yuksek + 44;
  if (k.metin && k.metin !== k.baslik) yaz(c, k.metin, {x: 110, y: metinUst, w: 860, h: alt - 40 - metinUst, punto: 44, font: DUZ, renk: '#d6dce6', agir: 400, satir: 1.45});
  c.strokeStyle = seffaf(palet.vurgu, .35); c.lineWidth = 2;
  c.beginPath(); c.moveTo(110, alt); c.lineTo(970, alt); c.stroke();
  c.fillStyle = '#9fb0c7'; c.font = `400 28px ${DUZ}`; c.fillText('Meczup Atölye', 110, alt + 56);
}

export async function ciz(kare, img = null, sinir = 2 * 1024 * 1024) {
  try { await document.fonts.load(`600 80px ${YAZI}`, 'ığşİĞŞ'); } catch (_e) { /* yazı tipi gelmezse sistemin serifi */ }
  const canvas = document.createElement('canvas');
  canvas.width = kare.en; canvas.height = kare.boy;
  const c = canvas.getContext('2d');
  (kare.kart ? kart : kapak)(c, kare, img);
  for (const kalite of [.92, .84, .72, .6]) {
    const blob = await new Promise(ok => canvas.toBlob(ok, 'image/jpeg', kalite));
    if (blob && blob.size <= sinir) return blob;
  }
  throw new Error('JPEG hazırlanamadı.');
}
