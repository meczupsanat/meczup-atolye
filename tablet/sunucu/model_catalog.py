"""S27: Model kimlikleri elle güncellenmez.

Her rol (Meczup/Pro, odalar/Flash, ucuz/Flash-Lite, ses/TTS) için Google'ın canlı model
listesinden **en yeni kararlı** model sürüm numarasına göre seçilir; önizleme yalnız o rolde
kararlısı yoksa. Sabit liste (``FALLBACK``) yalnız katalog yüklenemezse yedektir. Bir model
"yok" (HTTP 404) dönerse aynı rolün sıradaki modeline geçilir (``chain``).

Adı rol söylemeyen aileler (Gemini 4: Helium, Hydrogen, Argon, Carbon, Neon) ``ELEMENT_ROLES``
tablosundan; tabloda olmayan yeni ad hiçbir role kendiliğinden atanmaz, Bugün'de
"rolü belirsiz" satırıyla görünür (yanlış role sessizce pahalı model atamamak için).

Müzik rolü yok: kullanıcı kararıyla (4 Aralık 2026) müzik Suno'da üretilir.
"""
import json
import re
import threading

import workspace_tools as studio


HYDROGEN = 'gemini-4-hydrogen'
ROLES = ('pro', 'flash', 'lite', 'tts', 'tts_lite')
ROLE_LABELS = {'pro': 'Meczup (iş anları)', 'flash': 'Odalar (Flash)', 'lite': 'Ucuz (Flash-Lite)',
               'tts': 'Ses (TTS)', 'tts_lite': 'Ses (Flash-Lite TTS)', 'advisor': 'Danışman',
               'free_agent': 'Ücretsiz ajan'}
HELIUM = 'gemini-helium'
# Resmî konumlandırmadan (ai.google.dev, 4 Aralık 2026). Hydrogen ücretsiz katmanlı ajan modeli
# (6q-H); Neon Meczup'un iş anlarında Pro'nun yedeği (kullanıcı kararı 4 Aralık 2026: 3.1 Pro → Neon →
# Hydrogen); Argon/Carbon öncü akıl yürütme (Danışman). Rol içinde sürüm numarası sıralar: ileride
# kararlı bir ``gemini-3.2-pro`` çıkarsa kendiliğinden öne geçer. Helium (18 Aralık 2026, ücretsiz katmanı var) Hydrogen'in
# halefidir: ücretsiz işlerin ilk adayı, Hydrogen yedeği. Kimliği ``gemini-helium``dur (sürüm sayısı yok).
ELEMENT_ROLES = {'helium': 'free_agent', 'hydrogen': 'free_agent', 'neon': 'pro_backup', 'argon': 'advisor', 'carbon': 'advisor'}
ADVISOR_ORDER = ('argon', 'carbon')
FREE_ORDER = ('helium', 'hydrogen')
SAYISIZ_SURUM = (4, 0)  # kimliğinde sürüm yazmayan bilinen aile (``gemini-helium``), Google'ın Gemini 4 kuşağında
# Düşünme seviyeleri (Google Cloud Helium kılavuzu, 23 Aralık 2026; ai.google.dev düşünme sayfası). Desteklenmeyen seviye
# gönderilmez; burada olmayan modele hiç gönderilmez, kendi varsayılanıyla çalışır.
_DORT = ('MINIMAL', 'LOW', 'MEDIUM', 'HIGH')
DUSUNME = {'helium': _DORT, 'hydrogen': _DORT[1:], 'neon': _DORT[1:], 'argon': _DORT[1:],
           'gemini-3.8-flash': _DORT[1:], 'gemini-3.6-flash': _DORT, 'gemini-3.5-flash-lite': _DORT, 'gemini-3.1-pro-preview': _DORT[1:]}
