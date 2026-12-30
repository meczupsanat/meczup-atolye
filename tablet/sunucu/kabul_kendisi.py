"""S29 (5 Aralık 2026): kabul sihirbazında Atölye kendini sınar, sahip yalnız yargı verir.

Her kabul adımının bir kipi var (`MODES`):
  auto    Atölye kendisi doğrular; geçerse kanıtıyla kendiliğinden "Evet" olur, yalnız sorun varsa sahibe
          gelir, henüz doğrulanamıyorsa (ertesi gece, bir hafta sonra) sessizce izlenir.
          Bağlantılar da böyledir: sahip `baglanti` adımında tek listede görür, bağladıkça kendiliğinden işaretlenir.
  screens Otomatik tarayıcı testlerinin zaten sınadığı ekran mantığı; tek "ekranlar düzgün mü?" bakışına
          (`ekran-bakis`) iner, o adımın cevabı hepsine yazılır.
  event   Gerçek işte yaşanınca Atölye kanıtıyla kendisi işaretler; tek tek "iyi miydi?" diye sorulmaz (C5, ADR-040): sahip
          yargısını zaten işe verdiği cevapla ve `s17-is` adımının notuyla söyler. Yaşanmayan "yaşanmadı" diye kalır.
  istege  İsteğe bağlı deneme (ses, ev dışından telefon, süre karşılaştırması…): sorulmaz, listeden açılırsa cevaplanır; açılmazsa
          raporda "denenmedi" yazar, "Evet" sayılmaz.
  owner   Sahipte kalan üç adım: bağlantılar, küçük ve gerçek bir iş, ekranlara tek bakış.

Denetimler 0 token, yalnız sayı ve durum okur; eser içeriği, anahtar ya da yazılan metin girmez.

M7 (6 Aralık): olaylar ve "gerçek işte olan" denetimler yalnız bu kabul oturumu açıldıktan sonraki kayıtları
sayar (`since`). Eski sürümden kalan deneme verisi (0.83 kayıtları, telefondan yazılan bir deneme mesajı,
eski hata kayıtları) sahipten yargı istemez, Atölye'nin kendi "Evet"ine de kanıt olmaz.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

OK, PROBLEM, WAIT = 'ok', 'problem', 'wait'

AUTO = ('hz-yedek', 'hz-kurulum', 'hz-eserler', 'hz-ayni-ad', 'hz-bekleyen', 's23-bildirim', 's24-bag',
        'k17-kalici', 's4-butce', 'k6-otomatik', 's18-karne', 'su-kredi', 's15-fps', 's15-yavas',
        's11-varsayilan', 's10-rapor', 's10-karne', 's20-kayit', 's21-kutu', 's16-surdur', 's7-ilk',
        's7-ikinci', 'd7-pil', 's7-zip', 's6-serit', 's6-yukle')
# Bağlantılar: `baglanti` adımının listesi (kısa adıyla).
CONNECT = {'s3-anahtar': 'Gemini anahtarı', 's30-baglantilar': 'Google (Gmail, Drive, Takvim)', 'k17-oauth': 'Sosyal hesaplar', 'su-bagla': 'Suno',
           's9-qr': 'Telefon', 's7-hedef': 'Gece yedeği parolası', 's8-esles': 'Bilgisayar (MP4)'}
AUTO += tuple(CONNECT)
SCREENS = ('s24-kaldir', 'km-bildirim', 's27-bildirim', 'k7-acilis', 's12-ust', 's12-rozet', 's12-bugun',
           's12-eserler', 'ms-bos', 'ms-cip', 'ms-cip-dar', 'k9-yasayan', 'k4-katman', 'k5-sade', 'k12-konusmaci',
           's12-dokunma', 's9-klavye', 'k11-dil', 's10-geri', 's9-gorunum', 's9-bildirim', 's10-telefon', 's26-geri', 's1-gerekce')
EVENT = ('ms-emir', 'ms-soru', 'ms-rica', 'ms-araclar', 'ms-derle', 's25-oda', 's25-bekleme', 's25-eszamanli',
         's25-ajan', 's25-denetim', 's25-soru', 's25-pro', 's25-duzelt', 'k1-oda', 's14-orkestra', 's14-devir',
         's5-celiski', 's1-oneri', 's1-geri', 's2-kisi', 's2-yorum', 's2-olumsuz', 's26-kart', 's26-yerles',
         's26-ses', 'su-uret', 'su-vokal', 'su-miks', 'su-elle', 's8-kayit', 's8-kuyruk', 's8-zincir', 's11-uret',
         's10-gundem', 's10-ongoru', 's9-talimat', 's9-onay')
OPTIONAL = ('k10-hesap', 's27-secici', 'ms-kacan', 's19-tablet', 's19-gonder', 's19-telefon', 's25-eser', 's5-hatirla', 'k13-dize', 'k13-ucretli', 's8-sure', 's15-kayit',
            's9-flow', 'k14-disari')
OWNER = ('baglanti', 's17-is', 'ekran-bakis')
SCREEN_STEP = 'ekran-bakis'
WORK_STEP = 's17-is'
CONNECT_STEP = 'baglanti'


def mode_of(step_id):
    if step_id in AUTO:
        return 'auto'
    if step_id in SCREENS:
        return 'screens'
    if step_id in EVENT:
        return 'event'
    return 'owner' if step_id in OWNER else 'istege'  # yeni ve kipi yazılmamış adım sahibe düşmez


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def _one(db, sql, args=()):
    try:
        row = db.execute(sql, args).fetchone()
    except Exception:
        return None
    return row[0] if row else None


def _count(db, table, where='1=1', args=(), since='', col='created'):
    if not _has(db, table):
        return 0
    if since:  # M7: yalnız oturum açıldıktan sonraki kayıtlar (ISO UTC; saniyeye kadar karşılaştırılır)
        where, args = f'({where}) AND substr({col},1,19)>=?', (*args, since[:19])
    return _one(db, f'SELECT COUNT(*) FROM {table} WHERE {where}', args) or 0


def _since(ctx):
    """M7: kabul oturumunun açıldığı an; denetim oturum dışından çağrıldıysa '' (süzgeç yok)."""
    return str((ctx or {}).get('session_started') or '')


def _meta(db, key):
    return _one(db, 'SELECT value FROM acceptance_meta WHERE key=?', (key,)) if _has(db, 'acceptance_meta') else None


# ------------------------------------------------------------------ auto

def _hz_yedek(db, ctx):
    import upgrade_guard
    hist = upgrade_guard.history(db)
    if not hist:
        return OK, 'Temiz kurulum: yükseltilecek eski veri yoktu (elle yedek gerekmedi).'
    h = hist[0]
    if h['ok']:
        return OK, (f"Yükseltmeden önce veritabanı kopyalandı: {h['from_version']} → {h['to_version']} · "
                    f"{max(1, h['copy_bytes'] // 1048576)} MB · {h['copy']}")
    return PROBLEM, f"Yükseltme öncesi kopya alınamadı: {h['note']}"


def _hz_kurulum(db, ctx):
    import acceptance_wizard
    import upgrade_guard
    hist = upgrade_guard.history(db)
    line = acceptance_wizard._ev_build(db, ctx)
    return OK, line + (f" · önceki sürüm {hist[0]['from_version']}" if hist else ' · temiz kurulum')


def _hz_eserler(db, ctx):
    works = _count(db, 'works')
    root = ctx.get('asset_root')
    rows = db.execute('SELECT id FROM assets').fetchall() if _has(db, 'assets') else []
    missing = [r[0] for r in rows if root and not (Path(root) / r[0]).is_file()]
    line = f'{works} eser · {len(rows)} dosya kaydı'
    if missing:
        return PROBLEM, line + f' · {len(missing)} dosya diskte yok'
    return OK, line + (' · hepsi diskte' if root else '')


def _hz_ayni_ad(db, ctx):
    import acceptance_wizard
    line = acceptance_wizard._ev_works(db, ctx)
    return (OK if 'aynı adlı eser yok' in line else PROBLEM), line


def _hz_bekleyen(db, ctx):
    n = _count(db, 'company_jobs', "state='Onay bekliyor'")
    return OK, f'Onay bekleyen {n} teslim açılabiliyor (Bugün’de).' if n else 'Onay bekleyen eski teslim yok.'


def _s23(db, ctx):
    trial = _count(db, 'memory_legacy_reviews', "state='trial'")
    moved = _count(db, 'memory_legacy_reviews', "state='moved'")
    return OK, f'S31: {trial} eski “Karar” notu deneme sayıldı, taşınmadı · yeni notlardan {moved} karar oldu.'


def _s24(db, ctx):
    import acceptance_wizard
    return OK, acceptance_wizard._ev_series(db, ctx)


def _k17(db, ctx):
    keys = ctx.get('keys') or {}
    boots = int(_meta(db, 'boots') or 0)
    if not keys.get('free'):
        return WAIT, 'Birinci anahtar yuvası henüz bağlanmadı.'
    if boots < 2:
        return WAIT, 'Anahtar bağlı; kalıcılık Atölye bir kez yeniden açılınca doğrulanır.'
    return OK, f'Anahtar {boots}. açılışta da bağlı (kasada kalıcı).'


def _s4(db, ctx):
    import autonomy_policy
    b = autonomy_policy.budget_status(db)
    line = f"{b['month']}: {b['spent_usd']:.2f} $ / {b['cap_usd']:.2f} $ · {b['message']}"
    return OK, line


def _k6(db, ctx):
    if not _count(db, 'model_usage', since=_since(ctx)):
        return WAIT, 'Henüz model çağrısı yok.'
    import acceptance_wizard
    return OK, acceptance_wizard._ev_model_usage(db, ctx)


def _s18(db, ctx):
    since = _since(ctx)
    n = _count(db, 'outcome_ledger', 'historical=0', since=since)
    if not n:
        return WAIT, 'Karneye düşen karar henüz yok (ilk gerçek işle başlar).'
    rooms = _one(db, "SELECT COUNT(DISTINCT room) FROM outcome_ledger WHERE historical=0 AND room!='' "
                     'AND substr(created,1,19)>=?', (since[:19],)) or 0
    return OK, f'Oda karnesinde {n} kayıt · {rooms} oda.'


def _su_kredi(db, ctx):
    import acceptance_wizard
    line = acceptance_wizard._ev_suno_tools(db, ctx)
    return (WAIT if line.startswith('Suno bağlantısı kurulmadı') else OK), line


def _fps(db, ctx=None):
    raw = _meta(db, 'fps3d')
    try:
        m = json.loads(raw) if raw else None
    except ValueError:
        return None
    since = _since(ctx)
    if m and since and str(m.get('at') or '')[:19] < since[:19]:
        return None  # M7: eski sürümde ölçülmüş
    return m


def _s15_fps(db, ctx):
    m = _fps(db, ctx)
    if not m:
        return WAIT, '3B sahne bu cihazda henüz oynatılmadı.'
    return OK, f"3B ölçüm: ort. {m['fps']:.1f} kare/sn ({m.get('device', 'cihaz')}) · " + \
        ('akıcı' if m['fps'] >= 20 else '20’nin altında: 3B sahneler bu cihazda 2.5D çiziliyor')


def _s15_yavas(db, ctx):
    m = _fps(db, ctx)
    if not m:
        return WAIT, '3B ölçümü bekleniyor.'
    if m['fps'] >= 20:
        return OK, '3B akıcı; yavaş cihaz yoluna gerek kalmadı.'
    return PROBLEM, f"3B yavaş ({m['fps']:.1f} kare/sn): 2.5D görünüme ve “3B’yi yine dene”ye bak."


def _s11(db, ctx):
    import dubbing_studio
    rows = db.execute('SELECT id,title FROM works').fetchall() if _has(db, 'works') else []
    if not rows:
        return WAIT, 'Eser yok.'
    lines = []
    for r in rows[:12]:
        try:
            s = dubbing_studio.setting(db, r['id'])
        except Exception:
            continue
        lines.append(f"{r['title']}: {'açık' if s['enabled'] else 'kapalı'} ({s['origin']})")
    return OK, 'Dublaj: ' + ' · '.join(lines)


def _s10_rapor(db, ctx):
    import acceptance_wizard
    if not _count(db, 'finance_reports', since=_since(ctx)):
        return WAIT, 'İlk piyasa özeti bekleniyor (yerel 08:00 sonrası).'
    return OK, acceptance_wizard._ev_finance(db, ctx)


def _s10_karne(db, ctx):
    since = _since(ctx)
    n = _count(db, 'finance_forecasts', "outcome IN ('hit','miss')", since=since, col='settled')
    if not n:
        return WAIT, 'Sonuçlanan öngörü henüz yok (vadesi gelince).'
    hits = _count(db, 'finance_forecasts', "outcome='hit'", since=since, col='settled')
    return OK, f'Sonuçlanan {n} öngörü · {hits} isabet.'


def _s20(db, ctx):
    since = _since(ctx)  # M7: eski sürümün hata kayıtları bu sürümün kabulüne sorun diye gelmez
    new = _count(db, 'app_errors', "state='new'", since=since, col='last_seen')
    total = _count(db, 'app_errors', since=since, col='last_seen')
    return (PROBLEM if new else OK), f'Hata kaydında {total} kayıt · {new} yeni'


def _s21(db, ctx):
    n = _count(db, 'next_round_ideas')
    return OK, f'Sonraki tur kutusunda {n} öneri; hiçbiri iş açmadı.'


def _s16(db, ctx):
    last_boot = _meta(db, 'last_boot') or ''
    started = ctx.get('session_started') or ''
    if started and last_boot > started:
        return OK, 'Atölye kabul sırasında yeniden açıldı; sihirbaz kaldığı adımdan sürdü.'
    return WAIT, 'Atölye bir kez kapatılıp açılınca doğrulanır.'


def _runs(db, ctx=None):
    if not _has(db, 'nightly_backup_runs'):
        return []
    since = _since(ctx)[:19]  # M7: "ilk gece" bu sürümün ilk gecesi
    return [dict(r) for r in db.execute('SELECT * FROM nightly_backup_runs WHERE substr(at,1,19)>=? ORDER BY at',
                                        (since,))]


def _s7_ilk(db, ctx):
    import acceptance_wizard
    runs = _runs(db, ctx)
    row = db.execute('SELECT target,last_error FROM nightly_backup WHERE id=1').fetchone() \
        if _has(db, 'nightly_backup') else None
    if not runs:
        if row and row['last_error']:
            import nightly_backup
            if not ctx.get('backup_password') or nightly_backup.needs_owner(row['last_error']):  # Meczup ayrıca soruyor; kabulde ikinci kez sorulmaz
                return WAIT, 'Gece yedeği bekliyor: ' + row['last_error']
            return PROBLEM, acceptance_wizard._ev_backup(db, ctx)
        return WAIT, 'İlk gece yedeği bekleniyor (Wi-Fi + şarj, yerel 01–06).'
    first = runs[0]
    return OK, (f"İlk gece {first['at'][:16].replace('T', ' ')} UTC · hedef {first['target']} · "
                f"{first['uploaded']} blok, {first['uploaded_bytes'] // 1048576} MB · {first['seconds']} sn"
                + (f" · şifreleme {first['encrypt_mb_per_s']} MB/sn" if first['encrypt_mb_per_s'] else ''))


def _s7_ikinci(db, ctx):
    runs = _runs(db, ctx)
    if len(runs) < 2:
        return WAIT, 'İkinci gece bekleniyor.'
    first, second = runs[0], runs[1]
    small = second['uploaded_bytes'] <= max(first['uploaded_bytes'] // 2, 5 * 1048576)
    line = f"İkinci gece {second['uploaded_bytes'] // 1024} KB yükledi (ilk gece {first['uploaded_bytes'] // 1024} KB)."
    return (OK if small else PROBLEM), line


def _d7(db, ctx):
    import device_power
    p = device_power.status()
    if p['exempt'] is False:
        return PROBLEM, p['line'] + ('\n' + p['huawei_step'] if p['huawei_step'] else '')
    return OK, p['line'] + ('\n' + p['huawei_step'] if p['huawei_step'] else '')


def _s7_zip(db, ctx):
    if not _has(db, 'nightly_backup_restore_test'):
        return WAIT, 'Geri açma denemesi bekleniyor.'
    row = db.execute('SELECT * FROM nightly_backup_restore_test WHERE id=1').fetchone()
    if not row or not row['at']:
        return WAIT, 'İlk gece yedeğinden sonra Atölye boş bir hedefe geri açmayı kendisi dener.'
    return (OK if row['ok'] else PROBLEM), row['line']


def _s6_serit(db, ctx):
    """L14 (Ö7): listenin kapsamları Atölye'nin kendi verisinden okunur; sahibe "gördün mü?" diye sorulmaz."""
    import memory_seed
    st = memory_seed.state(db)
    if st['state'] == 'unavailable':
        return PROBLEM, 'Başlangıç hafızası okunamadı (hafıza tabloları yok).'
    seed = memory_seed.items()
    scopes = {}
    for item in seed:
        scopes[item['scope_label']] = scopes.get(item['scope_label'], 0) + 1
    line = f"{len(seed)} karar kapsamıyla listeleniyor (" + ' · '.join(f'{k} {v}' for k, v in scopes.items()) + ')'
    return OK, line + ('; onay sorulmadan yüklendi.' if st['state'] == 'loaded' else '; sahip daha önce istememişti, yüklenmedi.')


