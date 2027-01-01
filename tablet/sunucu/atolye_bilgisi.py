"""Tur 5b (sahip, 30 Aralık 2026: "Meczup Atölye'nin yöneticisi; ondan habersiz kuş uçmamalı") · Meczup'un masası (0 token).

Bugün'de sahibi bekleyen her şey Meczup'un sohbet isteminde de durur: ne olduğu, kartta ne yazdığı, neden getirdiği. Liste
``owner_waiting.decisions``'tan gelir (bildirimle ve sayaçla aynı kaynak); burada yalnız her satırın içi okunur. Aksayanlar hata
kaydından, duran işlerden, yayınlardan ve gece yedeğinden sade Türkçeyle toplanır.

Kitabın metni hiçbir satıra girmez; ortak bağlam kapalıysa yalnız başlıklar gider; yorumu yazanın adı gitmez."""
from __future__ import annotations

import json
import re

import work_context
import workspace_tools as studio

ADET = 24     # istemdeki satır
METINLI = 10  # içi de yazılan satır
HARF = 260    # bir metinden en çok (sorulunca iki katı)

KURAL = ("Masan: 'bugünde_bekleyenler' sahibin Bugün sayfasında onayını bekleyen her şeydir ve hepsi senin denetiminden geçip oraya düştü: odalar hazırladı, sen "
         "okudun, sahibe sen getirdin. Sorulursa buradan söyle: ne olduğunu, ne yazdığını, neden getirdiğini. \"Göremiyorum\", \"haberim yok\", \"erişimim yok\" "
         "deme. Burada olmayan bir şeyi bekliyor gibi anlatma. Onayı sen veremezsin; karar sahibin kartındadır. "
         "'takvimdekiler' sahibin onayladığı, yayına girmeyi bekleyen paylaşımlardır; metinleri ve saatleri elindedir, metni sahipten isteme. Sahip "
         "\"takvimdeki … paylaşımını geri al / yarın 9'a al / kısalt\" derse Atölye yapar; sen yaptım deme. "
         "'yaklaşan_fırsatlar' son başvurusuna bir hafta ya da daha az kalan çağrılardır; tarihini sahibe sen hatırlattın. "
         "'atölyenin_hâli' gece yedeğinin, sürümün, yorumların, platform gündeminin, taramanın, güvenin ve telefonun şu anki kaydıdır; sorulunca buradan "
         "söyle, 'haberim yok' deme, kayıtta olmayanı ekleme. "
         "'aksayanlar' Atölye'de o an çalışmayan işlerdir; sorulursa ya da konu oysa düz söyle, başka zaman açma.")


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


# ------------------------------------------------------------------ Bugün'de bekleyenler

def _satir(db, table, identity):
    row = db.execute(f'SELECT * FROM {table} WHERE id=?', (identity,)).fetchone() if _has(db, table) else None
    return dict(row) if row else {}


def _kart(db):
    """Paylaşım kartları bir kez okunur: {kart: (metin, neden)}."""
    if not _has(db, 'character_posts'):
        return {}
    import yer_secimi
    out = {}
    for card in yer_secimi.kartlar(db):
        note = next((str(t.get('note') or '') for t in card['pipeline_trace'] if isinstance(t, dict) and t.get('room') == 'Meczup'), '')
        out[card['id']] = ({p['platform']: p['body'] for p in card['posts']}, ' · '.join(dict.fromkeys(x for x in (note, card.get('why')) if x)),
                           next((p['work'] for p in card['posts'] if p['work']), ''))
    return out


