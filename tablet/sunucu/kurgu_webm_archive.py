"""GEL-017: explicit, verified, local KURGU-04 WebM asset provenance.

The owner's saved video is an UNREVIEWED artistic draft, not an approved
delivery, publication, decoded media verification, or remote model result.
Upload uses the existing idempotent octet-stream /api/eser-dosya handler.
Only this owner-approved linking step writes a source provenance receipt.
"""
import hashlib
import hmac
import json
import re

import kurgu_media
import kurgu_captions
import workspace_tools as studio

MAX_VIDEO = 128 * 1024 * 1024
CHUNK = 1024 * 1024
NOTICE = ('Yalnız yerel eserin dosyası ve kaba kurgunun kaynak kanıtı bağlanır. '
          'WebM akış başlıkları kontrol edilir; ses/video oynatılarak veya '
          'sanatsal açıdan denetlenmiş sayılmaz. Bu işlem oda teslimini '
          'onaylamaz, yayın açmaz, model çalıştırmaz, para harcamaz.')


def initialize(db):
    db.executescript("""
      CREATE TABLE IF NOT EXISTS kurgu_webm_archive (
        request_id TEXT PRIMARY KEY,
        work TEXT NOT NULL,
        source_run TEXT NOT NULL,
        asset TEXT NOT NULL UNIQUE,
        digest TEXT NOT NULL,
        bytes INTEGER NOT NULL,
        manifest TEXT NOT NULL,
        created TEXT NOT NULL
      );
      CREATE INDEX IF NOT EXISTS kurgu_webm_archive_work
        ON kurgu_webm_archive(work,created);
    """)


def _identifier(data,key):
    value=studio.field(data,key,32)
    if not re.fullmatch('[a-f0-9]{32}',value):
        raise ValueError('WebM kaynak/istek kimliği geçersiz.')
    return value


def _hash_file(path, max_bytes):
    if path.is_symlink() or not path.is_file():
        raise ValueError('Yerel kaynak dosya kayıp veya sembolik bağlantı; kayıt yapılmadı.')
    hasher=hashlib.sha256()
    size=0
    try:
        with path.open('rb') as reader:
            while True:
                chunk=reader.read(CHUNK)
                if not chunk:break
                size+=len(chunk)
                if size>max_bytes:raise ValueError('Dosya izinli okuma sınırını aşıyor.')
                hasher.update(chunk)
    except OSError:
        raise ValueError('Yerel kaynak okunamadı; kayıt yapılmadı.') from None
    return size,hasher.hexdigest()


def source(db,root,work,run):
    studio.work_row(db,work)
    studio.scope(db,{'work':work,'room':'Kurgu','agent':'Video Kurgucusu'})
    row=db.execute("""SELECT e.report,c.work,c.room,c.agent FROM agent_media_evidence e
      JOIN agent_evaluation_runs r ON r.id=e.run_id
      JOIN agent_evaluation_cases c ON c.id=r.case_id
      WHERE e.run_id=? AND c.work=?""",(run,work)).fetchone()
    if not row or row['room']!='Kurgu' or row['agent']!='Video Kurgucusu':
        raise ValueError('Bu eserin kaba kurgu kaydı bulunamadı.')
    report=json.loads(row['report'])
    if report.get('task')!='KURGU-03' or report.get('status')!='Hazır':
        raise ValueError('Sadece kaynakları doğrulanmış, Hazır kaba kurgu çıktısı bağlanabilir.')
    outputs=report.get('outputs',[])
    wav=next((entry for entry in outputs if entry.get('name')=='KURGU-03-kaba-kurgu.wav'),None)
    if not wav:raise ValueError('Kaba kurgunun gerçek WAV kaynağı bulunamadı.')
    existing=db.execute('SELECT id,size,url FROM assets WHERE id=? AND work=?',
                        (wav['asset'],work)).fetchone()
    if not existing or existing['url']:
        raise ValueError('Kaynak WAV bu esere ait yerel dosya değil.')
    size,digest=_hash_file(root/wav['asset'],64*1024*1024)
    if (size,digest)!=(wav['bytes'],wav['sha256']) or size!=existing['size']:
        raise ValueError('Kaba kurgunun WAV dosyasının kayıtlı SHA-256 özeti değişmiş.')
    sources=report.get('sources',{})
    if not isinstance(sources,dict) or not 1<=len(sources)<=8:
        raise ValueError('Konuşmacı kaynak kanıtı eksik.')
    checked={}
    for speaker,item in sources.items():
        if str(item.get('job','')).startswith('pool:'):
            _,actual=_hash_file(root/item['asset'],64*1024*1024)
            if actual!=item['sha256']:
                raise ValueError('Konuşmacı '+speaker+' kaynak WAV özeti değişmiş.')
        else:
            current=kurgu_media.approved(db,work,{'job':item['job'],'version':item['version']})
            if current!=item:
                raise ValueError('Konuşmacı '+speaker+' tesliminin onaylı sürümü değişmiş.')
            _,actual=_hash_file(root/current['asset'],64*1024*1024)
            if actual!=item['sha256']:
                raise ValueError('Konuşmacı '+speaker+' kaynak WAV özeti değişmiş.')
        checked[speaker]={'asset':item['asset'],'job':item['job'],
                          'version':item['version'],'sha256':item['sha256']}
    return {'run':run,'wav':{'asset':wav['asset'],'sha256':digest,'bytes':size},
            'speakers':checked,'pcm_sha256':report['checks']['pcm_sha256'],
            'duration_ms':report['timeline']['duration_ms'],
            'report_sha256':hashlib.sha256(json.dumps(report,sort_keys=True,
                              ensure_ascii=False,separators=(',',':')).encode()).hexdigest()}


