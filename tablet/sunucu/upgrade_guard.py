"""D4 (SON_HAL 8c): yükseltme öncesi otomatik kopya ve önceki sürüm kaydı.

Yeni sürüm ilk açılışta, şema yükseltmesinden ÖNCE veritabanının tutarlı bir kopyasını kendi alanına
(`<veri>/yukseltme-oncesi/`) alır ve hangi sürümden gelindiğini kaydeder. Eser dosyalarına yükseltme
dokunmaz (geçiş testleri doğrular), bu yüzden kopya yalnız veritabanıdır. Elle yedek adımı kalkar;
ilk gece yedeği (S7) Drive'a şifreli gider.

Sürüm işareti `<veri>/surum.json` dosyasıdır. 0.83 ve öncesi bu işareti yazmadığı için işaretsiz bir
veritabanı "0.86 öncesi" sayılır; 0.83-test.1 … test.4 şeması birebir aynı olduğundan (191 tablo,
aynı sütunlar) şema izi 0.83 ailesini tanır — cihazdaki test numarası veri geçişi için fark etmez.

S31: 0.86 öncesinden gelen veri deneme sayılır (`legacy_trial` = True döner; atolye açılışı buna göre
eski "Karar" notlarını taşımaz, 0.83 geçmişini karneye yazmaz).

Kopya alınamazsa (yer yok, disk hatası) açılış durmaz: eser dosyalarına dokunulmadığı ve şema
eklemeli olduğu için kayıt düşülür ve Meczup sohbette tek satırla söyler.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

import build_info

MARKER = 'surum.json'
COPY_DIR = 'yukseltme-oncesi'
KEEP = 3
# Şema izi → sürüm ailesi. 0.83-test.1 (bee4ebb) ve 0.83-test.4 (310dfd6) temiz kurulumdan ölçüldü.
KNOWN_SCHEMAS = {
    '758615c738dea734': '0.83 (test.1–test.4 aynı şema)',
}
FIRST_TRIAL_FREE = (0, 86)  # S31: bu sürümden öncesinin verisi deneme sayılır


def _now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def schema_fingerprint(db_path: Path) -> tuple[str, int]:
    with closing(sqlite3.connect(f'file:{db_path}?mode=ro', uri=True)) as db:
        names = sorted(r[0] for r in db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"))
        text = '\n'.join(n + ':' + ','.join(sorted(r[1] for r in db.execute(f'PRAGMA table_info("{n}")')))
                         for n in names)
    return hashlib.sha256(text.encode()).hexdigest()[:16], len(names)


def _version_tuple(name: str) -> tuple[int, int]:
    try:
        major, minor = name.split('-', 1)[0].split('.')[:2]
        return int(major), int(minor)
    except (ValueError, AttributeError):
        return (0, 0)


def read_marker(folder: Path) -> dict | None:
    try:
        data = json.loads((folder / MARKER).read_text(encoding='utf-8'))
        return data if isinstance(data, dict) and data.get('version') else None
    except (OSError, ValueError):
        return None


def write_marker(folder: Path) -> None:
    tmp = folder / (MARKER + '.tmp')
    tmp.write_text(json.dumps({'version': build_info.VERSION, 'version_code': build_info.VERSION_CODE,
                               'at': _now()}, ensure_ascii=False), encoding='utf-8')
    tmp.replace(folder / MARKER)


def _copy(db_path: Path, target: Path) -> int:
    """sqlite yedekleme API'si: WAL açıkken de tutarlı, yarım yazılmış dosya bırakmaz."""
    partial = target.with_suffix('.part')
    with closing(sqlite3.connect(f'file:{db_path}?mode=ro', uri=True)) as src, closing(sqlite3.connect(partial)) as dst:
        src.backup(dst)
    partial.replace(target)
    return target.stat().st_size


def _prune(folder: Path) -> None:
    copies = sorted(folder.glob('atolye-*.sqlite3'), key=lambda p: p.stat().st_mtime, reverse=True)
    for old in copies[KEEP:]:
        old.unlink(missing_ok=True)


