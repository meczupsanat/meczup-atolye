"""B7 (ADR-039) · Her platform kendi metnini alır.

Sahip (16 Aralık 2026): "aynı metin her yere kopyalanmasın"; varsayılan bütün platformlar, uymayan atlanır. Kural üç yerde aynıdır:
"paylaş" denen iş, Meczup'un kendi paylaşımları (özel gün, günlük not) ve gündem.

* **Başlangıç.** Her platformun bir cümlelik biçimi (``BICIM``); konuya nereden girileceğini model seçer. Bütün platformlar tek
  çağrıda yazılır. İşin metni bir yere olduğu gibi sığıyorsa orası için model harcanmaz.
* **Kopya.** Bir öncekinin aynısı, kısaltılmışı ya da uzatılmışı olan metin (``yayin_plani.kopya_mi``) sayılmaz; o platform bir kez
  daha yazılır, yine kopyaysa atlanır.
* **Sahibin gözü.** "Paylaş" sahibin gördüğü metin içindir. Yeni yazılan metin önce sohbette gösterilir; o türe güven verildiyse
  (S1) sorulmaz. "Paylaş" yalnız metinlerin hemen ardından onay sayılır; araya söz girdiyse metinler yeniden gösterilir. Her zaman onay isteyen konular (S2) ve kitabın dizeleri (K13) eskisi gibi durur.
* **Öğrenme.** Düzeltme Sosyal Medya'nın defterine düşer (C4); beş temiz onayda Meczup güvenmek isteyip istemediğini sorar (S1).
"""
from __future__ import annotations

import json
import re

import workspace_tools as studio
import yayin_plani

BICIM = {
    'X': 'tek gönderi, en çok 270 karakter; tek düşünce, ilk sözde konuya girer',
    'Threads': 'en çok 450 karakter; arkadaşına anlatır gibi, sohbet açan birkaç kısa cümle',
    'Instagram': 'görselin ya da videonun altındaki yazı; ilk satırı durdurur, sonra iki üç kısa paragraf, en sonda en çok 4 etiket',
    'Facebook': 'iki üç paragraf; bağlamını da anlatır, konuyu bilmeyen de anlar, etiketsiz',
    'YouTube': 'video açıklaması; ilk iki satırda videonun ne anlattığı, sonra kısa ayrıntı',
    'TikTok': 'videonun altındaki bir iki kısa cümle, en çok 3 etiket',
}
KURAL = ('Metinler birbirinin kopyası, kısaltılmışı ya da uzatılmışı olmasın; her biri konuya kendi yerinden girsin. '
         'Kaynakta olmayan bilgi ekleme.')