def _s6_yukle(db, ctx):
    """B6: kararlar kendiliğinden yüklendi mi, etkin ve geri alınabilir mi: Atölye'nin kendi kaydı."""
    import memory_seed
    st = memory_seed.state(db)
    if st['state'] == 'pending':
        return PROBLEM, 'Başlangıç kararları yüklenmemiş.'
    if st['state'] == 'unavailable':
        return PROBLEM, 'Başlangıç hafızası okunamadı (hafıza tabloları yok).'
    active = _one(db, "SELECT COUNT(*) FROM memory_decisions WHERE seed_no IS NOT NULL AND state='active'") or 0
    if st['state'] == 'loaded' and not active and st['loaded']:
        return PROBLEM, 'Yüklenen başlangıç kararları Hafıza’da etkin görünmüyor.'
    head = (f"{active} başlangıç kararı Hafıza’da etkin, her biri tek dokunuşla geri alınabilir"
            if st['state'] == 'loaded' else 'Başlangıç hafızasını daha önce istememiştin, hiçbir karar yüklenmedi')
    return OK, head + '; onay sorulmadı.'


def _anahtar(db, ctx):
    keys = ctx.get('keys') or {}
    if not keys.get('free') and not keys.get('paid'):
        return WAIT, 'bağlı değil'
    return OK, 'ücretsiz ' + ('bağlı' if keys.get('free') else 'yok') + ' · ücretli ' + ('bağlı' if keys.get('paid') else 'yok')


