"""M4 (sahip, 6 Aralık 2026): S28 döngüsü kapansın — kod gerektirmeyen öneri Bugün'de tek dokunuş.

S28 (`owner_touch.py`) sahibin dokunuşlarını sayıyor ve haftada bir, 5+ tekrar eden elle adımları
"Sonraki tur" kutusuna öneri olarak yazıyordu; hiçbiri uygulanamıyordu, döngü kapanmıyordu. Burada (0 token):

* Kod gerektirmeyen öneriler — mekanizması kodda zaten var, yalnız sahibin "evet"i eksik — Bugün'de
  "Kararını bekleyenler" altında tek satır: uygula ya da Hayır. Uygulanınca özette tek satır kalır,
  tek dokunuşla geri alınır.
    - **Güven ver** (S1): bir türü art arda eşik kadar düzeltmeden onayladın → `trust_system.grant`;
      geri al → `trust_system.revoke`. S2 "her zaman onay" kapsamı değişmez.
    - **Onayı kaldır**: rutin yorum yanıtı otomatiği kapalıyken rutin yanıtları sen onaylıyorsun →
      `autonomy_settings.auto_reply_routine_comments`; sohbette bağlam önizlemesini açtın ve hep "gönder"
      diyorsun → bu cihazdaki ayar (`meczup-ayar-baglam-onizle`) kapanır.
    - **Bir adımı Meczup yapsın**: ücretli anahtar yokken (her çağrı ücretsiz katmanda, çift ücret
      olamaz) zaman aşımı ya da ağ kopmasıyla duran işi sen yeniden deniyorsun → `stopped_runs` bu
      durumda da kendisi yeniden dener (en çok 5 kez, artan arayla). M26: bu artık varsayılan; öneri yalnız
      sahip kuralı kapattıysa ve yine elle deniyorsa açılır.
* Kod gerektirenler (eşleşen mekanizma yok) S28'in haftalık yolundan "Sonraki tur" kutusuna düşer;
  M2c'nin kod aracı önerileri de oraya gider (`model_learning`). Bir dokunuş grubu buradaki bir
  mekanizmanın kapsamındaysa (ör. paylaşım/yorum onayı S1 güveninin kapsamında) Sonraki tur'a yazılmaz.

M5: model bağlı değilken haber başlığından yazılmış araştırma beceri önerileri (ham HTML ya da modelsiz not kalıbı)
tek satırla reddedilir; aynı kalıptaki ajan dersleri ve hafıza notları da kalkar. Geri al hepsini yerine koyar.

Hayır denen öneri 30 gün yeniden açılmaz. Öneriler sayıya dayanır; içerik okunmaz (M5'in kalıp denetimi hariç).
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone

import workspace_tools as studio

HOLD_DAYS = 30            # "Hayır"dan sonra aynı öneri bu kadar gün açılmaz
TOUCH_DAYS = 7
TOUCH_THRESHOLD = 5       # S28 haftalık eşiğiyle aynı
RETRY_DAYS = 14
RETRY_THRESHOLD = 3       # duran işi elle yeniden deneme
COMMENT_OFF_REASON = 'Otomatik yorum yanıtı kapalı'

# Sahibin dokunduğu kart (web'de data-card) → hangi mekanizmanın kapsamında. Bunlar Sonraki tur'a yazılmaz.
COVERED_CARDS = {
    'paylasim-onayi': 'güven (S1)',
    'yorum-onayi': 'güven (S1) ya da rutin yorum otomatiği',
    'duran-is': 'Meczup yeniden denesin',
    'baglam-onizleme': 'bağlam önizlemesi ayarı',
}

REMEDIES = {
    'yorum_rutin': {
        'kind': 'onay', 'apply': 'Meczup yanıtlasın',
        'title': 'Rutin yorum yanıtlarını Meczup versin mi?',
        'done': 'Rutin yorum yanıtlarını artık Meczup veriyor (soru, hassas ve her zaman onay gerekenler sana gelir).',
        'undone': 'Geri alındı: rutin yorum yanıtları yine senin onayına geliyor.'},
    'yeniden_ucretsiz': {
        'kind': 'meczup', 'apply': 'Meczup denesin',
        'title': 'Zaman aşımında duran işi Meczup kendisi yeniden denesin mi?',
        'done': 'Ücretsiz modelde zaman aşımı ya da ağ kopmasıyla duran işi artık Meczup kendisi yeniden deniyor.',
        'undone': 'Geri alındı: zaman aşımıyla duran iş yine senin kararını bekliyor.'},
    'baglam_onizle': {
        'kind': 'onay', 'apply': 'Önizleme kalksın', 'device': 'tablet',
        'client_pref': 'baglam-onizle', 'client_value': '0', 'undo_value': '1',
        'title': 'Sohbette “gönder” öncesi bağlam önizlemesi kalksın mı?',
        'done': 'Sohbette bağlam önizlemesi kalktı (bu cihazda); ücretli çağrıda onay yine sorulur.',
        'undone': 'Geri alındı: sohbette bağlam önizlemesi yine açık.'},
    'bos_beceri': {
        'kind': 'temizlik', 'apply': 'Hepsini reddet',
        'title': 'Haber başlığından yazılmış beceri önerileri reddedilsin mi?',
        'done': 'Haber başlığından yazılmış beceri önerileri reddedildi; boş ajan notları kaldırıldı.',
        'undone': 'Geri alındı: o beceri önerileri yine kararını bekliyor, ajan notları yerine kondu.'},
    'guven': {
        'kind': 'guven', 'apply': 'Güven ver',
        'done': 'Güven verdin: {label} · bu türde Meczup onaylayıp takvime alıyor.',
        'undone': 'Geri alındı: {label} yine senin onayına geliyor.'},
    'beceri': {  # GEL-026-B1: onaylanan beceri/kural özette tek satır; geri al kapatır
        'kind': 'ogrenme', 'apply': 'Onayla',
        'done': 'Yeni kural etkin: {label} · ajan bundan sonra buna uyuyor.',
        'undone': 'Geri alındı: “{label}” artık uygulanmıyor.'},
    'beceri_geri': {  # GEL-026-B3: karne kapısı kuralı geri çekti; geri al kuralı yeniden açar
        'kind': 'ogrenme', 'apply': 'Geri getir',
        'done': 'Kural geri çekildi: {label} — {detail}; düzeltmeyi azaltmadı.',
        'undone': 'Geri alındı: “{label}” yeniden etkin.'},
    'gece': {  # GEL-026-B4: gece öğrenmesinin sabah satırı; geri al o gece emekliye ayrılan notları döndürür
        'kind': 'ogrenme', 'apply': 'Tamam', 'done': '{label}',
        'undone': 'Geri alındı: gece kalıcı kurala katılan notlar yerine kondu.'},
    'gece_bilgi': {'kind': 'ogrenme', 'apply': 'Tamam', 'done': '{label}', 'undo': False, 'undone': ''},
    'kart_gizle': {  # Yol haritası 21: görülüp hiç açılmayan bilgi kartı Bugün'e gelmesin
        'kind': 'sadelik', 'apply': 'Gelmesin',
        'title': '“{label}” kartları Bugün’e gelmesin mi?',
        'done': '“{label}” kartları artık Bugün’e gelmiyor; kendi ekranında duruyor.',
        'undone': 'Geri alındı: “{label}” kartları yine Bugün’de.'},
    'guncelleme': {  # Yol haritası 24: yeni sürüm tek dokunuşla; tablet uygulaması Termux'ta güncelleme betiğini başlatır
        'kind': 'surum', 'apply': 'Güncelle', 'device': 'tablet', 'client_device': 'update', 'undo': False,
        'title': 'Yeni sürüm {label} hazır: güncellensin mi?',
        'done': 'Güncelleme Termux’ta başladı; bitince Android “Güncelle” onayını soracak.',
        'undone': ''},
    'guncelleme_sor': {  # A17: paketin main'den geldiği doğrulanamadı; kasadaki parola verilmez, Meczup sorar
        'kind': 'surum', 'apply': 'Termux’ta bakayım', 'device': 'tablet', 'client_device': 'update', 'undo': False,
        'title': 'Yeni sürüm {label} var ama paketini doğrulayamadım. Yine de bakalım mı?',
        'done': 'Termux açıldı; paket orada yeniden denetleniyor, imza parolasını istersen kendin yazarsın.',
        'undone': ''},
    'oneri_paketi': {  # Yol haritası 28: ayda bir Sonraki tur paketi; seçilenler GitHub'a iş olur
        'kind': 'paket', 'apply': 'Paketi aç', 'device': 'tablet', 'client_open': 'sonraki-tur', 'undo': False,
        'title': 'Bu ayın Atölye önerileri hazır: {label}',
        'done': 'Bu ayın öneri paketi açıldı; seçtiklerini GitHub’a iş olarak gönderebilirsin.',
        'undone': ''},
    'hesap_ayari': {  # ADR-083: hesabın profil ayarı; platforma hesap_ayari.karar yazar (ağ kilit dışında), burada karar kaydedilir
        'kind': 'hesap', 'apply': 'Uygula', 'title': '', 'done': '', 'undone': 'Geri alındı: hesabın eski ayarları geri yazıldı.'},
    'hesap_metni': {  # platform yazmaya izin vermiyor: metin hazır, sahip yapıştırır
        'kind': 'hesap', 'apply': 'Metni kopyala', 'title': '', 'done': '', 'undo': False, 'undone': ''},
    'bos_eser': {
        'kind': 'temizlik', 'apply': 'Sil',
        'title': 'Boş duran eser silinsin mi?',
        'done': '“{label}” eseri kaldırıldı.',
        'undone': 'Geri alındı: “{label}” eseri Eserler listesine geri kondu.'},
}

EMPTY_WORK_DAYS = 3
PROTECTED_TITLES = {'eşik', 'esik', 'tecrit', 'iz ve gölge', 'iz ve golge', 'ses ve yankı', 'ses ve yanki'}

_UNCERTAIN = re.compile(r'cevap vermedi|zaman aşımı|ulaşılamadı|bağlantısı tamamlanamadı|koptu', re.IGNORECASE)


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def initialize(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS owner_actions(
            id TEXT PRIMARY KEY, remedy TEXT NOT NULL, subject TEXT NOT NULL DEFAULT '',
            count INTEGER NOT NULL DEFAULT 0, state TEXT NOT NULL, title TEXT NOT NULL DEFAULT '',
            detail TEXT NOT NULL DEFAULT '', done TEXT NOT NULL DEFAULT '', previous TEXT NOT NULL DEFAULT '',
            created TEXT NOT NULL, decided TEXT NOT NULL DEFAULT '');
        CREATE INDEX IF NOT EXISTS owner_actions_state ON owner_actions(state, remedy);
        CREATE TABLE IF NOT EXISTS owner_action_events(remedy TEXT NOT NULL, at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS owner_rules(key TEXT PRIMARY KEY, value TEXT NOT NULL, updated TEXT NOT NULL);
    """)