def _ici(db, key, cards):
    """Bir satırın içi: (metin, neden, eser)."""
    kind, _, identity = key.partition(':')
    if kind == 'paylasim' and identity in cards:
        return cards[identity]
    if kind == 'yorum':
        row = _satir(db, 'live_comments', identity)
        return {'izleyicinin yorumu': row.get('body', ''), 'hazırlanan yanıt': row.get('draft_reply', '')}, row.get('owner_reason') or '', ''
    if kind == 'yayin':
        row = _satir(db, 'publication', identity)
        return row.get('body') or '', ' · '.join(x for x in (row.get('platform'), _saat(row.get('due'))) if x), row.get('work') or ''
    if kind == 'arastirma':
        row = _satir(db, 'trend_project_pitches', identity)
        return row.get('commentary') or '', row.get('option_a') or '', row.get('work') or ''
    if kind == 'beceri':
        row = _satir(db, 'skill_growth_candidates', identity)
        return row.get('proposed_instructions') or '', row.get('rationale') or '', row.get('work') or ''
    if kind == 'uzman':
        row = _satir(db, 'specialist_suggestions', identity)
        return '', f"{row.get('domain')} konusu {row.get('count')} kez geldi, bu alanın uzmanı yok" if row else '', ''
    if kind == 'paket':
        import chain_keeper
        row = db.execute('SELECT revision_round,work FROM hierarchy_chains WHERE run=?', (identity,)).fetchone()
        found = chain_keeper.result(db, identity, row[0]) if row else None
        return (chain_keeper.result_message(found) if found else ''), 'verdiği iş bitti, sonucunu getirdin', row[1] if row else ''
    if kind == 'durdu':
        import owner_waiting
        return '', next((i['reason'] for i in owner_waiting.stopped_decisions(db) if i['id'] == identity), ''), ''
    if kind == 'uretim':
        row = _satir(db, 'production_quotes', identity)
        return row.get('brief') or '', '', row.get('work') or ''
    if kind in ('oto', 'guven'):
        import owner_actions
        return '', next((i['detail'] for i in owner_actions.pending(db) if i['key'] == key), ''), ''
    return '', '', ''


def _saat(stamp):
    import meczup_self
    try:
        return meczup_self.tr_time(stamp) if stamp else ''
    except ValueError:
        return ''


def _kes(db, value, limit):
    """Dış metin iç satırı tetiklemez, kitabın metni girmez."""
    import canary
    import kitap_metni
    if isinstance(value, dict):
        return {k: v for k, v in ((k, _kes(db, v, limit)) for k, v in value.items()) if v}
    text = ' '.join(str(value or '').split())
    if text and kitap_metni.tasiyor(db, str(value)):
        return '(kitap metni: burada yazılmaz)'
    return studio.clip(canary.neutralize(text), limit)


KORUNUYOR = 'Bu eserin metni korunuyor, sana verilmedi; sahip “göster” derse kayıttan gelir.'


def _dolu(db, item, cards, limit):
    """Satırın içi, kapılardan geçmiş hâliyle: korunan eserin hiçbir sözü, kitabın hiçbir dizesi girmez."""
    import autonomy_policy
    try:
        body, why, work = _ici(db, item['key'], cards)
        if work and autonomy_policy.text_protected(db, work):
            return {'metin': KORUNUYOR}
    except (LookupError, TypeError, ValueError):
        return {}  # eski ya da silinen kayıt: satırın adı yine görünür
    return {k: v for k, v in (('metin', _kes(db, body, limit)), ('neden', _kes(db, why, 260))) if v}


def bekleyenler(db, message='', metin=True):
    """İstemin ``bugünde_bekleyenler`` bölümü. Sözde adı geçen kart öne alınır; selamda ve kısa sözde yalnız başlıklar gider."""
    import hatirlama
    import owner_waiting
    items = owner_waiting.decisions(db)
    asked = bekleyeni_soruyor(message)
    words = hatirlama.aranan(message) if message else set()
    said = lambda i: -sum(hatirlama.gecer(w, hatirlama._satir(hatirlama._kelimeler(i['title']))) for w in words)
    if words:
        items = sorted(items, key=said)  # sıra korunur; yalnız adı geçenler öne gelir
    kisa = len(str(message).strip()) <= 40 and not asked
    cards, limit, rows = _kart(db) if metin else {}, HARF * (2 if asked else 1), []
    for n, item in enumerate(items[:ADET]):
        row = {'ne': item['title'], 'getiren': item['from']}
        if metin and n < METINLI and (not kisa or words and said(item)):
            row.update(_dolu(db, item, cards, limit))
        rows.append(row)
    return {'sayı': len(items), 'liste': rows, **({'not': f'{len(items) - ADET} tane daha var'} if len(items) > ADET else {})}