def _google(db, ctx):
    import dis_servisler
    st = dis_servisler.status(db)
    if not st['google']:
        return WAIT, 'bağlı değil'
    waiting = [s['label'] for s in st['services'] if s['state'] == 'izin' and s['key'] in ('gmail', 'drive', 'calendar')]
    return (WAIT, 'izin bekliyor: ' + ', '.join(waiting)) if waiting else (OK, 'bağlı')


def _sosyal(db, ctx):
    names = [r[0] for r in db.execute('SELECT DISTINCT platform FROM social_accounts WHERE connected=1 ORDER BY platform')] \
        if _has(db, 'social_accounts') else []
    return (OK, ', '.join(names)) if names else (WAIT, 'bağlı değil')


def _suno(db, ctx):
    import suno_music
    srv = suno_music.server(db)
    return (OK, 'bağlı') if srv and srv['connected'] else (WAIT, 'bağlı değil')


def _telefon(db, ctx):
    import telefon_kapisi
    paired = _count(db, 'phone_session') and telefon_kapisi.telefon_esli(db)
    return (OK, 'eşli') if paired else (WAIT, 'eşli değil')


def _yedek_parolasi(db, ctx):
    return (OK, 'belirlendi') if ctx.get('backup_password') else (WAIT, 'belirlenmedi')