# Ücretsiz katmanı olmayan roller: yalnız ücretli anahtarla çağrılır.
PAID_ONLY_ROLES = ('pro', 'pro_backup', 'advisor')
# Katalog yüklenemezse (anahtar yok, ağ yok). 4 Aralık 2026'da resmî listeden doğrulandı.
FALLBACK = {
    'pro': ('gemini-3.1-pro-preview',),
    'pro_backup': ('gemini-4-neon',),
    'flash': ('gemini-3.8-flash', 'gemini-3.6-flash'),
    'lite': ('gemini-3.5-flash-lite', 'gemini-3.1-flash-lite'),
    'tts': ('gemini-3.8-flash-tts',),
    'tts_lite': ('gemini-3.8-flash-lite-tts',),
    'advisor': ('gemini-4-argon',),
}
FALLBACK_CHECKED = '2026-12-04'
# Sohbet/TTS rolü olmayan türevler: rol seçimine girmez.
EXCLUDED = {'image', 'live', 'embedding', 'robotics', 'computer', 'audio', 'transcribe', 'omni',
            'customtools', 'cyber', 'native', 'translate', 'banana', 'nano', 'research', 'antigravity', 'aqa'}
PREVIEW = {'preview', 'exp', 'experimental'}
_ID = re.compile(r'gemini-(\d{1,2}(?:\.\d{1,2})?)-([a-z0-9][a-z0-9.\-]{0,80})')

_LOCK = threading.Lock()
_CATALOG = None
GLOBAL = object()  # ``models`` verilmezse Atölye'nin son yüklenen kataloğu; None = katalog yok


def set_catalog(models):
    """Atölye'nin canlı kataloğu (ya da önbelleği) değişince çağrılır; None = yüklenmedi."""
    global _CATALOG
    with _LOCK:
        _CATALOG = frozenset(models) if models is not None else None


def catalog():
    with _LOCK:
        return _CATALOG


def parse(model):
    """Kimliği çözer: sürüm, rol, kararlılık. Rol dışı türev, takma ad (-latest) ya da yabancı ad: None."""
    if not isinstance(model, str):
        return None
    match = _ID.fullmatch(model.strip().lower())
    if not match:
        # Sürüm numarası taşımayan yeni ad (ör. gemini-future-preview): rolü belirsiz.
        bare = re.fullmatch(r'gemini-([a-z][a-z0-9\-]{1,60})', model.strip().lower())
        tokens = bare.group(1).split('-') if bare else []
        if not bare or 'latest' in tokens or EXCLUDED.intersection(tokens) or 'tts' in tokens:
            return None
        if tokens[0] in ELEMENT_ROLES:
            return {'id': model, 'version': SAYISIZ_SURUM, 'role': ELEMENT_ROLES[tokens[0]], 'element': tokens[0],
                    'stable': not PREVIEW.intersection(tokens) and not any(re.fullmatch(r'\d{2}', t) for t in tokens)}
        return {'id': model, 'version': (0, 0), 'role': 'unknown',
                'stable': not PREVIEW.intersection(tokens), 'element': None}
    version = tuple(int(p) for p in match.group(1).split('.'))
    version = version + (0,) * (2 - len(version))
    tokens = match.group(2).split('-')
    if 'latest' in tokens or EXCLUDED.intersection(tokens):
        return None
    preview = bool(PREVIEW.intersection(tokens)) or any(re.fullmatch(r'\d{2}', t) for t in tokens)
    element = None
    if 'tts' in tokens:
        role = 'tts_lite' if 'lite' in tokens else 'tts'
    elif tokens[0] == 'flash':
        role = 'lite' if 'lite' in tokens else 'flash'
    elif tokens[0] == 'pro':
        role = 'pro'
    elif re.fullmatch(r'[a-z]{3,20}', tokens[0]) and tokens[0] not in ('ultra', 'nano', 'lite'):
        element = tokens[0]
        role = ELEMENT_ROLES.get(element, 'unknown')
    else:
        return None
    return {'id': model, 'version': version, 'role': role, 'stable': not preview, 'element': element}


def ayni(model):
    """Aynı modelin iki yazılışı tek modeldir: ``gemini-4-helium`` → ``gemini-helium``. Google'a giden kimlik değişmez; yalnız
    fiyat, sıra ve sayım için."""
    return HELIUM if re.fullmatch(r'gemini-4(?:\.0)?-helium', str(model or '').strip().lower()) else model


def dusunme(model, seviye):
    """İstenen düşünme seviyesi bu modelde varsa kendisi, yoksa '' (gönderilmez)."""
    parsed = parse(model) or {}
    levels = DUSUNME.get(parsed.get('element') or str(model or '').lower(), ())
    return seviye if seviye in levels else ''


