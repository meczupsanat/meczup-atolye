"""B9 (ADR-030, 2; inceleme 6b) · Model yokken ve kota doluyken Meczup soruya cevap verir (0 token).

Cevabı şu sırayla arar: kendi kayıtları (gün, işler, eserler, kararlar, odaların kaydı, eski konuşmalar) → rakam (altın, kur,
faiz; tarihiyle) → bilgi kasası → açık kaynak (Vikipedi; öğrendiği kasaya yazılır). Bulduğunu **kaynağıyla ve aynen** söyler;
kendi cümlesiyle bilgi kurmaz. Bulamazsa uydurmaz: "Bunu bilmiyorum, bakıp döneceğim" der, soruyu saklar (``sakla``) ve modele
ulaşınca aynı sohbette cevabıyla döner (``don``). Görüş, yorum ve dertleşme modelindir.

Emin olmanın ölçüsü dardır: sorunun konu kelimelerinin hepsi aynı cümlede (ansiklopedide başlık + cümle) geçmeli, "kaç" rakam,
"ne zaman" tarih, "neden" sebep bildiren cümle istemelidir. Yarım tutan bilgi söylenmez.

Kapılar: korunan eserin metni ve kitabın dizeleri aranmaz ve gösterilmez, dinî hüküm kuran cümle kasadan aktarılmaz; dışarıya
yalnız genel bilgi sorusunun en çok dört kelimesi gider (kişiye, kayda, esere ait soru gitmez). Hiçbir şey paylaşılmaz.
"""
from __future__ import annotations

import json
import re
import threading
from datetime import date, datetime, timedelta, timezone

import bilgi_kasasi
import hatirlama
import work_context
import workspace_tools as studio
from oda_verisi import AYLAR, _gun, _kat

GUNLER = ('Pazartesi', 'Salı', 'Çarşamba', 'Perşembe', 'Cuma', 'Cumartesi', 'Pazar')
# neden → (ne oldu, ne zaman döner)
NEDEN = {'yok': ('Şu an bağlı model yok', 'Anahtar bağlanınca'), 'kota': ('Ücretsiz kota doldu', 'Kota açılınca'),
         'butce': ('Bu ayın model bütçesi doldu', 'Model yeniden açılınca'), 'ag': ('İnternete ulaşamıyorum', 'Bağlantı gelince'),
         'model': ('Model şu an cevap vermiyor', 'Düzelince')}
KIP = 'kip'                      # sahip sohbeti bilerek yerel kipte tutuyor: modele kendiliğinden sorulmaz
ARALIK = (1, 5, 10, 20, 30, 60)  # dakika: dakikalık sınır hemen, günlük kota saatler sonra açılır
OMUR = timedelta(days=7)
HATA = 2                         # belirsiz hatada en çok bu kadar denenir (ücretli modelde çift ücret olmasın)
SIRA = 10                        # aynı anda bekleyen en çok soru
ACIK_SANIYE = 8
KARAR_ARASI = timedelta(seconds=20)


def kapali(exc):
    """Bu hata "model yok" demek mi? Neden anahtarı ya da '' (zaman aşımı ve anahtar hatası eskisi gibi hatadır: istek
    işlenmiş olabilir ya da sahibin düzeltmesi gerekir)."""
    import model_usage
    code, text = getattr(exc, 'code', None), str(exc)
    if code == 429 or 'ücretli payı' in text or 'ücretsiz sınırının %99' in text:
        return 'kota'
    if isinstance(exc, model_usage.BudgetExceeded):
        return 'butce'
    if isinstance(code, int) and code >= 500:
        return 'model'
    if text.startswith("Gemini'ye ulaşılamadı"):
        return 'ag'
    if getattr(exc, 'ucretsiz', False):  # ücretsiz modeller süresinde cevap vermedi: yeniden sormanın ücreti yok
        return 'model'
    return ''


# ------------------------------------------------------------------ gün, saat

def _tarih(day):
    return f'{day.day} {AYLAR[day.month - 1]} {day.year} {GUNLER[day.weekday()]}'


def _simdi(now=None):
    from meczup_self import TR
    return (now or datetime.now(timezone.utc)).astimezone(TR)


def bugun(now=None):
    return _tarih(_simdi(now).date())


_AY = {_kat(name): n for n, name in enumerate(AYLAR, 1)}
_HEDEF = re.compile(r'\b(?:(bugun)(?:un|ku)?|(yarin)(?:in|ki)?|(dun)(?:un|ku)?|(obur gun)|(evvelsi gun|onceki gun)|(yilbasi)(?:na|n[iı]n)?|'
                    r'(\d{1,2}) (' + '|'.join(_AY) + r')(?: (\d{4}))?(?: (?:a|e|ya|ye|ta|te|da|de|in|un))?)\b')
_DOLGU = re.compile(r'\b(?:meczup|peki|acaba|ya|bana|soyle\w*|soyler|hatirlat\w*|su an(?:da|ki)?|simdi|biliyor|bilir|misin|musun|bakar|tam olarak|biz)\b')


def takvim(message, now=None):
    """"Bugün hangi gün?", "saat kaç?", "yılbaşına kaç gün var?", "29 Ekim hangi gün?" → cevap; başka söz ''."""
    low = _kat(re.sub(r"['’](?=\w)", ' ', str(message)))
    if len(low.split()) > 10:
        return ''
    here = _simdi(now)
    left = ' '.join(_DOLGU.sub(' ', low).split())
    if re.fullmatch(r'saat(?:in)? kac(?: oldu)?|saat ne|saati', left):
        return f'Saat {here:%H:%M}.'
    found = _HEDEF.search(left)
    day, name = here.date(), ''
    if found:
        g = found.groups()
        shift = next((n for v, n in zip(g[:5], (0, 1, -1, 2, -2)) if v), None)
        try:
            if shift is not None:
                day += timedelta(days=shift)
                name = {0: 'Bugün', 1: 'Yarın', -1: 'Dün', 2: 'Öbür gün', -2: 'Evvelsi gün'}[shift]
            elif g[5]:
                day = date(day.year + 1, 1, 1)
            else:
                month, year = _AY[g[7]], int(g[8] or day.year)
                target = date(year, month, int(g[6]))
                day = target if g[8] or target >= day else date(year + 1, month, int(g[6]))
        except ValueError:
            return ''
        left = ' '.join((left[:found.start()] + ' ' + left[found.end():]).split())
    if found and not name and re.fullmatch(r'(?:kac gun|ne kadar)(?: daha)? (?:var|kaldi)', left):
        n = (day - here.date()).days
        return f'{n} gün var: {_tarih(day)}.' if n > 0 else f'Bugün: {_tarih(day)}.' if not n else f'{-n} gün önceydi: {_tarih(day)}.'
    if re.fullmatch(r'(?:hangi gun(?:deyiz|dayiz)?(?:e (?:denk )?(?:geliyor|gelir|gelecek))?|(?:haftanin )?gunlerden(?: ne(?:ydi)?)?|'
                    r'ne gun(?:u|uydu)?|tarihi?(?: (?:ne(?:dir|ydi)?|kac))?|ne tarih|hangi tarih(?:teyiz)?|ayin kaci(?:ndayiz|ydi)?|'
                    r'hangi (?:aydayiz|yildayiz|ay|yil))', left):
        return f'{name or ("Bugün" if not found else "")} {_tarih(day)}.'.strip()
    return ''


# ------------------------------------------------------------------ sözün türü

_SELAM = re.compile(r'^(?:merhaba\w*|selam\w*|gunaydin|iyi (?:aksamlar|geceler|gunler)|nasilsin\w*|naber|ne haber|iyi misin|orada misin|'
                    r'(?:beni )?duyuyor musun|burada misin|hey|alo)\b')
_TESEKKUR = re.compile(r'^(?:tesekkur\w*|sag ol\w*|eyvallah|eline saglik)\b')
_SORAR = re.compile(r'\b(?:ne(?:dir|ler|ydi|yi|den|ye|rede\w*|reye|reden|resi)?|niye|nicin|nasil(?:di|dir|sin\w*)?|kim(?:dir|di|in|e|i|le|den|de|ler\w*)?|kac(?:a|i|ta|ti|inci)?|hangi\w*|acaba|'
                    r'm[iu](?:yiz|yim|sin\w*|ydi|dir)?)\b')
_ISTER = re.compile(r'\b(?:soyle|anlat|hatirlat|goster|acikla|oner)(?:sene|sana|y?in|[ae]?r|ir)?(?:\s+(?:misin|bana|lutfen))*$')
_UNLEM = re.compile(r'\bne (?:guzel|hos|iyi|kotu|yazik|mutlu|kadar (?:guzel|hos|iyi|yoruldu\w*))\b|\bkim bilir\b|\bne yap(?:alim|ayim)\b')
# Görüş, yorum, gelecek: rakam ya da kayıt bulunsa da asıl cevabı modelindir.
_YORUM = re.compile(r'\b(?:sence|bence|neden|niye|nicin|nasil (?:gecti|gidiyor|buluyorsun|yapalim|yapmaliyim|olur|artir\w*)|ne yapmali\w*|'
                    r'hangisi\w*|mantikli\w*|\w+(?:mali|meli)(?:yim|yiz)?|tahmin\w*|beklent\w*|ne ol(?:ur|acak)|\w+(?:ayim|eyim|alim|elim) m[iu]|'
                    r'\w{2,}(?:[aeiu]r|[ae]c[ae][kg]\w*) m[iu]\w*|duzel\w+ mi|yorumla\w*|degerlendir\w*)\b')


def soru_mu(message):
    """Cevap bekleyen söz mü? Soru işareti konmamış soru da ("bugün hangi gün") sorudur; ünlem ("ne güzel gün") değildir."""
    low = work_context.folded(message or '').strip()
    if re.search(r'\bdegil mi\W*$', low) or re.fullmatch(r'(?:tamam|oldu|olur|anladin|anlastik|duydun|gordun) m[iu]\W*', low):
        return False  # "hava güzel, değil mi?": onay bekler, bilgi değil
    if '?' in low:
        return True
    if _UNLEM.search(low) or len(low.split()) > 25:
        return False
    return bool(_SORAR.search(low) and not re.search(r'\b(?:ne (?!var ne yok\W*$)\w+ ne|bilmiyorum|bilmem|anlamadim)\b', low) or _ISTER.search(low.rstrip(' .!')))


_KOK_FIIL = frozenset('bul sun uydur say sec kur coz tut cek kes bol ac kapat sor topla diz ciz cal et'.split())


def is_gibi(message):
    """Kuralın emin olamadığı söz iş emrine benziyor mu ("slogan bul bana")? Model varken buna model karar verir; yokken
    Meczup yalnız fiili olan sözde sorar, "bugün hava çok güzel" sohbettir."""
    import anlama
    for part in anlama._parcala(message):
        for before, (word, suffix, _, _) in zip(part, part[1:]):
            plain = work_context.folded(word)
            if plain == 'yaz' and anlama._MEVSIM.fullmatch(before[0]):
                continue  # "bu yaz çok sıcak"
            if not suffix and (plain in _KOK_FIIL or anlama._bilinen_fiil(word)
                               or anlama._TUREV.fullmatch(plain) and plain not in anlama._TUREV_DEGIL and plain.endswith(('la', 'le', 'lestir', 'lastir'))
                               and word == part[anlama._fiil(part)][0] and not re.search(r'[aeiou]yl[ae]$', plain)):
                return True
    return False


_DILER = re.compile(r'\w{2,}m[ae]s[iu]n(?:l[ae]r)?|olsun(?:lar)?|\w{2,}(?:(?<![gk])[iu]n|[iu]l|l[ae]n)s[iu]n(?:l[ae]r)?')  # olmasın, olsun, kullanılsın
_ORTAK = re.compile(r'\w{2,}(?:[ae]l[iu]m|[ae]c[ae](?:k|g[iu]z)|m[ae]l[iu](?:y[iu]z)?|m[ae](?:y[iu]n(?:[iu]z)?)?|(?<!r)(?<!yor)(?<!c[ae]k)(?<!m[iu]s)s[iu]n(?:l[ae]r)?)')
_SUREKLI = re.compile(r'\b(?:hep|her(?! sey)|hicbir|asla|daima|surekli|artik|bir daha|bundan (?:sonra|boyle))\b')
_VAZGECIS = re.compile(r'\b(?:artik|bundan (?:sonra|boyle))\b.*\w{2,}m[iu]yoruz\b')
_KARAR_VERDI = re.compile(r'\bkarar (?:verdi[mk]|aldi[mk])\b|\bkararim(?:iz)?\b')
_IYI_DILEK = re.compile(r'\b(?:sag|kutlu|mutlu|hayirli|ugurlu|afiyet|helal|gecmis|razi|kolay|gule gule|nur icinde|mekani|oyle|varsin|olursa|insallah|umarim|keske|allah\w*|mubarek|bereketli|dert gormesin|(?:gozun|aklin|canin)(?:iz)?)\b')