def _ready(db):
    if not _has(db, 'owner_actions'):
        initialize(db)


def _iso(dt):
    return dt.isoformat(timespec='seconds')


# ------------------------------------------------------------------ kurallar (mekanizmalar)

def rule_on(db, key):
    if not _has(db, 'owner_rules'):
        return False
    row = db.execute('SELECT value FROM owner_rules WHERE key=?', (key,)).fetchone()
    return bool(row and row[0] == '1')


def _set_rule(db, key, on):
    db.execute('INSERT INTO owner_rules VALUES(?,?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value,'
               'updated=excluded.updated', (key, '1' if on else '0', studio.stamp()))


def uncertain(reason):
    """Zaman aşımı / ağ kopması: istek modelde işlenmiş olabilir (ücretli anahtarda çift ücret riski)."""
    return bool(_UNCERTAIN.search(str(reason or '')))


def _paid_key():
    import autonomy_policy
    return autonomy_policy.paid_gemini_ready()


def rule_off(db, key):
    """Sahip bu kuralı açıkça kapattı mı (Geri al / Ayarlar)? Hiç karar verilmediyse kapalı sayılmaz."""
    if not _has(db, 'owner_rules'):
        return False
    row = db.execute('SELECT value FROM owner_rules WHERE key=?', (key,)).fetchone()
    return bool(row and row[0] == '0')