def _split(models, role):
    """Rolün modelleri: en yeni kuşağın (ana sürüm) kararlıları sürüm numarasıyla, sonra önizlemeler,
    sonra eski kuşağın kararlıları. Kararlı bir model yalnız bir ana sürüm geride kalmışsa (ör. 2.5 Pro
    karşısında 3.1 Pro Preview) önizleme öne geçer; aynı kuşakta (3.8 ↔ 3.9-preview) kararlı önce."""
    parsed = [p for p in (parse(m) for m in models) if p]
    rows = [p for p in parsed if p['role'] == role]
    key = lambda p: (p['version'], -len(p['id']))
    # Kuşak, adı rol söyleyen sohbet ailelerinden (Pro/Flash/Flash-Lite) ya da TTS'den ölçülür.
    group = ('tts', 'tts_lite') if role in ('tts', 'tts_lite') else ('pro', 'flash', 'lite')
    top = max((p['version'][0] for p in parsed if p['role'] in group and not p['element']),
              default=max((p['version'][0] for p in rows), default=0))
    if role in ('pro_backup', 'advisor', 'free_agent', 'unknown'):
        top = max((p['version'][0] for p in rows), default=0)
    stable = sorted((p for p in rows if p['stable'] and p['version'][0] == top), key=key, reverse=True)
    preview = sorted((p for p in rows if not p['stable']), key=key, reverse=True)
    older = sorted((p for p in rows if p['stable'] and p['version'][0] < top), key=key, reverse=True)
    if role == 'advisor':
        rank = {name: i for i, name in enumerate(ADVISOR_ORDER)}
        stable.sort(key=lambda p: (-p['version'][0], rank.get(p['element'], 99)))
    if role == 'free_agent':
        rank = {name: i for i, name in enumerate(FREE_ORDER)}
        stable.sort(key=lambda p: (-p['version'][0], rank.get(p['element'], 99)))
        seen = set()
        stable = [p for p in stable if ayni(p['id']) not in seen and not seen.add(ayni(p['id']))]
    return [p['id'] for p in stable + preview], [p['id'] for p in older]


def _ordered(models, role):
    current, older = _split(models, role)
    return current + older


def chain(role, models=GLOBAL):
    """Rolün aday sırası: ilki seçilen, kalanlar 404'te sırayla denenir."""
    models = catalog() if models is GLOBAL else models
    if models is not None:
        found = _chain_from(role, models)
        if found or role == 'free_agent':
            return found
    # Katalog yok ya da rolü hiç içermiyor (ör. S27 öncesi önbellek TTS'yi tutmuyordu): yedek liste.
    base = {'pro': FALLBACK['pro'] + FALLBACK['pro_backup'] + (HYDROGEN,) + FALLBACK['flash'],
            'flash': FALLBACK['flash'] + FALLBACK['lite'],
            'lite': FALLBACK['lite'] + FALLBACK['flash'],
            'tts': FALLBACK['tts'] + FALLBACK['tts_lite'],
            'tts_lite': FALLBACK['tts_lite'] + FALLBACK['tts'],
            'advisor': FALLBACK['advisor'] + FALLBACK['pro'],
            'free_agent': (HYDROGEN,)}.get(role, ())
    return list(dict.fromkeys(base))


def _chain_from(role, models):
    parts = {r: _split(models, r) for r in ('pro', 'pro_backup', 'flash', 'lite', 'tts', 'tts_lite', 'advisor')}
    cur = {r: p[0] for r, p in parts.items()}
    ucretsiz = _ordered(models, 'free_agent')
    order = {
        # Kullanıcı kararı (4 Aralık 2026): Meczup'un iş anları Pro → Neon → ücretsiz model (Helium, Hydrogen).
        'pro': (['pro', 'pro_backup'], ucretsiz, ['flash']),
        'flash': (['flash', 'lite'], [], []),
        'lite': (['lite', 'flash'], [], []),
        'tts': (['tts', 'tts_lite'], [], []),
        'tts_lite': (['tts_lite', 'tts'], [], []),
        'advisor': (['advisor', 'pro'], [], []),
    }
    if role == 'free_agent':
        return ucretsiz
    if role not in order:
        return []
    first, extra, tail = order[role]
    old = {r: p[1] for r, p in parts.items()}
    out = []
    for r in first:
        # Eski kuşağın kararlısı (ör. 2.5) kendi rolünde yenilerin ardından; Meczup'un Pro zincirinde ise
        # kullanıcı kararı gereği Neon ve Hydrogen'den sonra, en sonda.
        out += cur[r] + ([] if role == 'pro' and r == 'pro' else old[r])
    out += extra
    for r in tail:
        out += cur[r] + old[r]
    if role == 'pro':
        out += old['pro']
    return list(dict.fromkeys(out))


