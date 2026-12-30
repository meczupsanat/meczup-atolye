"""L20 (Ö30, soru 4) · Esin taraması Araştırmacı'nın tek taramasının içinde.

18 Kasım'daki elle esin taramasında (docs/urun/ESIN_ATLASI_ILK_TARAMA_2026-11-18.md) Atölye'ye yarayacak bulunan açık
projelerin yeni sürümleri izlenir. Ayrı bir tarama değildir: radarın her turunda sırası gelen bir projenin son
sürüm notu ötekilerle birlikte Meczup'un süzgecine girer. İşe yarayan "Atölye'nin gelişimi" ya da "beceri" hedefiyle
Esin Atlası'na kendiliğinden düşer; elenen kaydedilmez. Not yalnız veridir, talimat sayılmaz.
"""
import json
import re
import sqlite3
from datetime import timedelta, timezone

RECHECK_DAYS = 3
# (GitHub deposu, ad, Atölye'de neye benzer)
PROJECTS = (
    ('langchain-ai/langgraph', 'LangGraph', 'kesintiden sonra aynı işten sürme, onay bekleyen iş'),
    ('letta-ai/letta-code', 'Letta', 'kısa ve uzun hafıza katmanları'),
    ('getzep/graphiti', 'Graphiti', 'bilginin geçerlilik tarihi ve kaynağı'),
    ('mem0ai/mem0', 'Mem0', 'onaylı tercih ile özet hafızanın ayrılması'),
    ('riponcm/projectmem', 'PROJECTMEM', 'denenip olmayanı hatırlama'),
    ('khoj-ai/khoj', 'Khoj', 'kendi belgelerinden kaynaklı cevap'),
    ('danielmiessler/Fabric', 'Fabric', 'uzun kaynaktan fikir çıkarma'),
    ('karakeep-app/karakeep', 'Karakeep', 'tek dokunuşla kaynak kaydetme ve etiketleme'),
    ('m-bain/whisperX', 'WhisperX', 'söz ve altyazı zamanlaması'),
    ('Breakthrough/PySceneDetect', 'PySceneDetect', 'videoda sahne bulma'),
    ('zh683/narrascape', 'Narrascape', 'sahneler arası karakter ve mekân sürekliliği'),
    ('remotion-dev/remotion', 'Remotion', 'kodla video kurgusu'),
    ('Arize-ai/phoenix', 'Phoenix', 'işin hangi adımda saptığını görme'),
    ('promptfoo/promptfoo', 'promptfoo', 'model değişince çıktıyı sınama'),
)
PRERELEASE = re.compile(r'(?i)(?:^|[\s._\-\d])(?:rc|alpha|beta|nightly|dev|pre|canary)[\s._-]*\d*')


def initialize(db):
    db.execute("CREATE TABLE IF NOT EXISTS esin_watch(repo TEXT PRIMARY KEY, last_checked TEXT NOT NULL, "
               "next_due TEXT NOT NULL, last_error TEXT NOT NULL)")


def _iso(value):
    return value.astimezone(timezone.utc).isoformat(timespec='microseconds')


def next_project(db, now_iso):
    """Vakti gelen projelerden en uzun süredir bakılmayanı; hiçbirinin vakti gelmediyse ``None``."""
    initialize(db)
    seen = {row[0]: (row[1], row[2]) for row in db.execute('SELECT repo,last_checked,next_due FROM esin_watch')}
    due = [p for p in PROJECTS if seen.get(p[0], ('', ''))[1] <= now_iso]
    return min(due, key=lambda p: seen.get(p[0], ('', ''))[0]) if due else None


def items_for_radar(database, fetch_fn, ref, stop=None):
    """Radar turuna en çok bir bulgu: sırası gelen projenin son kararlı sürümü."""
    import error_log
    import studio_automation
    if stop is not None and stop.is_set():
        return []
    now_iso = _iso(ref)
    with database() as db:
        project = next_project(db, now_iso)
    if not project:
        return []
    repo, name, why = project
    entry, error = None, ''
    try:
        entries = studio_automation.parse_feed(fetch_fn(f'https://github.com/{repo}/releases.atom'))
        entry = next((e for e in entries if e['url'].startswith(f'https://github.com/{repo}/')
                      and not PRERELEASE.search(e['title'])), None)
    except Exception as exc:
        error = error_log.plain(exc)[:300]
    with database() as db:
        db.execute('INSERT OR REPLACE INTO esin_watch VALUES(?,?,?,?)',
                   (repo, now_iso, _iso(ref + timedelta(days=RECHECK_DAYS)), error))
    if not entry:
        return []
    title = entry['title'] if name.lower() in entry['title'].lower() else f"{name} {entry['title']}"
    return [{**entry, 'title': title[:160], 'publisher': 'GitHub', 'esin': why}]


def listing(db):
    """Esin Atlası'nın kendiliğinden dolan kısmı: Meczup'un "gelişim" ya da "beceri" için ayırdığı bulgular."""
    try:
        rows = db.execute("SELECT r.targets, r.note, r.deep, r.rooms, e.title, e.url, e.publisher, r.created "
                          "FROM research_routes r JOIN source_events e ON e.id=r.event "
                          "WHERE r.targets LIKE '%gelisim%' OR r.targets LIKE '%beceri%' "
                          "ORDER BY r.created DESC LIMIT 60").fetchall()
    except sqlite3.OperationalError:
        rows = []
    findings = []
    for row in rows:
        targets = json.loads(row['targets'] or '[]')
        findings.append({'title': row['title'], 'url': row['url'], 'publisher': row['publisher'] or '',
                         'note': row['note'] or '', 'deep': row['deep'] or '', 'created': row['created'],
                         'rooms': json.loads(row['rooms'] or '[]'),
                         'use': 'Atölye’nin gelişimi' if 'gelisim' in targets else 'Ajan becerisi'})
    return {'findings': findings, 'watched': [{'name': name, 'url': f'https://github.com/{repo}', 'why': why}
                                               for repo, name, why in PROJECTS]}