def retry_free_allowed(db, reason):
    """stopped_runs: ücretli anahtar yoksa (her çağrı ücretsiz katmanda, çift ücret olamaz) Meczup takılan işi
    kendisi yeniden dener. M26 (sahip, 8 Aralık): bu artık varsayılan; M4'teki "3 kez elle denedin" önerisi
    beklenmez. Sahip kuralı açıkça kapattıysa (eski M4 satırında Geri al) denemez."""
    return not _paid_key() and not rule_off(db, 'yeniden_ucretsiz')


def note_owner_retry(db, reason):
    """Sahip duran işi elle yeniden denedi (S28 dokunuşunun sunucudaki kesin karşılığı)."""
    if uncertain(reason):
        _ready(db)
        db.execute('INSERT INTO owner_action_events VALUES(?,?)', ('yeniden_ucretsiz', studio.stamp()))


# ------------------------------------------------------------------ öneri bulma (0 token)

def _blocked(db, remedy, subject, now):
    """Açık ya da uygulanmış öneri varsa yeni öneri açılmaz; Hayır / Geri al / kapatılan satır 30 gün bekletir
    (sahip uygulananı sonradan Ayarlar'dan kapattıysa o da onun kararıdır)."""
    rows = db.execute('SELECT state,decided FROM owner_actions WHERE remedy=? AND subject=?', (remedy, subject)).fetchall()
    hold = _iso(now - timedelta(days=HOLD_DAYS))
    for r in rows:
        if r['state'] == 'superseded':  # yerini yenisine bıraktı (karar değil); L13: kurulmayan güncelleme de
            continue
        if r['state'] in ('open', 'applied'):
            return True
        if r['decided'] and r['decided'][:19] >= hold[:19]:
            return True
    return False


def _open(db, remedy, count, detail, subject='', title='', done=''):
    spec = REMEDIES[remedy]
    identity = studio.identifier()
    db.execute('INSERT INTO owner_actions(id,remedy,subject,count,state,title,detail,done,created) '
               'VALUES(?,?,?,?,?,?,?,?,?)',
               (identity, remedy, subject, count, 'open', title or spec['title'], detail, done or spec['done'],
                studio.stamp()))
    return identity


# ------------------------------------------------------------------ M5: modelsiz araştırma çöpü

def _junk_research(db):
    """M5: model bağlı değilken haber başlığından yazılmış araştırma beceri önerileri (bekleyen) ve aynı kalıptaki
    ajan dersleri + hafıza notları. Yeni kod bunları üretmez; cihazda birikmiş olanlar tek satırla kapanır."""
    import character_engine
    cands, lessons = [], []
    if _has(db, 'skill_growth_candidates'):
        cands = [r['id'] for r in db.execute(
            "SELECT id, proposed_instructions FROM skill_growth_candidates WHERE state='pending' "
            "AND skill_id LIKE 'ozel-arastirma-%'") if character_engine.junk_research_note(r['proposed_instructions'])]
    if _has(db, 'work_lessons'):
        lessons = [r['id'] for r in db.execute(
            "SELECT id, note FROM work_lessons WHERE kind='research_insight'")
            if character_engine.junk_research_note(r['note'])]
    return cands, lessons