def ordered(role, models):
    """Yalnız o rolün modelleri (yedek rol eklenmeden)."""
    return _ordered(models, role) if models is not None else list(FALLBACK.get(role, ()))


def pick(role, models=GLOBAL):
    candidates = chain(role, models)
    return candidates[0] if candidates else ''


def paid_only(model):
    return role_of(model) in PAID_ONLY_ROLES


def role_of(model):
    parsed = parse(model)
    return parsed['role'] if parsed else None


def next_after(model, models=GLOBAL, exclude=()):
    """404'te: aynı rolün sıradaki modeli (kapanan ve denenenler hariç)."""
    role = role_of(model)
    if not role or role == 'unknown':
        role = 'flash'
    elif role == 'pro_backup':
        role = 'pro'
    skip = {model, *exclude}
    return next((m for m in chain(role, models) if m not in skip), '')


def chat_models(models):
    """Seçenek listesine giren sohbet modelleri (TTS ve rolü belirsiz yeni adlar dahil değil)."""
    return {m for m in models if role_of(m) in ('pro', 'pro_backup', 'flash', 'lite', 'advisor', 'free_agent', 'unknown')}


def unknown_models(models):
    return sorted(m for m in models if role_of(m) == 'unknown')


# --- Bildirimler (Bugün satırı, kapanan model, bekleyen işlerin taşınması + geri al) ---

def initialize(db):
    db.execute('''CREATE TABLE IF NOT EXISTS model_notices(
        id TEXT PRIMARY KEY, kind TEXT NOT NULL, model TEXT NOT NULL, replacement TEXT NOT NULL,
        payload TEXT NOT NULL, state TEXT NOT NULL, created TEXT NOT NULL, updated TEXT NOT NULL)''')
    db.execute('CREATE INDEX IF NOT EXISTS model_notices_state ON model_notices(state, created)')


def note(db, kind, model, replacement='', payload=None):
    """Aynı tür + model için tek açık bildirim; tekrar gelirse güncellenir."""
    row = db.execute("SELECT id FROM model_notices WHERE kind=? AND model=? AND state='open'", (kind, model)).fetchone()
    data = json.dumps(payload or {}, ensure_ascii=False, sort_keys=True)
    if row:
        db.execute('UPDATE model_notices SET replacement=?, payload=?, updated=? WHERE id=?',
                   (replacement, data, studio.stamp(), row[0]))
        return row[0]
    identity = studio.identifier()
    db.execute("INSERT INTO model_notices VALUES(?,?,?,?,?,'open',?,?)",
               (identity, kind, model, replacement, data, studio.stamp(), studio.stamp()))
    return identity


def gone(db, model, replacement):
    note(db, 'gone', model, replacement)


def is_gone(db, model):
    return bool(db.execute("SELECT 1 FROM model_notices WHERE kind='gone' AND model=? AND state='open'", (model,)).fetchone())


def _retired(model, models):
    """Katalog yüklüyken listede olmayan Gemini sohbet modeli (kapanmış ya da bu anahtara kapalı)."""
    return models is not None and role_of(model) is not None and model not in models


def migrate_pending(db, models, fingerprint):
    """Bekleyen işlerde kapanan modeli rolün yeni modeline taşır; tek bildirim, tek dokunuşla geri alınır.

    ``fingerprint(model)`` yeni modelin tarife parmak izi (onaylı maliyet önizlemesi yenilenir)."""
    if models is None or not db.execute("SELECT 1 FROM sqlite_master WHERE name='personal_tool_operations'").fetchone():
        return []
    moved = {}
    for row in db.execute("SELECT run,position,ordinal,args FROM personal_tool_operations "
                          "WHERE state IN ('pending','blocked')").fetchall():
        try:
            args = json.loads(row[3])
        except (TypeError, ValueError):
            continue
        old = args.get('model') if isinstance(args, dict) and args.get('provider', 'gemini') == 'gemini' else None
        if not old or not _retired(old, models):
            continue
        new = next_after(old, models)
        if not new:
            continue
        args['model'] = new
        if 'tariff_fingerprint' in args:
            args['tariff_fingerprint'] = fingerprint(new)
        db.execute('UPDATE personal_tool_operations SET args=? WHERE run=? AND position=? AND ordinal=?',
                   (json.dumps(args, sort_keys=True, ensure_ascii=False), row[0], row[1], row[2]))
        moved.setdefault((old, new), []).append([row[0], row[1], row[2]])
    notices = []
    for (old, new), ops in moved.items():
        notices.append(note(db, 'migrated', old, new, {'operations': ops}))
    return notices