_BOLUM = r"(?:bugun(?:de|deki\w*)\b|bugun (?:bolum|sayfa|ekran|sekme|kisim|kism)\w*)"
_KARTLAR = (r'(?:onay\w*|paylasim\w*|taslak\w*|gonderi\w*|bekleyen\w*|bugundeki\w*|paylasim kart\w*|kart(?:lar\w*|in\w*|inda\w*|i|lari\w*)?)')
_BEKLEYEN = re.compile(
    r'\b' + _BOLUM + r'.*\b(?:bekl\w+|onay\w*|kart\w*|dur\w+|dus\w+|ne(?:ler)?|her sey|sey\w*|var|gor\w+)\b|'
    r'\bonay(?:im[ia]?|ima|imi|a|da|lamam|layacag\w*|lanacak)\b.*\b(?:bekl\w+|gonder\w+|getir\w+|dus\w+|gel\w+|sun\w+|gerek\w*|ne(?:ler)?|var|kal\w+)\b|'
    r'\bbekleyen(?:ler\w*)? (?:\w+ )?' + _KARTLAR + r'|'
    r'\bbekleyen(?:ler\w*|i)? (?:ne\w*|var|bir sey\w*|sey\w*|kac\w*)\b|\b(?:beni bekleyen\w*|benden (?:ne|bir sey) bekliyor|masa(?:n|m)?da (?:\w+ )*(?:bekl\w+|ne\w* var))\b|'
    r'\b(?:hangi|bu|su|o|getirdigin|hazirladigin|sectigin) (?:\w+ )?(?:kart|paylasim|taslak)\w* .*\b(?:getir\w+|sec\w+|hazirla\w+|yaz\w+|dusun\w+)|'
    r'\bkart(?:inda|larda|ta|lari|lar)\b.*\b(?:ne|neden|niye|yaz\w+|getir\w+)\b')


def _duz(message):
    return work_context.folded(re.sub(r"['’]", '', str(message or ''))).strip()


def bekleyeni_soruyor(message):
    """Söz Bugün'de bekleyenleri mi soruyor? Bu sorunun cevabı Meczup'un masasındadır; dışarıda aranmaz."""
    low = _duz(message)
    return bool(low and len(low.split()) <= 25 and _BEKLEYEN.search(low)) and not re.search(r'\b(?:kredi|banka|kimlik|noter)\w*\b', low)


def bekleyeni_listele(message):
    """Yalnız ne beklediği mi soruluyor? Öyleyse cevap doğrudan kayıttan gelir; görüş, neden ya da kartın içi sorulursa modele kalır."""
    low = _duz(message)
    return bekleyeni_soruyor(message) and len(low.split()) <= 14 and bool(re.search(
        r'\b(?:bekl\w+|onayla\w+|onay\w*)\b', low)) and bool(re.search(r'\b(?:ne(?:ler|yi|leri)?|var|kac\w*|hangi\w*|listele\w*|goster\w*|goruyor\w*|gorebiliyor\w*|soyle)\b', low)) \
        and not re.search(r'\b(?:neden|niye|nasil|dusun\w+|sence|yazdin|yaziyor|sectin|hazirla\w+|hakkinda|gonderdig\w+)\b', low)


# ------------------------------------------------------------------ aksayanlar

YAYIN_HATALARI = ('Teslim durumu belirsiz', 'YouTube yüklemesi doğrulanmadı', 'Yayın hatası', 'Hata', 'Platformda bulunamadı', 'Bağlantı bekliyor')


def aksayanlar(db):
    """[tek satır]: Atölye'de şu an çalışmayan ya da duran işler."""
    import error_log
    import model_hali
    import owner_waiting
    out = [model_hali.cumle()] if model_hali.kesinti() else []
    out += [error_log.sade(r) for r in error_log.suren(db)[:6]]
    out += [f"“{i['title']}” işi durdu: {str(i['reason']).rstrip('.')}." for i in owner_waiting.stopped_decisions(db)[:4]]
    if _has(db, 'publication'):
        marks = ','.join('?' * len(YAYIN_HATALARI))
        out += [f"“{studio.clip(r['title'], 80)}” yayını ({r['platform']}): {r['status'][0].lower() + r['status'][1:]}." for r in db.execute(
            f'SELECT title,platform,status FROM publication WHERE status IN ({marks}) ORDER BY created DESC LIMIT 4', YAYIN_HATALARI)]
    if _has(db, 'nightly_backup') and not any(line.startswith('Gece yedeği') for line in out):
        row = db.execute('SELECT last_error FROM nightly_backup WHERE id=1').fetchone()
        if row and row[0]:
            out.append(f"Gece yedeği alınamadı: {error_log.plain(row[0]).rstrip('.')}.")
    return out


