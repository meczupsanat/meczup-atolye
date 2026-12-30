'use strict';
// C10b (ADR-050): sahne altyazısı. Satır baştan görünür, o an söylenen kelime parlar. Oynatıcı ve 2.5D önizleme aynı işlevi kullanır
// (önizlemeye sunucu gömer). `satirlar`: [{metin, bas, son, kelime: [[kelime, bas, son]]}], sahne başına göre ms.
function altyaziCiz(ctx, en, boy, cap, satirlar, t) {
  const satir = satirlar.filter(s => t >= s.bas).pop();
  if (!satir) return;
  const [x0, y0, x1, y1] = cap.box, punto = Math.round(boy * cap.size), metin = satir.metin;
  ctx.save();
  ctx.fillStyle = 'rgba(8,12,22,0.62)';
  ctx.fillRect(en * x0, boy * y0, en * (x1 - x0), boy * (y1 - y0));
  ctx.font = punto + 'px Georgia,serif';
  ctx.textAlign = 'left';
  const uzun = ctx.measureText(metin).width;
  ctx.translate(en * (x0 + x1) / 2, boy * cap.baseline);
  ctx.scale(Math.min(1, en * cap.max_width / Math.max(1, uzun)), 1);  // uzun satır eskisi gibi daralır, bölünmez
  ctx.fillStyle = '#f7ebd2';
  ctx.fillText(metin, -uzun / 2, 0);
  let gecen = 0;
  for (const [kelime, bas, son] of satir.kelime) {
    if (t >= bas && t < son) {
      const x = ctx.measureText(metin.slice(0, gecen)).width - uzun / 2;
      ctx.globalAlpha *= Math.min(1, (t - bas + 30) / 90, (son - t + 30) / 90);
      ctx.fillStyle = '#ffe878';
      ctx.shadowColor = 'rgba(255,190,80,0.9)';
      ctx.shadowBlur = punto * 0.45;
      ctx.fillText(kelime, x, 0);
      break;
    }
    gecen += kelime.length + 1;
  }
  ctx.restore();
}
