"""KURGU-03: three approved PCM speakers, real cuts and sandboxed audio preview."""
import array
import base64
import hashlib
import json
import math
import sys

import kurgu_audio
import kurgu_media as media
from kurgu_subtitles import speech_spans

ENGINE='KURGU-03 / yerel üç konuşmacılı ses kurgusu v1'
LIMITATION=('Gerçek PCM kesitleri birleştirildi. Konuşmacı eşlemesi kullanıcı/reference tablosundandır; '
            'otomatik konuşmacı veya sözcük tanıma yapılmadı. Önizleme 320×180 konuşmacı kartları ve sestir; '
            'video görüntüsü işlenmedi. Sözcük kaybı ve anlatı niteliği bağımsız dinleme bekler.')


def preview(audio,timeline):
    payload=json.dumps(timeline,ensure_ascii=False).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    html='''<!doctype html><html lang="tr"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; media-src data:">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Kaba kurgu · sesli önizleme</title>
<style>body{background:#111921;color:#eee;font:14px sans-serif;margin:8px}canvas{max-width:100%}audio{width:100%}button{margin:5px;padding:8px}</style>
<p>320×180 konuşmacı kartları · sesli kaba kurgu</p><canvas id="screen" width="320" height="180"></canvas>
<audio id="audio" controls preload="metadata" src="data:audio/wav;base64,AUDIO"></audio><div id="jump"></div>
<p id="position"></p><script>
const timeline=TIMELINE,audio=document.getElementById('audio'),canvas=document.getElementById('screen'),ctx=canvas.getContext('2d');
function draw(){const ms=audio.currentTime*1000,s=timeline.segments.find(s=>s.output_in_ms<=ms&&ms<s.output_out_ms);
canvas.dataset.speaker=s?s.speaker:'pause';ctx.fillStyle=s?({A:'#264653',B:'#49345b',C:'#496047'}[s.speaker]):'#1a222c';ctx.fillRect(0,0,320,180);
ctx.fillStyle='#fff';ctx.font='22px sans-serif';ctx.fillText(s?'Konuşmacı '+s.speaker:'Planlı duraklama / bitiş',12,60);
ctx.font='14px sans-serif';ctx.fillText(s?s.name.slice(0,35):'',12,92);ctx.fillText((ms/1000).toFixed(2)+' sn',12,125);
document.getElementById('position').textContent=s?s.reason:'Planlı duraklama / bitiş';}
for(const s of timeline.segments){const b=document.createElement('button');b.textContent=s.speaker+' · '+(s.output_in_ms/1000).toFixed(2)+' sn';
b.onclick=()=>{audio.currentTime=s.output_in_ms/1000;draw();audio.play().catch(()=>{});};document.getElementById('jump').append(b);}
audio.addEventListener('timeupdate',draw);audio.addEventListener('seeked',draw);draw();
</script></html>'''
    return html.replace('AUDIO',base64.b64encode(audio).decode(),1).replace('TIMELINE',payload,1).encode()


def plan_validate(plan, sources):
    if not isinstance(plan,dict) or type(plan.get('schema')) is not int or plan['schema']!=1:raise ValueError('Şema 1 kaba kurgu planı gerekli.')
    segments=plan.get('segments');references=plan.get('reference')
    min_segs=1 if len(sources)<3 else 3
    if not isinstance(segments,list) or not min_segs<=len(segments)<=30:raise ValueError(f'{min_segs}–30 kurgu kesiti gerekli.')
    if not isinstance(references,list) or len(references)!=len(segments):raise ValueError('Her kesit için ayrı referans eşleme satırı gerekli.')
    if plan.get('source_sha256')!={speaker:s['source']['sha256'] for speaker,s in sources.items()}:
        raise ValueError('Planın dosya özetleri seçilen konuşmacı sürümleriyle uyuşmuyor.')
    for index,(segment,reference) in enumerate(zip(segments,references)):
        if not isinstance(segment,dict) or not isinstance(reference,dict):raise ValueError('Kesit ve referans alanları geçersiz.')
        if not isinstance(segment.get('speaker'),str) or segment['speaker'] not in sources or reference.get('speaker')!=segment['speaker']:raise ValueError('Konuşmacı eşlemesi referansla uyuşmuyor.')
        for row in (segment,reference):
            if type(row.get('start_ms')) is not int or type(row.get('end_ms')) is not int or not 0<=row['start_ms']<row['end_ms']:
                raise ValueError('Kaynak giriş/çıkış aralığı geçersiz.')
        if max(abs(segment[k]-reference[k]) for k in ('start_ms','end_ms'))>200:
            raise ValueError('Kaynak/ref eşleme sapması 200 ms sınırını aşıyor.')
        if not isinstance(segment.get('reason'),str) or not 5<=len(segment['reason'])<=500:raise ValueError('Her kesmenin anlatı gerekçesini yaz.')
        gap=segment.get('gap_ms',0)
        if type(gap) is not int or not 0<=gap<=2000:raise ValueError('Planlı duraklama 0–2000 ms olabilir.')
        if segment.get('overlap_ms',0)!=0:raise ValueError('Bu sürüm üst üste konuşma karıştırmaz; sıralı ses kurgusu kullan.')
    if {s['speaker'] for s in segments}!=set(sources):raise ValueError('Seçilen konuşmacıların her biri planda bulunmalı.')
    return segments,references


