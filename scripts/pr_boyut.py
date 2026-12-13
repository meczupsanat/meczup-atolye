#!/usr/bin/env python3
"""Dİ-8 — PR boyut freni: PR'ın `main`den kaç commit ileride olduğunu sayar; sınır aşılırsa CI'da uyarı.

Kırmızı değildir (tek sürümlük PR de çok commit'li olabilir); Dİ-1 "bir PR = bir sürüm" kuralını
makineyle destekler. Kullanım: python3 scripts/pr_boyut.py <taban> [<uç>]  (varsayılan uç HEAD)
"""
from __future__ import annotations

import subprocess
import sys

LIMIT = 60


def ahead(base: str, head: str = 'HEAD', cwd=None) -> int:
    out = subprocess.run(['git', 'rev-list', '--count', f'{base}..{head}'], cwd=cwd, check=True,
                         capture_output=True, text=True).stdout
    return int(out.strip())


def message(count: int, base: str, limit: int = LIMIT) -> str:
    if count > limit:
        return (f'::warning title=PR boyutu (Dİ-8)::Bu PR {base} dalından {count} commit ileride (sınır {limit}). '
                'Bir PR bir sürüm olmalı (Dİ-1); gerekiyorsa sürümü bölmeyi düşün.')
    return f'PR boyutu: {base} dalından {count} commit ileride (sınır {limit}).'


def main(argv: list[str]) -> int:
    if not argv:
        print('Kullanım: pr_boyut.py <taban> [<uç>]', file=sys.stderr)
        return 2
    base, head = argv[0], (argv[1] if len(argv) > 1 else 'HEAD')
    try:
        count = ahead(base, head)
    except (subprocess.CalledProcessError, ValueError) as exc:
        print(f'::warning title=PR boyutu (Dİ-8)::Sayılamadı ({base}..{head}): {exc}')
        return 0
    print(message(count, base))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
