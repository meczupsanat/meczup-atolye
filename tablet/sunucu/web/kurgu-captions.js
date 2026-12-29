'use strict';
// GEL-019 KURGU-07: manually human-verified final MIX timeline SRT burned
// into actual local canvas+Opus WebM frames, never ASR, never automatic delivery.
const KURGU_CAPTION_MAX_BYTES=16384;
const KURGU_CAPTION_MAX_CUES=100;

function kurguCaptionClock(stamp) {
  const m=/^(\d{2}):([0-5]\d):([0-5]\d),(\d{3})$/.exec(stamp);
  if(!m)throw new Error('Altyazı zaman kodu HH:MM:SS,mmm olmalı.');
  return ((Number(m[1])*60+Number(m[2]))*60+Number(m[3]))*1000+Number(m[4]);
}

function kurguParseSrt(raw,durationMs) {
  if(typeof raw!=='string'||new TextEncoder().encode(raw).length>KURGU_CAPTION_MAX_BYTES)
    throw new Error('Manuel SRT en çok 16 KB UTF-8 olabilir.');
  if(!Number.isFinite(durationMs)||durationMs<=0||durationMs>120000)
    throw new Error('Kaba kurgunun sesli zaman çizelgesi yok veya 120 saniyeyi aşıyor.');
  const normalized=raw.replace(/^\uFEFF/,'').replace(/\r\n?/g,'\n').trim();
  if(!normalized)throw new Error('Altyazı SRT boş.');
  const groups=normalized.split(/\n\s*\n/);
  if(groups.length<1||groups.length>KURGU_CAPTION_MAX_CUES)
    throw new Error('SRT 1–100 tekil konuşma aralığı içermeli.');
  let previous=0;
  return groups.map((group,index)=>{
    const lines=group.split('\n');
    if(lines.length<3||lines.length>4||lines[0]!==String(index+1))
      throw new Error('SRT sıra numaraları 1’den başlamalı; her aralık 1–2 satır olmalı.');
    const time=/^(\d{2}:[0-5]\d:[0-5]\d,\d{3}) --> (\d{2}:[0-5]\d:[0-5]\d,\d{3})$/.exec(lines[1]);
    if(!time)throw new Error('SRT satırı HH:MM:SS,mmm --> HH:MM:SS,mmm biçiminde olmalı.');
    const start_ms=kurguCaptionClock(time[1]),end_ms=kurguCaptionClock(time[2]);
    if(start_ms<previous||start_ms>=end_ms||end_ms>durationMs+1)
      throw new Error('SRT zamanları sıralı, çakışmasız ve kaba kurgunun son ses süresinde olmalı.');
    const text=lines.slice(2).join('\n');
    const rows=lines.slice(2);
    if(rows.some(line=>![...line].length||[...line].length>42||
      /[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u202a-\u202e\u2066-\u2069]/.test(line)||
      /[<>]/.test(line))) {
      throw new Error('Her SRT satırı 1–42 karakter, düz metin ve görünür olmalı.');
    }
    previous=end_ms;
    return {start_ms,end_ms,text,lines:rows};
  });
}

function kurguCaptionFrame(ctx,canvas,seconds,cues) {
  if(!cues||!cues.length)return null;
  const ms=seconds*1000;
  const cue=cues.find(item=>item.start_ms<=ms&&ms<item.end_ms);
  if(!cue)return null;
  ctx.save();
  const width=canvas.width,height=canvas.height;
  const center=width/2;
  const h=cue.lines.length*19+10;
  const y=height-h-6;
  ctx.fillStyle='rgba(0,0,0,0.88)';
  ctx.fillRect(4,y,width-8,h);
  ctx.fillStyle='#ffffff';ctx.textAlign='center';
  ctx.textBaseline='middle';ctx.font='bold 14px sans-serif';
  cue.lines.forEach((line,i)=>ctx.fillText(line,center,y+12+i*19,width-22));
  ctx.restore();
  return cue;
}

async function kurguLoadHumanSrt(file,durationMs) {
  if(!file||file.size===0||file.size>KURGU_CAPTION_MAX_BYTES||
      !/\.srt$/i.test(file.name))
    throw new Error('En fazla 16 KB büyüklüğünde manuel doğrulanmış .srt dosyası seç.');
  const raw=await file.text();
  const cues=kurguParseSrt(raw,durationMs);
  const bytes=new TextEncoder().encode(raw);
  const sha256=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)))
    .map(byte=>byte.toString(16).padStart(2,'0')).join('');
  return {raw,cues,sha256,bytes:bytes.length,
    first_ms:cues[0].start_ms,last_ms:cues[cues.length-1].end_ms,
    human_verified:true};
}