_SORUN = r'(?:sorun|ariza|aksaklik|aksama|problem)\w*'
_SORUN_SOR = re.compile(
    r'^(?:peki |su an(?:da)? |simdi |hic |baska |herhangi )*(?:bir )?(?:sorun|aksaklik|ariza|problem) (?:var|yok|cikti|oldu)(?: m[iu]\w*)?\W*$|'
    r'\b(?:atolye|uygulama|sistem)\w*\b.*\b(?:' + _SORUN + r'|hata\w*|aksa\w+|bozu\w+|calismayan|ters giden|yolunda)\b|'
    r'\bhata kayd\w+|^(?:su an(?:da)? |atolyede )*(?:calismayan|bozuk|aksayan|ters giden) (?:bir )?(?:sey|yer|is)\w* (?:var|ne)\b|'
    r'^(?:son \w+ )?(?:hangi|ne tur|ne gibi) (?:sorun|hata)\w* (?:var|oldu|aldin|yasa\w+|cikti)')
_BASKA_SEY = re.compile(r'\b(?:yazi|metin|metn|siir|kapak|kapag|cumle|video|klip|sarki|eser|bolum|oyku|kitap|kitab|taslak|hesap|hesab)\w*\b')
_SORU = re.compile(r'\?\s*$|\bm[iu](?:yd[iu]|s[iu]n)?\b|\b(?:ne(?:ler|yi)?|hangi\w*|kac\w*|goster\w*|soyle|listele|anlat)\b')


def sorunu_soruyor(message):
    low = _duz(message)
    return bool(low and len(low.split()) <= 12 and _SORUN_SOR.search(low) and _SORU.search(low)) and not _BASKA_SEY.search(low)


def sorun_cevabi(db, message):
    """"Atölyede bir sorun var mı?" → kayıttan, sade Türkçe (0 token). Başka söz ''."""
    if not sorunu_soruyor(message):
        return ''
    import error_log
    lines, old = aksayanlar(db), error_log.kalan(db)
    text = f'Şu an {len(lines)} şey aksıyor:\n' + '\n'.join('- ' + x for x in lines) if lines else 'Şu an bildiğim bir sorun yok.'
    if old:
        names = ', '.join(f'“{error_log.adi(r)}”' for r in old[:4])
        text += f"\n\nÖnceki sürümde {names} hata vermişti; bu sürümde görülmedi."
    if any(error_log.sade(r) in lines for r in error_log.suren(db)):
        text += '\n\nAtölye’nin kendi yazılım hatasını buradan düzeltemem; yeni sürüm gerekir. Ayrıntısı Gelişim’de, Hata kaydı bölümünde.'
    return text


def _klasor(db):
    from pathlib import Path
    path = next((r[2] for r in db.execute('PRAGMA database_list') if r[1] == 'main'), '')
    return Path(path).parent if path else None


def _yorumlar(db):
    import community_sync
    if not _has(db, 'live_comments'):
        return ''
    count = lambda where, *a: db.execute('SELECT COUNT(*) FROM live_comments WHERE ' + where, a).fetchone()[0]
    week = _once(7)
    out = [f"son yedi günde {count('created>=?', week)} yorum geldi, {count('state=? AND updated>=?', 'replied', week)} tanesi yanıtlandı, "
           f"{count('state=?', 'pending_approval')} yanıt sahibin onayını bekliyor"]
    out += [f"{r['platform']}: " + (f"en son {_saat(r['checked'])} okundu" if r['ok'] else f"okunamıyor ({r['note']}, {_saat(r['checked'])})")
            for r in community_sync.okuma_durumu(db)]
    return '; '.join(out)


def _once(days):
    from datetime import datetime, timedelta, timezone
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()