def karar_gibi(message, db=None):
    """Açık not 24 (sahip: "evet, sorsun"): söz bundan sonrası için bir karar gibi mi duruyor ("Kıyı'da dublaj olmasın")?
    Yüklemin kipine bakar; ortak ya da gelecek kip ("kullanmayalım", "olacak") ancak süreklilik sözü ya da bir eserin adı
    varsa sayılır. Kayıt açmaz: karar olup olmadığını model söyler, eklenip eklenmeyeceğini sahip."""
    import anlama
    if soru_mu(message):
        return False
    named = None
    for part in anlama._parcala(message):
        plain = [work_context.folded(w[0]) for w in part]
        text = ' '.join(plain)
        if _KARAR_VERDI.search(text) or _VAZGECIS.search(text):
            return True
        if _IYI_DILEK.search(text):
            continue
        for at, word in enumerate(plain):
            if at + 1 < len(plain) and re.match(r'(?:diye|de(?:di|mis|r|n)\w*|iste\w*)$', plain[at + 1]):
                continue  # "olmasın diye", "olsun dedi": başkasının sözü ya da neden
            if not any(w[0] not in anlama._BELIRTEC for w in part[:at] + part[at + 1:]):
                continue
            if _DILER.fullmatch(word):
                return True
            if at == anlama._fiil(part) and _ORTAK.fullmatch(word):
                if _SUREKLI.search(text):
                    return True
                if db is not None and named is None:
                    named = bool(anlama.adiyla(db, message, _eser_listesi(db))['eserler'])
                if named:
                    return True
    return False


def _eser_listesi(db):
    import meczup_intent
    return meczup_intent.works_for(db)


# ------------------------------------------------------------------ 1. kendi kayıtları

def kimlik(message):
    low = _kat(_DOLGU.sub(' ', _kat(message)))
    if re.fullmatch(r'(?:sen )?(?:kimsin|nesin)|(?:senin )?adin ne(?:dir)?|kendini tanit\w*', low):
        return 'Ben Meczup; bu Atölye’yi çekip çeviririm. İşi bana söylersin, ilgili odaya yaptırır, sonucu buraya getiririm.'
    if re.fullmatch(r'(?:sen )?(?:neler|ne) (?:yapabilir\w*|biliyor\w*|yaparsin)|(?:hangi|kac) (?:odalar\w*|odan?) var|odalar\w* neler', low):
        from meczup_self import ROOM_NAMES, ROOM_WORK
        return 'Odalarım ve işleri:\n' + '\n'.join(f'- {name}: {ROOM_WORK[key]}' for key, name in ROOM_NAMES.items())
    return ''


def hal(message, neden, now=None):
    """Meczup'un o anki hâli: "model bağlı mı?", "kota ne zaman açılacak?", "neden cevap vermiyorsun?"."""
    low = _kat(message)
    if not soru_mu(message) or not re.search(r'\bkota\w*\b|\bmodel(?:e|in|i)? (?:bagli|acik|kapali|calis\w*|ne durumda|var)\b|\bneden (?:cevap ver\w*|sustun|susuyorsun|konusmuyorsun)\b', low) \
            and not modeli_soruyor(message) or neden not in NEDEN or len(low.split()) > 7:
        return ''
    why, when = NEDEN[neden]
    text = f'{why}. {when} kendim sürdürürüm; o zamana kadar kayıtlarımdan cevap veririm.'
    if neden == 'kota':
        import kota_saati
        reset = _simdi(kota_saati.next_reset(now or datetime.now(timezone.utc)))
        text += f' Günlük kota en geç {_gun(reset.isoformat())} {reset:%H:%M} gibi yenilenir.'
    return text


_ESERLER = re.compile(r'(?:hangi|kac|butun|tum) (?:tane )?eser(?:ler)?(?:im|imiz|in)?(?: var| neler)?|eserler(?:im|imiz)? (?:neler|hangileri|nedir)')
_DURUM = re.compile(r'\b(?:ne durumda|ne alemde|ne oldu|nasil gidiyor|bitti mi|hazir mi|yetisti mi|nerede kaldi|hangi asamada|basladi mi|surdu mu|suruyor mu|'
                    r'onayladim mi|paylasildi mi)\b')


def eserler(db, message):
    if not _ESERLER.fullmatch(_kat(_DOLGU.sub(' ', _kat(message)))):
        return ''
    names = [r[0] for r in db.execute('SELECT title FROM works ORDER BY created DESC,id DESC')]
    if not names:
        return 'Henüz eser yok.'
    more = f'\n- ve {len(names) - 20} tane daha' if len(names) > 20 else ''
    return f'{len(names)} eser var:\n' + '\n'.join('- ' + n for n in names[:20]) + more


_NE_YAPTIK = re.compile(r'(?:(bugun|dun|bu hafta|gecen hafta) )?(?:ne|neler|hangi isler\w*|hangi isi) (?:yaptik|bitirdik|yaptin|bitirdin|bitti|cikardik|tamamladik)(?: (bugun|dun|bu hafta|gecen hafta))?')


def biten_isler(db, message, now=None):
    """"Dün ne yaptık?" → o gün sonucu gelen işler ve alınan kararlar."""
    import anlama
    import vade
    found = _NE_YAPTIK.fullmatch(_kat(_DOLGU.sub(' ', _kat(message))))
    if not found:
        return ''
    when, today = found.group(1) or found.group(2) or 'bugun', _simdi(now).date()
    week = today - timedelta(days=today.weekday())
    first, last = {'bugun': (today, today), 'dun': (today - timedelta(days=1),) * 2, 'bu hafta': (week, today),
                   'gecen hafta': (week - timedelta(days=7), week - timedelta(days=1))}[when]
    done = [f"- {i['etiket']}" for i in anlama.isler(db) if i['created'] and i['round'] and first <= vade.today(datetime.fromisoformat(i['created'])) <= last]
    head = {'bugun': 'Bugün', 'dun': 'Dün', 'bu hafta': 'Bu hafta', 'gecen hafta': 'Geçen hafta'}[when]
    return f'{head} sonucu gelen işler:\n' + '\n'.join(dict.fromkeys(done)) if done else f'{head} sonucu gelen iş yok.'


def is_durumu(db, message):
    """"Fener yazısı ne durumda?" → o işin kayıttaki hâli."""
    import anlama
    import meczup_intent
    if not _DURUM.search(_kat(message)):
        return ''
    items = anlama.isler(db)
    found = anlama.an(message, items)
    hits = found['bulunan'] if found['bulunan'] and (found['belli'] or found['durum']) else []
    lines = []
    for item in list({i['run']: i for i in hits}.values())[:3]:
        state = (meczup_intent.progress(db, item['run']) or {}).get('text')
        if item['bekliyor']:
            state = 'sonucu geldi, senden cevap bekliyor'
        if state:
            lines.append(f"“{item['etiket']}”: {state.rstrip('.')}.")
    if not lines:  # planı henüz kurulamayan iş
        import owner_waiting
        waits = [{'title': w['title'], 'goal': w['title'], 'etiket': anlama.etiket(w['title'])} for w in owner_waiting.plan_waits(db)]
        lines = [f"“{w['etiket']}”: henüz başlayamadım, modele ulaşınca planını kurup sürdüreceğim." for w in anlama.an(message, waits)['bulunan'][:3]]
    return '\n'.join(lines)


def _hepsi(stems, text):
    words = hatirlama._satir(hatirlama._kelimeler(text))
    return all(hatirlama.gecer(s, words) for s in stems)


def _dizesiz(db, text):
    """Kitabın dizesi hiçbir cevapta gösterilmez."""
    import kitap_metni
    try:
        shown = kitap_metni.gizle(db, text)
    except RuntimeError:
        return ''
    return '' if kitap_metni.GIZLI in shown else shown


def karar(db, message):
    """Kayıtlı karar ve yöntemler: sorunun bütün konu kelimeleri kararda geçiyorsa. Yalnız "hangi kararlar var?" bütün
    listeyi getirir."""
    import memory_layers
    low = _kat(message)
    asks = bool(re.search(memory_layers.DECISION_QUESTION, low))
    stems = [s for s in hatirlama.aranan(message) if not re.match(r'karar|kural|kararl', s) and s not in ('zzal', 'verdik', 'vermis', 'konus')]
    rows = []
    if memory_layers._ready(db):
        rows = [(r['title'], r['note'], r['created']) for r in db.execute("SELECT title,note,created FROM memory_decisions WHERE state='active' ORDER BY created DESC")]
    rows += [('', r['note'], r['created']) for r in work_context.memories(db, '', shared=True, limit=400) if r['kind'] == 'Karar']
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='defter'").fetchone():  # "her yerde" denen ortak kural
        rows += [('', r[0], r[1]) for r in db.execute("SELECT ders,updated FROM defter WHERE kimin='meczup' AND durum='gecerli' ORDER BY updated DESC")]
    if not stems and not asks:
        return ''
    hits = [(t, n, c) for t, n, c in rows if not stems or _hepsi(stems, f'{t} {n}')]
    if not hits or not asks and (len(stems) < 2 or _OLAY.search(low)):
        return ''
    lines = []
    for title, note, created in hits[:6 if not stems else 3]:
        text = _dizesiz(db, studio.clip(' '.join(str(note).split()), 300))
        if text and text not in ' '.join(lines):
            lines.append(f'- {text} ({_gun(created)})')
    return ('Kayıtlı karar:\n' if len(lines) == 1 else 'Kayıtlı kararlar:\n') + '\n'.join(lines) if lines else ''


# Kendisinden, yakınından ya da aramızda geçen bir şeyden söz eden soru: cevabı eski konuşmadadır.
_EK_BENIM = r'(?:[ıiuü]z)?(?:[ıiuü]n|[ıiuüae]|[dt][ae]n?|l[ae])?'
_BENIM = re.compile(r'\b\w{2,}[ıiuüae]m' + _EK_BENIM + r'\b')
_YAKINIM = re.compile(r'\b(?:anne|baba|abla|abi|ağabey|teyze|hala|amca|dayı|dede|nine|nene|babaanne|anneanne|torun|eş|karı|koca|oğl|kız|kardeş|yeğen|kuzen|'
                      r'komşu|patron|arkadaş|dost|sevgili|nişanlı|ev|araba|kedi|köpek|telefon|hesab|iş)[ıiuü]?m' + _EK_BENIM + r'\b')
_ANDIRIR = re.compile(r'\b(?:hatirl\w*|unuttu\w*|neydi|kimdi|nasildi|neredeydi|kacti|hangisiydi|\w*(?:mistim|mistik|mustum|mustuk|mistin|mustun)|'
                      r'(?:ne|kim|nerede|hangi \w+) .*\w(?:yordu\w*|[dt][iu]m?)|daha once|gecen gun)\b')
_DEDIN = re.compile(r'\b(?:(?:soyle|oner|de|anlat|yaz|tavsiye et)\w*(?:mistin|mustun|din|tin))\b')


def _cumleler(text):
    flat = re.sub(r'\s+', ' ', str(text or '').replace('\n', '. '))
    out = []
    for piece in re.split(r'(?<=[.!?…])\s+(?=[A-ZÇĞİÖŞÜ0-9“"])|(?<=\.)\s\.\s', flat):
        if out and re.search(r'\b(?:[A-ZÇĞİÖŞÜ]|[IVX]{2,5}|\d{1,3}|Dr|Prof|St|vb|vs|yy|bkz|Hz)\.$', out[-1]):
            out[-1] += ' ' + piece  # "I. Justinianus", "16. yüzyıl": cümle orada bitmez
        else:
            out.append(piece)
    return [s.strip(' .') for s in out if len(s.strip(' .')) > 2]