def _sweep_junk(db, now):
    if _blocked(db, 'bos_beceri', '', now):
        return None
    cands, lessons = _junk_research(db)
    if not cands:
        return None
    notes = f' Ajan hafızasındaki aynı kalıptan {len(lessons)} not da kalkar.' if lessons else ''
    return _open(db, 'bos_beceri', len(cands),
                 f'Model bağlı değilken haber başlıklarından yazılmışlar; içlerinde öğrenilmiş bir yöntem yok.{notes} '
                 'Geri alınabilir.',
                 title=f'Haber başlığından yazılmış {len(cands)} beceri önerisi reddedilsin mi?',
                 done=f'{len(cands)} boş beceri önerisi reddedildi' + (f', {len(lessons)} boş ajan notu kaldırıldı.'
                                                                     if lessons else '.'))


def _apply_junk(db, row):
    import json
    cands, lessons = _junk_research(db)
    now = studio.stamp()
    saved = {'candidates': cands, 'lessons': [], 'memory': []}
    for cid in cands:
        db.execute("UPDATE skill_growth_candidates SET state='rejected', decided=? WHERE id=? AND state='pending'",
                   (now, cid))
    has_memory = _has(db, 'memory')
    for lid in lessons:
        lesson = db.execute('SELECT * FROM work_lessons WHERE id=?', (lid,)).fetchone()
        if not lesson:
            continue
        saved['lessons'].append(list(lesson))
        if has_memory:
            for m in db.execute('SELECT * FROM memory WHERE source=?', ('lesson:' + lid,)).fetchall():
                saved['memory'].append(list(m))
            db.execute('DELETE FROM memory WHERE source=?', ('lesson:' + lid,))
        db.execute('DELETE FROM work_lessons WHERE id=?', (lid,))
    db.execute('UPDATE owner_actions SET previous=? WHERE id=?', (json.dumps(saved, ensure_ascii=False), row['id']))


def _undo_junk(db, row):
    import json
    try:
        saved = json.loads(row['previous'] or '{}')
    except ValueError:
        saved = {}
    for cid in saved.get('candidates', []):
        db.execute("UPDATE skill_growth_candidates SET state='pending', decided='' WHERE id=? AND state='rejected'",
                   (cid,))
    for values in saved.get('lessons', []):
        db.execute('INSERT OR IGNORE INTO work_lessons VALUES(' + ','.join('?' * len(values)) + ')', values)
    if _has(db, 'memory'):
        for values in saved.get('memory', []):
            db.execute('INSERT OR IGNORE INTO memory VALUES(' + ','.join('?' * len(values)) + ')', values)


# ------------------------------------------------------------------ M11: boş duran eser ("Senfoni") önerisi ve geri alınabilir silme

def _count(db, table, where, params):
    if not _has(db, table):
        return 0
    return db.execute(f'SELECT COUNT(*) FROM {table} WHERE {where}', params).fetchone()[0]


def work_is_empty(db, work_id, *, allow_urls=False):
    """M11: dosya, metin sürümü, teslim, yayın, çalışan iş, alt eser veya bağlı hesap kaydı yoksa boş."""
    asset_where = 'work=? AND url IS NULL' if allow_urls else 'work=?'
    if _count(db, 'assets', asset_where, (work_id,)):
        return False
    for table, where in (
        ('document_versions', 'work=?'),
        ('episode_releases', 'work=?'),
        ('personal_runs', "work=? AND state IN ('running','awaiting_approval','awaiting_review','completed')" if allow_urls else 'work=?'),
        ('project_profiles', 'parent=?'),
        ('campaigns', 'work=?'),
        ('work_payments', 'work=?'),
        ('paper_trades', 'work=?'),
        ('youtube_measurements', 'work=?'),
        ('youtube_tracking', 'work=?'),
    ):
        if _count(db, table, where, (work_id,)):
            return False
    if _has(db, 'company_deliveries') and _has(db, 'company_jobs'):
        n = db.execute('SELECT COUNT(*) FROM company_deliveries WHERE job IN (SELECT id FROM company_jobs WHERE work=?)',
                       (work_id,)).fetchone()[0]
        if n:
            return False
    return True


def _work_created_before(created, cutoff_dt):
    try:
        dt = datetime.fromisoformat(str(created or '').replace('Z', '+00:00'))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt <= cutoff_dt
    except ValueError:
        return str(created or '')[:19] <= _iso(cutoff_dt)[:19]


_EMPTY_WORK_ROWS = ('project_profiles', 'project_profile_versions', 'work_series_items', 'company_jobs',
                    'work_lessons', 'skill_growth_candidates', 'inspiration_sources', 'assets')
_EMPTY_WORK_UNLINK = ('trend_project_pitches', 'opportunities')


