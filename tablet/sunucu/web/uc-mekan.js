// S15 (SON_HAL 6aa): Three.js 3B mekân — ortak web katmanında (WebGL), kütüphane uygulamaya gömülü (çevrimdışı).
// Yalnız Meczup'un özgün varlıkları: eserin kendi görselleri gerçek derinlikte düzlemlere dizilir (arka plan + en çok
// üç ön katman, saydam PNG'ler: siluet, eşya, ön plan); ışık ve toz/yağmur yordamsal. Hazır 3B model,
// hazır maskot ya da genel karakter, dış doku yok. Çizim gizli bir WebGL tuvaline yapılır; 2.5D oynatıcı onu kendi tuvaline
// kopyalar, böylece canlı oynatma ve mevcut kayıt yolu (MP4 ya da WebM) aynen çalışır.
import * as THREE from '/three.module.js';

// Mevcut 2.5D kamera anahtarları 3B yola çevrilir (yeni ayar yok): x/y/z kayma, yaw (derece).
const MOVES = {
  dolly_in: {z: [0, -1.4]},
  dolly_out: {z: [-1.4, 0]},
  pan_left: {x: [0.7, -0.7], yaw: [2, -2]},
  pan_right: {x: [-0.7, 0.7], yaw: [-2, 2]},
  slow_breathe: {y: [-0.12, 0.12], z: [0, -0.35]},
  still_hold: {z: [0, -0.1]},
  amber_flicker: {z: [0, -0.7], x: [0, 0.18]},
};
const BASE_Z = 6;
const BACK_Z = -4;
const LAYER_Z = [1.2, 2.4, 3.4];  // önce verilen katman arkada, sonuncusu kameraya en yakın
const FOV = 40;

function ease(t) {
  return t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
}

function lerp(pair, p) {
  return pair ? pair[0] + (pair[1] - pair[0]) * p : 0;
}

function frustum(distance, aspect) {
  const h = 2 * Math.tan(THREE.MathUtils.degToRad(FOV / 2)) * distance;
  return {w: h * aspect, h};
}

function texture(img) {
  const tex = new THREE.Texture(img);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.generateMipmaps = false;
  tex.minFilter = THREE.LinearFilter;
  tex.needsUpdate = true;
  return tex;
}