def konusma(db, message, now=None):
    """"Yeğenimin adı neydi?" → sahibin eskiden söylediği cümle, tarihiyle. Soru bütün konu kelimeleriyle aynı sözde
    geçmiyorsa susar. "Bana ne önermiştin?" Meczup'un eski cevabına bakar."""
    text = str(message)
    low = work_context.folded(text)
    said_by_me = bool(_DEDIN.search(low))
    names = {w for w in re.findall(r"(?<!^)(?<![.!?] )\b([A-ZÇĞİÖŞÜ][a-zçğıöşü]{2,})", text)} | (
        {text.split()[0].split('’')[0].split("'")[0].strip('?.,!')} if re.search(r'\bkim(?:di|dir)?\b', low) and text[:1].isupper() else set())
    kind = _tur(low)
    personal = said_by_me or _ANDIRIR.search(low) or names or _BENIM.search(anlasilir(text)) and not re.search(r'\bnedir\b|\bne demek', low)
    stems = [s for s in hatirlama.aranan(text) if not re.match(r'(?:oner|tavsi|soyle|anlat)', s) or not said_by_me]
    if not personal or not stems:
        return ''
    if len(stems) == 1 and not said_by_me and kind not in ('yer', 'zaman', 'sayı', 'sebep') and not (names and re.search(r'\bkim', low)):
        return ''  # tek kelimeyle doğru söz seçilemez
    lines = []
    for hit in hatirlama.bul(db, ' '.join(stems) if said_by_me else text, limit=12, kim='meczup' if said_by_me else 'sahip'):
        unnamed = hit['eksik'] == {'adi'} and len(stems) > 1 and not said_by_me  # "yeğenim Deniz geldi": adı hemen ardında
        if hit['eksik'] and not unnamed:
            continue
        turn = hit['tur']
        body = turn['answer'] if said_by_me else turn['message']
        if not said_by_me and soru_mu(body):
            answer = hit['sonraki'] and hit['sonraki']['message']
            if not answer or soru_mu(answer):
                continue  # kendi sorusu cevap değildir
        if said_by_me:
            if turn['model'] in ('Kayıttan', 'Yerel') or turn['mode'] == 'local' or str(body).startswith('Tamam, başlıyorum'):
                continue
            quote = studio.clip(' '.join(str(body).split()), 500)
        else:
            need = [s for s in stems if s != 'adi'] if unnamed else stems
            quote = next((s for s in _cumleler(body) if _hepsi(need, s)), '') or studio.clip(' '.join(str(body).split()), 300)
            if unnamed and not _adi_ardinda(need, quote) or hit['sonraki'] is None and not _cumle_uyar(kind, quote, low):
                continue
            if names and not any(re.search(rf"\b{re.escape(n)}\b", quote) for n in names):
                continue  # "Deniz" kişi; "denize girdim" o değil
        quote = _dizesiz(db, quote)
        if quote and quote not in ' '.join(lines):
            lines.append(f"{'Sana şöyle demiştim' if said_by_me else 'Şöyle demiştin'} ({_gun(turn['created'])}): “{quote.rstrip('.')}.”")
        if len(lines) == (1 if said_by_me else 2):
            break
    return '\n'.join(lines)


def son_konusulan(database, message):
    """"En son ne konuşmuştuk?", "nerede kalmıştık?" → sahibin son sözleri."""
    if not re.fullmatch(r'(?:en )?(?:son )?(?:ne(?:yi|den|ler)? (?:konus(?:mustuk|uyorduk|tuk)|demistim|soylemistim)|nerede kalmistik)|sana ne (?:demistim|soylemistim)',
                        _kat(_DOLGU.sub(' ', _kat(message)))):
        return ''
    with database() as db:
        rows = [r for r in (hatirlama._tur(db, t) for t in hatirlama._turlar(db)[:-60:-1]) if r['message'] and not soru_mu(r['message'])
                and not _SELAM.match(work_context.folded(r['message']))][:5]
        said = [f"- {_gun(r['created'])}: “{_dizesiz(db, studio.clip(' '.join(r['message'].split()), 160))}”" for r in rows[::-1]]
    return 'Son söylediklerin:\n' + '\n'.join(said) if said else ''


def _adi_ardinda(stems, sentence):
    words = re.findall(r"[^\W\d_]+(?:['’]\w+)?", sentence)
    return any(b[:1].isupper() and _kat(b) not in _AY and hatirlama.gecer(s, hatirlama._kelimeler(a)) for a, b in zip(words, words[1:]) for s in stems)


def anlasilir(text):
    return str(text).replace('I', 'ı').replace('İ', 'i').lower()


# ------------------------------------------------------------------ 2. rakam

_VARLIK = (  # sırayla; tutan söz çıkarılır ki "dolar endeksi" ayrıca "dolar" sayılmasın
    (r'gram altin\w*', ('GRAMALTIN',)), (r'ons altin\w*', ('ALTIN',)),
    (r'altin(?:in|i|a|dan|lar\w*)?', ('GRAMALTIN', 'ALTIN')), (r'dolar endeks\w*|dxy', ('DOLAR',)),
    (r'euro dolar|parite\w*', ('EURUSD',)), (r'(?:dolar|usd)(?:in|i|a|dan|lar\w*)?', ('USDTRY',)),
    (r'(?:euro|avro|eur)(?:nun|yu|ya|n?un|dan)?', ('EURTRY',)), (r'(?:bitcoin|btc)\w*', ('BTC',)), (r'(?:ethereum|eth)(?:un|u|a)?', ('ETH',)),
    (r'brent\w*|petrol(?:un|u|e|den)?', ('BRENT',)), (r's p 500|sp500', ('SP500',)), (r'nasdaq\w*', ('NASDAQ',)), (r'nikkei\w*', ('NIKKEI',)),
    (r'vix', ('VIX',)), (r'bist(?: ?100)?|borsa(?: istanbul)?', ('BIST100',)), (r'fed(?:in)? (?:etkin )?faiz\w*', ('FED',)),
    (r'abd (?:10 yillik\w*|tahvil\w*)(?: faiz\w*)?', ('ABD10Y',)), (r'(?:doviz )?kur(?:u|lar\w*)?|doviz\w*', ('USDTRY', 'EURTRY')))
_FIYAT_SORUSU = re.compile(r'\b(?:kac\w*|ne kadar\w*|fiyat\w*|deger\w*|kuru?|ne (?:durumda|alemde|oldu|yapti)|nasil|son durum\w*|art\w+ mi|dus\w+ mu|cik\w+ mi|yuksel\w+ mi|in\w+ mi)\b')
_MALI = re.compile(r'\b(?:harca\w*|gider\w*|masraf\w*|ode\w*|fatura\w*|butce\w*|borc\w*|alacak\w*|aldi[mk]|almistim|satti[mk]|elim\w*|kasam\w*|hesabim\w*)\b')
_CEVIR = re.compile(r'\b(\d[\d.]*(?:,\d+)?)\s*(gram altin|dolar|euro|lira|tl)\b')


def _kapanis(db, key, day=None):
    import finance_desk
    points = finance_desk.series(db, key)
    hit = points[-1] if points and not day else finance_desk._value_on_or_before(points, day.isoformat()) if points else None
    return hit and (hit[1], hit[0])


def _hangi_gun(day, now=None):
    """Bugünün fiyatı kapanış değildir: gün sürüyor."""
    return _gun(day) + (' kapanışı' if day < _simdi(now).date().isoformat() else ', gün içi')


def varliklar(low):
    """Sözde anılan fiyatlar: (anahtarlar, geri kalan söz)."""
    keys, left = [], low
    for pattern, found in _VARLIK:
        if re.search(rf'\b(?:{pattern})\b', left):
            left = re.sub(rf'\b(?:{pattern})\b', ' ', left)
            keys += [k for k in found if k not in keys]
    return keys, left


def rakam(db, message, now=None):
    """"Altın bugün ne kadar?", "dün dolar kaçtı?", "100 dolar kaç lira?" → kayıtlı son kapanış, tarihi ve çekildiği saatle.
    İzlenmeyen rakam için ''."""
    import finance_desk
    import meczup_self
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='finance_series'").fetchone():
        return ''
    low = _kat(re.sub(r"['’]\w+", ' ', str(message)))
    if _MALI.search(low) or not (_FIYAT_SORUSU.search(low) or _YORUM.search(low) or len(low.split()) <= 2) \
            or re.search(r'\b(?:nedir|ne demek)\b', low) and not re.search(r'\b(?:kur|fiyat)\w*', low):
        return ''
    pair = _CEVIR.search(work_context.folded(message))
    if pair and re.search(r'\bkac (?:lira|tl|dolar|euro)\b', low):
        amount = float(pair.group(1).replace('.', '').replace(',', '.'))
        want = re.search(r'\bkac (lira|tl|dolar|euro)\b', low).group(1)
        unit = {'dolar': 'USDTRY', 'euro': 'EURTRY', 'gram altin': 'GRAMALTIN'}
        have, back = pair.group(2), want in ('dolar', 'euro')
        key = unit.get(want if back else have)
        rate = key and (have in ('lira', 'tl')) == back and _kapanis(db, key)
        if rate:
            out = amount / rate[0] if back else amount * rate[0]
            return (f"{finance_desk.fmt(amount, 0 if amount == int(amount) else 2)} {'TL' if back else pair.group(2).replace('altin', 'altın')} ≈ {finance_desk.fmt(out)} "
                    f"{want if back else 'TL'} ({finance_desk.BY_KEY[key][1]} {finance_desk.fmt(rate[0])}, {_hangi_gun(rate[1], now)}).")
    keys, left = varliklar(low)
    today = _simdi(now).date()
    ago = re.search(r'\b(\d{1,3}) (gun|hafta|ay) once', low)
    back = 0 if re.search(r'\bgore\b|\b(?:art|dus|yuksel|degis)\w* m[iu]\b', low) else 1 if re.search(r'\bdun(?:ku)?\b', low) else 7 if re.search(r'\bgecen hafta', low) else 30 if re.search(r'\bgecen ay', low) else \
        int(ago.group(1)) * {'gun': 1, 'hafta': 7, 'ay': 30}[ago.group(2)] if ago else 0
    lines = []
    for key in keys:
        found = finance_desk.summary(db, key)
        hit = found and _kapanis(db, key, today - timedelta(days=back) if back else None)
        if not hit:
            continue
        value, day = hit
        moves = [] if back else [f'{name} {finance_desk.fmt_change(key, found[k])}' for k, name in (('d1', '1 günde'), ('w1', '1 haftada')) if found[k] is not None]
        taken = db.execute('SELECT MAX(fetched) FROM finance_series WHERE instrument=?', (key,)).fetchone()[0]
        lines.append(' · '.join([f"{found['label']}: {finance_desk.fmt(value, 4 if value < 10 and not finance_desk.is_rate(key) else 2)}", _hangi_gun(day, now), *moves]
                                + ([f'{meczup_self.tr_time(taken)} çekildi'] if not back else [])))
    return '\n'.join(lines)


# ------------------------------------------------------------------ 3 ve 4. kasa, açık kaynak

_BIRIM = {'kilometre': 'km', 'metre': 'm', 'metrekare': 'm²', 'kilogram': 'kg', 'kilo': 'kg', 'santimetre': 'cm', 'derece': '°', 'yuzde': '%'}
_TANIM = re.compile(r'\b(?:nedir|kimdir|ne demek(?:tir)?|kim(?:di)?|ne)\s*[?.!]*\s*$|\bnedir\b|\bkimdir\b|\bne demek\b|^(?:ne|kim)\b')
_SEBEP = re.compile(r'\b(?:cunku|neden(?:i|iyle|leri)|sebeb\w*|dolayi\w*|yuzunden|kaynaklan\w*|sayesinde|amaciyla|sonucu(?:nda)?)\b')
_ZAMAN = re.compile(r'\b(?:\d{3,4}|\d{1,2} (?:' + '|'.join(_AY) + r')|' + '|'.join(_AY) + r'|yuzyil\w*|' + '|'.join(_kat(g) for g in GUNLER) + r'|kis(?:in)?|yaz(?:in)|bahar\w*|saat|dun|bugun|yarin|gecen (?:gun|hafta|ay|yil))\b')
_SAYI = re.compile(r'\d|\b(?:iki|uc|dort|bes|yedi|sekiz|dokuz|yirmi|otuz|kirk|elli|altmis|yetmis|seksen|doksan|bin|milyon|milyar)(?:[dty]?[ae])?\b|'
                   r'\b(?:bir[ed]e?|on[ad]a?|altiy?[da]a?|yuzden?)\b')
