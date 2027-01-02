#!/usr/bin/env python3
"""Sürümü tek komutla üç yerde birden yükseltir (SON_HAL 8c D2).

Kullanım:
    python3 scripts/surum_yukselt.py 0.86-test.1          # kod bir artar
    python3 scripts/surum_yukselt.py 0.86-test.1 --kod 89
    python3 scripts/surum_yukselt.py 0.86-test.1 --dal docs/son-hal-plani-20261203 --taban <40 haneli SHA>

Değişen dosyalar:
    tablet/app/build.gradle      versionName / versionCode
    tablet/sunucu/build_info.py  VERSION / VERSION_CODE
    project-state.json           current.version / version_code / release_record (+ dal, taban)
    docs/surumler/<sürüm>.md     yoksa şablondan açılır ("İmzalanmadı (not signed)" satırıyla)

Aynı ad ile farklı kodun yeniden derlenmesini önlemek için yeni ad mevcut addan farklı,
yeni kod mevcut koddan büyük olmak zorundadır. Kabul sihirbazı sürüm adına bağlıdır.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GRADLE = ROOT / 'tablet/app/build.gradle'
BUILD_INFO = ROOT / 'tablet/sunucu/build_info.py'
STATE = ROOT / 'project-state.json'
RECORDS = ROOT / 'docs/surumler'
VERSION_RE = re.compile(r'\d+\.\d+(?:-[A-Za-z0-9.]+)?')


def _sub_once(pattern: str, repl: str, text: str, label: str) -> str:
    new, count = re.subn(pattern, repl, text, count=1, flags=re.M)
    if count != 1:
        raise SystemExit(f'HATA: {label} bulunamadı')
    return new


def bump(version: str, code: int | None = None, branch: str | None = None,
         base: str | None = None, root: Path = ROOT, today: str | None = None) -> dict:
    gradle_p = root / 'tablet/app/build.gradle'
    info_p = root / 'tablet/sunucu/build_info.py'
    state_p = root / 'project-state.json'
    records = root / 'docs/surumler'
    if not VERSION_RE.fullmatch(version):
        raise SystemExit(f'HATA: geçersiz sürüm adı: {version}')
    state = json.loads(state_p.read_text(encoding='utf-8'))
    cur = state['current']
    old_version, old_code = cur['version'], int(cur['version_code'])
    if version == old_version:
        raise SystemExit(f'HATA: sürüm adı zaten {version}; aynı adla yeni kod derlenmez')
    code = old_code + 1 if code is None else int(code)
    if code <= old_code:
        raise SystemExit(f'HATA: yeni kod ({code}) mevcut koddan ({old_code}) büyük olmalı')
    if base is not None and not re.fullmatch(r'[a-f0-9]{40}', base):
        raise SystemExit('HATA: taban commit 40 haneli SHA olmalı')

    gradle = gradle_p.read_text(encoding='utf-8')
    gradle = _sub_once(r"^(\s*versionCode\s+)\d+", rf"\g<1>{code}", gradle, 'versionCode')
    gradle = _sub_once(r"^(\s*versionName\s+)['\"][^'\"]+['\"]", rf"\g<1>'{version}'", gradle, 'versionName')
    gradle_p.write_text(gradle, encoding='utf-8')

    info = info_p.read_text(encoding='utf-8')
    info = _sub_once(r"^VERSION\s*=\s*['\"][^'\"]+['\"]", f"VERSION='{version}'", info, 'VERSION')
    info = _sub_once(r"^VERSION_CODE\s*=\s*\d+", f"VERSION_CODE={code}", info, 'VERSION_CODE')
    info_p.write_text(info, encoding='utf-8')

    day = today or _dt.date.today().isoformat()
    record_rel = f'docs/surumler/{version}.md'
    record_p = root / record_rel
    created = False
    if not record_p.exists():
        record_p.write_text(
            f'# {version} — sürüm kaydı\n\n'
            f'{day} · `{cur["application_id"]}` · sürüm kodu **{code}** · önceki: `{old_version}` (kod {old_code})'
            + (f' · dal `{branch}`' if branch else '') + '\n\n'
            '**İmzalanmadı (not signed).** Kaynak adayı; imzasız APK CI\'da derlenir, imza cihazda.\n\n'
            '## Değişenler\n- \n'
            # Dİ-11: sürüm başına tek ölçü — S28 sahip dokunuşu karnesinden (S17 ölçümü taban).
            '- Elle adım (Dİ-11): önceki sürümde günde ortalama … otomatiğe dönebilecek dokunuş → bu sürümde …; '
            'kalkan elle adımlar: … (kaynak: Çalışma araçları → Gelişim → Sahip dokunuşu karnesi, korunan onaylar sayılmaz)\n\n'
            '## Doğrulama\n- Python: \n- Tarayıcı: \n- 0.64 / 0.83 geçişi: \n'
            '- İmzasız APK (CI) ve SHA-256: \n\n## Devir\n- Sıradaki tek iş: \n',
            encoding='utf-8')
        created = True

    cur['version'] = version
    cur['version_code'] = code
    cur['release_record'] = record_rel
    cur['status'] = 'unsigned_candidate'
    cur['source_application_commit'] = None
    cur.setdefault('signed_package', {})['sha256'] = None
    # L16: yeni sürüm henüz cihazda değil; kurulu sürüm installed_on_device'ta kalır (sahip kurunca güncellenir).
    cur['user_device_acceptance'] = {'installed_and_opened': False, 'full_functional_acceptance': False}
    if branch:
        cur['branch'] = branch
    if base:
        cur['base_source_commit'] = base
    state['updated_at'] = day
    state_p.write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    budget = _budget_entry(root, version, day)
    return {'old': [old_version, old_code], 'new': [version, code], 'record': record_rel, 'record_created': created,
            'budget': budget}


def _budget_entry(root: Path, version: str, day: str):
    """Yol haritası 22: yeni sürüm ekran bütçesine (pencere, form) bugünkü sayıyla girer."""
    rules_p = root / 'docs/m3_ekran_kararlari.json'
    script = root / 'scripts/ekran_envanteri.py'
    if not rules_p.exists() or not script.exists():
        return None
    import importlib.util
    spec = importlib.util.spec_from_file_location('ekran_envanteri_bump', script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    counts = module.budget()
    rules = json.loads(rules_p.read_text(encoding='utf-8'))
    entries = rules.setdefault('butce', [])
    if any(e.get('sürüm') == version for e in entries):
        return None
    entry = {'sürüm': version, **counts, 'not': f'{day} sürüm yükseltmesi.'}
    entries.append(entry)
    rules_p.write_text(json.dumps(rules, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    return entry


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description='Sürümü build.gradle, build_info.py ve project-state.json içinde birlikte yükseltir.')
    ap.add_argument('surum')
    ap.add_argument('--kod', type=int)
    ap.add_argument('--dal')
    ap.add_argument('--taban')
    a = ap.parse_args(argv)
    out = bump(a.surum, a.kod, a.dal, a.taban)
    print(f"{out['old'][0]} ({out['old'][1]}) → {out['new'][0]} ({out['new'][1]}) · kayıt {out['record']}"
          + (' (yeni açıldı)' if out['record_created'] else ''))
    print('Sonra: python3 scripts/check_project_memory.py')
    return 0


if __name__ == '__main__':
    sys.exit(main())