def before_upgrade(db_path: Path) -> dict:
    """Şema değişmeden önce çağrılır. Döner: {'state': fresh|same|upgrade, ...}."""
    folder = db_path.parent
    marker = read_marker(folder)
    current = build_info.VERSION
    if not db_path.exists():
        return {'state': 'fresh', 'to': current, 'legacy_trial': False}
    if marker and marker.get('version') == current:
        return {'state': 'same', 'to': current, 'legacy_trial': False}
    info = {'state': 'upgrade', 'to': current, 'to_code': build_info.VERSION_CODE, 'at': _now(),
            'copy': '', 'copy_bytes': 0, 'ok': False, 'note': ''}
    try:
        fingerprint, tables = schema_fingerprint(db_path)
    except sqlite3.Error as error:
        fingerprint, tables = '', 0
        info['note'] = f'Şema okunamadı: {error}'
    if marker:
        info['from'], info['from_code'] = marker['version'], marker.get('version_code')
    else:
        info['from'] = KNOWN_SCHEMAS.get(fingerprint, 'işaretsiz eski sürüm')
        info['from_code'] = None
    info['schema'], info['tables'] = fingerprint, tables
    info['legacy_trial'] = (marker is None) or _version_tuple(marker['version']) < FIRST_TRIAL_FREE
    copies = folder / COPY_DIR
    try:
        copies.mkdir(exist_ok=True)
        size = db_path.stat().st_size
        free = shutil.disk_usage(copies).free
        if free < size * 2 + 50 * 1024 * 1024:
            raise OSError(f'yer yetmiyor (gereken ~{(size * 2) // 1048576 + 50} MB, boş {free // 1048576} MB)')
        label = str(info['from_code'] or info['from'].split(' ')[0]).replace('/', '-')
        target = copies / f"atolye-{label}-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')}.sqlite3"
        info['copy_bytes'] = _copy(db_path, target)
        info['copy'] = f'{COPY_DIR}/{target.name}'
        info['ok'] = True
        _prune(copies)
    except (OSError, sqlite3.Error) as error:
        info['note'] = (info['note'] + ' ' if info['note'] else '') + f'Kopya alınamadı: {error}'
    return info


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS upgrade_history(
        id INTEGER PRIMARY KEY, at TEXT NOT NULL, from_version TEXT NOT NULL, from_code INTEGER,
        to_version TEXT NOT NULL, to_code INTEGER NOT NULL, schema TEXT NOT NULL, tables INTEGER NOT NULL,
        copy TEXT NOT NULL, copy_bytes INTEGER NOT NULL, ok INTEGER NOT NULL, note TEXT NOT NULL,
        legacy_trial INTEGER NOT NULL DEFAULT 0)""")


def record(db, info: dict) -> None:
    """Şema kurulduktan sonra: yükseltmeyi kaydeder ve Meczup sohbetinde bir kez söyler."""
    if info.get('state') != 'upgrade':
        return
    db.execute('INSERT INTO upgrade_history(at,from_version,from_code,to_version,to_code,schema,tables,copy,'
               'copy_bytes,ok,note,legacy_trial) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
               (info['at'], info['from'], info['from_code'], info['to'], info['to_code'], info['schema'],
                info['tables'], info['copy'], info['copy_bytes'], int(info['ok']), info['note'],
                int(info['legacy_trial'])))
    try:
        import chain_voice
        if info['ok']:
            text = (f"Atölye {info['from']} → {info['to']} yükseltildi. Önceki veritabanını yükseltmeden önce "
                    f"kopyaladım ({max(1, info['copy_bytes'] // 1048576)} MB, cihazda); eser dosyalarına dokunulmadı. "
                    'Bu gece şifreli yedek Drive\'a gider.')
        else:
            text = (f"Atölye {info['from']} → {info['to']} yükseltildi ama önceki veritabanının kopyasını alamadım "
                    f"({info['note']}). Eser dosyaları ve kayıtlar yerinde; bu gece şifreli yedek Drive'a gider.")
        if info['legacy_trial']:
            text += (' Önceki sürümün kayıtlarını deneme saydım: eserler, dosyalar ve bağlantılar duruyor; eski "Karar" '
                     'notları karara taşınmadı, oda karnesi gerçek işle sıfırdan başlıyor.')
        chain_voice.post(db, f"yukseltme:{info['from']}:{info['to']}:{info['at']}", text)
    except sqlite3.Error:
        pass


def history(db) -> list[dict]:
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='upgrade_history'").fetchone():
        return []
    return [dict(r) for r in db.execute('SELECT * FROM upgrade_history ORDER BY id DESC')]
