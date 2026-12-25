"""S25-b (7d) — Oda işe bakıp gereken ajanları seçer (0 token).

Bugüne kadar oda içi "ajan zinciri" (ör. Müzisyen → Aranjör → Ses Prodüktörü → Müzik Yayıncısı)
tek model çağrısında liste olarak verilir, model hepsini tek metinde canlandırırdı. Artık oda
işe göre yalnız gereken ajanları seçer (çoğu iş 1–2 ajan) ve her ajan ayrı çağrıyla çalışır:
ilk ajan taslağı yazar, sonraki ajan öncekinin çıktısını görüp kendi uzmanlığıyla eleştirir ve
düzeltilmiş teslimi yazar (taslak → eleştiri → düzeltme). Seçim ve nedeni zincir kartında tek
satırla görünür.

Kural: yaratıcı odalarda (Müzik, Yazı, Görsel ve Kurgu) varsayılan iki ajandır (taslak + eleştiri),
diğer odalarda tek ajan; ikinci/üçüncü ajan ancak talimatta o uzmanlığın işareti varsa eklenir.
Ajana doğrudan verilen iş o ajanda kalır. En çok üç ajan.
"""
import re

import workspace_tools as studio

MAX_AGENTS = 3

# Odaya göre: (ajan, işaretler). Sıra önceliktir. Lider seçilen ajansa atlanır.
SIGNALS = {
    'Müzisyen': (
        ('Aranjör', ('aranj', 'enstrüman', 'düzenleme', 'akor', 'armoni', 'gitar', 'piyano', 'yaylı', 'tempo', 'ritim')),
        ('Ses Prodüktörü', ('miks', 'master', 'prodüktör', 'lufs', ' eq', 'kayıt', 'vokal katman', 'suno')),
        ('Müzik Yayıncısı', ('dağıtım', 'distrokid', 'spotify', 'isrc', 'künye', 'telif', 'müzik yayın')),
    ),
    'Redaktör': (
        ('Editör', ('açıklama', 'başlık', 'metin', 'bülten', 'akış', 'bölüm', 'senaryo', 'dış ses', 'hikâye', 'hikaye')),
        ('Redaktör', ('redaksiyon', 'dize', 'kıta', 'imla', 'yazım', 'italik', 'şiir', 'güfte', 'altyazı')),
        ('Mizanpajcı', ('mizanpaj', 'baskı', 'sayfa düzeni', 'a5', 'pdf', 'isbn', 'yayınevi', 'kitap yayın')),
    ),
    'Kurgu': (
        ('Görsel Yönetmen', ('kompozisyon', 'ışık', 'renk', 'atmosfer', 'süreklilik', 'sahne', 'kamera', 'klip', 'kapak')),
        ('Ressam', ('ressam', 'yağlı boya', 'tablo', 'boyalı', 'illüstrasyon', 'kare', 'görsel tarz')),
        ('Video Kurgucusu', ('kurgu', 'montaj', 'altyazı', 'zamanlama', 'ritme', 'video')),
    ),
    'Tasarı': (
        ('Araştırmacı', ('araştır', 'kaynak', 'doğrula', 'trend', 'literatür', 'incele', 'gündem', 'haber')),
        ('Proje Yürütücüsü', ('plan', 'takvim', 'adım', 'kabul ölçütü', 'tasarı')),
    ),
    'marketing': (
        ('Reklam ve Bütçe Uzmanı', ('reklam', 'bütçe', 'cpc', 'cpm', 'uygulama mağaza')),
        ('SEO ve GEO Uzmanı', ('seo', 'geo', 'anahtar kelime', 'arama')),
    ),
    'social': (
        ('Sosyal Medya Koordinatörü', ('takvim', 'zamanla', 'yayın saati')),
    ),
    'analysis': (
        ('Performans Analisti', ('performans', 'izlenme', 'ölçüm', 'analitik')),
    ),
    'finance': (
        ('Strateji Araştırmacısı', ('strateji', 'portföy', 'sınama', 'backtest')),
        ('Makro Analist', ('makro', 'faiz', 'enflasyon', 'kur', 'piyasa')),
    ),
    'mail': (
        ('İş Birliği Sorumlusu', ('sponsor', 'iş birliği', 'ortak tanıtım')),
    ),
}

# Yaratıcı odalarda işaret yoksa eleştirecek ikinci ajan.
DEFAULT_CRITIC = {
    'Müzisyen': {'Müzisyen': 'Aranjör', '*': 'Müzisyen'},
    'Redaktör': {'Editör': 'Redaktör', 'Şair': 'Redaktör', '*': 'Editör'},
    'Kurgu': {'Görsel Yönetmen': 'Video Kurgucusu', '*': 'Görsel Yönetmen'},
}