def _bilgisayar(db, ctx):
    n = _count(db, 'mp4_stations', 'revoked=0')
    return (OK, f'{n} bilgisayar eşli') if n else (WAIT, 'eşli değil')


def baglantilar(db, ctx=None):
    """`baglanti` adımının listesi: [{'id','ad','ok','line'}]."""
    out = []
    for sid, name in CONNECT.items():
        state, line = check(db, sid, ctx)
        out.append({'id': sid, 'ad': name, 'ok': state == OK, 'line': line})
    return out


def biten_is(db, since=''):
    """Kabul açıldıktan sonra sahibin baştan sona bitirdiği son iş (onayladığı ya da paylaştığı): adı, yoksa ''."""
    if not _has(db, 'hierarchy_chains'):
        return ''
    return _one(db, "SELECT w.title FROM hierarchy_chains c JOIN works w ON w.id=c.work WHERE c.state='approved' AND substr(c.created,1,19)>=? "
                    'ORDER BY c.updated DESC LIMIT 1', (since[:19],)) or ''


CHECKS = {
    's3-anahtar': _anahtar, 's30-baglantilar': _google, 'k17-oauth': _sosyal, 'su-bagla': _suno, 's9-qr': _telefon, 's7-hedef': _yedek_parolasi,
    's8-esles': _bilgisayar,
    'hz-yedek': _hz_yedek, 'hz-kurulum': _hz_kurulum, 'hz-eserler': _hz_eserler, 'hz-ayni-ad': _hz_ayni_ad,
    'hz-bekleyen': _hz_bekleyen, 's23-bildirim': _s23, 's24-bag': _s24, 'k17-kalici': _k17, 's4-butce': _s4,
    'k6-otomatik': _k6, 's18-karne': _s18, 'su-kredi': _su_kredi, 's15-fps': _s15_fps, 's15-yavas': _s15_yavas,
    's11-varsayilan': _s11, 's10-rapor': _s10_rapor, 's10-karne': _s10_karne, 's20-kayit': _s20, 's21-kutu': _s21,
    's16-surdur': _s16, 's7-ilk': _s7_ilk, 's7-ikinci': _s7_ikinci, 'd7-pil': _d7, 's7-zip': _s7_zip,
    's6-serit': _s6_serit, 's6-yukle': _s6_yukle,
}
assert set(CHECKS) == set(AUTO)


