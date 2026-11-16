"""Local media evaluations share approval, provenance, persistence and replay."""
import hashlib
import io
import json
import os
import re
import wave

import agent_specialization
import company_ops
import delivery_review
import durable_files
import kurgu_audio
import workspace_tools as studio


def initialize(db):
    db.execute('''CREATE TABLE IF NOT EXISTS agent_media_evidence (
        run_id TEXT PRIMARY KEY, request_id TEXT NOT NULL UNIQUE,
        fingerprint TEXT NOT NULL, task TEXT NOT NULL, report TEXT NOT NULL
    )''')


def scope(db, data, task):
    work, _, _ = studio.scope(db, {**data, 'room':'Kurgu', 'agent':'Video Kurgucusu'})
    request = studio.field(data, 'request_id', 32)
    if not re.fullmatch('[0-9a-f]{32}', request):
        raise ValueError('Geçerli bir deneme istek kimliği gerekli.')
    fingerprint = hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    old = db.execute('SELECT e.*,r.case_id,c.work FROM agent_media_evidence e '
                     'JOIN agent_evaluation_runs r ON r.id=e.run_id JOIN agent_evaluation_cases c ON c.id=r.case_id '
                     'WHERE request_id=?', (request,)).fetchone()
    if old:
        if (old['fingerprint'],old['task'],old['work']) != (fingerprint,task,work):
            raise ValueError('Aynı istek farklı görev veya girdiyle kullanılamaz.')
        return work, fingerprint, {'id':old['run_id'],'case_id':old['case_id'],'report':json.loads(old['report'])}
    return work, fingerprint, None


def approved(db, work, spec):
    if not isinstance(spec,dict):
        raise ValueError('Onaylı kaynak teslimini seç.')
    job = studio.field(spec,'job',32)
    version = spec.get('version')
    if type(version) is not int or version < 1:
        raise ValueError('Kaynak teslim sürümünü seç.')
    row = db.execute('''SELECT d.*,a.name,a.url,j.work,j.state,j.room,j.agent FROM company_deliveries d
        JOIN company_jobs j ON j.id=d.job JOIN assets a ON a.id=d.asset AND a.work=j.work
        WHERE d.job=? AND d.version=? AND j.work=?''', (job,version,work)).fetchone()
    if not row or row['state'] not in ('Onaylandı','Devredildi') or row['url'] or company_ops.latest_delivery(db,job)['version'] != version:
        raise ValueError('Bu eserin güncel onaylı yerel teslim sürümünü seç.')
    studio.scope(db,dict(row));delivery_review.require_pass(db,job,version)
    if not re.fullmatch('[a-f0-9]{32}',row['asset']):
        raise ValueError('Kaynak dosya kimliği geçersiz.')
    return {'job':job,'version':version,'asset':row['asset'],'name':row['name'],'sha256':row['digest']}


def read(source, root):
    path = root/source['asset']
    if path.is_symlink():
        raise ValueError('Kaynak sembolik bağlantı olamaz.')
    try:
        with path.open('rb') as stream:
            raw = stream.read(kurgu_audio.MAX_BYTES+1)
    except OSError:
        raise ValueError('Ses dosyası açılamadı veya okunamadı.') from None
    if len(raw)>kurgu_audio.MAX_BYTES:
        raise ValueError('Ses okuma sınırı 64 MB.')
    if hashlib.sha256(raw).hexdigest()!=source['sha256']:
        raise ValueError('Ses dosyası onaylı sürümün SHA-256 özetiyle uyuşmuyor.')
    return raw