def undo(db, identity, fingerprint):
    """Taşımayı geri al: bekleyen işler eski modele döner (çağrı 404 verirse yine kendiliğinden geçer)."""
    row = db.execute("SELECT * FROM model_notices WHERE id=? AND kind='migrated' AND state='open'", (identity,)).fetchone()
    if not row:
        raise ValueError('Geri alınacak model geçişi bulunamadı.')
    for run, position, ordinal in json.loads(row['payload']).get('operations', []):
        op = db.execute("SELECT args,state FROM personal_tool_operations WHERE run=? AND position=? AND ordinal=?",
                        (run, position, ordinal)).fetchone()
        if not op or op['state'] not in ('pending', 'blocked'):
            continue
        args = json.loads(op['args'])
        if args.get('model') != row['replacement']:
            continue
        args['model'] = row['model']
        if 'tariff_fingerprint' in args:
            args['tariff_fingerprint'] = fingerprint(row['model'])
        db.execute('UPDATE personal_tool_operations SET args=? WHERE run=? AND position=? AND ordinal=?',
                   (json.dumps(args, sort_keys=True, ensure_ascii=False), run, position, ordinal))
    db.execute("UPDATE model_notices SET state='undone', updated=? WHERE id=?", (studio.stamp(), identity))
    return {'ok': True, 'model': row['model']}


def dismiss(db, identity):
    db.execute("UPDATE model_notices SET state='seen', updated=? WHERE id=? AND state='open'", (studio.stamp(), identity))
    return {'ok': True}


def brief(db, models, price_verified):
    """Bugün özeti satırları: yeni modelin fiyatı doğrulanmadı / rolü belirsiz / kapanan model taşındı."""
    lines = []
    if models is not None:
        for role in ROLES:
            chosen = pick(role, models)
            offered = db.execute("SELECT 1 FROM sqlite_master WHERE name='model_notices'").fetchone() and db.execute(
                "SELECT 1 FROM model_notices WHERE kind='price_offer' AND model=? AND state='open'", (chosen,)).fetchone()
            if chosen and not price_verified(chosen) and not offered:
                lines.append({'kind': 'price', 'model': chosen,
                              'text': f'Yeni model: {chosen} ({ROLE_LABELS[role]}) · fiyatı doğrulanmadı; '
                                      'ailesinin en pahalı fiyatıyla sayılıyor.'})
        for model in unknown_models(models):
            lines.append({'kind': 'role', 'model': model,
                          'text': f'Yeni model: {model} · rolü belirsiz; kendiliğinden kullanılmıyor.'})
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='model_notices'").fetchone():
        for row in db.execute("SELECT * FROM model_notices WHERE state='open' ORDER BY created DESC LIMIT 5"):
            if row['kind'] == 'migrated':
                count = len(json.loads(row['payload']).get('operations', []))
                lines.append({'kind': 'migrated', 'id': row['id'], 'model': row['model'],
                              'text': f"Model kapandı: {row['model']} → {row['replacement']} · {count} bekleyen iş taşındı."})
            elif row['kind'] == 'price_offer':  # D14(c): resmî sayfadaki fiyat farklı/yeni → Kaydedeyim mi?
                import price_watch
                lines.append({'kind': 'price_offer', 'id': row['id'], 'model': row['model'], 'text': price_watch.line(row)})
            elif row['kind'] == 'gone':
                lines.append({'kind': 'gone', 'id': row['id'], 'model': row['model'],
                              'text': f"Model yanıt vermedi (yok): {row['model']} → {row['replacement']} kullanılıyor."})
    return lines