def delete_work_reversible(db, work_id):
    row = db.execute('SELECT * FROM works WHERE id=?', (work_id,)).fetchone()
    if not row:
        return None
    saved = {'work_id': work_id, 'title': row['title'], 'work': list(row), 'rows': {}, 'unlink': {}}
    for table in _EMPTY_WORK_UNLINK:
        if _has(db, table):
            ids = [r[0] for r in db.execute(f'SELECT id FROM {table} WHERE work=?', (work_id,)).fetchall()]
            if ids:
                saved['unlink'][table] = ids
                db.execute(f"UPDATE {table} SET work='' WHERE work=?", (work_id,))
    for table in _EMPTY_WORK_ROWS:
        if _has(db, table):
            rows = db.execute(f'SELECT * FROM {table} WHERE work=?', (work_id,)).fetchall()
            if rows:
                saved['rows'][table] = [list(r) for r in rows]
                db.execute(f'DELETE FROM {table} WHERE work=?', (work_id,))
    db.execute('DELETE FROM works WHERE id=?', (work_id,))
    return saved


def restore_deleted_work(db, saved):
    if not saved or not saved.get('work'):
        return ''
    work_vals = saved['work']
    db.execute('INSERT OR IGNORE INTO works VALUES(' + ','.join('?' * len(work_vals)) + ')', work_vals)
    for table, rows in (saved.get('rows') or {}).items():
        if _has(db, table):
            for vals in rows:
                db.execute(f'INSERT OR IGNORE INTO {table} VALUES(' + ','.join('?' * len(vals)) + ')', vals)
    work_id = saved.get('work_id') or work_vals[0]
    for table, ids in (saved.get('unlink') or {}).items():
        if _has(db, table):
            for rid in ids:
                db.execute(f'UPDATE {table} SET work=? WHERE id=?', (work_id, rid))
    return saved.get('title') or ''


def delete_by_owner(db, work_id):
    """M11: sahip Eserler ekranından boş eseri siler; Bugün'den tek dokunuşla geri alınabilir."""
    _ready(db)
    row = studio.work_row(db, work_id)
    if not work_is_empty(db, work_id, allow_urls=True):
        raise ValueError('Dosyası, çalışan işi ya da yayın kaydı olan eser doğrudan silinmez; önce dosyaları/yayını kontrol et.')
    saved = delete_work_reversible(db, work_id)
    now = studio.stamp()
    db.execute("UPDATE owner_actions SET state='seen',decided=? WHERE remedy='bos_eser' AND subject=? AND state='open'",
               (now, work_id))
    action_id = studio.identifier()
    done_text = REMEDIES['bos_eser']['done'].format(label=row['title'])
    db.execute('INSERT INTO owner_actions(id,remedy,subject,count,state,title,detail,done,previous,created,decided) '
               'VALUES(?,?,?,?,?,?,?,?,?,?,?)',
               (action_id, 'bos_eser', work_id, 1, 'applied', row['title'], '', done_text,
                json.dumps(saved, ensure_ascii=False), now, now))
    return {'ok': True, 'id': 'oto:' + action_id, 'done': done_text}


def _sweep_empty_works(db, now):
    if not _has(db, 'works'):
        return []
    cutoff = now - timedelta(days=EMPTY_WORK_DAYS)
    opened = []
    for w in db.execute('SELECT * FROM works ORDER BY created, id').fetchall():
        title_cf = str(w['title'] or '').strip().casefold()
        if title_cf in PROTECTED_TITLES:
            continue
        if not _work_created_before(w['created'], cutoff):
            continue
        if _blocked(db, 'bos_eser', w['id'], now):
            continue
        if not work_is_empty(db, w['id']):
            continue
        opened.append(_open(
            db, 'bos_eser', 1,
            'İçinde dosya, metin sürümü, teslim ya da yayın kaydı yok; silersen Eserler listesinden kalkar. Tek dokunuşla geri alınabilir.',
            subject=w['id'],
            title=f'Boş duran “{w["title"]}” eseri silinsin mi?',
            done=f'“{w["title"]}” eseri kaldırıldı.',
        ))
    return opened


def _apply_empty_work(db, row):
    import json
    saved = delete_work_reversible(db, row['subject'])
    if saved is not None:
        db.execute('UPDATE owner_actions SET previous=? WHERE id=?', (json.dumps(saved, ensure_ascii=False), row['id']))


def _undo_empty_work(db, row):
    import json
    try:
        saved = json.loads(row['previous'] or '{}')
    except ValueError:
        saved = {}
    return restore_deleted_work(db, saved) or row['title']


def _touches(db, card, category, since):
    if not _has(db, 'owner_touches'):
        return 0
    return db.execute("SELECT COUNT(*) FROM owner_touches WHERE card=? AND category=? AND protected=0 AND at>=?",
                      (card, category, since)).fetchone()[0]


