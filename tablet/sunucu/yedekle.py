"""Copy a consistent local SQLite snapshot and the immutable files it references."""
import argparse
from contextlib import closing
import os
from pathlib import Path
import re
import shutil
import sqlite3
from tempfile import mkdtemp


def snapshot_database(source, target_db):
    """Tutarlı SQLite anlık görüntüsü (oturum/izin kayıtları ayıklanmış) yazar; dosyaya bağlı eser
    dosyalarının (kimlik, boyut) listesini döndürür. Gece yedeği ve elle yedek aynı yolu kullanır."""
    source, target_db = Path(source).resolve(), Path(target_db)
    with closing(sqlite3.connect((source / 'atolye.sqlite3').as_uri() + '?mode=ro', uri=True)) as original:
        with closing(sqlite3.connect(target_db)) as snapshot:
            original.backup(snapshot)
            snapshot.execute('PRAGMA trusted_schema=OFF')
            tables = {row[0] for row in snapshot.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            # Never silently omit a paid output whose file survived a DB
            # error but whose asset registration still needs recovery.
            for table,column in (('music_requests','asset'),('production_results','asset'),('audio_adapter_requests','raw_asset')):
                if table in tables:
                    pending = snapshot.execute(f'''SELECT r.{column} FROM {table} r
                        WHERE NOT EXISTS (SELECT 1 FROM assets a WHERE a.id=r.{column})''').fetchall()
                    if any((source / 'eser-dosyalari' / row[0]).is_file() for row in pending):
                        raise ValueError('Kaydı bekleyen üretim dosyası var. Önce Atölye’de yerel kayıt kurtarmayı tamamla.')
            if snapshot.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='phone_session'").fetchone():
                snapshot.execute('PRAGMA secure_delete=ON')
                with snapshot:
                    snapshot.execute('DELETE FROM phone_session')
            if 'remote_tool_grants' in tables:
                snapshot.execute('PRAGMA secure_delete=ON')
                snapshot.execute('DELETE FROM remote_tool_grants')
                snapshot.execute('DELETE FROM remote_tool_uploads')
                snapshot.commit()
            if snapshot.execute('PRAGMA quick_check').fetchone() != ('ok',):
                raise ValueError('Yedek bütünlük kontrolünü geçemedi.')
            assets = list(snapshot.execute('SELECT id,size FROM assets WHERE url IS NULL'))
    return assets


def backup(source, target):
    source, target = source.resolve(), target.resolve()
    if target.exists() or target.is_relative_to(source):
        raise ValueError('Veri dizininin dışında, henüz oluşturulmamış bir hedef seç.')
    if not (source / 'atolye.sqlite3').is_file():
        raise ValueError('Kaynak Atölye veritabanı bulunamadı.')
    target.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(mkdtemp(prefix='.meczup-yedek-', dir=target.parent))
    try:
        assets = snapshot_database(source, stage / 'atolye.sqlite3')
        destination = stage / 'eser-dosyalari'
        destination.mkdir()
        for identity, size in assets:
            if not re.fullmatch(r'[a-f0-9]{32}', identity):
                raise ValueError('Geçersiz eser dosyası kimliği.')
            source_file = source / 'eser-dosyalari' / identity
            shutil.copyfile(source_file, destination / identity)
            if (destination / identity).stat().st_size != size:
                raise ValueError('Yedek dosyanın boyutu kayıtla uyuşmuyor.')
        if target.exists():
            raise FileExistsError(target)
        os.rename(stage, target)
    finally:
        if stage.exists():
            shutil.rmtree(stage)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('target', type=Path)
    args = parser.parse_args()
    backup(args.source, args.target)
    print('Yedek hazır.')