_YER = re.compile(r"[A-ZÇĞİÖŞÜ]\w+['’]?(?:[dt][ae]|n[dt][ae])(?:ki|n|dır|dir)?\b|\b(?:bulun|yer al|konumlan|otur)\w*|\b\w{3,}[dt][ae] (?:çalış|yaşı|görev|kalı)\w*")


def _tur(low):
    """Sorunun beklediği cevap: 'tanım' · 'sayı' · 'zaman' · 'yer' · 'sebep' · 'kim' · 'düz' · '' (kasadan cevaplanmaz: nasıl)."""
    if re.search(r'\b(?:neden|niye|nicin)\b', low):
        return 'sebep'
    if re.search(r'\bne zaman\b|\bhangi (?:yil|tarih|ay|gun)\w*\b|\bkac yilinda\b', low):
        return 'zaman'
    if re.search(r'\bkac\w*\b|\bne kadar\b', low):
        return 'sayı'
    if re.search(r'\bneresi\w*\b', low):
        return 'kim'  # "başkenti neresi": yer adı bekler
    if re.search(r'\bnere\w*\b', low):
        return 'yer'
    if re.search(r'\bnasil\b', low):
        return ''
    if _TANIM.search(low.strip()) and len(hatirlama.aranan(low)) <= (3 if re.search(r'\b(?:nedir|kimdir|ne demek\w*)\b', low) else 1):
        return 'tanım'
    return 'kim' if re.search(r'\bkim\w*\b', low) else 'düz'


# "Merkez Bankası faizi ne yaptı?": cevabı ansiklopedide değil haberdedir.
_OLAY = re.compile(r'\bne (?:karar\w* )?\w*(?:(?<=[fstkchp])t|(?<![fstkchp])d)[iu](?:l[ae]r)?\b|\bson durum(?:u|da)?(?: ne(?:dir)?)?\b')
_OLACAK = re.compile(r'[ae]c[ae][kg]\w*\b')
_ROMA = {'i': '1', 'ii': '2', 'iii': '3', 'iv': '4', 'v': '5', 'vi': '6', 'vii': '7', 'viii': '8', 'ix': '9', 'x': '10'}


def _kisalar(text):
    """Adı ayıran kısa sözler: "C vitamini", "II. Dünya Savaşı"; Roma rakamı sayıya iner."""
    words = re.findall(r'[a-z0-9]+', re.sub(r"['’`´]\w+", ' ', work_context.folded(text or '')))
    return {_ROMA.get(w, w) for w in words if (len(w) == 1 or w in _ROMA or w.isdigit() and len(w) < 3) and w != 'o'}


def _adi_mi(message, name, fazla=0):
    """Sorulan şey bu maddenin kendisi mi? Sorulan adın bütün sözleri maddenin adında, maddenin adının bütün sözleri soruda
    olmalı: "Dünya su günü"ne "Dünya Günü" maddesi, "kahve"ye "Türk kahvesi" cevap değildir. ``fazla``: kişide tek adla sorulur."""
    import anlama
    name = re.sub(r'\([^)]*\)', ' ', str(name))
    plain = lambda text: [w for w, _, _, _ in anlama.kelimeler(text) if w not in ('ve', 'ile')]
    asked = [w for w in plain(message) if w == 'su' or work_context.folded(w) not in hatirlama.SORU_SOZU]
    own = plain(name)
    same = lambda a, b: anlama.ayni(a, b, 2) or anlama.ayni(work_context.folded(a), work_context.folded(b), 3) or bool(hatirlama._es(work_context.folded(a))) \
        and hatirlama._es(work_context.folded(a)) == hatirlama._es(work_context.folded(b))
    return bool(asked) and all(any(same(a, b) for b in own) for a in asked) and sum(not any(same(a, b) for a in asked) for b in own) <= fazla


def _baska_ad(message, text):
    """Soruda yan yana duran iki söz cümlede ancak başka bir adın parçası mı ("Dünya günü" ~ "Dünya Su Günü")?"""
    asked = [s for s in hatirlama.aranan(message)]
    words = re.findall(r'\w+', re.sub(r"['’`´]\w+", ' ', str(text)))
    at = {s: [n for n, w in enumerate(words) if hatirlama.gecer(s, hatirlama._kelimeler(w))] for s in asked}
    for a, b in zip(asked, asked[1:]):
        gaps = [(x, y) for x in at[a] for y in at[b] if 0 < y - x <= 3]
        if gaps and all(y - x > 1 and all(w[:1].isupper() for w in words[x:y + 1]) for x, y in gaps):
            return True
    return False


def _birimler(low):
    return [w for w in _BIRIM if re.search(rf'\bkac {w}(?:dir|si|ye|yi)?\b', low)]


def _cumle_uyar(kind, sentence, low):
    folded = work_context.folded(sentence)
    if kind == 'sayı':
        return bool(_SAYI.search(folded)) and all(re.search(rf'\d\s*(?:bin|milyon|milyar)?\s*{re.escape(_BIRIM[w])}(?!(?<!°)[a-z])|\b{w}', folded) for w in _birimler(low))
    return {'zaman': lambda: bool(_ZAMAN.search(folded)), 'yer': lambda: bool(_YER.search(sentence)), 'sebep': lambda: bool(_SEBEP.search(folded)),
            'kim': lambda: bool(re.search(r'(?<!^)\b[A-ZÇĞİÖŞÜ][a-zçğıöşü]+', sentence))}.get(kind, lambda: True)()


def kasadan(db, message, *, dosyalar=True, kendi=False):
    """Kasadaki en uygun cümle ve kaynağı; emin değilse ''. ``kendi``: yalnız Meczup'un eskiden modelle verdiği cevaptan
    kalan; kaynağı yoksa öyle söylenir ve ancak başka kaynak bulunamayınca bakılır."""
    import trust_system
    low = work_context.folded(message)
    kind, news = _tur(low), {}
    if kind == 'düz' and _OLAY.search(low):
        kind, message = 'olay', _OLAY.sub(' ', work_context.folded(hatirlama.su(message)).replace('?', ' '))
    stems, marks = hatirlama.aranan(message), _kisalar(message)
    units = kind == 'sayı' and _birimler(low)
    if units:  # "kaç kilometre": birim cümlede "km" yazabilir
        stems = [s for s in stems if not any(w.startswith(s) for w in units)]
    if not kind or not stems or kind == 'olay' and len(stems) < 2:
        return ''
    best, same = None, {}  # same: kaynak → soruya uyan cümlesi ve hangi kaynak olduğu
    for order, hit in enumerate(hatirlama.kasa(db, message, dosyalar=dosyalar, limit=10, atla=units or ())):
        public = hit['tur'] in bilgi_kasasi.OPEN_KINDS
        if hit['tur'] in ('sonuc', 'metin', 'esin') or hit['tur'] == 'haber' and hit['yer'] or (hit['tur'] == bilgi_kasasi.CEVAP) != kendi or kind == 'tanım' and hit['tur'] not in ('wikipedia', 'wikidata') \
                or kind == 'olay' and hit['tur'] != 'haber':
            continue  # Atölye'nin kendi yazdığı metin bilgi kaynağı değildir; tanım ansiklopedinin işidir
        name = hatirlama._kelimeler(hit['ad']) if public or kendi else []
        if kind == 'tanım':
            own = [w for w in name if not w.startswith('zz')]
            if not _adi_mi(message, hit['ad'], fazla=int(bool(re.search(r'\bkim', low)))):
                continue
            sentences = _cumleler(hit['metin'])[:2]
            text, score = ' '.join(s.rstrip('.') + '.' for s in sentences), (2, -len(own), -order)
        else:
            text, score = '', None
            for sentence in _cumleler(hit['metin']):
                words = hatirlama._kelimeler(sentence)
                inside = [s for s in stems if hatirlama.gecer(s, words)]
                if len(inside) < len(stems) and not all(hatirlama.gecer(s, name) for s in stems if s not in inside):
                    continue
                if not inside and not (kind == 'sayı' and units or kind == 'yer' and re.search(r'\b(?:bulun|yer al|konumlan)', work_context.folded(sentence))):
                    continue  # konu yalnız başlıkta: birimi ya da yeri açıkça söyleyen cümle ister
                if not _cumle_uyar(kind, sentence, low) or marks - _kisalar(f"{hit['ad']} {sentence}") or kind == 'olay' and (soru_mu(sentence) or _OLACAK.search(work_context.folded(sentence))) \
                        or hit['tur'] in ('wikipedia', 'wikidata') and _baska_ad(message, sentence) and (_baska_ad(message, hit['ad']) or not all(hatirlama.gecer(s, name) for s in stems)):
                    continue
                if hit['tur'] == 'haber':  # haberler arasında en yenisi geçerlidir; ne olduğunu yalnız o söyler
                    news[hit['ref']] = db.execute('SELECT created FROM kasa_kaynak WHERE ref=?', (hit['ref'],)).fetchone()[0]
                day = news.get(hit['ref'], '')
                value = (1, day if kind == 'olay' else '', -bilgi_kasasi.SIRA[hit['derece']] - 2 * (hit['durum'] == 'yeniden doğrulanmalı'), day[:10], len(inside), -order, -len(sentence))  # B3
                if score is None or value > score:
                    text, score = sentence, value
        if text and not trust_system.dini_hukum(text):
            same.setdefault(hit['ref'], (text, hit['kaynak'], hit['derece']))
            if best is None or score > best[0]:
                best = (score, text, hit)
    if not best:
        return ''
    _, text, hit = best
    text = _dizesiz(db, studio.clip(' '.join(text.split()), 520))
    if not text:
        return ''
    if kendi:
        return f"“{text.rstrip('.')}.”\n" + (f"(Bunu {hit['yer']} günü söylemiştim. Kaynak: {hit['baglanti']})" if hit['baglanti'] else
                                             f"(Bunu {hit['yer']} günü ben söylemiştim; kaynağını yazmamıştım, doğrulanmalı.)")
    note = '' if hit['durum'] == 'kaynaklı' else f" · {hit['durum']}"
    link = f"\n{hit['baglanti']}" if hit['baglanti'] else ''
    if hit['ref'] in news:  # eski haber bugünün bilgisi gibi durmasın
        said = bilgi_kasasi._date(news[hit['ref']])
        old = (_simdi().date() - said.date()).days if said else 0
        note += f" · {_gun(news[hit['ref']])}" + (f' ({old} gün önce)' if old > 1 else '')
    # Aynı haberin ikinci kopyası ayrı kaynak değildir; önceki günün haberi de yenisiyle çelişmiş sayılmaz.
    others = [v for ref, v in same.items() if ref != hit['ref'] and v[0] != best[1] and not (hit['ref'] in news and ref in news and news[ref][:10] < news[hit['ref']][:10])]
    return f"“{text.rstrip('.')}.”\nKaynak: {hit['kaynak']}{', ' + hit['yer'] if hit['yer'] else ''}{note}{link}{_uyusma(db, kind, message, text, hit['derece'], others)}"


_GUNDEM = re.compile(r'\b(?:gundem(?:i|de|deki\w*|imiz\w*)?|haberler(?:i|de|deki)?|haberi(?= var)|(?:son|yeni|bugunku|guncel|baska|ne) haber|son dakika)\b')
_GUNDEM_SORU = re.compile(r'\b(?:ne|neler|nedir|nasil|hangi\w*|var|yok|mi|ne oluyor|oluyor|oldu|olmus|bitiyor|konusuluyor|konusulan\w*|anlat|soyle|ozetle|goster|oku|getir|bugun\w*|dun\w*|bu|hafta\w*|sabah|aksam|'
                          r'son|yeni|guncel|baska|dakika|haber\w*|gelisme\w*|dunya(?:da)?|turkiye\w*|ulke\w*|kasada\w*|misin|bir|sey|seyler|onemli|ve|su|an|aralar\w*)\b')
GUNDEM_SATIR = 5
HABERLER = 'Kasadaki son haberler:'