def sweep(db, now=None):
    """Arka plan turu: kod gerektirmeyen önerileri bulur, Bugün'e tek satır olarak açar. Döner: açılanlar."""
    import autonomy_policy
    _ready(db)
    now = now or datetime.now(timezone.utc)
    out = []
    week = _iso(now - timedelta(days=TOUCH_DAYS))
    # Onayı kaldır: rutin yorum otomatiği kapalı ve rutin yanıtları sahip onaylıyor.
    if _has(db, 'live_comments') and not autonomy_policy.get_policy(db)['auto_reply_routine_comments'] \
            and not _blocked(db, 'yorum_rutin', '', now):
        n = db.execute("SELECT COUNT(*) FROM live_comments WHERE approved_by='Sen' AND owner_reason LIKE ? "
                       'AND updated>=?', (COMMENT_OFF_REASON + '%', week)).fetchone()[0]
        if n >= TOUCH_THRESHOLD:
            out.append(_open(db, 'yorum_rutin', n, f'Son 7 günde {n} rutin yanıtı sen onayladın; otomatik yanıt kapalı. '
                                                   'Soru, hassas ve her zaman onay gerekenler yine sana gelir.'))
    # Bir adımı Meczup yapsın: ücretli anahtar yokken zaman aşımıyla duran işi sahip elle yeniden deniyor.
    # M26: ücretsiz katmanda yeniden deneme varsayılan; öneri yalnız sahip kuralı kapatmışsa ve yine elle deniyorsa.
    if rule_off(db, 'yeniden_ucretsiz') and not _paid_key() and not _blocked(db, 'yeniden_ucretsiz', '', now):
        n = db.execute("SELECT COUNT(*) FROM owner_action_events WHERE remedy='yeniden_ucretsiz' AND at>=?",
                       (_iso(now - timedelta(days=RETRY_DAYS)),)).fetchone()[0]
        if n >= RETRY_THRESHOLD:
            out.append(_open(db, 'yeniden_ucretsiz', n, f'Son 14 günde {n} kez zaman aşımıyla duran işi sen yeniden '
                                                        'denedin. Ücretli anahtar yok, çift ücret olmaz; en çok 5 kez, '
                                                        'artan arayla.'))
    # Onayı kaldır (bu cihaz): bağlam önizlemesinde hep "gönder".
    if not _blocked(db, 'baglam_onizle', '', now):
        n = _touches(db, 'baglam-onizleme', 'onay', week)
        if n >= TOUCH_THRESHOLD:
            out.append(_open(db, 'baglam_onizle', n, f'Son 7 günde {n} kez önizlemeyi görüp “gönder” dedin. '
                                                     'Ücretli çağrıda onay yine sorulur.'))
    # M5: modelsiz yazılmış araştırma beceri önerileri tek satırla kapanır.
    junk = _sweep_junk(db, now)
    if junk:
        out.append(junk)
    # M11: en az 3 gündür boş duran korumalı olmayan eserler ("Senfoni") tek satırla silme önerisi alır.
    out.extend(_sweep_empty_works(db, now))
    # Yol haritası 28: ayda bir Sonraki tur paketi (yeni ve saklanan öneriler) Bugün'e tek satır.
    import scope_brake
    package = scope_brake.monthly_package(db, now)
    if package:
        db.execute("UPDATE owner_actions SET state='superseded' WHERE remedy='oneri_paketi' AND state='open'")
        spec = REMEDIES['oneri_paketi']
        out.append(_open(db, 'oneri_paketi', package['count'],
                         'Odaların ve Meczup’un Atölye’ye dair önerileri Sonraki tur kutusunda toplandı. Seçtiğin '
                         'öneri GitHub’a iş olarak gider; gerisi kutuda kalır, hiçbiri kendiliğinden iş başlatmaz.',
                         subject=package['id'], title=spec['title'].format(label=f"{package['count']} öneri")))
    # Yol haritası 21: 14 günün en az 7'sinde görünüp hiç açılmayan bilgi kartı türü.
    import kart_gorunum
    for kind, days in kart_gorunum.passed(db, now):
        if rule_on(db, kart_gorunum.RULE + kind) or _blocked(db, 'kart_gizle', kind, now):
            continue
        label = kart_gorunum.KINDS[kind]
        spec = REMEDIES['kart_gizle']
        out.append(_open(db, 'kart_gizle', days,
                         f'Son 14 günün {days} gününde Bugün’de gördün, hiç açmadın. Kartlar kendi ekranında durur; '
                         'onay bekleyen ve işlem gereken kartlar hiçbir zaman gizlenmez.',
                         subject=kind, title=spec['title'].format(label=label), done=spec['done'].format(label=label)))
    return out


def covers(card):
    """S28 haftalık yolu: bu kart bir mekanizmanın kapsamındaysa Sonraki tur'a yazılmaz."""
    return card in COVERED_CARDS


# ------------------------------------------------------------------ Bugün ve telefon

