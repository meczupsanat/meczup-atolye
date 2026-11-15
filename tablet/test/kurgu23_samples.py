"""Real audible synthetic speech fixture; the app itself has no TTS dependency."""
import base64
import hashlib
import io
import json
import wave
import zlib
from pathlib import Path

FIXTURE=json.loads((Path(__file__).parent/'fixtures/kurgu23_speech.json').read_text())


def speech(index=0):
    item=FIXTURE['samples'][index]
    raw=zlib.decompress(base64.b64decode(item['wav_zlib_b64']))
    assert hashlib.sha256(raw).hexdigest()==item['sha256']
    return raw


def subtitle_sample():
    pieces=[];cues=[];at=0
    for i in (0,1):
        item=FIXTURE['samples'][i]
        with wave.open(io.BytesIO(speech(i)),'rb') as reader:pcm=reader.readframes(reader.getnframes())
        cues.append({'start_ms':round(at+item['start_ms']),'end_ms':round(at+item['end_ms']),'text':item['text']})
        pieces.append(pcm);at+=len(pcm)/32
    output=io.BytesIO()
    with wave.open(output,'wb') as writer:
        writer.setnchannels(1);writer.setsampwidth(2);writer.setframerate(16000);writer.writeframes(b''.join(pieces))
    raw=output.getvalue()
    return raw,'\n\n'.join(FIXTURE['samples'][i]['text'] for i in (0,1)),{'audio_sha256':hashlib.sha256(raw).hexdigest(),'cues':cues}


def approve(fixture,name,raw):
    job=fixture.api('/api/ekip',{'work':fixture.work,'room':'Müzisyen','agent':'Müzisyen','title':name,'brief':'İzinli üretilmiş konuşma denemesi.'})['id']
    asset=fixture.asset(name,raw)
    fixture.api('/api/ekip-teslim',{'job':job,'version':0,'action':'deliver','asset':asset,'note':'Deneme ses sürümü.'})
    fixture.approve_delivery(job,1)
    return {'job':job,'version':1},asset


def subtitle_input(fixture):
    raw,text,reference=subtitle_sample()
    source,asset=approve(fixture,'altyazi-konusma.wav',raw)
    return {'work':fixture.work,'source':source,'transcript':text,'reference':reference,'request_id':'2'*32},asset


def roughcut_plan():
    segments=[]
    for speaker,item,reason in zip(('A','B','C'),FIXTURE['samples'],
        ('İlk konuşmacı anlatının sorusunu kurar.','İkinci konuşmacı bakış açısını karşılaştırır.','Üçüncü konuşmacı iki fikri sonuçta birleştirir.')):
        segments.append({'speaker':speaker,'start_ms':round(item['start_ms']),'end_ms':round(item['end_ms']),
                         'gap_ms':0 if speaker=='A' else 250,'reason':reason})
    return {'schema':1,'source_sha256':{s:i['sha256'] for s,i in zip(('A','B','C'),FIXTURE['samples'])},
            'segments':segments,'reference':[{k:seg[k] for k in ('speaker','start_ms','end_ms')} for seg in segments]}


def roughcut_input(fixture):
    sources=[]
    for index,speaker in enumerate(('A','B','C')):
        source,_=approve(fixture,'konusmaci-'+speaker+'.wav',speech(index));sources.append({**source,'speaker':speaker})
    return {'work':fixture.work,'sources':sources,'plan':roughcut_plan(),'request_id':'7'*32}