ANKET = 'İş bir anketse X ve Threads metni: soru, altında her satırda "- seçenek" (2–4 tane, her biri en çok 25 harf); başka söz yok.\n'  # ADR-078
ODA, AJAN = 'social', 'Sosyal Medya Koordinatörü'
VAKIT = 'vakit'  # ``anlama_kaydi.run``: paylaşımın saati soruldu (``yayin_vakti``)
METIN = 'metin'  # ``anlama_kaydi.run``: Meczup platform metinlerini gösterip "böyle paylaşayım mı?" diye sordu


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS platform_metni(
        run TEXT NOT NULL, tur INTEGER NOT NULL, platform TEXT NOT NULL, metin TEXT NOT NULL, neden TEXT NOT NULL DEFAULT '',
        kez INTEGER NOT NULL DEFAULT 1, created TEXT NOT NULL, PRIMARY KEY(run, tur, platform))""")


def satirlar(platforms):
    return '\n'.join(f'- {p}: {BICIM[p]}.' for p in platforms)


def ayikla(data, platforms, onceki=()):
    """Modelin cevabı → ({platform: metin}, {platform: neden uymuyor}, [yeniden yazılacak]). ``onceki``: kabul edilmiş metinler."""
    texts, unfit, again = {}, {}, []
    if isinstance(data, str):
        start, end = data.find('{'), data.rfind('}')
        try:
            data = json.loads(data[start:end + 1]) if start != -1 else None
        except ValueError:
            data = None
    low = {str(k).strip().lower(): v for k, v in data.items()} if isinstance(data, dict) else {}
    seen, said = list(onceki), []
    for p in platforms:
        value = low.get(p.lower())
        if isinstance(value, dict) and value.get('uymuyor'):
            unfit[p] = ' '.join(str(value['uymuyor']).split())[:120].rstrip(' .')
            continue
        if isinstance(value, dict):  # yerini Meczup seçti: "burada ne söyleyeceğim?" cevapsızsa ya da öteki yerde söylendiyse susar
            soz, value = str(value.get('soz') or '').strip(), value.get('metin')
            if not soz or any(yayin_plani.kopya_mi(soz, other) for other in said):
                unfit[p] = 'aynı sözü öteki yerde söyledim' if soz else 'oraya ayrı bir sözüm yok'
                continue
            said.append(soz)
        text = value.strip() if isinstance(value, str) else ''
        if not text or any(yayin_plani.kopya_mi(text, other) for other in seen):
            again.append(p)
            continue
        texts[p] = yayin_plani.body_for(p, '', text)
        seen.append(texts[p])
    return texts, unfit, again


def istem(platforms, title, text, *, digerleri=None, note='', istendi=False, defter='', ses=''):
    """``ses`` (``karakter.paylasim``): yazılan, bir işin duyurusu değil Meczup'un kendi sözü."""
    keep = ''.join(f'\n[{p}]\n{t}\n' for p, t in (digerleri or {}).items())
    return ('PLATFORM METİNLERİ\n' + ('Meczup’un kendi paylaşımını yazıyorsun; her platforma ayrı bir metin.\n' + ses if ses else
                                      'Sen Meczup Atölye\'nin Sosyal Medya odasısın. Aşağıdaki iş bitti, sahibi paylaşmak istiyor. '
                                      'Her platforma o platformun diliyle ayrı bir metin yaz: doğal, abartısız, tıklama tuzağı olmayan Türkçe.\n')
            + satirlar(platforms) + '\n' + (ANKET if re.search(r'\banket|\boylama', (title + ' ' + text[:2000]).casefold()) else '') + KURAL
            + (' Bu platformları sahibi seçti, hepsine yaz.' if istendi else
               ' İşin içeriği bir platforma uymuyorsa metin yerine {"uymuyor": "kısa neden"} yaz.')
            + (f'\nSahibin düzeltmesi (uygula): {note}' if note else '') + defter
            + ('\nÖteki platformlara gidecek metinler (bunlara benzemesin):' + keep if keep else '')
            + f'\nİşin adı: {title}\nİşin metni:\n<<<\n{text[:12000]}\n>>>\n'
            'YALNIZCA geçerli JSON döndür, anahtarlar platform adları: '
            + json.dumps({p: '…' for p in platforms}, ensure_ascii=False))


def yaz(call, platforms, title, text, *, digerleri=None, note='', istendi=False, defter='', ses=''):
    """({platform: metin}, {platform: neden}). Model cevap vermezse çağrının hatası çağırana gider."""
    texts, unfit, left = {}, {}, list(platforms)
    for _ in range(2):
        kept = {**(digerleri or {}), **texts}
        raw = str(call(istem(left, title, text, digerleri=kept, note=note, istendi=istendi, defter=defter, ses=ses)) or '')
        if not raw.strip():
            raise RuntimeError('Model cevap vermedi.')
        got, no, left = ayikla(raw, left, kept.values())
        texts.update(got)
        unfit.update(no)
        if not left:
            break
    unfit.update({p: 'oraya özgü bir metin çıkmadı' for p in left})
    return texts, unfit


def oku(db, run, tur):
    """Bu işin bu turu için yazılmış metinler: {platform: {'metin', 'neden', 'kez'}}."""
    if not yayin_plani._has(db, 'platform_metni'):
        return {}
    return {r['platform']: dict(r) for r in db.execute('SELECT * FROM platform_metni WHERE run=? AND tur=?', (run, int(tur or 1)))}


def sakla(db, run, tur, texts, unfit):
    initialize(db)
    for p, body, why in [(p, t, '') for p, t in texts.items()] + [(p, '', w) for p, w in unfit.items()]:
        db.execute('INSERT INTO platform_metni VALUES(?,?,?,?,?,1,?) ON CONFLICT(run,tur,platform) DO UPDATE SET '
                   'metin=excluded.metin,neden=excluded.neden,kez=kez+1', (run, int(tur or 1), p, body, why, studio.stamp()))


# ------------------------------------------------------------------ "böyle paylaşayım mı?" sorusunun cevabı