def pending(db, device='tablet'):
    """Kararını bekleyen otomasyon önerileri (güven önerileri dahil). Bildirim ve iki cihaz için tek kaynak."""
    _ready(db)
    out = []
    if _has(db, 'trust_units'):
        for r in db.execute("SELECT unit,label,clean_streak,updated FROM trust_units WHERE state='suggested' "
                            'ORDER BY updated DESC LIMIT 20'):
            out.append({'key': 'guven:' + r['unit'], 'remedy': 'guven', 'from': 'Meczup',
                        'title': r['label'] + ' · güvenmek ister misin?',
                        'detail': f"{r['clean_streak']} taslak düzeltmeden onaylandı; güvenirsen Meczup onaylar, her iş "
                                  'tek dokunuşla geri alınır. Her zaman onay gerekenler yine sana gelir.',
                        'apply_label': REMEDIES['guven']['apply'], 'created': r['updated']})
    for r in db.execute("SELECT * FROM owner_actions WHERE state='open' ORDER BY created DESC LIMIT 20"):
        spec = REMEDIES.get(r['remedy'])
        if not spec or (spec.get('device') and spec['device'] != device):
            continue
        item = {'key': 'oto:' + r['id'], 'remedy': r['remedy'], 'from': 'Meczup', 'title': r['title'],
                'detail': r['detail'], 'apply_label': spec['apply'], 'created': r['created']}
        if spec.get('client_pref'):
            item.update(client_pref=spec['client_pref'], client_value=spec['client_value'])
        if spec.get('client_device'):
            item.update(client_device=spec['client_device'], subject=r['subject'])
        if spec.get('client_open'):
            item['client_open'] = spec['client_open']
        out.append(item)
    return out


UPDATE_DETAIL = ('GitHub’da doğrulamadan geçti. Termux indirir, özgün anahtarınla imzalar ve Android’in kurulum '
                 'ekranını açar; verilerin yerinde kalır.')


UPDATE_ASK = ('Paketin gerçekten bizim depodan çıktığını okuyamadım; kasadaki imza parolasını vermedim. Beklersen altı saatte bir kendim yeniden bakarım. “Termux’ta bakayım” dersen paket orada '
              'bir kez daha denetlenir; doğrulanırsa parolayı sen yazarsın, doğrulanmazsa durur ve sorar.')


def offer_update(db, version, now=None, detail=UPDATE_DETAIL, remedy='guncelleme'):
    """Yol haritası 24: yeni sürüm satırı. Açık ya da 30 gün içinde "Hayır" denmiş aynı sürüm yeniden açılmaz."""
    _ready(db)
    now = now or datetime.now(timezone.utc)
    if _blocked(db, remedy, version, now):
        return None
    spec = REMEDIES[remedy]
    return _open(db, remedy, 1, detail, subject=version, title=spec['title'].format(label=version))


def notices(db, limit=3):
    """Uygulanan öneri özette tek satır: Geri al / Tamam."""
    if not _has(db, 'owner_actions'):
        return []
    out = []
    for r in db.execute("SELECT * FROM owner_actions WHERE state='applied' ORDER BY decided DESC LIMIT ?", (limit,)):
        spec = REMEDIES.get(r['remedy'], {})
        item = {'kind': 'owner_action', 'id': 'oto:' + r['id'], 'text': r['done'], 'undo': spec.get('undo', True)}
        if spec.get('client_pref'):
            item.update(client_pref=spec['client_pref'], client_value=spec['undo_value'])
        out.append(item)
    return out


def owns(db, key):
    key = str(key or '')
    if key.startswith('guven:'):
        return True
    return key.startswith('oto:') and _has(db, 'owner_actions') and bool(
        db.execute('SELECT 1 FROM owner_actions WHERE id=?', (key[4:],)).fetchone())


def _row(db, key):
    row = db.execute('SELECT * FROM owner_actions WHERE id=?', (str(key)[4:],)).fetchone()
    if not row:
        raise ValueError('Bu otomasyon önerisi bulunamadı.')
    return row


def trust_granted(db, unit, label):
    """trust_system.grant öneriden geldiyse: özette "Güven verdin · Geri al" satırı."""
    _ready(db)
    spec = REMEDIES['guven']
    now = studio.stamp()
    db.execute("UPDATE owner_actions SET state='seen',decided=? WHERE remedy='guven' AND subject=? AND state='applied'",
               (now, unit))
    db.execute('INSERT INTO owner_actions(id,remedy,subject,count,state,title,detail,done,created,decided) '
               'VALUES(?,?,?,?,?,?,?,?,?,?)',
               (studio.identifier(), 'guven', unit, 0, 'applied', label, '', spec['done'].format(label=label), now, now))


def skill_activated(db, candidate_id, label):
    """learning_loop.decide_skill_growth onayladı: özette "Yeni kural etkin · Geri al" satırı."""
    _ready(db)
    now = studio.stamp()
    db.execute('INSERT INTO owner_actions(id,remedy,subject,count,state,title,detail,done,created,decided) '
               'VALUES(?,?,?,?,?,?,?,?,?,?)',
               (studio.identifier(), 'beceri', candidate_id, 0, 'applied', label, '',
                REMEDIES['beceri']['done'].format(label=label), now, now))