def gundem(db, message):
    """"Gündemde ne var?", "ekonomi haberlerinde ne var?" → Araştırmacı'nın ayırdığı, kasadaki son haberler; kaynağı ve günüyle.
    Konusu söylenmişse yalnız onu anan haber; uyan haber yoksa ''."""
    import anlama
    import trust_system
    low = ' '.join(_DOLGU.sub(' ', _kat(re.sub(r"['’](?=\w)", ' ', str(message)))).split())
    if not _GUNDEM.search(low) or _YORUM.search(low) or _YAKINIM.search(anlasilir(message)) or len(low.split()) > 9 or not (soru_mu(message) or len(low.split()) <= 3):
        return ''
    topic = [w for w in _GUNDEM_SORU.sub(' ', _GUNDEM.sub(' ', low)).split() if len(w) > 2 and w not in hatirlama.SORU_SOZU]
    has = db.execute("SELECT 1 FROM sqlite_master WHERE name='source_events'").fetchone()
    lines, seen = [], set()
    for r in db.execute("SELECT k.ref,k.ad,k.url,k.created,p.metin FROM kasa_kaynak k JOIN kasa_parca p ON p.ref=k.ref AND p.sira=0 "
                        "WHERE k.tur='haber' AND (k.gecerli='' OR k.gecerli>=?) ORDER BY k.created DESC LIMIT 200", (_simdi().date().isoformat(),)):
        mark = _kat(r['ad'])
        words = _kat(re.sub(r"['’]\w+", ' ', f"{r['ad']} {r['metin']}")).split() if topic else ()
        if mark in seen or not all(any(anlama.ayni(t, w) for w in words) for t in topic) or trust_system.dini_hukum(r['ad']) or not _dizesiz(db, r['ad']):
            continue
        seen.add(mark)
        said = has and db.execute('SELECT publisher FROM source_events WHERE id=?', (r['ref'].partition(':')[2],)).fetchone()
        source = said and said[0] or re.sub(r'^https?://(?:www\.)?([^/]+).*', r'\1', r['url'] or '')
        lines.append(f"- {studio.clip(r['ad'], 180)} ({' · '.join(x for x in (source, _gun(r['created'])) if x)})" + (f"\n  {r['url']}" if r['url'] else ''))
        if len(lines) == GUNDEM_SATIR:
            break
    return HABERLER + '\n' + '\n'.join(lines) if lines else ''


_SIRALI = re.compile(r'(?:su |bu |o )?(ilk|birinci|ikinci|ucuncu|dorduncu|besinci|sonuncu|son)(?:s?[iu])?(?:n[iu]n?|yi|nde)? ?(?:(?:haber|makale|yayin)\w* )?'
                     r'(?:(?:anlat|ac|acikla|ozetle|goster|oku|soyle|getir)(?:sana|sene|[aei]?r ?misin|yin|in)?|ne (?:diyor\w*|anlatiyor\w*|yaziyor\w*|var)|nedir)')


def siradaki(db, message):
    """Az önce saydığı haber ya da yayınlardan biri: "ikincisini anlat" yeni iş değildir; kasadaki metni ve bağlantısı gelir."""
    import trust_system
    found = _SIRALI.fullmatch(' '.join(_DOLGU.sub(' ', _kat(message)).split()))
    # Liste hemen önceki cevapta ya da listeden bir şey sorulmuşsa ("ikincisini anlat", ardından "ilkini anlat") onun önündedir.
    said = found and db.execute("SELECT message,answer FROM meczup_conversation WHERE mode!='bildirim' AND answer!='' ORDER BY created DESC,rowid DESC LIMIT 4").fetchall() or []
    last = None
    for r in said:
        if r['answer'].startswith((HABERLER, YAYIN)):
            last = (r['answer'],)
            break
        if not _SIRALI.fullmatch(' '.join(_DOLGU.sub(' ', _kat(r['message'])).split())):
            break
    if not last:
        return ''
    links = re.findall(r'(?m)^  (https?://\S+)$', last[0])
    at = {'ilk': 0, 'birinci': 0, 'ikinci': 1, 'ucuncu': 2, 'dorduncu': 3, 'besinci': 4}.get(found.group(1), len(links) - 1)
    if not 0 <= at < len(links):
        return f'{len(links)} tane saymıştım.'
    r = db.execute('SELECT k.ad,k.tur,p.metin FROM kasa_kaynak k JOIN kasa_parca p ON p.ref=k.ref AND p.sira=0 WHERE k.url=? ORDER BY length(p.metin) DESC', (links[at],)).fetchone()
    body = _dizesiz(db, studio.clip(r['metin'].partition('\n')[2].strip(), 900)) if r else ''
    if not body or trust_system.dini_hukum(body):
        return f"Bunun kasada yalnız adı var; ayrıntısı bağlantıda:\n{links[at]}"
    return f"“{studio.clip(r['ad'], 200)}”\n{body}\n{links[at]}"


_NASIL = re.compile(r'\bnasil (?:yap|ol|ed|et|bak)\w*')
YAZIMIZ = 'Kendi yazımızda şöyle geçiyor:'
_ELESTIRI = re.compile(r'\bnasil (?:olmus|oldu|bul\w*|gid\w*|gecti|sin\w*)\b|\b(?:yazi|metin|metn|is|eser)(?:m|miz|mizi|yi|si|sini)\b')


def kendi_yazimiz(db, message, *, dosyalar=True):
    """Başka kaynak bulunamayınca: bu konuda onayladığın bir yazımız varsa ilgili yeri, kendi yazımız olduğunu söyleyerek. Yazı o
    konunun yazısı olmalı (sorunun sözlerinin en az yarısı adında); şiir ve öykü bilgi vermez."""
    import acik_veri
    import trust_system
    low = work_context.folded(hatirlama.su(message))
    kind = _tur(low) or 'nasıl'
    if _YORUM.search(re.sub(r'\b(?:neden|niye|nicin)\b', ' ', low)) or _ELESTIRI.search(low) or _OLAY.search(low):
        return ''
    asked = _NASIL.sub(lambda m: ' bakim' if m.group().split()[1].startswith('bak') else ' ', low)
    stems, marks, best = hatirlama.aranan(asked), _kisalar(message), None
    if not stems:
        return ''
    for order, hit in enumerate(hatirlama.kasa(db, asked, dosyalar=dosyalar, limit=10)):
        name = hatirlama._kelimeler(hit['ad'])
        in_name = [s for s in stems if hatirlama.gecer(s, name)]
        if hit['tur'] != 'sonuc' or len(in_name) * 2 < len(stems) or acik_veri._KURMACA.search(work_context.folded(hit['ad'])) or marks - _kisalar(hit['ad'] + ' ' + hit['metin']):
            continue
        said = _cumleler(re.sub(r'(?m)^\s*#+.*$|\*\*|^\s*[-*•]\s+', ' ', hit['metin']))
        for at, sentence in enumerate(said):
            words = hatirlama._kelimeler(sentence)
            inside = [s for s in stems if hatirlama.gecer(s, words)]
            if not inside or len(set(inside) | set(in_name)) < len(stems) or kind not in ('nasıl', 'düz', 'tanım') and not _cumle_uyar(kind, sentence, low):
                continue
            value = (len(inside), -order, -at)
            if best is None or value > best[0]:
                best = (value, said[at:at + (3 if kind in ('nasıl', 'düz', 'tanım') else 1)], hit)
    if not best:
        return ''
    _, said, hit = best
    text = _dizesiz(db, studio.clip(' '.join(s.rstrip('.') + '.' for s in said), 520))
    if not text or trust_system.dini_hukum(text):
        return ''
    day = db.execute('SELECT created FROM kasa_kaynak WHERE ref=?', (hit['ref'],)).fetchone()[0]
    return f"{YAZIMIZ} “{text.rstrip('.')}.”\n(“{hit['ad']}”, {_gun(day)}. Bizim yazdığımız metin; doğrulanmış bilgi değil.)"


def _olculer(kind, sentence, message):
    """Cümlenin sorulan sayıları: 'zaman' sorusunda yıllar ve günler, 'sayı' sorusunda miktarlar (yanında duran yıl değil)."""
    low, asked = work_context.folded(sentence), set(re.findall(r'\d+', str(message)))
    if kind == 'zaman':
        return {float(y) for y in re.findall(r'\b(?:1\d|20)\d\d\b', low) if y not in asked}
    out = []
    for m in re.finditer(r'\d[\d.]*(?:,\d+)?(?: (bin|milyon|milyar)\b)?', low):
        raw = m.group().split()[0].rstrip('.')
        if raw not in asked:
            value = float(re.sub(r'\.(?=\d{3}(?:\D|$))', '', raw).replace(',', '.')) if raw.count('.') <= 1 or re.fullmatch(r'\d{1,3}(?:\.\d{3})+(?:,\d+)?', raw) else 0
            out.append((value * {'bin': 1e3, 'milyon': 1e6, 'milyar': 1e9}.get(m.group(1), 1), bool(m.group(1)) or '.' in raw or not 1000 <= value <= 2100))
    return {v for v, sure in out if v and (sure or not any(s for _, s in out))}


def _uyusma(db, kind, message, text, rank, others):
    """GEL-027 §4.4: sayı ve tarih sorusunda kasadaki öteki kaynaklar aynı şeyi mi söylüyor? (0 token) Dayanağı daha zayıf olanın
    (haber) sayısı gösterilmez, yalnız başka söylediği yazılır (B3); aynı derecedekinin sözü gösterilir."""
    mine = _olculer(kind, text, message) if kind in ('sayı', 'zaman') else set()
    if not mine:
        return ''
    share = .03 if re.search(r'\b(?:yaklasik|civari\w*|kadar|asagi yukari)\b', work_context.folded(text)) else .01
    near = (lambda a, b: a == b) if kind == 'zaman' else (lambda a, b: abs(a - b) <= share * max(a, b))
    agree, against = 0, []
    for said, source, level in others:
        found = _olculer(kind, said, message)
        if found and any(near(a, b) for a in mine for b in found):
            agree += 1
        elif found:
            against.append((said, source, bilgi_kasasi.SIRA[level] > bilgi_kasasi.SIRA[rank]))
    if not against:
        return f'\nKasadaki {agree} kaynak daha aynısını söylüyor.' if agree else ''
    count = f'Kasadaki {agree + len(against) + 1} kaynağın {agree + 1} tanesi bunu söylüyor, ' if agree else ''
    equal = next((x for x in against if not x[2]), None)
    if not equal:
        kinds = ', '.join(dict.fromkeys(source.split(' · ')[0] for _, source, _ in against))
        return f"\n{count or 'Kasada '}{len(against)} {'tanesi' if agree else 'kaynak'} ({kinds}) başka söylüyor; dayanağı daha zayıf olduğu için bunu öne aldım."
    shown = _dizesiz(db, studio.clip(' '.join(equal[0].split()), 260))
    lead = f'{count}{len(against)} tanesi başka' if agree else 'Kaynaklar çelişiyor; aynı derecede başka bir kaynak'
    return f'\n{lead}: “{shown.rstrip(".")}.” ({equal[1]})' if shown else ''


_ANLATILMAZ = re.compile(r'\b(?:kendin\w*|fikra\w*|bilmece\w*|gunun\w*|ruya\w*)\b')


# Atölye'nin kendi hâli ve az önceki konuşma: ansiklopediye değil, kendi kaydına bakılır. Tek başına "model", "onay", "yedek"
# yetmez ("dil modeli nedir?" genel sorudur); yanında o anki bir hâl ya da "az önce" olmalı.
_SEYLER = (r'(?:model|gemini|helium|hydrogen|flash|kota|baglanti|internet|uygulama|ekran|sohbet|bildirim|yedek|gece yedeg|cevab|cevap|yanit|mesaj|anahtar|'
           r'tablet|panel|onay|kart|paylasim|gonderi|taslak|tarama)\w*')
_HALLER = (r'(?:cevap|yanit|calis\w+|bagli\w*|acik|kapali|dolu|doldu|bitti|koptu|kopuk|coktu|gelmi\w+|geldi|geliyor|gitti|gitmi\w+|alindi|alinmi\w+|kesil\w+|kaldi|'
           r'yavas\w*|gec|takil\w+|dur(?:du|mus|uyor)|duzel\w+|bozul\w+|bekliyor|bekleyen|kullaniliyor|kullaniyor\w*|hangisi|var|yok|yaz(?:ild|ilmi)\w+|ver(?:iyor|miyor|medi|di))')
_KENDIMIZ = re.compile(r'\b' + _SEYLER + r'\b(?:\s+\w+){0,4}?\s+' + _HALLER + r'\b|^(?:hala |neden |niye |su an(?:da)? |simdi )*(?:cevap|yanit) (?:\w+ )?(?:gel|ver|yok)\w*|'
                       r'\bhangi model\w*(?: \w+)?\s*\??$|\b(?:az once|az evvel|biraz once|demin\w*|son (?:mesaj|cevab|cevap|yanit)\w*)\b')
