"""GEL-026-C2 · Keep + Split sahne kilidi ve teşhis önceliği (0 token, arayüz yok).

Kodda doğrulanan eksikler (9 Aralık 2026):

* Sahip sonuca "düzelt" deyince aşama düzeltme notuyla **sıfırdan** yazılıyordu: ajan kendi önceki teslimini görmüyordu
  (yalnız oda denetiminin düzeltmesinde görüyordu). Beğenilen ya da hiç anılmayan sahne/kıta/paragraf da değişiyordu.
  Artık düzeltilen aşamanın ve ona bağlı aşamaların önceki teslimi istemde salt veri olarak durur; ajan notun işaret
  etmediği her bölümü birebir korur (**Keep**), yalnız işaret edilen yeri yeniden yazar (**Split**). Aşama düzeyindeki
  koruma (S25-b: bağımsız teslimler yeniden koşmaz) aynen sürer.
* Düzeltilmiş Kurgu/Müzik teslimindeki FLOW/SUNO satırları **hiç işlenmiyordu** ("aynı iş için bir kez"): sahip "3.
  sahneyi gece yap" deyince yeni istem sessizce düşüyordu. Artık yalnız değişen satır yeni istek/iş açar; aynı kalan
  sahnenin yerleşmiş klibi ve tarz onayı korunur (``cinecode_studio.replace_scenes`` ``touched`` yalnız değişen sahne),
  aynı kalan şarkı yeniden üretilmez (kredi harcanmaz). Henüz üretilmemiş eski istek/iş iptal edilir.
* **Teşhis önceliği:** düzeltmede (sahibin notu ya da oda denetiminin bulduğu sorun) körlemesine yeniden yazmak yok;
  ajan önce tek satır ``TEŞHİS: <kök neden>`` yazar. Satır tesliminden ayrılır, zincir kaydına düşer, sahibe gitmez.
"""
from __future__ import annotations

import re

KEEP_LIMIT = 12000
DIAG_RULE = ("İlk satıra yalnız 'TEŞHİS: <tek cümle kök neden — önceki teslim neden böyleydi, hangi seçim ya da "
             "parametre değişecek>' yaz; körlemesine baştan yazma.")
KEEP_RULE = ("Sahibin notunun işaret etmediği her bölümü (sahne, kıta, paragraf, FLOW ve SUNO satırları dahil) BİREBİR "
             "koru; yalnız işaret edilen yeri değiştir.")
OWNER_REVISION_TEXT = ("Sahip bu aşamanın önceki teslimini gördü ve düzeltme istedi (kullanici_duzeltme_talimati). "
                       + DIAG_RULE + " Sonra '## Düzeltilmiş teslim' başlığı altında teslimin TAM halini yaz. "
                       + KEEP_RULE + " Önceki teslimin 'onceki_teslimin_salt_veri' alanında.")
_DIAG = re.compile(r'^\s*(?:\*\*)?\s*TE[ŞS]H[İI]S\s*(?:\*\*)?\s*[:：]\s*(?:\*\*)?\s*(.+?)\s*(?:\*\*)?\s*$',
                   re.IGNORECASE)


def strip_diagnosis(text):
    """→ (TEŞHİS satırları çıkmış metin, ilk teşhis ya da '')."""
    found, keep = '', []
    for line in str(text or '').split('\n'):
        hit = _DIAG.match(line)
        if hit:
            found = found or ' '.join(hit.group(1).split())[:300]
            continue
        keep.append(line)
    return '\n'.join(keep).strip(), found


def norm(text):
    return ' '.join(str(text or '').casefold().split())


# ------------------------------------------------------------------ FLOW (sahne)

def flow_same(old, new):
    """Aynı sahne isteği mi? İstem (yoksa tarif), süre ve ses aynıysa evet."""
    import flow_requests
    import sahne_kisi
    prompt = re.sub(r'\n\[[^\]]*\]\s*$', '', sahne_kisi.yalin(old['prompt']))  # Atölye'nin eklediği kişi tarifi ve biçim/süre etiketi
    a = norm(prompt if new.get('prompt') else old['description'])
    b = norm(new.get('prompt') or new.get('description'))
    return (a == b and bool(old['audio']) == bool(new['audio'])  # süre Flow'un 4/6/8 sn kovasıyla (plan hizası oynatır)
            and flow_requests.flow_seconds(int(old['scene_ms'])) == flow_requests.flow_seconds(int(new['scene_ms'])))


# ------------------------------------------------------------------ SUNO (şarkı)

def suno_plan(rows, olds):
    """Düzeltilmiş SUNO satırları ↔ bu işin eski Suno işleri → (açılacak satırlar, iptal edilecek eski işler).

    Eşleşme tür + başlıkla (başlık yoksa sırayla). Aynı tarz/vokal/aralık → korunur (yeniden üretilmez).
    Değişen satır yeni iş açar; eski iş henüz üretilmediyse (bekliyor/soru) iptal edilir, üretildiyse çıktısı kalır."""
    pool = [o for o in olds if o['state'] != 'iptal']
    opened, cancel = [], []
    for i, r in enumerate(rows):
        old = next((o for o in pool if o['kind'] == r['kind'] and norm(o['title']) == norm(r['title']) and r['title']),
                   None) or (pool[i] if i < len(pool) and not r['title'] else None)
        if old:
            pool = [o for o in pool if o is not old]
            params = {k: v for k, v in dict(old.get('params') or {}).items() if k != 'options'}
            same = norm(old['style']) == norm(r['style']) and params == dict(r['params'])
            if same:
                continue
            if old['state'] in ('bekliyor', 'soru'):
                cancel.append(old['id'])
        opened.append(r)
    return opened, cancel
