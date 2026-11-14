"""Keep paid production results independently of optional job/operation attachment."""
import hashlib
import os
import re
import sqlite3

import company_ops
import durable_files
import production
import room_files
import workflow_operations
import workspace_tools as studio


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS production_results (
        quote TEXT PRIMARY KEY, asset TEXT NOT NULL UNIQUE, name TEXT NOT NULL,
        size INTEGER NOT NULL, digest TEXT, actual INTEGER NOT NULL,
        job TEXT NOT NULL, version INTEGER, operation TEXT NOT NULL, attempt INTEGER,
        state TEXT NOT NULL, linked INTEGER NOT NULL DEFAULT 0,
        error TEXT NOT NULL DEFAULT '', created TEXT NOT NULL
    )""")
    db.execute("""UPDATE production_results SET state='Kayıt bekliyor',
        error='Yükleme sırasında sunucu kapandı. Kaydedilen dosyayı kontrol et.' WHERE state='Alınıyor'""")


def target_from(data):
    job = studio.field(data, 'job', 32, False)
    operation = studio.field(data, 'operation', 32, False)
    def number(key):
        value = data.get(key)
        if type(value) is int and 0 <= value <= 2**31 - 1:
            return value
        if isinstance(value, str) and re.fullmatch(r'[0-9]{1,9}', value):
            return int(value)
        raise ValueError('Görev sürümünü ve işlem denemesini kontrol et.')
    if operation and not job:
        raise ValueError('İşlemin bağlı olduğu ekip görevini seç.')
    return {'job': job, 'version': number('job_version') if job and not operation else None,
            'operation': operation, 'attempt': number('operation_attempt') if operation else None}


def validate_target(db, quote, target):
    if not target['job']:
        return
    job = workflow_operations.job_scope(db, target['job'])
    if (job['work'], job['room']) != (quote['work'], quote['room']) or (
            quote['agent'] and job['agent'] != quote['agent']):
        raise ValueError('Üretim teklifiyle aynı eser, oda ve ajana ait bir görev seç.')
    if target['operation']:
        _, operation = workflow_operations.selection(db, {'id': target['operation'], 'attempt': target['attempt']})
        if operation['job'] != job['id'] or operation['mode'] != 'manual' or operation['state'] != 'Sonuç bekleniyor':
            raise ValueError('Bu görevin sonuç bekleyen dış araç işlemini seç.')
    else:
        if db.execute('SELECT 1 FROM workflow_operations WHERE job=?', (job['id'],)).fetchone():
            raise ValueError('İşlemleri olan görev için sonuç bekleyen işlemi seç.')
        latest = company_ops.latest_delivery(db, job['id'])
        if target['version'] != (latest['version'] if latest else 0):
            raise ValueError('Teslim sürümü değişti. Kartı yeniden aç.')


def result(db, quote):
    row = db.execute('SELECT * FROM production_results WHERE quote=?', (quote,)).fetchone()
    return dict(row) if row else None


def receive(database, root, query, stream, size):
    identity = studio.field(query, 'quote', 32)
    work = studio.field(query, 'work', 32)
    name = studio.field(query, 'name', 200)
    actual = production.credits(query.get('actual'), maximum=20_000_000)
    target = target_from(query)
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        quote = db.execute('SELECT * FROM production_quotes WHERE id=? AND work=?', (identity, work)).fetchone()
        if not quote:
            raise ValueError('Bu esere ait üretim teklifini seç.')
        saved = result(db, identity)
        if saved and saved['state'] == 'Alınıyor':
            raise ValueError('Bu sonuç yükleniyor. Üretim kartından durumunu kontrol et.')
        replay = bool(saved and (root / saved['asset']).is_file())
        if replay:
            if (saved['name'], saved['size'], saved['actual']) != (name, size, actual) or any(saved[key] != value for key, value in target.items()):
                raise ValueError('Bu teklifin sonucu zaten kaydedildi. Yeni dosya veya hedef için mevcut sonuç kartını aç.')
        else:
            if quote['state'] != 'Elle üretim onaylandı':
                raise ValueError('Sonuç eklemek için onaylı bir üretim teklifi seç.')
            validate_target(db, quote, target)
            asset = saved['asset'] if saved else studio.identifier()
            db.execute("""INSERT INTO production_results
                (quote,asset,name,size,actual,job,version,operation,attempt,state,created)
                VALUES (?,?,?,?,?,?,?,?,?,'Alınıyor',?)
                ON CONFLICT(quote) DO UPDATE SET name=excluded.name,size=excluded.size,actual=excluded.actual,
                    job=excluded.job,version=excluded.version,operation=excluded.operation,attempt=excluded.attempt,
                    state='Alınıyor',error='',digest=NULL""",
                (identity, asset, name, size, actual, target['job'], target['version'], target['operation'], target['attempt'], studio.stamp()))
            saved = result(db, identity)
    path = root / saved['asset']
    temporary = root / ('.' + saved['asset'] + '.part')
    checksum = hashlib.sha256()
    try:
        if not replay:
            temporary.unlink(missing_ok=True)
        handle = None if replay else temporary.open('xb')
        try:
            remaining = size
            while remaining:
                chunk = stream.read(min(remaining, 1024 * 1024))
                if not chunk:
                    raise ValueError('Dosya aktarımı yarıda kaldı.')
                checksum.update(chunk)
                if handle:
                    handle.write(chunk)
                remaining -= len(chunk)
            if handle:
                handle.flush()
                os.fsync(handle.fileno())
        finally:
            if handle:
                handle.close()
        if replay:
            if checksum.hexdigest() != company_ops.file_digest(path):
                raise ValueError('Tekrar gönderilen dosya kayıtlı sonuçtan farklı.')
        else:
            temporary.replace(path)
            durable_files.sync_parent(path)
            with database() as db:
                db.execute("UPDATE production_results SET digest=?,state='Kayıt bekliyor' WHERE quote=?",
                           (checksum.hexdigest(), identity))
    except (OSError, ValueError, sqlite3.Error) as exc:
        if not replay:
            with database() as db:
                db.execute('UPDATE production_results SET state=?,error=? WHERE quote=?',
                           ('Kayıt bekliyor' if path.is_file() else 'Yükleme kesildi', str(exc)[:1000], identity))
            if path.is_file():
                return {'id': saved['asset'], 'state': 'Kayıt bekliyor', 'error': str(exc)}
        raise
    finally:
        if not replay:
            temporary.unlink(missing_ok=True)
    answer = recover(database, root, identity)
    return {**answer, 'reused': replay}


def attach(db, saved, quote, root):
    if saved['linked']:
        return
    if quote['asset'] != saved['asset']:
        raise ValueError('Dosya saklandı; üretim teklifinin durumu değişmiş. Sonucu kontrol et.')
    validate_target(db, quote, saved)
    if saved['operation']:
        workflow_operations.record(db, {'id': saved['operation'], 'attempt': saved['attempt'], 'action': 'complete',
            'output': 'Üretim sonucu · ' + quote['title'], 'asset': saved['asset']}, root)
    elif saved['job']:
        company_ops.delivery_action(db, {'job': saved['job'], 'version': saved['version'], 'action': 'deliver',
            'note': 'Üretim sonucu · ' + quote['title'] + '\n' + quote['brief'][:2700], 'asset': saved['asset']}, root)
    db.execute('UPDATE production_results SET linked=1 WHERE quote=?', (quote['id'],))


def recover(database, root, identity, target=None):
    with database() as db:
        initial = result(db, identity)
    if not initial or initial['state'] == 'Alınıyor':
        raise ValueError('Kaydı tamamlanabilecek bir üretim sonucu seç; devam eden yüklemeyi bekle.')
    if target is not None and initial['linked'] and any(initial[key] != value for key, value in target.items()):
        raise ValueError('Tamamlanan sonuç bağlantısı değiştirilemez.')
    if not (root / initial['asset']).is_file():
        raise ValueError('Tam sonuç dosyası henüz kaydedilmedi. Dosyayı yeniden yükle.')
    error = ''
    try:
        with database() as db:
            db.execute('BEGIN IMMEDIATE')
            saved = result(db, identity)
            if not saved or saved['state'] == 'Alınıyor':
                raise ValueError('Kaydı tamamlanabilecek bir üretim sonucu seç.')
            quote = db.execute('SELECT * FROM production_quotes WHERE id=?', (identity,)).fetchone()
            path = root / saved['asset']
            if path.stat().st_size != saved['size'] or (saved['digest'] and company_ops.file_digest(path) != saved['digest']):
                raise ValueError('Kaydedilen sonuç dosyasının boyutu veya içeriği değişmiş.')
            existing = db.execute('SELECT * FROM assets WHERE id=?', (saved['asset'],)).fetchone()
            if existing and (existing['work'], existing['name'], existing['size'], existing['url']) != (quote['work'], saved['name'], saved['size'], None):
                raise ValueError('Sonuç dosyası kaydı eşleşmiyor.')
            if not existing:
                db.execute('INSERT INTO assets VALUES (?,?,?,?,?,?)',
                           (saved['asset'], quote['work'], saved['name'], saved['size'], None, studio.stamp()))
            if quote['state'] == 'Elle üretim onaylandı':
                production.complete(db, identity, saved['asset'], saved['actual'])
            db.execute("UPDATE production_results SET state='Bağlantı bekliyor' WHERE quote=?", (identity,))
        # Saving the immutable asset and its usage must survive a stale target.
        with database() as db:
            db.execute('BEGIN IMMEDIATE')
            saved = result(db, identity)
            quote = db.execute('SELECT * FROM production_quotes WHERE id=?', (identity,)).fetchone()
            if target is not None:
                if saved['linked'] and any(saved[key] != value for key, value in target.items()):
                    raise ValueError('Tamamlanan sonuç bağlantısı değiştirilemez.')
                if not saved['linked']:
                    validate_target(db, quote, target)
                    db.execute('UPDATE production_results SET job=?,version=?,operation=?,attempt=? WHERE quote=?',
                               (target['job'], target['version'], target['operation'], target['attempt'], identity))
                    saved = result(db, identity)
            attach(db, saved, quote, root)
    except (OSError, sqlite3.Error, ValueError) as exc:
        error = 'Dosya kaydedildi, kayıt veya işlem bağlantısı bekliyor: ' + str(exc)[:700]
    try:
        with database() as db:
            db.execute('BEGIN IMMEDIATE')
            saved = result(db, identity)
            quote = db.execute('SELECT * FROM production_quotes WHERE id=?', (identity,)).fetchone()
            if not db.execute('SELECT 1 FROM assets WHERE id=?', (saved['asset'],)).fetchone():
                raise ValueError('Dosyanın eser kaydı henüz tamamlanmadı.')
            old, _ = room_files.organize(db, root, {'work': quote['work'], 'asset': saved['asset'],
                'room': quote['room'], 'agent': quote['agent'], 'category': 'Teslimler'})
        if old:
            old.unlink(missing_ok=True)
    except (OSError, sqlite3.Error, ValueError) as exc:
        error = error or 'Dosya kaydedildi; oda dosyalaması bekliyor: ' + str(exc)[:700]
    with database() as db:
        saved = result(db, identity)
        if not saved:
            raise ValueError('Üretim sonucu bulunamadı.')
        registered = db.execute('SELECT 1 FROM assets WHERE id=?', (saved['asset'],)).fetchone()
        state = 'Kayıt bekliyor' if not registered else 'Bağlantı bekliyor' if error else 'Tamamlandı'
        db.execute('UPDATE production_results SET state=?,error=? WHERE quote=?', (state, error, identity))
    return {'id': saved['asset'], 'state': state, 'error': error}


def recover_all(database, root):
    with database() as db:
        rows = db.execute("SELECT quote,asset FROM production_results WHERE state!='Tamamlandı'").fetchall()
    for row in rows:
        if (root / row['asset']).is_file():
            try:
                recover(database, root, row['quote'])
            except (OSError, sqlite3.Error, ValueError):
                pass  # Keep the immutable result and its recovery record.