_BASKASI = re.compile(r'\b(?:nedir|ne demek\w*|kimdir|ne ise yarar|nasil (?:\w+ )?\w+[iu][lnr][iu]?r?|(?:dunya|turkiye|ulke|sehir|insan|hayvan|araba|ucak|telefon)\w*)\b')
_MODEL_HALI = re.compile(r'\b(?:model\w*|gemini\w*|helium|hydrogen|kota\w*)\b')


def kendimiz(message):
    """Söz Atölye'nin o anki hâlini, onayları ya da az önceki konuşmayı mı soruyor?"""
    import atolye_bilgisi
    low = work_context.folded(re.sub(r"['’]", '', str(message))).strip()
    return atolye_bilgisi.soruyor(message) or len(low.split()) <= 9 and bool(_KENDIMIZ.search(low)) and not _BASKASI.search(low)


def modeli_soruyor(message):
    low = work_context.folded(message)
    return kendimiz(message) and bool(_MODEL_HALI.search(low)) and bool(re.search(
        r'\b(?:cevap|yanit|calis\w+|bagli|dolu|doldu|bitti|coktu|gelmi\w+|duzel\w+|acil\w+|yavas\w*)\b', low))


def model_durumu(message, bagli=True):
    """"Hâlâ cevap vermiyor mu model?", "kota doldu mu?" → son çağrıların kaydından cevap (0 token)."""
    import model_hali
    return model_hali.cumle(bagli) if modeli_soruyor(message) else ''


def _genel(db, message, acik=False):
    """Açık kaynağa sorulabilecek genel bilgi sorusu mu? Kişiye, kayda, esere, zamana bağlı söz dışarı çıkmaz. ``acik``: model
    açık; anlatılacak ("nasıl", "anlat") ve zamanla değişen genel konu da aranır."""
    import acik_veri
    import kitap_metni
    import tekrar
    low = work_context.folded(message)
    if kendimiz(message):
        return False
    if not soru_mu(message) or not (_tur(low) or acik and re.search(r'\bnasil\b', low)) or _YAKINIM.search(anlasilir(message)):
        return False
    ister = '?' not in str(message) and _ISTER.search(low.rstrip(' .!'))
    if ister and acik and not acik_veri._KURMACA.search(low) and not _ANLATILMAZ.search(low):
        ister = None
    if re.search(r'\b\w{2,}(?:[ae]c[ae][kg]\w*|m[iu]st[iu]\w*|yordu\w*|[ae]y[iu]m|s[ae][mk]|[ae]l[iu]m)\b', work_context.folded(message)) or ister:
        return False  # "olacaktı", "almıştık", "ne pişirsem", "anlat": bizim işimiz ya da istek
    if tekrar.ozel(db, message, degisen=not acik) or kitap_metni.tasiyor(db, message):
        return False
    # "Matbaa toplantısı ne zaman?": sahibin sözünde ya da dosyasında geçen bir konu büyük ihtimalle bizim işimizdir.
    ours = _tur(work_context.folded(message)) in ('zaman', 'kim', 'düz') and (
        any(not soru_mu(h['tur']['message']) and set(hatirlama.aranan(message)) - h['eksik'] - {'zzyil'} for h in hatirlama.bul(db, message, limit=6, kim='sahip'))
        or any(h['tur'] not in (*bilgi_kasasi.PUBLIC_KINDS, bilgi_kasasi.CEVAP) for h in hatirlama.kasa(db, message)))
    return not ours


def _disari(message):
    """Açık kaynakta aranacak sözler; adı ayıran kısa söz de ("Dünya su günü", "C vitamini", "II. Dünya Savaşı")."""
    text = re.sub(r"['’`´]\w+", ' ', str(message))
    return [m.group() for m in re.finditer(r'\w+', text) if hatirlama.soz_mu(m.group()) or m.group().lower() == 'su' and hatirlama._SU.match(text, m.start())
            or re.fullmatch(r'(?!O$)[A-ZÇĞİÖŞÜ]{1,2}|\d{1,2}', m.group())]


def acik_kaynak(database, message, arama=None):
    """Konuyu Vikipedi'de arar, bulduğunu kasaya yazar. Uzun sürerse beklenmez; arama arkada biter, sonra kasadadır."""
    import acik_veri
    words = _disari(message)[:4]
    if not words:
        return
    if arama:
        return arama.ansiklopedi(database, words)
    work = threading.Thread(target=_ara, args=(acik_veri, database, words), daemon=True, name='acik-soru')
    work.start()
    work.join(ACIK_SANIYE + 4)


def _ara(acik_veri, database, words, kapilar=()):
    import sqlite3
    try:
        acik_veri.ara(database, kapilar or acik_veri.ANSIKLOPEDI, words, seconds=ACIK_SANIYE)
    except (OSError, ValueError, RuntimeError, sqlite3.Error):
        pass  # kaynağa ulaşılamadı: bilmiyorum denir, sonra yeniden bakılır


_YAYIN_SOR = re.compile(r'\b(?:bilimsel|akademik)\b|\b(?:makale|literatur|yayin|arastirma|calisma|tez)(?:ler|lar)?(?:i|in|si|yi)?\b(?= (?:var|bul|ne|hangi|goster|soyle|oner))')
_YAYIN_SOR2 = re.compile(r'\b(?:hangi|kac|ne gibi) (?:\w+ )?(?:makale|arastirma|calisma)\w* (?:var|yapil\w*|yayimlan\w*)|\bne(?:ler)? arastiril(?:mis|di)\w*|'
                         r'\b(?:makale|literatur)(?:ler|lar)?\w* (?:neler|oner\w*|tara\w*|varsa)\b')
_YAYIN_DOLGU = re.compile(r'\b(?:bilimsel|akademik|makale\w*|literatur\w*|yayin\w*|arastir\w*|calisma\w*|tez\w*|yapil\w*|yayimlan\w*|oner\w*|tara\w*|varsa|konu\w*|hakkinda|uzerine|konusunda|ilgili|var|yok|m[iu]|bul\w*|goster\w*)\b')


def yayin_sorusu(low):
    """Yayın mı isteniyor ("uyku üzerine makale var mı?", "bu konuda ne araştırılmış?")?"""
    return _YAYIN_SOR.search(low) or _YAYIN_SOR2.search(low)


def makaleler(database, message, arama=None):
    """Ansiklopedide cevabı çıkmayan genel soruda akademik kapılar (OpenAlex, Crossref, arXiv): (yayın listesi, istenen bu muydu).
    Yayının ne dediğini Meczup söylemez; adını, yılını ve bağlantısını verir."""
    import acik_veri
    import kitap_metni
    import tekrar
    import trust_system
    low = work_context.folded(message)
    if re.search(r'\b(?:farz|haram|helal|caiz|gunah|sevap|vacip|mekruh|mubah)\w*\b', low):
        return '', False  # dinî hüküm sorusu: yayın adıyla da cevap verilmez
    asked, topic = bool(yayin_sorusu(low)), ' '.join(_YAYIN_DOLGU.sub(' ', low).split())
    words = _yayin_sozleri(message)
    with database() as db:
        general = not _YAKINIM.search(anlasilir(message)) and not tekrar.ozel(db, topic) and not kitap_metni.tasiyor(db, message) if asked else \
            _tur(low) in ('sebep', 'düz') and _genel(db, message, acik=bool(arama))
    if not words or not general:
        return '', asked
    if arama:
        arama.yayin = asked
        if arama.disari:
            arama.akademi(database, words)
        with database() as db:
            return _kasadaki_yayin(db, words), asked
    kapilar = ('crossref', 'arxiv', 'openalex')  # OpenAlex'in anahtarsız günlük payı küçük: en sonda
    work = threading.Thread(target=_ara, args=(acik_veri, database, words, kapilar), daemon=True, name='akademik-soru')
    work.start()
    work.join(ACIK_SANIYE + 4)
    with database() as db:
        return _kasadaki_yayin(db, words), asked


def _yayin_sozleri(message):
    return [w for w in _disari(message) if not _YAYIN_DOLGU.fullmatch(work_context.folded(w))][:4]


def _kasadaki_yayin(db, words):
    """Kasadaki yayınlardan konusu bu olanlar: sorulan sözlerin hepsi yayının adında, özetinde ya da arandığı konuda geçer."""
    import trust_system
    stems, lines, seen = hatirlama.aranan(' '.join(words)), [], set()
    if not stems:
        return ''
    for r in db.execute("SELECT k.ad,k.url,k.konu,p.metin FROM kasa_kaynak k JOIN kasa_parca p ON p.ref=k.ref AND p.sira=0 "
                        "WHERE k.tur IN ('crossref','arxiv','openalex') ORDER BY k.konu=? DESC,k.updated DESC", (' '.join(words),)):
        mark = work_context.folded(r['ad'])
        if mark in seen or not _hepsi(stems, f"{r['ad']} {r['konu']} {r['metin']}") or not _dizesiz(db, r['ad']) or trust_system.dini_hukum(r['ad']):
            continue
        seen.add(mark)
        year = re.search(r'\((\d{4})\)', r['metin'].splitlines()[0])
        lines.append(f"- {studio.clip(r['ad'], 160)}{f' ({year.group(1)})' if year else ''}{' · ön baskı' if 'arxiv.org' in r['url'] else ''}\n  {r['url']}")
        if len(lines) == 3:
            break
    return YAYIN + '\n' + '\n'.join(lines) if lines else ''


YAYIN = 'Bu konuda bulduğum yayınlar (ne dediklerini henüz okumadım):'


# ------------------------------------------------------------------ modelin cevabından kalan (GEL-027 §4.2, 4. kanal)

_KISISEL_SOZ = re.compile(r'\b(?:sen|sana|seni\w*|ben|bana|bence|sence|biz\w*|istersen\w*|dilersen\w*|galiba|sanir\w*|muhtemelen|belki|\w+(?:abilirim|ebilirim|ayim|eyim))\b')


def ogren(database, message, answer):
    """Modelin genel bilgi sorusuna verdiği cevaptan en çok üç kısa cümle kasaya girer; bağlantı yazdıysa kaynağıyla, yazmadıysa
    "doğrulanmalı" diye. Kişiye, kayda, esere, zamana bağlı soru; görüş; dinî hüküm; kasadan alınmış cevap saklanmaz."""
    import tekrar
    import trust_system
    low, text = work_context.folded(message or ''), str(answer or '')
    if len(text) < 20 or tekrar._BILMIYOR.search(work_context.folded(text)) or _YORUM.search(re.sub(r'\b(?:neden|niye|nicin)\b', ' ', low)) or not _tur(low):
        return 0
    stems, link = hatirlama.aranan(message), re.search(r'https://[^\s)\]]+', text)
    with database() as db:
        if not stems or not _genel(db, message):
            return 0
        plain = work_context.folded(text)
        if any(len(h['ad']) > 3 and h['tur'] != bilgi_kasasi.CEVAP and (work_context.folded(h['ad']) in plain and work_context.folded(h['kaynak'].split(' · ')[0]) in plain)
               for h in hatirlama.kasa(db, message)):
            return 0  # kaynağı zaten kasada
        kept = []
        for sentence in _cumleler(re.sub(r'https?://\S+', ' ', text)):
            words = hatirlama._kelimeler(sentence)
            if len(sentence) <= 260 and not re.match(r'(?:kaynak|bkz|bak)\b', words[0] if words else 'bak') and not soru_mu(sentence) and not _KISISEL_SOZ.search(work_context.folded(sentence)) and not trust_system.dini_hukum(sentence) \
                    and (kept or any(hatirlama.gecer(s, words) for s in stems)) and _dizesiz(db, sentence):
                kept.append(sentence.rstrip('.') + '.')
            if len(kept) == 3:
                break
        if not kept:
            return 0
        names = [w for w in re.findall(r'\b[A-ZÇĞİÖŞÜ]\w+', re.sub(r"['’`´]\w+", ' ', str(message))) if hatirlama.soz_mu(w)]
    import hashlib
    ref = 'cevap:' + hashlib.sha256(' '.join(sorted(tekrar._iz(message))).encode()).hexdigest()[:32]
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        bilgi_kasasi.yaz(db, ref, bilgi_kasasi.CEVAP, [(_gun(studio.stamp()), ' '.join(kept) + (f' {link.group().rstrip(".,;")}' if link else ''))],
                         ad=' '.join(names), url=link.group().rstrip('.,;') if link else '', konu=' '.join(hatirlama._sozler(message)), imza='1')
    return len(kept)


