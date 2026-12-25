"""Transfer an Atölye snapshot between Termux and the tablet app."""

import argparse
import hashlib
import json
import re
import shutil
import sqlite3
import time
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

from yedekle import backup

DATABASE = 'atolye.sqlite3'
MEMBER = re.compile(r'eser-dosyalari/[0-9a-f]{32}')
MAX_ASSET = 256 * 1024 * 1024
MAX_ARCHIVE_CONTENT = 8 * 1024 * 1024 * 1024
MANIFEST='manifest.json'


def digest(path):
    value=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):value.update(block)
    return value.hexdigest()


def export_archive(source, output):
    source, output = Path(source).resolve(), Path(output).resolve()
    if output.exists() or output.is_relative_to(source):
        raise ValueError('Mevcut olmayan bir ZIP dosyası seç.')
    with TemporaryDirectory(prefix='atolye-yedek-', dir=output.parent) as temp:
        staging = Path(temp) / 'snapshot.zip'
        staging.touch(exist_ok=False)
        stage_archive(source, staging)
        with output.open('xb') as stream:
            try:
                with staging.open('rb') as data:
                    shutil.copyfileobj(data, stream)
            except OSError:
                output.unlink()
                raise


def stage_archive(source, output):
    """Write to an empty, private staging file supplied by the caller."""
    source, output = Path(source).resolve(), Path(output).resolve()
    if output.is_relative_to(source):
        raise ValueError('Yedek dosyasını veri dizini dışında oluştur.')
    with output.open('r+b') as stream, TemporaryDirectory(dir=output.parent) as temp:
        if stream.seek(0, 2):
            raise ValueError('Geçici yedek dosyası boş olmalı.')
        snapshot = Path(temp) / 'snapshot'
        backup(source, snapshot)
        database = snapshot / DATABASE
        files = sorted((snapshot / 'eser-dosyalari').iterdir())
        sizes = [path.stat().st_size for path in files]
        if any(size > MAX_ASSET for size in sizes) or sum(sizes) + database.stat().st_size > MAX_ARCHIVE_CONTENT:
            raise ValueError('Yedek içeriği çok büyük.')
        manifest={'schema':1,'kind':'private-backup','algorithm':'SHA-256','members':{
            DATABASE:{'bytes':database.stat().st_size,'sha256':digest(database)},
            **{'eser-dosyalari/'+p.name:{'bytes':p.stat().st_size,'sha256':digest(p)} for p in files}},
            'restore_policy':'External schedules pause for user review; credentials and pairing excluded.',
            **_version_fields()}
        with ZipFile(stream, 'w', ZIP_DEFLATED) as archive:
            archive.writestr(MANIFEST,json.dumps(manifest,ensure_ascii=False))
            archive.write(database, DATABASE)
            for path in files:
                archive.write(path, 'eser-dosyalari/' + path.name)
        if stream.tell() > MAX_ARCHIVE_CONTENT:
            raise ValueError('Yedek ZIP dosyası çok büyük.')


def _version_fields():
    """L2 (Ö50): yedeği alan sürüm; geri açılınca sürüm işareti buna göre yazılır."""
    try:
        import build_info
        return {'version': build_info.VERSION, 'version_code': build_info.VERSION_CODE}
    except (ImportError, AttributeError):
        return {}


def stage_encrypted_archive(source, output):
    """L2 (Ö52): Android "Atölye yedeği al" yolu. Gece yedeğinin parolasıyla şifreli (.meczup) yazar;
    parola yoksa yedek alınmaz (şifresiz yedek kalmadı)."""
    import archive_stream
    import nightly_backup
    source, output = Path(source).resolve(), Path(output).resolve()
    secret = nightly_backup.password(source)
    if not secret:
        raise ValueError('Önce gece yedeği parolasını belirle; Atölye yedeği o parolayla şifrelenir.')
    with TemporaryDirectory(dir=output.parent) as temp:
        clear = Path(temp) / 'snapshot.zip'
        clear.touch()
        stage_archive(source, clear)
        sealed = Path(temp) / 'snapshot.meczup'
        archive_stream.encrypt_file(clear, sealed, secret)
        with sealed.open('rb') as data, output.open('r+b') as stream:
            stream.truncate(0)
            shutil.copyfileobj(data, stream)


RESTORE_NOTICE = 'geri-yukleme.json'
VAULT = 'gizli-kasa'