_ADLAR = (('X', r'x|twitter\w*|tweet\w*'), ('Threads', r'thread\w*'), ('Instagram', r'[ıi]nsta\w*'), ('Facebook', r'facebook\w*|face'),
          ('YouTube', r'you ?tube\w*'), ('TikTok', r'tik ?tok\w*'))
_OLUMSUZ = re.compile(r'değil|olmasın|gitmesin|çıkmasın|kalsın|dursun|hariç|dışında|atla\w{0,4}|istemiyorum|istemem|gerek|paylaşma|gönderme|yayınlama|koyma'
                      r'|(?:çıkar|kaldır|sil)(?:[ıi]n(?:[ıi]z)?|s[ae]n[ae]|[ae]l[ıi]m|[ıi]?ver)?|iptal')
_OLUMLU = re.compile(r'gitsin|çıksın|olsun|yeter\w{0,3}')
_YALNIZ = re.compile(r'yalnız|yalnızca|sadece|tek')
_BAG = frozenset('ve ile de da ama fakat bir o bu ikisi yok hayır olmaz olmadı oraya gerek '
                 'et gerisi gerisini kalanı kalanını kalanları ötekini ötekileri ötekilerini diğerini diğerleri diğerlerini'.split())
_OVGU = frozenset('çok güzel harika süper mükemmel iyi olmuş oldu teşekkürler teşekkür ederim sağol'.split())
_BOYLE = frozenset('böyle boyle bu şu haliyle hâliyle şekilde sekilde aynı ayni gibi olduğu oldugu o zaman'.split())  # "tamam böyle paylaş" (K3)
_OVGU_DUZ = frozenset(w.translate(str.maketrans('çğıöşü', 'cgiosu')) for w in _OVGU)
_TESEKKUR = frozenset('eline ellerine sağlık saglik eyvallah bayıldım beğendim tamamdır onay'.split())
_KENDI = ('yazı', 'iş', 'eser', 'klip', 'video', 'şarkı', 'şiir', 'kapak', 'hikâye', 'makale', 'film')


def _ad(word):
    return next((p for p, rx in _ADLAR if re.fullmatch(rx, word)), '')


def yonler(text):
    """Sözde adı geçen platformlardan hangileri isteniyor, hangileri istenmiyor: "X'te değil Threads'te paylaş" → (['Threads'], ['X']).
    Her ad, kendisinden sonra gelen ilk yükleme bağlanır; yüklemsiz ad istenmiş sayılır. "Yalnız X kalsın" X'i tutar."""
    import anlama
    wanted, out, names, only = [], [], [], False
    for word, _, _, _ in anlama.kelimeler(text):
        if _ad(word):
            names.append(_ad(word))
        elif _YALNIZ.fullmatch(word) and not names:
            only = True
        elif names and _OLUMSUZ.fullmatch(word) and not (only and word in ('kalsın', 'dursun')):
            out, names, only = out + names, [], False
        elif names and (_OLUMLU.fullmatch(word) or anlama._yayin(word) == 'emir' or word in ('kalsın', 'dursun')):
            wanted, names, only = wanted + names, [], False
    return [p for p in dict.fromkeys(wanted + names) if p not in out], list(dict.fromkeys(out))


def platformlar(text):
    """Sözde adı geçen platformlar."""
    import anlama
    return list(dict.fromkeys(_ad(w) for w, _, _, _ in anlama.kelimeler(text) if _ad(w)))


def paylas_mi(text):
    """Metinler gösterildikten sonra "paylaş", "harika, hemen paylaş", "paylaşabilirsin", "çıksın gitsin": açık evet."""
    import anlama
    words = [w for w, _, _, _ in anlama.kelimeler(text)]
    say = lambda w: anlama._yayin(w) == 'emir' or w in ('çıksın', 'gitsin')
    return bool(words) and not str(text).strip().endswith('?') and any(map(say, words)) \
        and all(say(w) or w in anlama._ONAY_SOZU or w in _OVGU or w in _BOYLE for w in words)