# ------------------------------------------------------------------ cevap

_NE_BEKLIYOR = re.compile(r'(?:(?:peki|ee|simdi|su an|hala|bende|benden) )*(?:ne|neler|kim|hangisi|hangi isler)(?: var)? (?:bekliyor|bekleyen|duruyor|kaldi)(?: var)?|bekleyen(?: bir sey)? var mi|ne durumda(?:yiz)?')


def _bul(database, message, onceki, dosyalar, arama=None):
    """(metin, tam mı). Sıra: kayıt → gündem → rakam → kasa → açık kaynak → Meczup'un eski cevabı → kendi yazımız → akademik yayınlar.
    ``arama`` (``cevap_sirasi.Arama``): model açık. Sıra aynıdır; anlatılacak ya da tam uymayan "tam" sayılmaz, dış aramalar onun
    süresini paylaşır."""
    import cikarim
    import kiyas
    import oda_verisi
    import tekrar
    with database() as db:
        text = '' if not arama else model_durumu(message)
        if text:
            return text, True
        text = kiyas.donem(db, message)
        if text:
            return text, not _YORUM.search(work_context.folded(message))
        text = kiyas.izlenme(db, message) or kiyas.sinir(db, message) or cikarim.birlestir(db, message)
        if text:
            return text, True
        import atolye_bilgisi
        text = atolye_bilgisi.hal_cevabi(db, message) or eserler(db, message) or biten_isler(db, message) or tekrar.durum(
            db, 'bekleyen işler neler?' if not arama and _NE_BEKLIYOR.fullmatch(_kat(message).strip(' ?!.')) else 'süren işler neler?' if re.fullmatch(r'(?:sen )?(?:su an(?:da)? |simdi )?ne(?:ler)? yapiyorsun', _kat(message)) else message) or is_durumu(db, message)
        if text:
            return text, True
        text = karar(db, message)
        if text:  # model açıkken karar ancak sorulunca cevaptır ("Barış Manço kimdir?" kararı sormaz)
            import memory_layers
            return text, not arama or bool(re.search(memory_layers.DECISION_QUESTION, _kat(message)))
        comment = bool(_YORUM.search(work_context.folded(message)))
        if not oda_verisi.konusu(db, message, adlar=False):  # yalnız bir ad geçiyor ("Pelikan Otel’in müdürü kimdi?"): önce söylediğin
            text = konusma(db, message)
            if text:
                return text, not (arama and (arama.anlat or arama.evet_hayir))
        text = gundem(db, message) or yayin_sorusu(work_context.folded(message)) and _kasadaki_yayin(db, _yayin_sozleri(message))
        if text:
            return text, True
        text = rakam(db, message) or oda_verisi.soruya(db, message, onceki)
        if text:
            return text, not comment and not (arama and 'kaydında bununla ilgili bir şey yok' in text and not oda_verisi._BIZIM.search(_kat(message)))
        text = konusma(db, message) or _esinden(db, message) or ('' if arama else tekrar.eski_cevap(db, message))
        if text:
            return text, not (arama and (arama.anlat or arama.evet_hayir))
        if re.search(r'\bsence\b', work_context.folded(message)) or arama and not arama.disari:
            return '', False  # görüş soruluyor: kasadaki bilgi onun cevabı değildir
        # Kişiye ya da konuşmanın gidişine bakan soruya ("sen günde kaç saat uyursun?") ansiklopedi cümlesi cevap değildir.
        text = '' if arama and (arama.anlat or tekrar.kisisel(message)) else kasadan(db, message, dosyalar=dosyalar)
        # Model açıkken tek konu sözü ("başkenti neresi?") yetmez: neyin başkenti olduğu bir önceki sözdedir.
        full = not arama or _tur(work_context.folded(message)) == 'tanım' or len(hatirlama.aranan(message)) > 1 and not arama.evet_hayir
        if text and full:
            return text, True
        general = _genel(db, message, acik=bool(arama))
    if arama:
        arama.genel = general
        if text:  # kasada var ama tam uymuyor: kaynağıyla modele
            return '', False
    if general:
        if arama and arama.anlat:
            arama.akademi(database, _disari(message)[:4])
            return '', False
        acik_kaynak(database, message, arama)
        with database() as db:
            text = kasadan(db, message, dosyalar=dosyalar) or ('' if arama else kasadan(db, message, dosyalar=dosyalar, kendi=True))
        if text:
            return text, full
    if not yayin_sorusu(work_context.folded(message)):
        with database() as db:
            text = kendi_yazimiz(db, message, dosyalar=dosyalar)
        if text:
            return text, not arama
    text, asked = makaleler(database, message, arama)
    return text, asked


def _esinden(db, message):
    """"Deniz nerede oturuyor?" ← "yeğenim İzmir'de oturuyor" + "yeğenimin adı Deniz"."""
    import cikarim
    for said, why in cikarim.esleri(db, message):
        text = konusma(db, said)
        if text:
            return f'{text}\n({why.rstrip(".")})'
    return ''


def cevap(database, message, neden, *, onceki='', dosyalar=True, yapistirilan=False, donebilir=True):
    """Model yokken Meczup'un cevabı: {'metin', 'sakla': sonra dönülecek mi ('karar': karar olup olmadığına
    bakılacak söz)}."""
    import cevap_sirasi
    low = work_context.folded(message or '').strip()
    why, when = NEDEN.get(neden, ('Sohbet kipi yerelde', ''))
    if _TESEKKUR.match(low) and len(low.split()) <= 5:
        return {'metin': 'Rica ederim.', 'sakla': False}
    with database() as db:
        text = cevap_sirasi.sayim(db, message)
    text = text or takvim(message) or kimlik(message) or hal(message, neden)
    if text:
        return {'metin': text, 'sakla': False}
    if re.match(r'iyi (?:geceler|aksamlar)|hosca kal|gorusuruz', low) and len(low.split()) <= 5:
        return {'metin': 'İyi geceler.' if 'gece' in low else 'İyi akşamlar.' if 'aksam' in low else 'Görüşürüz.', 'sakla': False}
    if _SELAM.match(low) and len(low.split()) <= 5:
        return {'metin': f"{'Günaydın' if low.startswith('gunaydin') else 'Buradayım'}. {why}; kayıtlarımdan ve bildiklerimden cevap veririm, uzun sohbet için modeli beklerim.", 'sakla': False}
    if len(low.split()) <= 2 and not yapistirilan:  # "altın", "dolar kuru"
        with database() as db:
            text = rakam(db, message)
        if text:
            return {'metin': text, 'sakla': False}
    donebilir = donebilir and neden != KIP
    if not yapistirilan and not soru_mu(message) and donebilir:
        with database() as db:
            decision = karar_gibi(message, db)
        if decision:
            return {'metin': f'Duydum, yazdım. {why}; bunun bir karar olup olmadığına {when[0].lower() + when[1:]} bakarım. Kararsa eklemeden '
                             'önce sana sorarım.', 'sakla': 'karar'}
    if not yapistirilan and not soru_mu(message) and donebilir and cevap_bekler(message):  # K9: yalnız sorusu değil, sözü de cevapsız kalmaz
        return {'metin': f'Duydum. {why}; {when[0].lower() + when[1:]} cevabını buraya yazarım.', 'sakla': 'söz'}
    if yapistirilan or not soru_mu(message):
        return {'metin': f'Duydum, yazdım. {why}; üstüne konuşmayı ' + (f'{when[0].lower() + when[1:]} sürdürürüz.' if when else 'modele bağlı kipte sürdürürüz.'),
                'sakla': False}
    text = son_konusulan(database, message)
    if text:
        return {'metin': text, 'sakla': False}
    text, whole = _bul(database, message, onceki, dosyalar)
    if text and whole:
        return {'metin': text, 'sakla': False}
    if text:
        what = 'Cevabını' if text.startswith(YAYIN) else 'Yorumunu'
        return {'metin': text + (f'\n\n{what} düşünüp döneceğim. {when} buraya yazarım.' if donebilir else ''), 'sakla': donebilir}
    if not donebilir:
        return {'metin': f'Bunu bilmiyorum; kayıtlarımda da yok. {why}.', 'sakla': False}
    opinion = _YORUM.search(low) and not re.search(r'\b(?:neden|niye|nicin)\b', low) or re.search(r'\bdaha (?:iyi|guzel|onemli|dogru)\b|\b\w+(?:[ae]y[iu]m|s[ae][mk]|[ae]l[iu]m)\b', low)
    head = 'Bunu düşünüp döneceğim.' if opinion else 'Buna sonra döneceğim.' if '?' not in low and _ISTER.search(low.rstrip(' .!')) else 'Bunu bilmiyorum, bakıp döneceğim.'
    return {'metin': f'{head} {why}; {when[0].lower() + when[1:]} cevabını buraya yazarım.', 'sakla': True}


# ------------------------------------------------------------------ "bakıp döneceğim"

