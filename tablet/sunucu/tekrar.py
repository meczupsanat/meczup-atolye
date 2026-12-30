"""B11 (ADR-030, 1; GEL-027) · Aynı bilgi için ikinci kez model harcanmaz (0 token).

* **Aynı iş** (``bul``): sahip daha önce yaptırdığı işi yeniden isterse Meczup eldekini gösterir, "yenisini hazırlayayım mı?"
  diye sorar; "evet" yeniden yaptırır. Aynı iş sürüyorsa ikincisi açılmaz, sorulur. Verisi değişen işte (bu ayın gideri,
  altın raporu, gündem) eldeki ancak aynı gün içinde geçerlidir.
* **Aynı soru** (``soru``): zamana, kayda ya da konuşmanın gidişine bağlı olmayan soruya Meczup'un verdiği cevap bir daha
  modelden istenmez; görüşü de değişmeden kalır. "Yeniden düşün" denirse model çağrılır.
* **İşlerin durumu** (``durum``): "bekleyen işim var mı?" kayıttan cevaplanır.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

import anlama
import chain_keeper
import hatirlama
import work_context
import workspace_tools as studio

NEDEN = 'Aynı iş daha önce yapıldı.'
SORU_GUN = 30
_DOLGU = frozenset('bir bana bize sana lutfen hemen simdi hadi haydi icin uzerine hakkinda konulu dair ustune ilgili ile ve ki de da '
                   'meczup artik su bakalim acaba peki ya sence'.split())
_GUNCEL = re.compile(
    r'\b(?:bugun\w*|dun(?:ku|den)?|yarin\w*|simdi\w*|su an\w*|bu (?:ay|hafta|yil|sene|sabah|aksam|gece|donem|sezon|mevsim)\w*|gecen \w+|'
    r'gelecek \w+|onumuzdeki \w+|haftalik|gunluk|aylik|yillik|son (?:durum|gelisme|haber|dakika|hafta|ay|gun|hal)\w*|guncel\w*|'
    r'gundem\w*|haber\w*|hava\w*|saat\w*|her (?:gun|hafta|ay|sabah|aksam|pazar\w*|sali|carsamba|persembe|cuma\w*)|20\d\d)\b')
_BAGLI = re.compile(r'\b(?:bu|su|o|bun\w+|sun\w+|on(?:u|un|a|da|dan|lar\w*)|bura\w*|ora\w*|boyle|oyle|ben\w*|biz\w*|sen|seni\w*|sana|sende\w*|'
                    r'hangisi\w*|digeri\w*|oteki\w*|ayni\w*|daha|baska\w*|devam\w*)\b')
# Bilgi ya da görüş sorusu ("… nedir", "neden …", "sence …?"). Kişiye, konuşmaya ya da Atölye'nin hâline bakan soru değildir.
_SORU = re.compile(r'\b(?:nedir|ne demek(?:tir)?|kimdir|neden|niye|nicin|ne ise yarar|nerededir|nasil \w+(?:[iu]l[iu]r|[iu]n[iu]r|l[iu]r|n[iu]r|[iu]s[iu]r|ar|er)|'
                   r'kac \w+|ne zaman \w+[dt][iu]|sence .+\?|m[iu]d[iu]r|m[iu](?=\s*\?*\s*$))(?!\w)')
_KISI = re.compile(r'(?:\w{2,}(?:y?[ae]y[iu]m|yor(?:sun\w*|uz|um)|(?:[fstkchp]t|[^fstkchp]d)[iu][kmn]|m[iu]s[iu]n\w*|[iu]m[iu]z\w*|s[iu]n(?:[iu]z)?|y?[ae]l[iu]m|m[iu]st?[iu]k)|'
                   r'(?:adin|yasin|sesin|kendin|merhaba|selam|gunaydin)\w*)')
_HALI = re.compile(r'\b(?:gidiyor|durum\w*|ol(?:du|mus|muyor)|var|yok|gelecek|cikiyor|kaldi|bitti|karar\w*|atolye\w*|meczup\w*|oda(?:lar\w*|n\w*|si\w*)?|bolum\w*|'
                   r'paragraf\w*|kita(?:si\w*|lar\w*)?|dize\w*|tempo\w*|eser\w*|is(?:ler\w*|im\w*|i|in)?|gorev\w*|yazi\w*|metin\w*|metn\w*|klip\w*|defter\w*)\b')
_BILMIYOR = re.compile(r'bilmiyorum|bilemiyorum|emin degil|kayitta yok|bilgim yok|erisemiyorum|ulasamadim|goremiyorum|bakip donecegim')
_YENISI = re.compile(r'(?:evet|olur|tamam)?[\s,]*(?:yeni(?:sini|den|si)?|tekrar\w*|bastan|bir daha|bir tane daha)(?:\s+(?:bir tane|yap\w*|yaz\w*|hazirla\w*|'
                     r'baslat\w*|olsun|istiyorum|isterim|lutfen))*[\s.!]*')
_EKLER = ('ta', 'ta', 'ta', 'da', 'ta', 'da', 'da', 'ta', 'de', 'de', 'da', 'ta')


def _kelimeler(text):
    low = re.sub(r"['’]\w+", '', work_context.folded(hatirlama.su(text)))
    return [w for w in re.findall(r'[a-z0-9]+', low) if w not in _DOLGU]


def _iz(text):
    """Sözün aynılığı: dolgu sözleri ve ekler çıkınca kalan kökler ("kedileri" ~ "kediler"); sayılar aynen."""
    return frozenset(w if w.isdigit() else w[:6] for w in _kelimeler(text))


def ne_zaman(stamp, now=None):
    import vade
    from oda_verisi import AYLAR
    now = now or datetime.now(timezone.utc)
    try:
        when = datetime.fromisoformat(str(stamp).replace('Z', '+00:00'))
    except ValueError:
        return 'daha önce'
    if now - when < timedelta(hours=1):
        return 'az önce'
    day, today = vade.today(when), vade.today(now)
    if day == today:
        return 'bugün'
    if (today - day).days == 1:
        return 'dün'
    return f'{day.day} {AYLAR[day.month - 1]}’{_EKLER[day.month - 1]}' + (f' ({day.year})' if day.year != today.year else '')


def _degisen(db, text):
    """Cevabı zamanla değişen söz: zaman bildiren ya da odaların kaydına (gider, izlenme, fiyat…) bakan."""
    import finance_desk
    import oda_verisi
    return bool(_GUNCEL.search(work_context.folded(text or ''))) or finance_desk.is_finance_message(text) \
        or any(room in oda_verisi.RAKAMLI for room in oda_verisi.konusu(db, text))


# ------------------------------------------------------------------ aynı iş

def bul(db, goal, work='', conversation='meczup', now=None):
    """Aynı işin sonuçlanmış ya da süren hâli: ``anlama.isler`` öğesi ya da None. Kendi konusu olmayan söz ("kapak
    hazırla") yalnız aynı eserde aynı iştir; "bunu çevir" her seferinde başka bir şeyi gösterir."""
    import vade
    mark = _iz(goal)
    if len(mark) < 2 or anlama.gosteriyor(goal) or re.search(r'\b(?:bun|sun|on)(?:u|lari)\b', work_context.folded(goal)):
        return None
    import oda_verisi
    if oda_verisi.kendi_isi(db, goal):
        return None  # kayıttan modelsiz gelir: her istenişte güncel hâli
    konulu = len(mark) > 2
    today = vade.today(now)
    for item in anlama.isler(db, conversation):
        if _iz(item['goal']) != mark or (item['work'] != work if work or not konulu else False):
            continue
        if item['round'] is None:
            return item  # sürüyor
        if _degisen(db, goal) and vade.today(datetime.fromisoformat(item['created'])) != today:
            return None
        return item
    if conversation == 'meczup':  # az önce alındı, planı kuruluyor ya da modele ulaşmayı bekliyor
        import owner_waiting
        for wait in owner_waiting.plan_waits(db):
            if _iz(wait['title']) == mark and (konulu or wait['work'] == work):
                return {'run': '', 'round': None, 'work': wait['work'], 'etiket': anlama.etiket(wait['title'])}
    return None


def isi_goster(db, item, message, conversation='meczup'):
    """Aynı işin cevabı: süreni söyler, sonuçlananı gösterir; ikisinde de yenisini sorar."""
    if item['round'] is None:
        import meczup_intent
        state = (meczup_intent.progress(db, item['run']) or {}).get('text') or 'sürüyor'
        return f"Bu işi zaten aldım: “{item['etiket']}” · {state.rstrip('.')}. Bir tane daha başlatayım mı?"
    found = chain_keeper.result(db, item['run'], item['round'])
    anlama.uygulandi(db, anlama._eylem(db, 'show', message, item, conversation, extra=''))  # "paylaş", "düzelt" artık buna
    ask = 'Yenisini hazırlayayım mı?' if conversation == 'meczup' else 'Yenisini istersen “yeniden yaz” de.'
    return f"Bunu {ne_zaman(item['created'])} yapmıştım. “{item['etiket']}”, son hâli:\n\n{chain_keeper.result_message(found)}\n\n{ask}"


def cevap(db, message):
    """Son turda "yenisini hazırlayayım mı?" diye sorulduysa: 'evet' · 'hayır' · None."""
    import meczup_intent
    offer = meczup_intent.pending_offer(db) if chain_keeper._has(db, 'meczup_chat_launches') else None
    last = db.execute("SELECT id FROM meczup_conversation WHERE mode!='bildirim' ORDER BY created DESC,id DESC LIMIT 1").fetchone()
    if not offer or offer['reason'] != NEDEN or not last or last[0] != offer['turn']:
        return None
    low = work_context.folded(message or '').strip()
    if _YENISI.fullmatch(low) or meczup_intent.affirmation(message):
        return 'evet'
    if anlama._HAYIR.fullmatch(anlama.kucuk(message).strip()) or re.search(r'\b(?:istem(?:iyorum|em|edim)|yeter\w*|kalsin|gerek yok)[\s.!]*$', low):
        meczup_intent.dismiss(db, offer['turn'])
        return 'hayır'
    return None


# ------------------------------------------------------------------ aynı soru

_YENIDEN = _iz('yeniden tekrar düşün düşünür müsün')  # "yeniden düşün, …": son söylediği geçerlidir


def kisisel(message):
    """Söz konuşanlardan birine ya da bir önceki söze mi bakıyor ("sen", "bana", "o", "gidiyoruz")?"""
    low = work_context.folded(hatirlama.su(message))
    return bool(_BAGLI.search(low)) or any(_KISI.fullmatch(w) for w in re.findall(r'\w+', low))


def ozel(db, message, degisen=True):
    """Söz kişiye, konuşmanın gidişine, Atölye'nin kaydına, bir esere ya da zamana mı bağlı? (genel bilgi sorusu değil)
    ``degisen=False``: zamanla değişen genel konu ("Merkez Bankası faiz kararı ne oldu?") özel sayılmaz; odaların kaydı sayılır."""
    low = work_context.folded(hatirlama.su(message))
    hali = re.sub(r'\bne ise yarar\b', '', low)
    if not degisen:
        import oda_verisi
        hali = re.sub(r'\b(?:durum(?:u|da)?|karar(?:i|ini)?|oldu)\b', ' ', hali)
        if any(room in oda_verisi.RAKAMLI and room != 'finance' for room in oda_verisi.konusu(db, message)):
            return True
    if kisisel(message) or _HALI.search(hali) or len(str(message)) > 300 or degisen and _degisen(db, message):
        return True
    return any(len(t) > 3 and t in low for t in (work_context.folded(r[0]) for r in db.execute('SELECT title FROM works'))) \
        or bool(anlama.an(message, anlama.isler(db))['bulunan'])  # bir eseri ya da getirdiği işi soruyor


def soru(db, message, now=None):
    """Meczup'un bu soruya daha önce verdiği cevap ya da ''. Kayda, zamana, konuşmanın gidişine bağlı soru her seferinde
    yeniden cevaplanır; "bilmiyorum" denen ve soruyla biten cevap da."""
    low = work_context.folded(message or '')
    mark = _iz(message)
    if not _SORU.search(low) or len(mark) < 2 or ozel(db, message):
        return ''
    found = _verilen(db, mark, now)
    return f"{found[0]}\n\n(Bunu {ne_zaman(found[1], now)} de konuşmuştuk; cevabım aynı. İstersen yeniden düşünürüm.)" if found else ''


def eski_cevap(db, message, now=None):
    """B9: model yokken aynı soruya daha önce verdiği cevap, görüş olsa da ("en güzel ışık hangisi?"); zamana ve kayda bağlı
    olan hariç. Gününü söyler, bugün düşünülmüş gibi sunmaz."""
    mark = _iz(message)
    found = _verilen(db, mark, now) if len(mark) >= 2 and not _degisen(db, message) \
        and not anlama.gosteriyor(message) and not _HALI.search(work_context.folded(message or '')) else None
    return f"{found[0]}\n\n(Bunu {ne_zaman(found[1], now)} de sormuştun; o zaman böyle demiştim.)" if found else ''


def _verilen(db, mark, now=None):
    """Aynı söze modelin verdiği son cevap ve günü; "bilmiyorum" denen, soruyla biten ya da işe dönen söz sayılmaz (None)."""
    since = ((now or datetime.now(timezone.utc)) - timedelta(days=SORU_GUN)).isoformat(timespec='microseconds')
    said = db.execute("SELECT id,message,answer,model,created FROM meczup_conversation WHERE mode IN ('gemini','gateway') AND created>=? "
                      "AND model NOT IN ('sonuc',?) ORDER BY created DESC LIMIT 3000", (since, KAYITTAN)).fetchall()
    if chain_keeper._has(db, 'bekleyen_soru'):  # B9: "bakıp döneceğim" deyip sonradan verdiği cevap
        said = sorted([*said, *db.execute("SELECT turn AS id,soru AS message,cevap AS answer,'' AS model,created FROM bekleyen_soru WHERE durum='dondu' AND tur='soru' "
                                          "AND cevap!='' AND created>=?", (since,))], key=lambda r: r['created'], reverse=True)
    for r in said:
        if _iz(r['message']) - _YENIDEN != mark:
            continue
        answer = str(r['answer'] or '').strip()
        if len(answer) < 20 or answer.endswith('?') or _BILMIYOR.search(work_context.folded(answer)) or db.execute(
                'SELECT 1 FROM meczup_chat_launches WHERE turn=?', (r['id'],)).fetchone():
            return None
        return answer, r['created']
    return None


KAYITTAN = 'Kayıttan'  # `model` sütunu: cevap modelden değil


# ------------------------------------------------------------------ işlerin durumu

_ISLER = re.compile(r'\b(?:bekleyen|suren|surmekte olan|devam eden|yarim(?: kalan)?|acik|duran|calisan|elindeki|onay\w* bekleyen)\s+(?:\w+\s+)?(?:is|gorev)(?:ler\w*|im\w*|in\w*|i)?\b|'
                    r'\b(?:is|gorev)(?:ler\w*|lerim\w*)\s+(?:ne (?:durumda|alemde|oldu)|nasil gidiyor|bitti mi)|\bbenden (?:ne|bir sey) bekliyor\w*|'
                    r'\bne(?:ler)? (?:uzerinde|uzerine) calisiyorsun|\bonayim[ia] (?:bekleyen|ne)')
# "Kaç onay bekliyor?", "onaylanacak bir şey kaldı mı?": üst çubuktaki onaylar ("noter onayı nedir?" değil).
_ONAYLAR = re.compile(r'\b(?:onay\w*|kart\w*)\b.*\b(?:bekl\w+|kaldi|var(?: m[iu])?|birik\w+)\b|\bbekleyen (?:kac |bir )?(?:onay|kart)\w*|\bkac (?:tane )?(?:onay|kart)\w*(?: var| bekl\w+| kaldi)?\s*\??$')
_SORAR = re.compile(r'\?\s*$|\b(?:var m[iu]|ne(?:ler)?|hangi\w*|kac\w*|goster\w*|soyle|say|listele)\b')


def durum(db, message):
    """"Bekleyen işlerim neler?", "Atölyede bir sorun var mı?" → kayıttan cevap; başka söz None."""
    import atolye_bilgisi
    low = work_context.folded(message or '')
    sorun = atolye_bilgisi.sorun_cevabi(db, message)
    if sorun:
        return sorun
    listele = atolye_bilgisi.bekleyeni_listele(message)
    onay = bool(_ONAYLAR.search(low)) or listele
    if not listele and (len(low.split()) > 9 or not (onay or _ISLER.search(low)) or not _SORAR.search(low)):
        return None
    import chain_voice
    import meczup_intent
    import owner_waiting
    waits, running = owner_waiting.decisions(db), []
    if chain_keeper._has(db, 'hierarchy_chains'):
        for r in db.execute("SELECT run,goal FROM hierarchy_chains WHERE state='running' ORDER BY updated DESC LIMIT 20"):
            state = (meczup_intent.progress(db, r['run']) or {}).get('text') or 'sürüyor'
            running.append(f"- “{studio.clip(chain_voice._goal_text(db, r['goal']), 80)}”: {state.rstrip('.')}")
    running += [f"- “{studio.clip(p['title'], 80)}”: planı bekliyor" for p in owner_waiting.plan_waits(db)]
    stopped = {w['title'].removeprefix('Durdu: ') for w in waits if w['key'].startswith('durdu:')}
    running = [line for line in running if not any(line.startswith(f'- “{t}') for t in stopped)]
    parts = []
    if waits:
        parts.append(f'Senden cevap bekleyen {len(waits)}:\n' + '\n'.join(
            '- ' + w['title'].replace('Son paket: ', 'Sonucu geldi: ') for w in waits[:12]) + (f'\n- ve {len(waits) - 12} tane daha' if len(waits) > 12 else ''))
    if running and not onay:
        parts.append(f'Süren {len(running)}:\n' + '\n'.join(running[:12]))
    return '\n\n'.join(parts) or ('Onay bekleyen bir şey yok.' if onay else 'Bekleyen ya da süren iş yok.')
