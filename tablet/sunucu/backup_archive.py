"""Transfer an Atölye snapshot between Termux and the tablet app."""

import argparse
import re
import shutil
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

from yedekle import backup

DATABASE = 'atolye.sqlite3'
MEMBER = re.compile(r'eser-dosyalari/[0-9a-f]{32}')
MAX_ASSET = 256 * 1024 * 1024
MAX_ARCHIVE_CONTENT = 8 * 1024 * 1024 * 1024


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
        with ZipFile(stream, 'w', ZIP_DEFLATED) as archive:
            archive.write(database, DATABASE)
            for path in files:
                archive.write(path, 'eser-dosyalari/' + path.name)
        if stream.tell() > MAX_ARCHIVE_CONTENT:
            raise ValueError('Yedek ZIP dosyası çok büyük.')


def import_archive(archive_path, destination):
    target = Path(destination).resolve()
    if target.exists():
        raise ValueError('Uygulamada kayıt var. Yedek mevcut verilerin üzerine aktarılamaz.')
    with TemporaryDirectory(prefix='.atolye-aktarim-', dir=target.parent) as temp:
        stage = Path(temp)
        (stage / 'eser-dosyalari').mkdir()
        with ZipFile(archive_path) as archive:
            members = [member for member in archive.infolist() if member.filename != 'eser-dosyalari/']
            names = {member.filename for member in members}
            if (DATABASE not in names or len(names) != len(members)
                    or sum(member.file_size for member in members) > MAX_ARCHIVE_CONTENT):
                raise ValueError('Yedek ZIP içeriği geçersiz veya çok büyük.')
            for member in members:
                if member.filename != DATABASE and (not MEMBER.fullmatch(member.filename)
                                                       or member.file_size > MAX_ASSET):
                    raise ValueError('Yedekte geçersiz bir dosya var.')
                with archive.open(member) as data, (stage / member.filename).open('xb') as out:
                    shutil.copyfileobj(data, out)
        _validate_snapshot(stage, names)
        backup(stage, target)


def _validate_snapshot(stage, names):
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
    if expected != names:
        raise ValueError('Yedekte kayıt dışı dosya var.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source')
    parser.add_argument('output')
    args = parser.parse_args()
    export_archive(args.source, args.output)
    print('Aktarım ZIP’i hazır.')
