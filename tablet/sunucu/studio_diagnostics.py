"""Local metadata-only diagnostics and selected abandoned upload cleanup."""
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import shutil

import build_info
import local_studio_tools as tools
import project_center
import workspace_tools as studio


def canonical(value):return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'))


def signature(secret,value):return hmac.new(secret.encode(),canonical(value).encode(),'sha256').hexdigest()


def temporary_files(db,root,secret):
    folder=root.parent/'uzak-arac-gecici';result=[]
    if folder.is_symlink():return result
    for row in db.execute('''SELECT u.id,u.grant_id,g.expires,g.revoked,g.state FROM remote_tool_uploads u
                            JOIN remote_tool_grants g ON g.id=u.grant_id'''):
        if not re.fullmatch('[a-f0-9]{32}',row['id']):continue
        path=folder/row['id']
        if path.is_symlink() or not path.is_file():continue
        eligible=bool(row['revoked'] or row['expires']<=studio.stamp() or row['state']=='completed')
        size=path.stat().st_size
        entry={'id':row['id'],'bytes':size,'eligible':eligible,'reason':'İş tamamlandı/izin iptal edildi veya süresi doldu.' if eligible else 'Aktif aktarım; temizlenemez.'}
        if eligible:
            digest=hashlib.sha256()
            with path.open('rb') as source:
                for block in iter(lambda:source.read(1024*1024),b''):digest.update(block)
            entry['sha256']=digest.hexdigest();entry['proof']=signature(secret,{key:value for key,value in entry.items() if key!='proof'})
        result.append(entry)
    return result


def report(db,root,secret):
    versions=[]
    for executable,flag in (('ffmpeg','-version'),('ffprobe','-version'),('tesseract','--version'),('whisper-cli','--help')):
        exists=bool(shutil.which(executable));version=None
        if exists:
            try:
                lines=tools.native([executable,flag],timeout=3).decode(errors='replace').splitlines()
                version=next((line[:180] for line in lines if line.strip()),None)
            except (ValueError,OSError):version='Sürüm bilgisi okunamadı.'
        versions.append({'tool':executable,'present':exists,'version':version})
    failed=[dict(row) for row in db.execute("SELECT run,position,ordinal,tool,state,attempt FROM personal_tool_operations WHERE state='blocked' ORDER BY rowid DESC LIMIT 50")]
    counters={table:db.execute('SELECT COUNT(*) FROM '+table).fetchone()[0] for table in
              ('works','assets','company_jobs','company_deliveries','personal_runs','episode_artifacts','episode_packages')}
    revision=os.getenv('MECZUP_SOURCE_REVISION','')
    try:free=shutil.disk_usage(root).free
    except OSError:free=None
    return {'schema':1,'application':{'version':build_info.VERSION,'version_code':build_info.VERSION_CODE,
            'id':build_info.APPLICATION_ID,'source_revision':revision if re.fullmatch('[a-f0-9]{40}',revision) else None},
            'tools':versions,'counts':counters,'failed_steps':failed,'storage_free_bytes':free,
            'temporary_files':temporary_files(db,root,secret),
            'notice':'Tanı özgün eser metni/ses/görüntüsü, bağlantı anahtarı, hesap veya ham hata yanıtı içermez. Kaynak revizyonu bilinmiyorsa boş gösterilir.'}


def clean(db,root,data,secret):
    selected=data.get('files')
    if data.get('confirmed') is not True or not isinstance(selected,list) or not 1<=len(selected)<=100 or any(not isinstance(row,dict) for row in selected):
        raise ValueError('Temizlenecek geçici aktarım dosyalarını seç.')
    ids=[studio.field(row,'id',32) for row in selected]
    if len(set(ids))!=len(ids):raise ValueError('Geçici dosya seçimi yinelenemez.')
    current={row['id']:row for row in temporary_files(db,root,secret)}
    for row in selected:
        now=current.get(row['id'])
        if not now or not now['eligible'] or not hmac.compare_digest(str(row.get('proof','')),now['proof']):
            raise ValueError('Geçici dosya veya aktarım durumu değişti. Güncel alan görünümünü aç.')
    cleaned=0
    for identity in ids:
        if (root.parent/'uzak-arac-gecici').is_symlink():raise ValueError('Geçici alanın konumu değişti.')
        path=root.parent/'uzak-arac-gecici'/identity
        path.unlink();cleaned+=current[identity]['bytes']
        db.execute('DELETE FROM remote_tool_uploads WHERE id=?',(identity,))
    return {'cleaned_files':len(ids),'cleaned_bytes':cleaned,'original_assets_changed':False}


def execute(db,data,root,secret):
    work=studio.field(data,'work',32);studio.work_row(db,work)
    if data.get('action')=='export':
        content=report(db,root,secret)
        # Cleanup proofs are bearer capabilities for local deletion, not diagnostic evidence.
        for row in content['temporary_files']:row.pop('proof',None)
        return project_center.save_file(db,root,work,'atolye-tani.json',json.dumps(content,ensure_ascii=False,indent=2).encode())
    if data.get('action')=='clean':return clean(db,root,data,secret)
    raise ValueError('Tanı işlemi geçersiz.')