ROLE_HINT = {
    'Aranjör': 'aranjman', 'Ses Prodüktörü': 'ses ve kayıt', 'Müzik Yayıncısı': 'künye/dağıtım',
    'Editör': 'akış ve anlatım', 'Redaktör': 'dil ve dize doğruluğu', 'Mizanpajcı': 'mizanpaj ve yayın şartları',
    'Görsel Yönetmen': 'süreklilik ve kompozisyon',
    'Ressam': 'boyalı kare', 'Video Kurgucusu': 'kurgu ve zamanlama', 'Araştırmacı': 'kaynak',
    'Proje Yürütücüsü': 'plan', 'Reklam ve Bütçe Uzmanı': 'bütçe tavanı', 'SEO ve GEO Uzmanı': 'arama',
    'Sosyal Medya Koordinatörü': 'takvim', 'Performans Analisti': 'ölçüm', 'Strateji Araştırmacısı': 'strateji',
    'Makro Analist': 'makro', 'İş Birliği Sorumlusu': 'iş birliği', 'Müzisyen': 'beste ve söz',
}


def _norm(text):
    return ' ' + str(text or '').casefold().replace('i̇', 'i') + ' '


_RESIM = re.compile(r'\b(?:kapa[kğ]|afiş|poster|görsel|illüstrasyon|resi?m|davetiye|pankart)')
_VIDEO = re.compile(r'\b(?:video|kli[pb]|film|kurgu|montaj|altyazı|sahne|reels|animasyon)')
POEM_SIGNALS = ('şiir', 'dize', 'mısra', 'kafiye', 'güfte', 'söz yaz')


def refine_lead(room, text, lead):
    """Yazı odasında yedek seçim "Şair"di; şiir işareti yoksa metin işini Yazar üstlenir. C8: resim isteyen iş Ressam'ındır."""
    if room == 'Kurgu' and lead == 'Video Kurgucusu' and _RESIM.search(_norm(text)) and not _VIDEO.search(_norm(text)):
        return 'Ressam'
    if room == 'Redaktör' and lead == 'Şair' and not any(t in _norm(text) for t in POEM_SIGNALS):
        return 'Yazar'
    return lead


def select(room, text, lead, *, fixed=False):
    """Odanın bu iş için seçtiği ajanlar.

    ``lead`` ilk (taslak) ajandır. ``fixed`` doğrudan ajana verilen iştir: tek ajan kalır.
    Dönüş: {'agents': [...], 'why': 'tek satır neden', 'mode': 'solo'|'review'}."""
    allowed = studio.ROOMS.get(room, ())
    if lead not in allowed:
        lead = allowed[0] if allowed else lead
    if fixed or not allowed:
        return {'agents': [lead], 'why': 'iş doğrudan bu ajana verildi', 'mode': 'solo'}
    lead = refine_lead(room, text, lead)
    low = _norm(text)
    picked, reasons = [lead], []
    for agent, terms in SIGNALS.get(room, ()):
        if len(picked) >= MAX_AGENTS:
            break
        if agent in picked or agent not in allowed:
            continue
        hit = next((t.strip() for t in terms if t in low), '')
        if hit:
            picked.append(agent)
            reasons.append(f'{hit} → {agent}')
    if len(picked) == 1 and room in DEFAULT_CRITIC:
        critic = DEFAULT_CRITIC[room].get(lead) or DEFAULT_CRITIC[room]['*']
        if critic == lead:
            critic = DEFAULT_CRITIC[room].get(critic, '')
        if critic and critic in allowed and critic != lead:
            picked.append(critic)
            reasons.append(f'yaratıcı iş, {ROLE_HINT.get(critic, critic)} eleştirisi')
    if len(picked) == 1:
        return {'agents': picked, 'why': 'tek uzmanlık yeterli', 'mode': 'solo'}
    return {'agents': picked, 'why': '; '.join(reasons)[:160], 'mode': 'review'}


def line(room_label, selection):
    agents = selection.get('agents') or []
    if len(agents) <= 1:
        return f"{room_label}: {agents[0] if agents else '-'} ({selection.get('why') or 'tek ajan'})"
    flow = 'taslak → eleştiri ve düzeltme' + (' → ikinci eleştiri' if len(agents) > 2 else '')
    return f"{room_label}: {' → '.join(agents)} ({flow} · {selection.get('why', '')})"


def plan_line(stages, room_names):
    """Zincir kartı için tek satır: her odanın seçtiği ajanlar."""
    parts = []
    for st in stages:
        agents = st.get('agents') or list(st.get('intra_agents') or [st.get('agent', '')])
        label = room_names.get(st.get('room'), st.get('room'))
        parts.append(f"{label}: {' → '.join(a for a in agents if a)}")
    return 'Ajanlar: ' + ' · '.join(parts)