def cevap(text, shown):
    """Gösterilen metinlere sahibin sözü: ('seç', [platform]) · ('çıkar', [kalan platform]) · ('düzelt', [platform]) · ('sor', []) · None
    (bunlara söylenmedi). ``shown``: gösterilen platformlar. Yayına yalnız 'seç' verir: söz baştan sona platform adı ve açık istekse.
    Açık evet ve hayır bundan önce okunur."""
    import anlama
    import chain_keeper
    low = anlama.kucuk(text).strip()
    words = [w for w, _, _, _ in anlama.kelimeler(text)]
    if not words or low.endswith('?') or len(low) > 600:
        return None
    known = lambda w: _ad(w) or w in _BAG or w in anlama._ONAY_SOZU or w in _OVGU or anlama._yayin(w) == 'emir' or any(
        rx.fullmatch(w) for rx in (_YALNIZ, _OLUMLU, _OLUMSUZ))
    named = platformlar(text)
    if named and all(map(known, words)):
        wanted, out = yonler(text)
        only = any(_YALNIZ.fullmatch(w) for w in words)
        if only and out:
            return ('sor', [])  # "yalnız Threads değil"
        clear = only or 'olsun' not in words and (any(anlama._yayin(w) == 'emir' or w in ('gitsin', 'çıksın', 'yeter') for w in words)
                                                  or words[0] in ('evet', 'olur', 'tamam'))
        wanted = [p for p in wanted if p in shown]
        if out and not wanted:
            return ('çıkar', [p for p in shown if p not in out])
        return (('seç' if clear else 'çıkar'), wanted) if wanted else None
    # Yeni iş ("X için gündem paylaşımı hazırla"), karar ("müzik hep piyano olsun") ve numarayla anılan seçim bunlara söylenmemiştir.
    if re.search(r'\b(?:hazırla|tasarla|araştır|oluştur|üret)\w*|\bhep\b|her (?:yerde|zaman)|bundan sonra|\bkarar|\bseri|\b\d+(?:[.\'’]|$)', low):
        return None
    if (chain_keeper._REVISE.search(low) or re.search(r'\bdaha \w+', low)) and len(words) >= 2:
        if named:  # atlanan bir yer de olabilir: "Threads'e de yaz, kısa olsun"
            asked = [p for part in low.split(',') if chain_keeper._REVISE.search(part) or re.search(r'\bdaha \w+', part) for p in platformlar(part)]
            return ('düzelt', list(dict.fromkeys(asked)) or named)  # "X'teki güzel, Threads'teki olmamış" → yalnız Threads
        # "yazıyı kısalt", "ikinci paragrafı çıkar" işin kendisinedir; "daha kısa olsun" önündeki metinleredir.
        own = any(anlama._PARCA_SOZU.fullmatch(anlama.work_context.folded(w)) or any(anlama.ayni(w, k, 2) for k in _KENDI) for w in words)
        return None if own else ('düzelt', list(shown))
    if (chain_keeper._THANKS.search(low) or all(w in _OVGU for w in words)) and len(words) <= 6 and (
            any(anlama._KESIN_TESEKKUR.match(w) or w in _TESEKKUR for w in words) or all(
                known(w) or w in _OVGU_DUZ or w in anlama._BELIRTEC or any(anlama.ayni(w, k) for k in (*anlama._GENEL, *anlama._PARCALAR)) for w in words)):
        return ('sor', [])  # "bugün hava çok güzel" metinlere söylenmemiştir
    return None


def goster(name, share):
    """Sahibe gösterilecek metinler: her platform kendi metniyle, atlananlar tek satır."""
    blocks = [f"**{e['platform']}**\n{e['body']}" for e in share['entries']]
    return (f'{name} için her yere kendi metnini hazırladım:\n\n' if len(blocks) > 1 else f'{name} için metni hazırladım:\n\n') \
        + '\n\n'.join(blocks) + ('\n\n' + yayin_plani.skipped_line(share['skipped']).strip() if share['skipped'] else '')


def sonuc(db, run, tur, out, *, guvenle=False):
    """S1: sahibin onayladığı (ya da güvenle giden) yeni metinler güven dizisine sayılır; işin aynen giden metni sayılmaz."""
    import trust_system
    own = oku(db, run, tur)
    for p in out.get('scheduled_publications') or []:
        row = own.get(p['platform'])
        if not row or not row['metin']:
            continue
        reasons = trust_system.evaluate(db, content_type='paylasim', platform=p['platform'], text=row['metin'], work=out.get('work') or '',
                                        room=ODA, agent=AJAN)['reasons']
        trust_system.record(db, domain='content', subject_kind='publication', subject_id=p['id'], room=ODA, agent=AJAN,
                            outcome='auto' if guvenle else 'clean' if row['kez'] == 1 else 'fixed',
                            unit=trust_system.unit_key('paylasim', p['platform']),
                            eligible=not reasons)


SORU = 'Böyle paylaşayım mı?'
