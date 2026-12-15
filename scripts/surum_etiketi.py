#!/usr/bin/env python3
"""main'e birleşen sürümün etiket ve sürüm sayfası notunu hazırlar (SON_HAL 8f Dİ-4).

CI (`verify-atolye.yml` → `surum-etiketi` işi) yalnız `main` push'unda, tam doğrulama ve imzasız APK
derlemesi yeşil geçtikten sonra bunu çağırır; çıktıyla `v<sürüm>` etiketi ve GitHub sürüm sayfası
açılır. Sayfaya **APK yüklenmez**: yalnız sürüm notu, kaynak commit ve imzasız APK'nın SHA-256'sı.
İmzalı APK'nın SHA'sı cihazda oluşur ve sürüm kaydında kalır.

Kullanım:
    python3 scripts/surum_etiketi.py --commit <SHA> --yapit delivery --cikti notlar.md
Standart çıktıya yalnız etiket adını (`v0.86-test.2`) yazar.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GITHUB_NOTE_LIMIT = 120_000  # GitHub sürüm notu sınırı 125 000 karakter


def tag_name(version: str) -> str:
    if not re.fullmatch(r'[0-9]+\.[0-9]+(?:-[a-z]+\.[0-9]+)?', version or ''):
        raise ValueError(f'Geçersiz sürüm adı: {version!r}')
    return 'v' + version


def unsigned_sha(artifact: Path | None, version: str) -> str:
    """Yapıttaki `unsigned-sha256.txt`'den bu sürümün APK'sının SHA-256'sı; yoksa boş."""
    if not artifact:
        return ''
    record = artifact / 'unsigned-sha256.txt'
    if not record.is_file():
        return ''
    expected = f'Meczup_Atolye_{version}_aligned-unsigned.apk'
    for line in record.read_text(encoding='utf-8').splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1].lstrip('*') == expected and re.fullmatch(r'[0-9a-f]{64}', parts[0]):
            return parts[0]
    return ''


def notes(root: Path, commit: str, artifact: Path | None) -> tuple[str, str, bool]:
    """Döner: (etiket, not metni, ön sürüm mü)."""
    state = json.loads((root / 'project-state.json').read_text(encoding='utf-8'))['current']
    version, code = state['version'], state['version_code']
    tag = tag_name(version)
    if not re.fullmatch(r'[0-9a-f]{40}', commit or ''):
        raise ValueError('Kaynak commit 40 haneli SHA olmalı')
    record_path = root / state['release_record']
    record = record_path.read_text(encoding='utf-8') if record_path.is_file() else ''
    sha = unsigned_sha(artifact, version)
    head = [
        f'**{version}** · sürüm kodu **{code}** · `{state.get("application_id", "sanat.meczup.atolye")}`',
        f'Kaynak commit: `{commit}`',
        (f'İmzasız APK SHA-256 (CI): `{sha}`' if sha else 'İmzasız APK SHA-256: bu koşunun yapıtında bulunamadı.'),
        'APK bu sayfaya yüklenmez; imza cihazda yerel `.p12` ile yapılır (`tablet/termux_guncelle.sh`). '
        f'İmzalı APK\'nın SHA-256\'sı sürüm kaydında: `{state["release_record"]}`.',
        '',
        '---',
        '',
    ]
    body = '\n'.join(head) + record
    if len(body) > GITHUB_NOTE_LIMIT:
        body = body[:GITHUB_NOTE_LIMIT] + f'\n\n… (kısaltıldı; tamamı `{state["release_record"]}`)\n'
    return tag, body, '-' in version


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--commit', required=True)
    ap.add_argument('--yapit', type=Path, default=None, help='indirilen meczup-unsigned-build klasörü')
    ap.add_argument('--cikti', type=Path, required=True)
    ap.add_argument('--kok', type=Path, default=ROOT)
    args = ap.parse_args(argv)
    try:
        tag, body, pre = notes(args.kok, args.commit, args.yapit)
    except (ValueError, KeyError, OSError, json.JSONDecodeError) as exc:
        print(f'HATA: {exc}', file=sys.stderr)
        return 2
    args.cikti.write_text(body, encoding='utf-8')
    print(tag + (' on-surum' if pre else ''))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