def _after_import(stage, target, aside):
    """L2: geri açılan veriye sürüm işareti ve tek seferlik dönüş notu; ilk kurulumun kasası taşınır."""
    manifest = {}
    if (stage / MANIFEST).is_file():
        try:
            manifest = json.loads((stage / MANIFEST).read_text())
        except (ValueError, UnicodeError, OSError):
            manifest = {}
    if manifest.get('version'):
        marker = {'version': str(manifest['version'])[:40], 'version_code': manifest.get('version_code'),
                  'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'from_backup': True}
        (target / 'surum.json').write_text(json.dumps(marker, ensure_ascii=False), encoding='utf-8')
    if aside is not None and (aside / VAULT).is_dir() and not (target / VAULT).exists():
        # Temiz kurulumda girilen anahtar ve yedek parolası kaybolmasın (kasa yedeğe girmez, buradan taşınır).
        shutil.copytree(aside / VAULT, target / VAULT)
        (target / VAULT).chmod(0o700)
    notice = {'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'version': manifest.get('version', ''),
              'snapshot': manifest.get('nightly_snapshot', ''), 'aside': aside.name if aside else ''}
    (target / RESTORE_NOTICE).write_text(json.dumps(notice, ensure_ascii=False), encoding='utf-8')


# Temiz kurulumda Atölye ilk açılışta kendi boş veritabanını kurar (otomatik başlatma).
# Bu tablolarda tek satır ya da eser/havuz klasöründe tek dosya varsa kullanıcının verisi var sayılır.
USER_TABLES = ('works', 'tasks', 'assets', 'conversation', 'meczup_conversation', 'memory',
               'desk_notes', 'sahip_dosyalari', 'publication', 'campaigns', 'referanslar', 'owner_rules')
USER_FOLDERS = ('eser-dosyalari', 'Meczup Havuzu')
# A15: Atölye'nin kendi yazdıkları sahibin kaydı değildir: Meczup'un bildirimi (ör. açılışın 30. saniyesindeki parola
# sorusu) ve sahibin dokunmadığı, eserden bağımsız paylaşım kartının görseli (ör. özel gün).
OWN_NOTICE = "mode='bildirim'"
OWN_CARDS = "SELECT media_asset_id FROM character_posts WHERE work='' AND state='pending_approval' AND revision_note=''"

OWN_ARCHIVE = "SELECT asset FROM asset_rights WHERE work='' AND origin='dis'"  # o kartın çizimini bekleyen açık arşiv görseli (cizim.hazirla)


def untouched_install(target):
    """Hedef yalnız ilk açılışın kurduğu boş Atölye mi? Emin olunamazsa False (koruma sürer)."""
    target = Path(target)
    if not target.is_dir() or target.is_symlink():
        return False
    present = set()
    for folder in USER_FOLDERS:
        path = target / folder
        if path.exists() and not path.is_dir():
            return False
        if path.is_dir():
            present |= {folder + '/' + item.name for item in path.iterdir()} if folder != 'Meczup Havuzu' else {
                folder + '/' + item.name for item in path.rglob('*')  # C12: boş odalar ve Atölye'nin yazdığı defterler sahibin değildir
                if item.name not in ('DEFTER.md', 'DURUM.md') and (item.is_symlink() or not item.is_dir() or item.parent.name == 'Eserler')}
    database = target / DATABASE
    if not database.exists():
        return not present
    try:
        with closing(sqlite3.connect(database.as_uri() + '?mode=ro', uri=True)) as db:
            tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            own = {'meczup_conversation': f'NOT ({OWN_NOTICE})'}
            if 'character_posts' in tables:
                mine = OWN_CARDS + (f' UNION {OWN_ARCHIVE}' if 'asset_rights' in tables else '')
                own['assets'] = f'id NOT IN ({mine})'
                present -= {'eser-dosyalari/' + row[0] for row in db.execute(mine)}
            if present:
                return False
            for table in USER_TABLES:
                if table in tables and db.execute(
                        f'SELECT 1 FROM "{table}" WHERE {own.get(table, "1")} LIMIT 1').fetchone():
                    return False
    except sqlite3.Error:
        return False
    return True


def import_archive(archive_path, destination):
    target = Path(destination).resolve()
    aside = None
    if target.exists():
        if not untouched_install(target):
            raise ValueError('Uygulamada kayıt var. Yedek mevcut verilerin üzerine aktarılamaz.')
        aside = _aside_path(target)
    target.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(prefix='.atolye-aktarim-', dir=target.parent) as temp:
        stage = Path(temp)
        (stage / 'eser-dosyalari').mkdir()
        with ZipFile(archive_path) as archive:
            members = [member for member in archive.infolist() if member.filename != 'eser-dosyalari/']
            names = {member.filename for member in members}
            if (DATABASE not in names or len(names) != len(members)
                    or sum(member.file_size for member in members) > MAX_ARCHIVE_CONTENT):
                raise ValueError('Yedek ZIP içeriği geçersiz veya çok büyük.')
            required=sum(member.file_size for member in members)
            if shutil.disk_usage(target.parent).free<required*2+8*1024*1024:
                raise ValueError('Geri yükleme için yeterli boş alan yok; mevcut veri korunuyor.')
            for member in members:
                if member.filename not in (DATABASE,MANIFEST) and (not MEMBER.fullmatch(member.filename)
                                                       or member.file_size > MAX_ASSET):
                    raise ValueError('Yedekte geçersiz bir dosya var.')
                if member.filename==MANIFEST and member.file_size>8*1024*1024:raise ValueError('Yedek manifesti çok büyük.')
                with archive.open(member) as data, (stage / member.filename).open('xb') as out:
                    shutil.copyfileobj(data, out)
        _validate_snapshot(stage, names)
        pause_external(stage/DATABASE)
        if aside is not None:
            # Boş ilk kurulum silinmez, kenara alınır; aktarım yarıda kalırsa geri konur.
            if not untouched_install(target):
                raise ValueError('Uygulamada kayıt var. Yedek mevcut verilerin üzerine aktarılamaz.')
            target.rename(aside)
        try:
            backup(stage, target)
        except BaseException:
            if aside is not None and not target.exists():
                aside.rename(target)
            raise
        _after_import(stage, target, aside)


def _aside_path(target):
    stamp = time.strftime('%Y%m%d-%H%M%S')
    for index in range(100):
        candidate = target.with_name(f'{target.name}.ilk-kurulum-{stamp}' + (f'-{index}' if index else ''))
        if not candidate.exists():
            return candidate
    raise ValueError('Boş ilk kurulum kenara alınamadı.')


def _validate_snapshot(stage, names):
    if MANIFEST in names:
        try:manifest=json.loads((stage/MANIFEST).read_text())
        except (ValueError,UnicodeError):raise ValueError('Yedek manifesti okunamadı.') from None
        if not isinstance(manifest,dict) or manifest.get('schema')!=1 or not isinstance(manifest.get('members'),dict) or set(manifest['members'])!=names-{MANIFEST}:raise ValueError('Yedek manifesti dosya kümesiyle eşleşmiyor.')
        for name,entry in manifest['members'].items():
            if not isinstance(entry,dict) or entry.get('bytes')!=(stage/name).stat().st_size or entry.get('sha256')!=digest(stage/name):
                raise ValueError('Yedek içerik özeti doğrulanamadı: '+name)
    with closing(sqlite3.connect((stage / DATABASE).as_uri() + '?mode=ro', uri=True)) as db:
        db.execute('PRAGMA trusted_schema=OFF')
        if db.execute('PRAGMA quick_check').fetchone() != ('ok',):
            raise ValueError('Yedek veritabanı bütünlük kontrolünden geçemedi.')
        tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not {'tasks', 'works', 'assets'} <= tables:
            raise ValueError('Bu ZIP bir Atölye yedeği içermiyor.')
        assets = db.execute('SELECT id,size FROM assets WHERE url IS NULL').fetchall()
    expected = {DATABASE}
    for identity, size in assets:
        name = 'eser-dosyalari/' + identity
        if not MEMBER.fullmatch(name) or name not in names or (stage / name).stat().st_size != size:
            raise ValueError('Yedekteki eser dosyası kayıtla eşleşmiyor.')
        expected.add(name)
    if MANIFEST in names:expected.add(MANIFEST)
    if expected != names:
        raise ValueError('Yedekte kayıt dışı dosya var.')


def pause_external(database):
    with sqlite3.connect(database) as db:
        tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        db.execute("UPDATE publication SET status='Onay bekliyor', approved=NULL WHERE status IN ('Planlandı','Yeniden sırada','Gönderiliyor','Platform işliyor','Durum sorgulanıyor')")
        for table,query in (
            ('local_resource_leases','DELETE FROM local_resource_leases'),
            ('episode_youtube_visibility',"UPDATE episode_youtube_visibility SET state='paused',lease='',expires='',error='Yedekten dönüşte görünürlük işlemi duraklatıldı; güncel karar gerekli.' WHERE state!='public'"),
            ('episode_promotion_scopes',"UPDATE episode_promotion_scopes SET state='paused',error='Yedekten dönüşte yerel olay takibi duraklatıldı; yeni kapsam gerekli.' WHERE state='active'"),
            ('episode_feedback',"UPDATE episode_feedback SET state='paused' WHERE state NOT IN ('delivered','cancelled')"),
            ('episode_feedback_checks',"UPDATE episode_feedback_checks SET state='paused',lease='',expires='',error='Yedekten dönüşte ölçüm okumaları duraklatıldı; güncel kapsam kararı gerekli.' WHERE state IN ('pending','retry','reading')"),
            ('episode_youtube_tracks',"UPDATE episode_youtube_tracks SET state='paused',lease='',expires='',error='Yedekten dönüşte dış altyazı aktarımı duraklatıldı; yeni kapsam kararı gerekli.' WHERE state!='ready'"),
            ('autonomous_goals',"UPDATE autonomous_goals SET state='paused' WHERE state IN ('running','awaiting_approval')"),
            ('personal_tool_operations',"UPDATE personal_tool_operations SET state='pending' WHERE state='station'"),
            ('personal_runs',"UPDATE personal_runs SET state='blocked',owner='',lease_until='',error='Yedekten geri alındı; kapsamı inceleyip sürdür.' WHERE state NOT IN ('completed','cancelled','expired')"),
            ('publication_routine','UPDATE publication_routine SET active=0'),
            ('youtube_tracking','UPDATE youtube_tracking SET enabled=0'),
            ('feed_watch','UPDATE feed_watch SET enabled=0'),
            ('source_feeds','UPDATE source_feeds SET enabled=0'),
            ('sharing_receipts','UPDATE sharing_receipts SET revoked=1'),
            ('studio_settings','UPDATE studio_settings SET enabled=0'),
            ('studio_jobs',"UPDATE studio_jobs SET state='Duraklatıldı' WHERE state IN ('Kuyrukta','Çalışıyor')"),
            # S8: yedekten dönüşte bilgisayar istasyonu yarım işi yeniden alır; zincir adımları yeniden yönlenir.
            ('mp4_station_jobs',"UPDATE mp4_station_jobs SET state=CASE WHEN kind='tool' THEN 'cancelled' ELSE 'queued' END,station='',claim='',lease_until='',error=CASE WHEN kind='tool' THEN 'Yedekten geri alındı.' ELSE error END WHERE state IN ('queued','claimed')"),
            ('mp4_station_uploads','DELETE FROM mp4_station_uploads')):
            if table in tables:db.execute(query)
        if 'mcp_tool_servers' in tables:
            cols={r[1] for r in db.execute('PRAGMA table_info(mcp_tool_servers)')}
            if 'allow_production' in cols:
                db.execute('UPDATE mcp_tool_servers SET allow_production=0 WHERE allow_production=1')
        if 'mcp_tool_runs' in tables:
            db.execute("UPDATE mcp_tool_runs SET state='cancelled',error='Yedekten dönüşte bekleyen dış araç çağrısı iptal edildi.' WHERE state='awaiting_approval'")
        if 'ad_proposals' in tables:
            db.execute("UPDATE ad_proposals SET state='paused' WHERE state='approved_plan'")
        for preview_table in ('episode_youtube_extra_previews', 'ad_proposal_previews'):
            if preview_table in tables:
                db.execute(f'DELETE FROM {preview_table}')


def readable_archive(source, root, password):
    import archive_crypto
    import archive_stream

    with source.open('rb') as stream:
        header = stream.read(32)
    clear = root / 'clear.zip'
    if header.startswith(archive_stream.MAGIC):
        archive_stream.decrypt_file(source, clear, password)
        return clear
    if header.startswith(archive_crypto.MAGIC):
        limit = 128 * 1024 * 1024 + 128
        with source.open('rb') as stream:
            if source.stat().st_size > limit:
                raise ValueError('Şifreli arşiv boyut sınırı aşıldı.')
            content = stream.read(limit + 1)
        clear.write_bytes(archive_crypto.decrypt(content, password))
        return clear
    return source


def inspect_archive(path,password=None):
    with TemporaryDirectory(prefix='meczup-prova-') as temp:
        root = Path(temp)
        archive = readable_archive(Path(path), root, password)
        with ZipFile(archive) as zipped:
            size=sum(m.file_size for m in zipped.infolist())
            legacy=MANIFEST not in zipped.namelist()
        target=root/'verified';import_archive(archive,target)
        return {'valid':True,'legacy':legacy,'unpacked_bytes':size,'estimated_free_bytes':size*2+8*1024*1024,'external_execution':'Paused for user review'}


def import_private_archive(path,destination,password=''):
    """Native/desktop entry point; password is never persisted or logged."""
    with TemporaryDirectory(prefix='meczup-coz-') as temp:
        archive = readable_archive(Path(path), Path(temp), password)
        return import_archive(archive, destination)



if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source')
    parser.add_argument('output')
    parser.add_argument('--import',dest='restore',action='store_true',help='Boş hedefe geri yükle; şifreli yedekte parola sorulur.')
    args = parser.parse_args()
    if args.restore:
        from archive_crypto import MAGIC
        import archive_stream
        from getpass import getpass
        with Path(args.source).open('rb') as stream:header=stream.read(32)
        encrypted=header.startswith(MAGIC) or header.startswith(archive_stream.MAGIC)
        import_private_archive(args.source,args.output,getpass('Yedek parolası: ') if encrypted else '')
        print('Boş hedefe aktarım tamamlandı; dış işler duraklatıldı.')
    else:
        export_archive(args.source, args.output)
        print('Aktarım ZIP’i hazır.')