def _video(db,root,work,asset):
    row=db.execute('SELECT name,size,url FROM assets WHERE id=? AND work=?',
                   (asset,work)).fetchone()
    if not row or row['url'] or not row['name'].lower().endswith('.webm'):
        raise ValueError('Bu eserin yüklenmiş yerel WebM dosyasını seç.')
    if not 1024 <= row['size'] <= MAX_VIDEO:
        raise ValueError('WebM kayıt boyutu 1 KB–128 MB aralığında olmalı.')
    path=root/asset
    size,digest=_hash_file(path,MAX_VIDEO)
    if size!=row['size']:raise ValueError('Yüklenen WebM dosyasının boyutu değişmiş.')
    with path.open('rb') as stream:header=stream.read(65536)
    if (not header.startswith(bytes.fromhex('1a45dfa3')) or
        b'webm' not in header[:1024].lower() or
        not any(tag in header for tag in (b'V_VP8',b'V_VP9')) or
        b'A_OPUS' not in header):
        raise ValueError('WebM EBML/VP8-VP9/Opus akış işaretleri bulunamadı; sahte veya desteklenmeyen video bağlanmaz.')
    return {'asset':asset,'name':row['name'],'bytes':size,'sha256':digest,
            'header_checks':{'ebml_webm':True,'video_track_marker':True,
                             'opus_track_marker':True,
                             'frames_decoded':False,'audio_samples_decoded':False}}


def _caption(db,root,work,identity,expected_sha256,duration_ms):
    if not re.fullmatch('[a-f0-9]{32}',identity or '') or not re.fullmatch('[a-f0-9]{64}',expected_sha256 or ''):
        raise ValueError('Altyazı kaynak kimliği veya SHA-256 biçimi geçersiz.')
    row=db.execute('SELECT name,size,url FROM assets WHERE id=? AND work=?',
                   (identity,work)).fetchone()
    if not row or row['url'] or not row['name'].lower().endswith('.srt') or not 0<row['size']<=kurgu_captions.MAX_BYTES:
        raise ValueError('Bu eserin yerel, en çok 16 KB SRT altyazı dosyasını seç.')
    path=root/identity
    size,sha256=_hash_file(path,kurgu_captions.MAX_BYTES)
    if size!=row['size'] or sha256!=expected_sha256:
        raise ValueError('Altyazı SRT dosyası veya SHA-256 özeti değişmiş.')
    if path.is_symlink():raise ValueError('Altyazı dosyası sembolik bağlantı olamaz.')
    with path.open('rb') as handle:raw=handle.read(kurgu_captions.MAX_BYTES+1)
    checked=kurgu_captions.parse_srt(raw,duration_ms)
    if checked['sha256']!=sha256:
        raise ValueError('Altyazı okuma sırasında değişmiş; yeniden kontrol et.')
    return {'asset':identity,'name':row['name'],'sha256':sha256,
            'bytes':size,'cue_count':checked['count'],
            'first_ms':checked['first_ms'],'last_ms':checked['last_ms'],
            'user_timed_to_final_mix':True,
            'alignment_verified_by_machine':False,
            'limitation':checked['timeline_verified']}


def _record(db,root,data):
    work=_identifier(data,'work')
    run=_identifier(data,'source_run')
    asset=_identifier(data,'asset')
    req=_identifier(data,'request_id')
    snapshot=source(db,root,work,run)
    video=_video(db,root,work,asset)
    caption=None
    if data.get('caption_asset'):
        if data.get('caption_confirmed') is not True:
            raise ValueError('Altyazının son üç sesli kurguya göre elle doğrulandığını ayrıca onayla.')
        caption=_caption(db,root,work,_identifier(data,'caption_asset'),
                         studio.field(data,'caption_sha256',64),snapshot['duration_ms'])
    elif any(key in data for key in ('caption_sha256','caption_confirmed')):
        raise ValueError('Altyazı bilgisi için doğrulanmış SRT kaynak dosyası seç.')
    return {'schema':1,'kind':'kurgu04-work-archive','work':work,
            'source_run':run,'request_id':req,
            'video':video,'source':snapshot,'caption':caption,
            'state':'Taslak arşiv · bağımsız insan denetimi bekliyor',
            'approved':False,'published':False,
            'limitations':NOTICE}


def _signature(secret,record):
    return hmac.new(secret.encode(),json.dumps(record,sort_keys=True,
       ensure_ascii=False,separators=(',',':')).encode(),hashlib.sha256).hexdigest()