def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS bekleyen_soru(
        id TEXT PRIMARY KEY, turn TEXT NOT NULL, soru TEXT NOT NULL, dahil INTEGER NOT NULL, durum TEXT NOT NULL,
        deneme INTEGER NOT NULL DEFAULT 0, hata INTEGER NOT NULL DEFAULT 0, siradaki TEXT NOT NULL, cevap TEXT NOT NULL DEFAULT '',
        created TEXT NOT NULL, tur TEXT NOT NULL DEFAULT 'soru', work TEXT NOT NULL DEFAULT '')""")  # durum: bekliyor · dondu · birakildi · kaldi
    have = {r[1] for r in db.execute('PRAGMA table_info(bekleyen_soru)')}
    for name, start in (('tur', 'soru'), ('work', '')):  # açık not 24: karar gibi duran söz de burada bekler
        if name not in have:
            db.execute(f"ALTER TABLE bekleyen_soru ADD COLUMN {name} TEXT NOT NULL DEFAULT '{start}'")


def _has(db):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE name='bekleyen_soru'").fetchone())


def _iso(moment):
    return moment.isoformat(timespec='microseconds')


def _ayni(db, message):
    import tekrar
    mark = tekrar._iz(message)
    return [r for r in db.execute("SELECT * FROM bekleyen_soru WHERE durum='bekliyor' ORDER BY created") if tekrar._iz(r['soru']) == mark] if _has(db) else []


def sakla(db, turn, message, *, dahil=True, now=None, tur='soru', work=''):
    """Soru (ya da karar gibi duran söz) sıraya girer; aynısı ikinci kez girmez, sıra doluysa en eskisi düşer."""
    now = now or datetime.now(timezone.utc)
    initialize(db)
    if _ayni(db, message):
        return False
    last = db.execute("SELECT id,soru FROM bekleyen_soru WHERE durum='bekliyor' AND tur='söz' ORDER BY created DESC LIMIT 1").fetchone() if tur == 'söz' else None
    if last and len(last['soru']) + len(str(message)) < 4000:  # ardı ardına söylenen sözlere tek cevap yazılır
        db.execute('UPDATE bekleyen_soru SET soru=? WHERE id=?', (last['soru'] + '\n' + str(message), last['id']))
        return True
    db.execute('INSERT INTO bekleyen_soru(id,turn,soru,dahil,durum,siradaki,created,tur,work) VALUES(?,?,?,?,?,?,?,?,?)',
               (studio.identifier(), turn, str(message)[:4000], int(bool(dahil)), 'bekliyor', _iso(now + timedelta(minutes=ARALIK[0])), _iso(now), tur, work))
    old = db.execute("SELECT id FROM bekleyen_soru WHERE durum='bekliyor' AND tur=? ORDER BY created DESC LIMIT -1 OFFSET ?", (tur, SIRA)).fetchall()
    db.executemany("UPDATE bekleyen_soru SET durum='kaldi' WHERE id=?", [(r[0],) for r in old])
    return True


def uyandir(db, now=None):
    """Model bağlandı ya da cevap verdi: bekleyen sorular hemen sıraya girer."""
    if _has(db):
        db.execute("UPDATE bekleyen_soru SET siradaki=? WHERE durum='bekliyor'", (_iso(now or datetime.now(timezone.utc)),))


def cevaplandi(db, message):
    """Sahip aynı soruyu yeniden sordu ve model cevapladı: ayrıca dönülmez. Model açık; ötekiler uyanır."""
    if not _has(db):
        return
    db.executemany("UPDATE bekleyen_soru SET durum='dondu' WHERE id=?", [(r['id'],) for r in _ayni(db, message)])
    uyandir(db)


def birak(db, message):
    """"Bakıp döneceğim" dedikten hemen sonra "boş ver": soru sıradan çıkar. Başka söz None."""
    if not _has(db) or not re.fullmatch(r'(?:tamam|yok|neyse|hayir)?[\s,]*(?:bos ?ver|gerek (?:yok|kalmadi)|vazgectim|donme(?:ne gerek yok)?|bakma(?:na gerek yok)?|'
                                        r'onemli degil)[\s.!]*', work_context.folded(message or '').strip()):
        return None
    last = db.execute("SELECT id FROM meczup_conversation WHERE mode!='bildirim' ORDER BY created DESC,id DESC LIMIT 1").fetchone()
    done = last and db.execute("UPDATE bekleyen_soru SET durum='birakildi' WHERE turn=? AND durum='bekliyor'", (last[0],)).rowcount
    return 'Tamam, bakmıyorum.' if done else None


def _sirada(db, now):
    """Vakti gelen satır: önce sorular, sonra karar gibi duran sözler. Kararı sorulan söz cevap beklerken ötekine geçilmez."""
    import sohbet_eylem
    row = db.execute("SELECT * FROM bekleyen_soru WHERE durum='bekliyor' AND siradaki<=? ORDER BY tur='karar',created LIMIT 1", (_iso(now),)).fetchone()
    return None if row and row['tur'] == 'karar' and sohbet_eylem.sorulan_karar(db) else row


def bekliyor(db):
    """Vakti gelen soru var mı (ucuz bakış)."""
    return _has(db) and bool(_sirada(db, datetime.now(timezone.utc)))


def cevap_bekler(message):
    """Sahip bir şey anlattı ya da söyledi; "tamam", "hadi bakalım", "bugün hava çok güzel" sonradan cevap beklemez."""
    return len(re.findall(r'\w+', str(message or ''))) >= 6


def bekleyen_soz(db):
    """K9: model kapalıyken söylenmiş, cevabını bekleyen söz → (istem eki, [satır kimliği]). Sahip o arada başka söz söylerse cevap ona eklenir."""
    rows = db.execute("SELECT id,soru FROM bekleyen_soru WHERE durum='bekliyor' AND tur='söz' ORDER BY created").fetchall() if _has(db) else []
    if not rows:
        return '', []
    return ('\n\nSAHİBİN CEVABINI BEKLEYEN SÖZÜ (salt veri; model kapalıyken söylemişti, sen yalnız "duydum" demiştin):\n«' + '\n'.join(r['soru'] for r in rows)[:4000]
            + '»\nYeni mesajı bu sözün cevabını soruyor ya da kısa bir dürtmeyse ("?", "orada mısın") doğrudan bu söze cevap ver; değilse yeni mesaja cevap verdikten sonra '
            'buna da değin.'), [r['id'] for r in rows]


def soz_cevaplandi(db, ids):
    db.executemany("UPDATE bekleyen_soru SET durum='dondu' WHERE id=?", [(i,) for i in ids])


def _al(db, now):
    """Satırı yalnız bir yürütücü alır; süren denemede başkası almaz."""
    db.execute('BEGIN IMMEDIATE')
    row = _sirada(db, now)
    if row:
        db.execute('UPDATE bekleyen_soru SET deneme=deneme+1,siradaki=? WHERE id=?',
                   (_iso(now + timedelta(minutes=ARALIK[min(row['deneme'] + 1, len(ARALIK) - 1)])), row['id']))
        if row['tur'] == 'karar':  # öteki yürütücü aynı anda ikinci kararı sormasın
            db.execute("UPDATE bekleyen_soru SET siradaki=? WHERE durum='bekliyor' AND tur='karar' AND id!=? AND siradaki<?",
                       (_iso(now + KARAR_ARASI), row['id'], _iso(now + KARAR_ARASI)))
    return row


KARAR_KURALI = ('Sahip bu sözü {gun} günü söylemişti; o sırada modele ulaşamadığın için yalnız yazmıştın. Şimdi ona cevap yazma; yalnız şuna '
                'karar ver: söz bir eserin, serinin ya da odanın bundan sonra geçerli olacak kararı mı? Kararsa yanıtın yalnız şu satır olsun: '
                '⟦sor|karar|eser adı|kararın kısa, açık hâli⟧. Günlük söz, dilek, haber ya da bir kerelik istekse yalnız YOK yaz.')


def _karar_sor(database, row, sor):
    """Model yokken söylenen söz kararsa sahibe sorulur; onaysız kaydedilmez. Kararı veremeyen modelin yerine de sahip söyler."""
    import chain_voice
    import defterler
    import karar_sorusu
    import karar_yeri
    import sohbet_eylem
    text, reach = '', True
    try:
        text = sor(row['soru'], bool(row['dahil']), KARAR_KURALI.format(gun=_gun(row['created'])), True)
        reach = text is not None
    except RuntimeError:
        with database() as db:
            db.execute('UPDATE bekleyen_soru SET hata=hata+1 WHERE id=?', (row['id'],))
        if row['hata'] + 1 < HATA:
            raise
        reach = None  # cevap gelmedi: karar mı değil mi, sahibe sorulur
    if reach is False and datetime.now(timezone.utc) - datetime.fromisoformat(row['created']) <= OMUR:
        return False
    found = next(((name, note) for _, kind, name, note in sohbet_eylem.parse_tags(text or '')[1] if kind == 'decision'), None)
    if not found and not reach:
        found = ('', studio.clip(' '.join(row['soru'].split()), 2000))
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        if db.execute('SELECT durum FROM bekleyen_soru WHERE id=?', (row['id'],)).fetchone()[0] != 'bekliyor':
            return False
        if found and sohbet_eylem.sorulan_karar(db):  # o arada başka bir karar soruldu: cevabı gelsin
            db.execute('UPDATE bekleyen_soru SET siradaki=? WHERE id=?', (_iso(datetime.now(timezone.utc) + KARAR_ARASI), row['id']))
            return False
        db.execute("UPDATE bekleyen_soru SET durum='dondu',cevap=? WHERE id=?", (found[1] if found else 'YOK', row['id']))
        if not found:
            return False
        name, note = found
        work = row['work'] if db.execute('SELECT 1 FROM works WHERE id=?', (row['work'],)).fetchone() else ''
        if not name and defterler.kapsam(row['soru']) == 'meczup':
            work = ''  # "bundan sonra her yazıda…": o an konuşulan esere yakıştırılmaz, hangisi olduğu sorulur
        place = karar_yeri.bul(db, row['soru'], name) or sohbet_eylem._hangi_eser(db, name, work, message=row['soru'], kind='decision')
        quoted = studio.clip(' '.join(row['soru'].split()), 300)
        title = sohbet_eylem._work_title(db, place['work']) if place['work'] else ''
        if not place['work'] and not place['soru']:
            place['soru'] = karar_yeri.soru(row['soru']) if defterler.kapsam(row['soru']) == 'meczup' else 'Hangi esere ekleyeceğimi de söyle.'
        elsewhere = place['work'].startswith((karar_yeri.SERI, karar_yeri.GENEL))
        where = karar_yeri.adi(place['work']) if elsewhere else f'“{title}” için ' if title else ''
        ask = f'Karar olarak ekleyeyim mi? {place["soru"]}' if place['soru'] else f'Bunu {where}karar olarak ekleyeyim mi?'
        key = 'karar:' + row['id']
        chain_voice.post(db, key, f'“{quoted.rstrip(".")}” demiştin. {ask}', limit=2000, kind=hatirlama.DONUS)
        turn = db.execute('SELECT id FROM meczup_conversation ORDER BY created DESC,rowid DESC LIMIT 1').fetchone()[0]
        sohbet_eylem.remember(db, 'meczup', turn, [{'kind': 'decision', 'work': place['work'], 'content': note,
                                                    'state': 'needs_work' if place['soru'] else 'asked', 'undo': {'soz': place['soz']}}])
        karar_sorusu.ac(db, turn, f'“{quoted.rstrip(".")}” demiştin. {ask}')  # açık not 33: Bugün'de ve telefonda da
    return True


def don(database, sor, now=None):
    """Arka plan turu: vakti gelen bir soruya bakar. ``sor(soru, dahil, kural)`` → modelin sahibe yazılacak cevabı; model
    kapalıysa ``None`` döner. Kilit tutulurken modele ve ağa çıkılmaz (A16). Döner: cevap yazıldı mı."""
    import chain_voice
    now = now or datetime.now(timezone.utc)
    with database() as db:
        row = _al(db, now)
    if not row:
        return False
    if row['tur'] == 'karar':
        return _karar_sor(database, row, sor)
    asked = datetime.fromisoformat(row['created'])
    rule = (f'Sahip bu soruyu {_gun(row["created"])} günü sormuştu; o sırada modele ulaşamadığın için “bakıp döneceğim” demiştin. '
            'Şimdi yalnız sorunun cevabını yaz; selam verme, gecikmeyi anlatma, yeni iş ya da kayıt açma.')
    if row['tur'] != 'soru':
        rule = (f'Sahip bu sözü {_gun(row["created"])} günü söylemişti; o sırada modele ulaşamadığın için cevap yazamamıştın. Şimdi o söze, konuşur gibi cevap yaz; '
                'selam verme, gecikmeyi anlatma, yeni iş ya da kayıt açma.')
    try:
        text = sor(row['soru'], bool(row['dahil']), rule, **({'gorsel': json.loads(row['work'])} if row['tur'] == 'gorsel' else {}))
    except RuntimeError as exc:  # zaman aşımı, boş cevap: istek işlenmiş (ücretlenmiş) olabilir; sonsuza kadar denenmez
        with database() as db:
            db.execute('BEGIN IMMEDIATE')
            db.execute('UPDATE bekleyen_soru SET hata=hata+1 WHERE id=?', (row['id'],))
            if row['hata'] + 1 >= HATA:
                db.execute("UPDATE bekleyen_soru SET durum='kaldi' WHERE id=? AND durum='bekliyor'", (row['id'],))
                chain_voice.say(db, 'meczup', 'donemedim:' + row['id'], f"“{studio.clip(' '.join(row['soru'].split()), 120)}” {'diye sormuştun' if row['tur'] == 'soru' else 'demiştin'}; modele "
                                f"{HATA} kez sordum, cevap alamadım ({str(exc).rstrip('.')[:120]}). İstersen yeniden sor.", kind=hatirlama.DONUS)
        raise
    modelden = bool(text)
    if not text:  # model hâlâ kapalı: ilk soruşta ağ yoktuysa kasa ve açık kaynak yine denenir
        with database() as db:
            general = row['tur'] == 'soru' and _genel(db, row['soru'])
        if general:
            acik_kaynak(database, row['soru'])
            with database() as db:
                text = kasadan(db, row['soru'], dosyalar=bool(row['dahil']))
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        if db.execute('SELECT durum FROM bekleyen_soru WHERE id=?', (row['id'],)).fetchone()[0] != 'bekliyor':
            return False  # o arada sahip bıraktı ya da cevabını aldı
        quoted = studio.clip(' '.join(row['soru'].split()), 120)
        if not text:
            if now - asked > OMUR:
                db.execute("UPDATE bekleyen_soru SET durum='kaldi' WHERE id=?", (row['id'],))
                chain_voice.say(db, 'meczup', 'donemedim:' + row['id'], f'“{quoted}” ' + ('diye sormuştun' if row['tur'] == 'soru' else 'demiştin') + '; bir haftadır modele ulaşamadım, cevabını '
                                'bulamadım. İstersen yeniden sor.', kind=hatirlama.DONUS)
            return False
        said = 'diye sormuştun' if row['tur'] == 'soru' else 'demiştin'
        chain_voice.post(db, 'donus:' + row['id'], f'“{quoted}” {said}.\n\n{text}', limit=12_000, kind=hatirlama.DONUS)
        db.execute("UPDATE bekleyen_soru SET durum='dondu',cevap=? WHERE id=?", (text, row['id']))
    if modelden and row['tur'] == 'soru':
        ogren(database, row['soru'], text)
    return True