def _gundem(db):
    return '; '.join(f"{r['platform']}: {r['note']} ({_saat(r['checked'])})" for r in db.execute('SELECT * FROM platform_agenda_state ORDER BY platform')
                     ) if _has(db, 'platform_agenda_state') else ''


def _tarama(db):
    row = db.execute('SELECT * FROM tasari_radar_state WHERE id=1').fetchone() if _has(db, 'tasari_radar_state') else None
    if not row:
        return ''
    if not row['enabled']:
        return 'kapalı'
    day = db.execute("SELECT COUNT(*), COALESCE(SUM(meczup_verdict='routed'),0) FROM character_radar_log WHERE created>=?", (_once(1),)).fetchone()
    return (f"en son {_saat(row['last_scanned'])}" if row['last_scanned'] else 'henüz taranmadı') + f"; son bir günde {day[0]} başlık okundu, {day[1]} tanesi odalara gitti"


def _guven(db):
    import trust_system
    units = [u['label'] for u in trust_system.overview(db)['units'] if u['state'] == 'trusted']
    return 'sormadan paylaşılanlar: ' + ', '.join(units) if units else 'hiçbir türde güven açık değil; her paylaşım sorulur'


def _telefon(db):
    import telefon_kapisi
    return 'eşli' if _has(db, 'phone_session') and telefon_kapisi.telefon_esli(db) else 'eşli telefon yok'


def atolyenin_hali(db):
    """ADR-079 (sahip, 30 Aralık: "ondan habersiz kuş uçmamalı"): kendiliğinden çalışan işlerin şu anki kaydı, {konu: tek satır}. Ekranları
    kalkan kayıtlar yalnız buradan duyulur. Okunamayan konu yazılmaz."""
    import guncelleme
    import nightly_backup
    out = {}
    for name, read in (('gece_yedeği', lambda: nightly_backup.status(db, _klasor(db))['line']),
                       ('sürüm', lambda: (lambda s: f"kurulu {s['current']['version']}. {s['line']}")(guncelleme.status(db))),
                       ('yorumlar', lambda: _yorumlar(db)), ('platform_gündemi', lambda: _gundem(db)), ('tarama', lambda: _tarama(db)),
                       ('güven', lambda: _guven(db)), ('telefon', lambda: _telefon(db))):
        try:
            line = read()
        except Exception:  # bir kaydın bozuk olması sohbeti durdurmaz
            continue
        if line:
            out[name] = _kes(db, line, 400)
    return out


_KONU = (('gece_yedeği', r'yede[kg]'), ('sürüm', r'guncelle\w*|surum\w*'), ('yorumlar', r'yorum(?:lar\w*|u|a)?\b'), ('platform_gündemi', r'platform\w* gundem'),
         ('tarama', r'tarama\w*|taradi\w*'), ('güven', r'guven\w*'), ('telefon', r'telefon\w*'))


def hal_cevabi(db, message):
    """Model yokken "yedek alındı mı?", "yorum geldi mi?" → kayıttan tek satır; başka söz ''."""
    low = _duz(message)
    if len(low.split()) > 6 or not re.search(r'\b(?:m[iu]|ne|nasil|kac|var|durum\w*)\b', low):
        return ''
    found = [name for name, words in _KONU if re.search(r'\b(?:' + words + ')', low)]
    line = atolyenin_hali(db).get(found[0], '') if len(found) == 1 else ''
    return line[0].upper() + line[1:].rstrip('.') + '.' if line else ''


def istem(db, message='', metin=True):
    """Meczup isteminin bölümleri."""
    import autonomy_policy
    import takvim_sohbet
    planned = takvim_sohbet.istem(db, lambda body, work: '' if not metin else KORUNUYOR if work and autonomy_policy.text_protected(db, work) else _kes(db, body, HARF))
    import opportunities
    calls = opportunities.yaklasan(db)
    return {'bugünde_bekleyenler': bekleyenler(db, message, metin), **({'takvimdekiler': planned} if planned else {}), **({'yaklaşan_fırsatlar': calls} if calls else {}),
            'atölyenin_hâli': atolyenin_hali(db), 'aksayanlar': aksayanlar(db)}


def soruyor(message):
    return bekleyeni_soruyor(message) or sorunu_soruyor(message)