def check(db, step_id, ctx=None):
    try:
        return CHECKS[step_id](db, ctx or {})
    except Exception as exc:  # denetim hiçbir zaman sihirbazı düşürmez
        return PROBLEM, f'Atölye bunu denetleyemedi ({type(exc).__name__}); bakman gerekiyor.'


# ------------------------------------------------------------------ events (gerçek işte yaşanınca)

def _hev(kind, label):
    def detect(db, since=''):
        n = _count(db, 'hierarchy_events', 'kind=?', (kind,), since)
        return f'{label} ({n} kez).' if n else None
    return detect


def _launch(intent, label, state=None):
    def detect(db, since=''):
        where, args = 'intent=?', [intent]
        if state:
            where += ' AND state=?'
            args.append(state)
        n = _count(db, 'meczup_chat_launches', where, tuple(args), since)
        return f'{label} ({n} kez).' if n else None
    return detect


def _rows(table, where, label, args=(), col='created'):
    def detect(db, since=''):
        n = _count(db, table, where, args, since, col)
        return f'{label} ({n}).' if n else None
    return detect


def _parallel(db, since=''):
    if not _has(db, 'hierarchy_events'):
        return None
    # L8 (Ö6): yalnız odaya giden devirler sayılır ve farklı oda olmalı. Eskiden "Sen → Meczup" devri de sayılıyordu;
    # tek odalık zincir "birden çok oda" diye bildiriliyordu.
    n = _one(db, "SELECT COUNT(*) FROM (SELECT run FROM hierarchy_events WHERE kind IN ('dispatch','inter_dispatch') "
                 "AND layer IN ('meczup_to_room','owner_to_room') AND recipient!='Meczup' "
                 'AND substr(created,1,19)>=? GROUP BY run HAVING COUNT(DISTINCT recipient)>=2)', (since[:19],))
    return f'Bir zincirde birden çok oda çalıştı ({n} zincir).' if n else None


