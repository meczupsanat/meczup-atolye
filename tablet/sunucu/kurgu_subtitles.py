"""KURGU-02: human transcript aligned to measured speech, never invented ASR."""
import array
import hashlib
import math
import re
import sys
import textwrap

import kurgu_audio
import kurgu_media as media
import workspace_tools as studio
import json

ENGINE='KURGU-02 / yerel döküm hizalama v1'
LIMITATION=('Metin kullanıcının doğruladığı dökümdür; otomatik konuşma tanıma yapılmadı. '
            'Zamanlar ses enerjisinden çıkarılır; kelime içi hizalama tahminidir. '
            'Duyulmayan sözler [anlaşılmıyor] olarak girilmeli. Bağımsız dinleme gerekiyor.')


def speech_spans(content,rate,channels):
    values=array.array('h',content)
    if sys.byteorder!='little':values.byteswap()
    frames=len(values)//channels;step=max(1,rate//50)
    windows=[]
    for first in range(0,frames,step):
        block=values[first*channels:min(frames,first+step)*channels]
        rms=math.sqrt(sum(v*v for v in block)/len(block))/32768
        windows.append((first,min(frames,first+step),20*math.log10(max(rms,1/32768))))
    threshold=max(-48,min(-30,max(w[2] for w in windows)-28))
    active=[w for w in windows if w[2]>threshold]
    spans=[]
    for first,last,_ in active:
        if spans and (first-spans[-1][1])*1000/rate<=240:spans[-1][1]=last
        else:spans.append([first,last])
    spans=[[max(0,a-rate*40//1000),min(frames,b+rate*40//1000)] for a,b in spans if (b-a)*1000/rate>=180]
    return spans,{'window_ms':20,'threshold_dbfs':round(threshold,2),'join_gap_ms':240,'padding_ms':40,
                  'speech_spans_frames':spans,'frames_read':frames,'pcm_sha256':hashlib.sha256(content).hexdigest()}


def edit_distance(expected,actual):
    previous=list(range(len(actual)+1))
    for index,word in enumerate(expected,1):
        current=[index]
        for j,other in enumerate(actual,1):
            current.append(min(current[-1]+1,previous[j]+1,previous[j-1]+(word!=other)))
        previous=current
    return previous[-1]


def words(text):
    return re.findall(r'\w+',text.casefold())


def reference_metrics(reference,cues,source,duration):
    if reference is None:return {'available':False,'reason':'Zamanlı bağımsız referans yüklenmedi; doğruluk/sapma ölçülmedi.'}
    if not isinstance(reference,dict) or reference.get('audio_sha256')!=source['sha256']:
        raise ValueError('Referans bu ses dosyasının SHA-256 özetiyle eşleşmiyor.')
    rows=reference.get('cues')
    if not isinstance(rows,list) or not 1<=len(rows)<=100:
        raise ValueError('Referans 1–100 zamanlı satır içermeli.')
    previous=0
    for row in rows:
        if (not isinstance(row,dict) or type(row.get('start_ms')) is not int or type(row.get('end_ms')) is not int
            or not previous<=row['start_ms']<row['end_ms']<=duration or not isinstance(row.get('text'),str)
            or not 1<=len(row['text'])<=1000):raise ValueError('Referans zaman/sıra/metin alanlarını kontrol et.')
        previous=row['end_ms']
    expected=words(' '.join(r['text'] for r in rows));actual=words(' '.join(r['text'] for r in cues))
    if len(expected)>2000 or len(actual)>2000:raise ValueError('Referans metni çok uzun.')
    distance=edit_distance(expected,actual)
    matched=len(rows)==len(cues)
    differences=[abs(row[key]-cue[key]) for row,cue in zip(rows,cues) for key in ('start_ms','end_ms')] if matched else []
    return {'available':True,'word_errors':distance,'reference_words':len(expected),
            'word_error_rate':distance/len(expected) if expected else None,
            'word_metric_scope':'Girilen dökümün referansla tutarlılığı; ASR başarısı değildir.',
            'cue_count_matches':matched,'mean_boundary_error_ms':round(sum(differences)/len(differences),2) if differences else None,
            'max_boundary_error_ms':max(differences) if differences else None}


def subtitles(lines,spans,rate):
    if len(lines)!=len(spans):
        raise ValueError(f'{len(spans)} konuşma aralığı bulundu, {len(lines)} döküm paragrafı verildi. '
                         'Her konuşma aralığı için ayrı paragraf kullan; zaman uydurulmadı.')
    cues=[]
    for line,(first,last) in zip(lines,spans):
        wrapped=textwrap.wrap(line,width=42,break_long_words=True,break_on_hyphens=False)
        groups=['\n'.join(wrapped[i:i+2]) for i in range(0,len(wrapped),2)]
        start,end=math.ceil(first*1000/rate),math.floor(last*1000/rate)
        weight=sum(len(group.replace('\n',' ')) for group in groups);at=start
        for index,group in enumerate(groups):
            stop=end if index==len(groups)-1 else at+round((end-start)*len(group.replace('\n',' '))/weight)
            if stop<=at:raise ValueError('Döküm bu ses aralığına sığmıyor.')
            cues.append({'start_ms':at,'end_ms':stop,'text':group,
                         'reason':'20 ms PCM enerji eşiği; 240 ms iç duraklamalar birleşti; satır en çok 42 karakter. '
                                  'Uzun paragraf bölünürse süre metin uzunluğuna oranlandı.'})
            at=stop
    return cues


def serialize(cues,vtt=False):
    def stamp(ms):return kurgu_audio.tc(ms).replace('.',',' if not vtt else '.')
    entries=[f'{i}\n{stamp(c["start_ms"])} --> {stamp(c["end_ms"])}\n{c["text"]}' for i,c in enumerate(cues,1)]
    return (('WEBVTT\n\n' if vtt else '')+'\n\n'.join(entries)+'\n').encode('utf-8')


def run(db,data,root):
    work,fingerprint,old=media.scope(db,data,'KURGU-02')
    if old:return old
    source=media.approved(db,work,data.get('source'))
    clip=None
    if data.get('job'):
        row=db.execute('SELECT c.content FROM job_source_clips c JOIN company_jobs j ON j.id=c.job WHERE c.job=? AND j.work=?',(data['job'],work)).fetchone()
        if not row:raise ValueError('Kurgu görevinin sabit ses girdisi yok.')
        clip=json.loads(row[0])
        if any(clip[key]!=source[other] for key,other in (('job','job'),('version','version'),('asset','asset'),('digest','sha256'))):raise ValueError('Altyazı kaynağı kurgu görevinin onaylı ses sürümüyle uyuşmuyor.')
        if data.get('start_ms')!=clip['start_ms'] or data.get('end_ms')!=clip['end_ms']:raise ValueError('Altyazı aralığı kurgu görevinin sabit aralığıyla uyuşmuyor.')
    transcript=studio.field(data,'transcript',6000)
    lines=[re.sub(r'\s+',' ',p).strip() for p in re.split(r'\n\s*\n',transcript) if p.strip()]
    if not 1<=len(lines)<=100:raise ValueError('Dökümde 1–100 konuşma paragrafı kullan.')
    report={'task':'KURGU-02','engine':ENGINE,'title':source['name'][:90],'source':source,
            'input_summary':f'Onaylı {source["job"]} v{source["version"]}; {len(lines)} döküm paragrafı.',
            'status':'Hata','readable':False,'limitations':LIMITATION,'cues':[]}
    outputs=[]
    try:
        raw=media.read(source,root);content,rate,channels,frames=media.pcm(raw)
        start=data.get('start_ms',0);end=data.get('end_ms',math.floor(frames*1000/rate))
        if type(start) is not int or type(end) is not int or not 0<=start<end<=frames*1000/rate:raise ValueError('Altyazı kaynak aralığını kayıt süresi içinde seç.')
        first=math.ceil(start*rate/1000);stop=math.floor(end*rate/1000)
        content=content[first*channels*2:stop*channels*2];selected_frames=stop-first
        report['source_clip']={'job':data.get('job'),'source':source,'start_ms':start,'end_ms':end,'timeline':'Altyazı 0 = seçili kaynak başlangıcı'}
        spans,measurement=speech_spans(content,rate,channels)
        report['readable']=True
        report['measurement']={**measurement,'sample_rate':rate,'channels':channels,'first_frame':first,
                               'end_frame_exclusive':stop,'source_duration_ms':frames*1000/rate,'output_duration_ms':selected_frames*1000/rate,
                               'tool':'Python wave/array; yerel PCM enerji hizalama v1','python':sys.version.split()[0]}
        if not spans:raise ValueError('Konuşma aralığı bulunamadı; sessiz kayıttan söz üretilmedi.')
        cues=subtitles(lines,spans,rate)
        metrics=reference_metrics(data.get('reference'),cues,source,selected_frames*1000/rate)
        report['cues']=cues;report['reference']=metrics
        report['checks']={'out_of_bounds':sum(c['end_ms']>selected_frames*1000/rate or c['start_ms']<0 for c in cues),
                          'overlaps':sum(b['start_ms']<a['end_ms'] for a,b in zip(cues,cues[1:])),
                          'max_line_length':max(len(line) for c in cues for line in c['text'].split('\n')),
                          'max_lines':max(len(c['text'].split('\n')) for c in cues),
                          'max_characters_per_second':round(max(len(c['text'].replace('\n',' '))*1000/(c['end_ms']-c['start_ms']) for c in cues),2)}
        report['warnings']=[]
        if report['checks']['max_characters_per_second']>20:report['warnings'].append('Okuma hızı 20 karakter/sn sınırını aşıyor; bağımsız düzeltme gerekli.')
        if metrics.get('max_boundary_error_ms',0) is not None and metrics.get('max_boundary_error_ms',0)>200:report['warnings'].append('Referans zaman sapması 200 ms sınırını aşıyor.')
        if metrics.get('available') and not metrics.get('cue_count_matches'):report['warnings'].append('Referans satır sayısı farklı; zaman sapması ölçülmedi.')
        report['status']='Hazır'
        outputs=[('KURGU-02-altyazi.srt',serialize(cues)),('KURGU-02-altyazi.vtt',serialize(cues,True))]
    except ValueError as exc:report['error']=str(exc)
    summary=ENGINE+'\n'+LIMITATION+'\n'+(serialize(report['cues']).decode() if report['status']=='Hazır' else 'ALTYAZI ÜRETİLMEDİ: '+report['error'])
    return media.finish(db,data,work,fingerprint,report,summary,outputs,root)