def skill_withdrawn(db, candidate_id, label, detail):
    """GEL-026-B3: karne kapısı kuralı geri çekti — özette tek satır; "Geri al" kuralı yeniden açar."""
    _ready(db)
    now = studio.stamp()
    db.execute("UPDATE owner_actions SET state='seen',decided=? WHERE remedy='beceri' AND subject=? AND state='applied'",
               (now, candidate_id))
    db.execute('INSERT INTO owner_actions(id,remedy,subject,count,state,title,detail,done,created,decided) '
               'VALUES(?,?,?,?,?,?,?,?,?,?)',
               (studio.identifier(), 'beceri_geri', candidate_id, 0, 'applied', label, detail,
                REMEDIES['beceri_geri']['done'].format(label=label, detail=detail), now, now))


def night_learned(db, night, text, *, undo):
    """GEL-026-B4: gece öğrenmesi oldu — sabah Bugün özetinde tek satır."""
    _ready(db)
    now = studio.stamp()
    remedy = 'gece' if undo else 'gece_bilgi'
    db.execute('INSERT INTO owner_actions(id,remedy,subject,count,state,title,detail,done,created,decided) '
               'VALUES(?,?,?,?,?,?,?,?,?,?)', (studio.identifier(), remedy, night, 0, 'applied', text, '', text, now, now))


def _apply(db, row):
    remedy = row['remedy']
    if remedy == 'yorum_rutin':
        import autonomy_policy
        autonomy_policy.update_policy(db, {'auto_reply_routine_comments': True})
    elif remedy == 'yeniden_ucretsiz':
        _set_rule(db, 'yeniden_ucretsiz', True)
    elif remedy == 'bos_beceri':
        _apply_junk(db, row)
    elif remedy == 'bos_eser':
        _apply_empty_work(db, row)
    elif remedy == 'kart_gizle':
        import kart_gorunum
        _set_rule(db, kart_gorunum.RULE + row['subject'], True)
    # guncelleme: Termux'u tablet uygulaması başlatır (client_device); sunucu kararı kaydeder.
    # baglam_onizle: ayar bu cihazda; istemci uygular (client_pref), sunucu kararı kaydeder.


def _undo(db, row):
    remedy = row['remedy']
    if remedy == 'yorum_rutin':
        import autonomy_policy
        autonomy_policy.update_policy(db, {'auto_reply_routine_comments': False})
    elif remedy == 'yeniden_ucretsiz':
        _set_rule(db, 'yeniden_ucretsiz', False)
    elif remedy == 'bos_beceri':
        _undo_junk(db, row)
    elif remedy == 'bos_eser':
        return _undo_empty_work(db, row)
    elif remedy == 'kart_gizle':
        import kart_gorunum
        _set_rule(db, kart_gorunum.RULE + row['subject'], False)
        return kart_gorunum.KINDS.get(row['subject'], row['subject'])
    elif remedy == 'guven':
        import trust_system
        trust_system.revoke(db, row['subject'], reason='Sahip Bugün’den geri aldı.')
    elif remedy == 'beceri':
        import learning_loop
        learning_loop.withdraw_skill(db, row['subject'], reason='Sahip Bugün’den geri aldı.')
        if learning_loop._gates_ready(db):
            db.execute("UPDATE skill_gates SET state='sahip',decided=? WHERE candidate=?", (studio.stamp(), row['subject']))
    elif remedy == 'gece':
        import gece_ogrenme
        gece_ogrenme.restore(db, row['subject'])
    elif remedy == 'beceri_geri':
        import learning_loop
        learning_loop.restore_skill(db, row['subject'])
    return None


def decide(db, key, action):
    """apply / decline (Kararını bekleyenler) · undo / seen (uygulanan satır)."""
    import trust_system
    _ready(db)
    key = str(key or '')
    if key.startswith('guven:'):
        unit = {'unit': key[6:]}
        if action == 'apply':
            trust_system.grant(db, {**unit, 'scope': 'platform'})
            return {'ok': True, 'applied': True}
        if action == 'decline':
            trust_system.decline(db, unit)
            return {'ok': True}
        raise ValueError('Güven önerisi için karar seç.')
    row = _row(db, key)
    spec = REMEDIES.get(row['remedy'], {})
    now = studio.stamp()
    if action in ('apply', 'decline'):
        if row['state'] != 'open':
            raise ValueError('Bu öneri zaten karara bağlandı.')
        if action == 'apply':
            _apply(db, row)
        db.execute('UPDATE owner_actions SET state=?,decided=? WHERE id=?',
                   ('applied' if action == 'apply' else 'declined', now, row['id']))
        return {'ok': True, 'applied': action == 'apply'}
    if action == 'undo':
        if row['state'] not in ('applied', 'seen'):
            raise ValueError('Bu satır geri alınamaz.')
        restored = _undo(db, row)
        label = restored if isinstance(restored, str) and restored else row['title']
        db.execute("UPDATE owner_actions SET state='undone',decided=? WHERE id=?", (now, row['id']))
        return {'ok': True, 'undone': True, 'text': spec.get('undone', 'Geri alındı.').format(label=label)}
    if action == 'seen':
        db.execute("UPDATE owner_actions SET state='seen' WHERE id=? AND state='applied'", (row['id'],))
        return {'ok': True}
    raise ValueError('Geçerli bir karar seç.')