def preview(db,root,data,secret):
    record=_record(db,root,data)
    return {'request_id':record['request_id'],'work':record['work'],
            'source_run':record['source_run'],'video':record['video'],
            'source':record['source'],'caption':record['caption'],'state':record['state'],
            'approval':_signature(secret,record),'notice':NOTICE,
            'fee':'Yerel dosya kaydı; dış servis ücreti yok.'}


def bind(db,root,data,secret):
    if data.get('confirmed') is not True:
        raise ValueError('WebM dosyasını bu esere kaynak kanıtıyla bağlamak için açık onay ver.')
    request_id=_identifier(data,'request_id')
    old=db.execute('SELECT * FROM kurgu_webm_archive WHERE request_id=?',(request_id,)).fetchone()
    if old:
        if (old['work'],old['source_run'],old['asset'])!=(
            _identifier(data,'work'),_identifier(data,'source_run'),_identifier(data,'asset')):
            raise ValueError('Aynı arşiv isteği başka esere veya dosyaya bağlanamaz.')
        old_caption=json.loads(old['manifest']).get('caption')
        if (old_caption or {}).get('asset')!=(data.get('caption_asset') or None) or \
           (old_caption or {}).get('sha256')!=(data.get('caption_sha256') or None) or \
           bool(old_caption)!=bool(data.get('caption_confirmed',False)):
            raise ValueError('Aynı arşiv isteği farklı altyazı kaynağı ile tekrarlanamaz.')
        # Read-only replay after a lost response; do not relink or create records.
        return {'request_id':request_id,'asset':old['asset'],
                'manifest':json.loads(old['manifest']),'replayed':True}
    record=_record(db,root,data)
    approval=studio.field(data,'approval',64)
    if not hmac.compare_digest(approval,_signature(secret,record)):
        raise ValueError('WebM veya onaylı ses kaynağı değişti. Yeniden önizle ve onayla.')
    used=db.execute('SELECT request_id FROM kurgu_webm_archive WHERE asset=?',
                    (record['video']['asset'],)).fetchone()
    if used:raise ValueError('Bu video zaten başka bir kaynak kaydına bağlanmış.')
    manifest={**record,'archived_at':studio.stamp()}
    db.execute('INSERT INTO kurgu_webm_archive VALUES (?,?,?,?,?,?,?,?)',
      (request_id,record['work'],record['source_run'],record['video']['asset'],
       record['video']['sha256'],record['video']['bytes'],
       json.dumps(manifest,ensure_ascii=False,sort_keys=True),manifest['archived_at']))
    # Room-file mapping makes the draft visible to Kurgu without auto-delivery.
    import room_files
    room_files.take_over(db,root,record['video']['asset'],('Kurgu','Video Kurgucusu','Taslaklar'))
    return {'request_id':request_id,'asset':record['video']['asset'],
            'manifest':manifest,'replayed':False}


def listing(db,work):
    studio.work_row(db,work)
    items=[{'request_id':r['request_id'],'asset':r['asset'],
            'source_run':r['source_run'],'digest':r['digest'],
            'bytes':r['bytes'],'created':r['created'],
            'manifest':json.loads(r['manifest'])}
           for r in db.execute('''SELECT * FROM kurgu_webm_archive
                     WHERE work=? ORDER BY created DESC,request_id DESC LIMIT 30''',(work,))]
    return {'items':items,'notice':NOTICE,'download_is_approval':False}


def integrity(db,root,query):
    """Read-only owner verification BEFORE playback; does not certify media codec."""
    work=_identifier(query,'work')
    asset=_identifier(query,'asset')
    stored=db.execute('SELECT * FROM kurgu_webm_archive WHERE work=? AND asset=?',
                      (work,asset)).fetchone()
    if not stored:
        raise ValueError('Bu eserin kaynak izi kayıtlı WebM taslağı bulunamadı.')
    manifest=json.loads(stored['manifest'])
    current_video=_video(db,root,work,asset)
    if (current_video['sha256'],current_video['bytes'])!=(stored['digest'],stored['bytes']):
        raise ValueError('Kayıtlı WebM taslağı değişmiş. Önce dosya bütünlüğünü onar.')
    current_source=source(db,root,work,stored['source_run'])
    if current_source!=manifest['source']:
        raise ValueError('Kaba kurgunun kaynağı veya onaylı konuşmacı sürümü değişmiş.')
    caption=manifest.get('caption')
    if caption:
        current_caption=_caption(db,root,work,caption['asset'],caption['sha256'],
                                 current_source['duration_ms'])
        if current_caption!=caption:
            raise ValueError('WebM altyazı SRT kaynağı değiştirilmiş.')
    return {'work':work,'asset':asset,'source_run':stored['source_run'],
            'video':current_video,'source':current_source,'caption':caption,
            'archive_created':stored['created'],
            'verified_now':studio.stamp(),'can_review':True,
            'limitation':('Sunucu WebM dosyasının ve kaba kurgudaki onaylı ses kaynaklarının '
                          'SHA-256 özünü yeniden okudu. İçerikte gerçek video oynatma, '
                          'görüntü/ses senkronu ve sanatsal kalite yalnız insan tarafından '
                          'WebView oynatıcısında ayrıca kontrol edilir.')}