function glowTexture() {
  const c = document.createElement('canvas');
  c.width = c.height = 128;
  const g = c.getContext('2d');
  const grad = g.createRadialGradient(64, 64, 2, 64, 64, 64);
  grad.addColorStop(0, 'rgba(255,214,140,1)');
  grad.addColorStop(0.35, 'rgba(245,180,72,0.45)');
  grad.addColorStop(1, 'rgba(245,180,72,0)');
  g.fillStyle = grad;
  g.fillRect(0, 0, 128, 128);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function seeded(n) {
  // Deterministik dağılım: her oynatmada aynı toz/yağmur (jüri ve kayıt tutarlı).
  let s = 1234567 + n;
  return () => { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; };
}

export function createSpace(spec, mediaEls) {
  const canvas = document.createElement('canvas');
  canvas.width = spec.width;
  canvas.height = spec.height;
  const renderer = new THREE.WebGLRenderer({canvas, antialias: true, preserveDrawingBuffer: true, powerPreference: 'high-performance'});
  renderer.setPixelRatio(1);
  renderer.setSize(spec.width, spec.height, false);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  const aspect = spec.width / spec.height;
  const built = new Map();
  const disposables = [];
  let glow = null;

  const keep = item => { disposables.push(item); return item; };

  function plane(img, w, h, z, {fog = true, cover = false} = {}) {
    const tex = keep(texture(img));
    if (cover) {  // arka plan: en-boy bozulmadan kırparak doldur
      const ia = (img.naturalWidth || img.width || 1) / (img.naturalHeight || img.height || 1);
      const pa = w / h;
      if (ia > pa) { tex.repeat.set(pa / ia, 1); tex.offset.set((1 - pa / ia) / 2, 0); }
      else { tex.repeat.set(1, ia / pa); tex.offset.set(0, (1 - ia / pa) / 2); }
    }
    const mat = keep(new THREE.MeshBasicMaterial({map: tex, transparent: !cover, fog, depthWrite: cover}));
    const geo = keep(new THREE.PlaneGeometry(w, h));
    const mesh = new THREE.Mesh(geo, mat);
    mesh.position.z = z;
    return mesh;
  }

  function build(index) {
    const s = spec.scenes[index];
    const img = mediaEls[index];
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x05070d);
    scene.fog = new THREE.Fog(0x05070d, 5, 14);
    const camera = new THREE.PerspectiveCamera(FOV, aspect, 0.1, 60);
    const back = frustum(BASE_Z - BACK_Z, aspect);
    const parts = {scene, camera, dust: null, rain: null, lamp: null};
    if (img) scene.add(plane(img, back.w * 1.35, back.h * 1.35, BACK_Z, {fog: false, cover: true}));
    const fronts = (img?.depthLayers || []).slice(0, 3);
    fronts.forEach((layer, k) => {
      const z = LAYER_Z[k];
      const f = frustum(BASE_Z - z, aspect);
      const ia = (layer.naturalWidth || 1) / (layer.naturalHeight || 1);
      let h = f.h * (0.78 - 0.08 * k);
      let w = h * ia;
      if (w > f.w * 0.7) { w = f.w * 0.7; h = w / ia; }   // geniş görsel kadrajı kapatmasın
      const mesh = plane(layer, w, h, z);
      mesh.position.y = -f.h / 2 + h / 2 - f.h * 0.02;   // katman zemine oturur
      mesh.position.x = (k - (fronts.length - 1) / 2) * f.w * 0.18;  // birden çok katman yana açılır (derinlik okunur)
      scene.add(mesh);
    });
    if (s.atmosphere === 'amber_lamp') {
      glow = glow || keep(glowTexture());
      const mat = keep(new THREE.SpriteMaterial({map: glow, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true}));
      const lamp = new THREE.Sprite(mat);
      const f = frustum(BASE_Z - 0.5, aspect);
      lamp.position.set(f.w * 0.3, f.h * 0.22, 0.5);
      lamp.scale.set(f.h * 0.9, f.h * 0.9, 1);
      scene.add(lamp);
      parts.lamp = lamp;
    } else if (s.atmosphere === 'night_dust') {
      const rnd = seeded(index);
      const pos = new Float32Array(420 * 3);
      for (let i = 0; i < 420; i++) {
        pos[i * 3] = (rnd() - 0.5) * 9;
        pos[i * 3 + 1] = (rnd() - 0.5) * 5.5;
        pos[i * 3 + 2] = BACK_Z + 0.5 + rnd() * 8.5;
      }
      const geo = keep(new THREE.BufferGeometry());
      geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
      const mat = keep(new THREE.PointsMaterial({color: 0xf5dca5, size: 0.035, transparent: true, opacity: 0.7,
        blending: THREE.AdditiveBlending, depthWrite: false}));
      parts.dust = new THREE.Points(geo, mat);
      scene.add(parts.dust);
    } else if (s.atmosphere === 'rain_window') {
      const rnd = seeded(index + 99);
      const pos = new Float32Array(360 * 6);
      for (let i = 0; i < 360; i++) {
        const x = (rnd() - 0.5) * 9, y = -3 + rnd() * 12, z = BACK_Z + 1 + rnd() * 7;  // kayma 0–6 boyunca görünen alan dolu kalır
        pos.set([x, y, z, x - 0.04, y - 0.32, z], i * 6);
      }
      const geo = keep(new THREE.BufferGeometry());
      geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
      const mat = keep(new THREE.LineBasicMaterial({color: 0xc3d7f0, transparent: true, opacity: 0.32}));
      parts.rain = new THREE.LineSegments(geo, mat);
      scene.add(parts.rain);
    }
    built.set(index, parts);
    return parts;
  }

  return {
    canvas,
    low: false,
    // Sahneyi verilen yerel zamanda (0–1) çizer; env: ses zarfı (0–1).
    draw(index, localT, env = 0.25, ms = 0) {
      const parts = built.get(index) || build(index);
      const s = spec.scenes[index];
      const move = MOVES[s.camera_key] || MOVES.dolly_in;
      const p = ease(Math.max(0, Math.min(1, localT)));
      const breathe = env * 0.06;
      parts.camera.position.set(lerp(move.x, p), lerp(move.y, p), BASE_Z + lerp(move.z, p) - breathe);
      parts.camera.rotation.set(0, THREE.MathUtils.degToRad(lerp(move.yaw, p)), 0);
      const sec = ms / 1000;
      if (parts.lamp) {
        const flicker = 0.55 + 0.35 * env + 0.06 * Math.sin(sec * 14);
        parts.lamp.material.opacity = Math.max(0, Math.min(1, flicker));
      }
      if (parts.dust) {
        parts.dust.rotation.y = sec * 0.05;
        parts.dust.position.y = Math.sin(sec * 0.4) * 0.15;
        parts.dust.material.opacity = 0.45 + 0.4 * env;
      }
      if (parts.rain) parts.rain.position.y = -((sec * 5.5) % 6);
      renderer.render(parts.scene, parts.camera);
      return canvas;
    },
    dispose() {
      for (const item of disposables) { try { item.dispose(); } catch (_e) {} }
      renderer.dispose();
      built.clear();
    },
  };
}

window.MeczupSpace = {createSpace, revision: THREE.REVISION};