def fade(block,rate,channels):
    values=array.array('h',block)
    if sys.byteorder!='little':values.byteswap()
    frames=len(values)//channels;edge=min(rate*5//1000,frames//2)
    for i in range(edge):
        gain=i/max(1,edge)
        for channel in range(channels):
            values[i*channels+channel]=round(values[i*channels+channel]*gain)
            at=(frames-1-i)*channels+channel;values[at]=round(values[at]*gain)
    peak=max(abs(v) for v in values)
    if sys.byteorder!='little':values.byteswap()
    return values.tobytes(),peak


def build_auto_plan(sources, root, *, trim_silences=True, gap_ms=250):
    """Automatically build a validated schema-1 flexible speaker roughcut plan (1..8 speakers, K12)."""
    segments = []
    references = []
    source_sha256 = {speaker: s['source']['sha256'] for speaker, s in sources.items()}
    order = list(sources.keys())
    for idx, speaker in enumerate(order):
        src = sources[speaker]['source']
        content, rate, channels, frames = media.pcm(media.read(src, root))
        spans, _ = speech_spans(content, rate, channels)
        total_ms = max(20, int(frames * 1000 / max(rate, 1)))
        if trim_silences and spans:
            chosen = spans[:max(3, 6 // max(1, len(order)))]
            for s_idx, (f_start, f_end) in enumerate(chosen):
                start_ms = max(0, int(f_start * 1000 / rate))
                end_ms = min(total_ms, max(start_ms + 20, int(f_end * 1000 / rate)))
                seg = {
                    'speaker': speaker,
                    'start_ms': start_ms,
                    'end_ms': end_ms,
                    'gap_ms': gap_ms if (segments and s_idx == 0) else (120 if s_idx > 0 else 0),
                    'reason': f'Konuşmacı {speaker} otomatik konuşma aralığı #{s_idx + 1} (sessizlik kırpıldı)',
                }
                segments.append(seg)
                references.append({'speaker': speaker, 'start_ms': start_ms, 'end_ms': end_ms})
        else:
            end_ms = min(total_ms, 35000)
            seg = {
                'speaker': speaker,
                'start_ms': 0,
                'end_ms': end_ms,
                'gap_ms': gap_ms if idx > 0 else 0,
                'reason': f'Konuşmacı {speaker} tam sıralı konuşma bloğu',
            }
            segments.append(seg)
            references.append({'speaker': speaker, 'start_ms': 0, 'end_ms': end_ms})
    return {
        'schema': 1,
        'source_sha256': source_sha256,
        'segments': segments[:30],
        'reference': references[:30],
    }


def _resolve_speaker_source(db, work, spec, root):
    if spec.get('job') is not None:
        return media.approved(db, work, spec)
    import project_center
    rec = project_center.asset(db, root, work, str(spec.get('asset') or ''), 64 * 1024 * 1024)
    return {
        'job': f"pool:{rec['id']}",
        'version': 1,
        'asset': rec['id'],
        'name': rec['name'],
        'sha256': rec['sha256'],
        'size': rec['size'],
    }


def run(db,data,root):
    work,fingerprint,old=media.scope(db,data,'KURGU-03')
    if old:return old
    specifications=data.get('sources')
    if not isinstance(specifications,list) or not 1<=len(specifications)<=8:
        raise ValueError('En az 1, en çok 8 onaylı konuşmacı kaydı seç (tek kişi Meczup veya çoklu karakter).')
    sources={}
    for spec in specifications:
        sp_name = str(spec.get('speaker') or '').strip() if isinstance(spec, dict) else ''
        if not sp_name or len(sp_name) > 40 or sp_name in sources:
            raise ValueError('Her konuşmacı veya karakter için tekil bir ad seç (ör. Meczup veya A, B, C).')
        sources[sp_name]={'source':_resolve_speaker_source(db,work,spec,root)}
    if len({s['source']['asset'] for s in sources.values()})!=len(sources):
        raise ValueError('Her konuşmacı için ayrı bir ses dosyası seç.')
    raw_plan = data.get('plan')
    if raw_plan is None and data.get('auto_plan') is True:
        raw_plan = build_auto_plan(
            sources, root,
            trim_silences=bool(data.get('trim_silences', True)),
            gap_ms=int(data.get('gap_ms', 250)) if type(data.get('gap_ms', 250)) is int else 250,
        )
    segments,references=plan_validate(raw_plan,sources)
    speaker_desc = ', '.join(sources.keys())
    title_label = ('İz ve Gölge · üç konuşmacı' if set(sources.keys()) == {'A', 'B', 'C'}
                   else f'İz ve Gölge · {len(sources)} konuşmacı ({speaker_desc})')
    report={'task':'KURGU-03','engine':ENGINE,'title':title_label,
            'input_summary':f'{speaker_desc} onaylı ses kayıtları; referanslı kaynak ve çıktı çizelgesi.',
            'status':'Hata','limitations':LIMITATION,'sources':{k:v['source'] for k,v in sources.items()},'segments':[],'measurements':{}}
    outputs=[]
    try:
        format_=None
        for speaker,item in sources.items():
            content,rate,channels,frames=media.pcm(media.read(item['source'],root))
            if format_ and format_!=(rate,channels):raise ValueError('Konuşmacı kayıtları aynı örnekleme ve kanal biçiminde olmalı; dönüştürme yapılmadı.')
            format_=rate,channels;spans,measurement=speech_spans(content,rate,channels)
            report['measurements'][speaker]={**measurement,'sample_rate':rate,'channels':channels,'source_frames':frames}
            if not spans:raise ValueError(f'Konuşmacı {speaker} kaydında işitilebilir ses yok; sessiz kurgu üretilmedi.')
            item.update(content=content,rate=rate,channels=channels,frames=frames,measurement=measurement)
        rate,channels=format_;position=0;pieces=[];cuts=[];gaps=[];used={};peak=0
        for segment,ref in zip(segments,references):
            speaker=segment['speaker'];item=sources[speaker]
            first=(segment['start_ms']*rate+999)//1000;last=segment['end_ms']*rate//1000
            if not first<last<=item['frames']:raise ValueError('Kurgu kesiti kaynak kaydının sınırını aşıyor.')
            if not any(first<b and a<last for a,b in item['measurement']['speech_spans_frames']):
                raise ValueError(f'Konuşmacı {speaker} seçkisinde işitilebilir ses yok.')
            previous=used.setdefault(speaker,[])
            if any(first<b and a<last for a,b in previous):raise ValueError('Aynı konuşma aralığı tekrarlanıyor; mükerrer kesit reddedildi.')
            previous.append((first,last))
            gap=segment.get('gap_ms',0)*rate//1000
            if gap:
                gaps.append({'output_in_ms':position*1000/rate,'duration_ms':gap*1000/rate,'reason':segment['reason']})
                pieces.append(bytes(gap*channels*2));position+=gap
            block=item['content'][first*channels*2:last*channels*2]
            transformed,local_peak=fade(block,rate,channels);peak=max(peak,local_peak)
            cut={'speaker':speaker,**item['source'],'source_in_ms':first*1000/rate,'source_out_ms':last*1000/rate,
                 'first_frame':first,'end_frame_exclusive':last,'frames_read':last-first,'pcm_sha256':hashlib.sha256(block).hexdigest(),
                 'output_first_frame':position,'output_in_ms':position*1000/rate,'output_out_ms':(position+last-first)*1000/rate,
                 'reason':segment['reason'],'reference_boundary_error_ms':max(abs(first*1000/rate-ref['start_ms']),abs(last*1000/rate-ref['end_ms']))}
            cuts.append(cut);pieces.append(transformed);position+=last-first
            if position>rate*120:raise ValueError('Kaba kurgu en çok 120 saniye olabilir.')
        output_pcm=b''.join(pieces);audio=media.wav(output_pcm,rate,channels)
        timeline={'schema':1,'segments':cuts,'planned_gaps':gaps,'duration_ms':position*1000/rate,
                  'sample_rate':rate,'channels':channels,'edge_fade_ms':5,'preview':'320×180 konuşmacı kartları + gerçek kurgu sesi'}
        report['segments']=cuts;report['timeline']=timeline
        report['measurements']={s:{**i['measurement'],'sample_rate':i['rate'],'channels':i['channels'],
                                   'source_frames':i['frames']} for s,i in sources.items()}
        report['checks']={'output_frames':position,'output_duration_ms':position*1000/rate,'overlaps_ms':0,
                          'planned_gap_ms':sum(g['duration_ms'] for g in gaps),
                          'max_reference_boundary_error_ms':max(c['reference_boundary_error_ms'] for c in cuts),
                          'pcm_sha256':hashlib.sha256(output_pcm).hexdigest(),'peak_dbfs':round(20*math.log10(max(peak,1)/32768),2),
                          'word_omissions_verified':False,'speaker_identity_automatic':False,'video_frames_processed':False}
        report['status']='Hazır'
        outputs=[('KURGU-03-kaba-kurgu.wav',audio),('KURGU-03-zaman-cizelgesi.json',json.dumps(timeline,ensure_ascii=False,indent=2).encode()),
                 ('KURGU-03-onizleme.html',preview(audio,timeline))]
    except ValueError as exc:report['error']=str(exc)
    summary=ENGINE+'\n'+LIMITATION+'\n'
    if report['status']=='Hazır':
        summary+='\n'.join(f'{c["speaker"]}: kaynak {kurgu_audio.tc(c["source_in_ms"])}–{kurgu_audio.tc(c["source_out_ms"])} → '
                            f'çıktı {kurgu_audio.tc(c["output_in_ms"])}–{kurgu_audio.tc(c["output_out_ms"])} · {c["reason"]}' for c in report['segments'])
    else:summary+='KURGU ÜRETİLMEDİ: '+report['error']
    return media.finish(db,data,work,fingerprint,report,summary,outputs,root)
