"""C1 · Sanat yöntemi, kanalın kimliği ve kömür-amber rengi yalnız kendi işine (0 token).

Ölçü tek yerde: eserin yaratıcı anayasası (``atelier_hierarchy.get_work_dna``). Siluet, amber lamba, asıl nüsha gibi
kurallar bir serinin ya da kitabın kuralıdır; ajanın mesleği değildir. "Genel" işte ajan mesleğiyle çalışır, üslubu
işin konusu, sahibin sözü ve kararları belirler.
"""
import re

import work_context
import workspace_tools as studio

GENEL = 'genel'
# Ajanın genel yöntemine yalnız o seride eklenen kural.
SERI_YONTEMI = {
    ('ses_ve_yanki', 'Ressam'): 'Yüzü açığa çıkmayan siluet, kömür siyahı/lacivert yağlı boya dokusu ve sakin amber lamba paletini koru.',
    ('ses_ve_yanki', 'Görsel Yönetmen'): 'Oda/nesne sürekliliğini (D01, D02, T01, K01, C01, G01) koru.',
    ('muhurlu_kitap', 'Mizanpajcı'): 'Asıl nüshayı (son hal) ve kıta boşluklarını koru; yayımlanmamışlık şartını denetle.',
}
# Metni belli seriler için yazılmış hazır beceriler: başka işte ajanın istemine girmez.
_SERILER = ('ses_ve_yanki', 'iz_ve_golge', 'muhurlu_kitap')
SERI_BECERISI = {
    'sahne-surekliligi': _SERILER, 'kurgu-ritim-senkron': ('ses_ve_yanki', 'iz_ve_golge'), 'aranjman-ve-katman': ('ses_ve_yanki',),
    'gufte-degerlendir': ('ses_ve_yanki',), 'siir-redaksiyon': ('ses_ve_yanki', 'muhurlu_kitap'),
    'kampanya-ve-pr': _SERILER, 'isbirligi-ve-iletisim': _SERILER,
}
_KANAL = re.compile(r'\b(?:kanal|meczup)\w*')
_VIDEO = re.compile(r'\b(?:altyazi|dublaj|video|klip)\w*')
# Paylaşım kartı: konusu sanat olmayan gönderi sade renkle çıkar.
_KART = {True: {'ad': 'MECZUP SANAT', 'vurgu': '#e2a452', 'zemin': ('#0d1320', '#141e30', '#0a0f18')},
         False: {'ad': 'MECZUP', 'vurgu': '#8fb7c9', 'zemin': ('#15191d', '#20272d', '#101316')}}
SANAT_ALANI = ('muzik', 'edebiyat', 'gorsel_sinema')


def seri(db, work):
    """Eserin anayasası; eser yoksa ya da okunamıyorsa 'genel'."""
    if not work or not db.execute('SELECT 1 FROM works WHERE id=?', (work,)).fetchone():
        return GENEL
    import atelier_hierarchy
    return atelier_hierarchy.get_work_dna(db, work)['dna_id']


def yontem(agent, dna=GENEL):
    return ' '.join(t for t in (studio.METHODS.get(agent, ''), SERI_YONTEMI.get((dna, agent), '')) if t)


def beceri_uyar(skill, dna):
    return skill not in SERI_BECERISI or dna in SERI_BECERISI[skill]


def kanal_karari(decision, dna, kinds, query):
    """Başlangıçtaki kanal kararları (Meczup'un silueti, kredi bloğu, Flow) kanalın işine aittir: seride ya da söz kanalı
    anıyorsa geçerli. Altyazı kararı her videoda geçerlidir (eserin türü ya da istenen iş video); sahibin kendi söylediği kanal kararına dokunulmaz."""
    said = work_context.folded(query)
    if decision.get('seed_no') is None or dna != GENEL or _KANAL.search(said):
        return True
    return 'altyazi' in decision['topics'] and bool(kinds & {'video', 'sarki'} or _VIDEO.search(said))


def kart(domain='', dna=GENEL):
    return _KART[dna != GENEL or domain in SANAT_ALANI]


def atmosfer(db, work):
    """Kurguda sahne için ayrıca söylenmediyse: lamba ışığı yalnız Ses ve Yankı'nındır."""
    return 'amber_lamp' if seri(db, work) == 'ses_ve_yanki' else 'none'