def _read_pcm(raw, bounds=None):
    try:
        with wave.open(io.BytesIO(raw), 'rb') as stream:
            rate, channels, frames = stream.getframerate(), stream.getnchannels(), stream.getnframes()
            if stream.getsampwidth() != 2 or channels not in (1, 2) or not 8000 <= rate <= 48000 or stream.getcomptype() != 'NONE':
                raise ValueError('16-bit PCM WAV, mono/stereo, 8–48 kHz gerekli.')
            first, stop = 0, frames
            if bounds is not None:
                start, end = bounds
                if end is None:
                    end = frames * 1000 // rate
                if type(start) is not int or type(end) is not int or not 0 <= start < end or end * rate > frames * 1000:
                    raise ValueError('Altyazı kaynak aralığını kayıt süresi içinde seç.')
                if end - start > 120000:
                    raise ValueError('Altyazı için en çok 120 saniyelik aralık seç.')
                first = (start * rate + 999) // 1000
                stop = end * rate // 1000
            if not 0 < stop - first <= rate * 120:
                raise ValueError('Ses kaydı 0–120 saniye arasında olmalı.')
            # Verify the declared end even when the selected frames are earlier.
            if stop < frames:
                stream.setpos(frames - 1)
                if len(stream.readframes(1)) != channels * 2:
                    raise ValueError('Ses verisi eksik; kayıt bütünüyle okunamadı.')
            stream.setpos(first)
            content = stream.readframes(stop - first)
            if len(content) != (stop - first) * channels * 2:
                raise ValueError('Ses verisi eksik; kayıt bütünüyle okunamadı.')
    except (wave.Error, EOFError):
        raise ValueError('Ses okunamadı; geçerli PCM WAV gerekli.') from None
    return content, rate, channels, frames, first, stop


def pcm(raw):
    return _read_pcm(raw)[:4]


def pcm_clip(raw, start, end):
    return _read_pcm(raw, (start, end))


def wav(content, rate, channels):
    output=io.BytesIO()
    with wave.open(output,'wb') as stream:
        stream.setnchannels(channels);stream.setsampwidth(2);stream.setframerate(rate);stream.writeframes(content)
    return output.getvalue()


def output(db,root,work,name,content,owned):
    identity=studio.identifier();path=root/identity
    with path.open('xb') as stream:
        owned.append(path);stream.write(content);stream.flush();os.fsync(stream.fileno())
    durable_files.sync_parent(path)
    db.execute('INSERT INTO assets VALUES (?,?,?,?,?,?)',(identity,work,name,len(content),None,studio.stamp()))
    db.execute('INSERT INTO room_files VALUES (?,?,?,?)',(identity,'Kurgu','Video Kurgucusu','Taslaklar'))
    return {'asset':identity,'name':name,'sha256':hashlib.sha256(content).hexdigest(),'bytes':len(content)}


def finish(db,data,work,fingerprint,report,summary,outputs,root):
    case,run=studio.identifier(),studio.identifier()
    context=agent_specialization.resolve(db,work,'Video Kurgucusu')
    report['context']=context
    report['context_usage']='Onaylı iş tanımı/tercihler iz için donduruldu; yerel motor serbest metin kurallarını yorumlamaz. Tercihler harcama/yayın yetkisi vermez.'
    report['assessment']='Bağımsız değerlendirme bekliyor'
    owned=[]
    try:
        report['outputs']=[output(db,root,work,name,content,owned) for name,content in outputs]
        db.execute('INSERT INTO agent_evaluation_cases VALUES (?,?,?,?,?,?,?,?)',
                   (case,work,'Kurgu','Video Kurgucusu',report['task']+' · '+report['title'],
                    report['input_summary'],'Doğru onaylı kaynaklar; zaman ve teknik kanıt; ayrı inceleme.',studio.stamp()))
        method=context['method']
        db.execute('INSERT INTO agent_evaluation_runs VALUES (?,?,?,?,?,?,?,?)',
                   (run,case,method['version'] if method else 0,report['engine'],summary,
                    'Değerlendirme bekliyor','',studio.stamp()))
        db.execute('INSERT INTO agent_media_evidence VALUES (?,?,?,?,?)',
                   (run,data['request_id'],fingerprint,report['task'],json.dumps(report,ensure_ascii=False)))
        agent_specialization.record(db,'evaluation',run,work,'','Video Kurgucusu',context)
    except Exception:
        for path in owned:path.unlink(missing_ok=True)
        raise
    return {'id':run,'case_id':case,'report':report}