def _touch(device, category, label):
    def detect(db, since=''):
        n = _count(db, 'owner_touches', 'device=? AND category=?', (device, category), since, 'at')
        return f'{label} ({n} dokunuş).' if n else None
    return detect


EVENTS = {
    'ms-emir': _launch('instruction', 'Meczup açık talimatla zincir başlattı', 'launched'),
    'ms-soru': _rows('meczup_free_turns', '1=1', 'Serbest sohbet iş açmadan yanıtlandı'),
    'ms-rica': _launch('ask', 'Rica/öneri için “İş olarak başlatayım mı?” soruldu'),
    'ms-araclar': _launch('convert', 'Mesaj talimata çevrildi'),
    'ms-derle': _launch('convert', 'Seçili mesajlardan talimat derlendi'),
    's25-oda': _hev('room_selection', 'Meczup odaları seçti'),
    's25-bekleme': _hev('room_selection', '“Kim kimi bekler” bilgisi üretildi'),
    's25-eszamanli': _parallel,
    's25-ajan': _hev('agent_selection', 'Oda ajan seçti'),
    's25-denetim': _hev('room_review', 'Oda kendi denetimini yaptı'),
    's25-soru': lambda db, since='': (_hev('room_question', 'Odalar arası soru soruldu')(db, since)
                                      or _hev('room_question_skipped', 'Odalar arası soru sınırla atlandı')(db, since)),
    's25-pro': _rows('meczup_package_reads', "state!=''", 'Meczup son paketi okudu', col='updated'),
    's25-duzelt': _hev('revision_scope', 'Düzeltme yalnız bağlı aşamalarda koştu'),
    'k1-oda': _hev('k1_escalation', 'Oda işi Meczup’a devredildi'),
    's14-orkestra': _hev('orchestra_plan', 'Orkestra planı bağlandı'),
    's14-devir': _rows('orchestra_lifecycle', '1=1', 'Otomatik DEVİR/orkestra kaydı yazıldı'),
    's5-celiski': _rows('memory_checks', "conflicts NOT IN ('','[]')", 'Bir iş onaylı kararla çelişti, uyarı çıktı'),
    's1-oneri': _rows('trust_units', "state IN ('suggested','trusted') AND origin!='Kullanıcı kararı (3 Aralık)'",
                      'Güven önerisi geldi', col='updated'),
    's1-geri': _rows('outcome_ledger', "outcome='undone'", 'Güvenle giden bir iş geri alındı'),
    's2-kisi': _rows('character_posts', "owner_reason LIKE '%Gerçek kişi%'", 'Gerçek kişi adı geçen taslak onaya düştü'),
    's2-yorum': _rows('live_comments', "owner_reason!=''", 'Yorumlar gerekçesiyle ayrıldı'),
    's2-olumsuz': _rows('outcome_ledger', "outcome='negative'", 'Olumsuz tepki güveni geri çekti'),
    's26-kart': _rows('flow_requests', '1=1', '“Flow’da üret” kartı açıldı'),
    's26-yerles': _rows('flow_requests', "state NOT IN ('bekliyor','uyumsuz','iptal')", 'Flow klibi sahnesine yerleşti',
                        col='updated'),
    's26-ses': _rows('flow_sound', '1=1', 'Flow klibinin sesi incelendi'),
    'su-uret': _rows('suno_jobs', "state IN ('secim','tamam')", 'Suno şarkı üretti'),
    'su-vokal': _rows('suno_jobs', "note LIKE '%vokal%' OR reason LIKE '%vokal%'", 'Vokal kuralı işledi'),
    'su-miks': _rows('music_ops', '1=1', 'Müzik odası miks işi yaptı'),
    'su-elle': _rows('suno_jobs', "state='elle' OR note LIKE '%elle%'", '“Suno’da elle” görevi açıldı'),
    's8-kayit': _rows('assets', "name LIKE '%.mp4' OR name LIKE '%.webm'", 'Tablette video kaydı esere girdi'),
    's8-kuyruk': _rows('mp4_station_jobs', "state='done'", 'Bilgisayar istasyonu kuyruktaki işi bitirdi', col='updated'),
    's8-zincir': _rows('mp4_station_jobs', "state='done' AND kind!='music'", 'Zincirdeki video adımı istasyonda yapıldı',
                       col='updated'),
    's11-uret': _rows('episode_dubs', '1=1', 'Dublaj üretildi'),
    's10-gundem': _rows('finance_reports', '1=1', 'Piyasa özeti yazıldı'),
    's10-ongoru': _rows('finance_forecasts', '1=1', 'Öngörü kayda geçti'),
    's9-talimat': _touch('phone', 'talimat', 'Telefondan talimat verildi'),
    's9-onay': _touch('phone', 'onay', 'Telefondan kart onaylandı'),
}
assert set(EVENTS) == set(EVENT)


def happened(db, step_id, since=''):
    """Olay yaşandıysa tek satır, yoksa None. M7: ``since`` verilirse yalnız o andan sonraki kayıtlar."""
    try:
        return EVENTS[step_id](db, since)
    except Exception:
        return None


def record_fps(db, data):
    """3B kare hızı ölçümü (istemcide ölçülür) kanıt olarak saklanır."""
    try:
        fps = float(data.get('fps'))
    except (TypeError, ValueError):
        raise ValueError('Kare hızı sayı olmalı.') from None
    if not 0 < fps < 500:
        raise ValueError('Kare hızı geçersiz.')
    value = json.dumps({'fps': round(fps, 1), 'device': str(data.get('device_kind') or 'tablet')[:20],
                        'at': datetime.now(timezone.utc).isoformat(timespec='seconds')})
    db.execute('INSERT OR REPLACE INTO acceptance_meta VALUES(?,?)', ('fps3d', value))
    return {'fps': round(fps, 1)}


def note_boot(db):
    """Her açılışta: kaç kez açıldı ve en son ne zaman (k17 kalıcılık, s16 sürme kanıtı)."""
    boots = int(_meta(db, 'boots') or 0) + 1
    db.execute('INSERT OR REPLACE INTO acceptance_meta VALUES(?,?)', ('boots', str(boots)))
    db.execute('INSERT OR REPLACE INTO acceptance_meta VALUES(?,?)',
               ('last_boot', datetime.now(timezone.utc).isoformat(timespec='microseconds')))
