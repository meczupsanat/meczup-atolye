"""L20 (Ö25): oda ekranı ve ajan kartı ne iş yaptığını, elindeki işi ve son bulgularını söyler.

Salt okur, model çağırmaz. Kaynaklar var olan kayıtlar: ekip işleri (``ajan_isleri``), karne defteri
(``outcome_ledger``), Araştırmacı'nın odaya verdiği bulgular (``research_routes``) ve ajanın açık becerileri.
"""
import json
import sqlite3

import workspace_tools as studio

ROOM_WORK = {
    'Müzisyen': 'Sözü besteye, düzenlemeye ve yayına hazır kayda dönüştürür.',
    'Redaktör': 'Yazar, düzeltir, basıma ve yayına hazırlar.',
    'Kurgu': 'Görsel, klip ve kurgu hazırlar.',
    'Tasarı': 'İşi adımlara böler, gündemi ve kaynakları araştırır.',
    'analysis': 'Yayınların sonucunu ölçer, gündemi ve başvuru fırsatlarını izler.',
    'finance': 'Piyasayı izler, öngörü yazar, sanal portföyü yürütür.',
    'social': 'Her platformun diline göre paylaşım ve yorum yanıtı hazırlar.',
    'marketing': 'Tanıtımı ve keşfedilmeyi planlar; senden izinsiz harcama yapmaz.',
    'mail': 'Yazışmaları sınıflandırır, iş birliği ve sponsorluk taslağı yazar.',
    'ledger': 'Gelir, gider ve tahmini maliyeti ayırır.',
}
AGENT_WORK = {
    'Müzisyen': 'Besteyi, vokali ve düzenleme yönünü belirler.',
    'Aranjör': 'Bölüm yapısını, enstrüman girişlerini ve yükselişleri kurar.',
    'Ses Prodüktörü': 'Kayıt, seviye ve miks kararlarını verir.',
    'Müzik Yayıncısı': 'Künyeyi, dağıtım takvimini ve hak bilgisini hazırlar.',
    'Şair': 'İmge, ritim ve söyleyiş için seçenek sunar.',
    'Yazar': 'Metni yazar: deneme, senaryo, anlatı, duyuru.',
    'Editör': 'Metnin bütünlüğünü ve anlatımını düzeltir.',
    'Redaktör': 'Yazımı, noktalamayı ve söyleyişi yazarın sesini bozmadan denetler.',
    'Mizanpajcı': 'Sayfa düzenini ve basım provasını hazırlar.',
    'Kitap Yayıncısı': 'Baskı, yayınevi ve künye şartlarını denetler.',
    'Ressam': 'Görselin tarzını ve kare tariflerini hazırlar.',
    'Görsel Yönetmen': 'Sahnelerin sürekliliğini, kamerayı ve geçişleri yönetir.',
    'Video Kurgucusu': 'Sahneleri, sesi ve altyazıyı birleştirir.',
    'Proje Yürütücüsü': 'Hedefi adımlara, süreye ve sorumlu odalara böler.',
    'Araştırmacı': 'Açık işler ve genel gündem için kaynak arar; bulguyu ilgili odaya verir.',
    'Performans Analisti': 'Yayınların sonucunu ölçer ve neyin işe yaradığını yazar.',
    'Gündem Editörü': 'Haberin tarihini ve kaynağını doğrular, içerik fikri çıkarır.',
    'Fırsat Takipçisi': 'Başvuru, fon ve yarışmaları son tarihiyle izler.',
    'Makro Analist': 'Günlük piyasa raporunu yazar, öngörülerini tarihle kaydeder.',
    'Strateji Araştırmacısı': 'Alım satım kurallarını geçmiş veride dener.',
    'Bütçe Takipçisi': 'Gelir, gider ve maliyet kayıtlarını ayırır, eksikleri söyler.',
    'Gelen Kutusu Sorumlusu': 'Yazışmaları sınıflandırır, yanıt taslağı yazar.',
    'İş Birliği Sorumlusu': 'İş birliği koşullarını ve teslimleri yazar.',
    'Sponsorluk Sorumlusu': 'Sponsorluk teklifini ve ölçüm koşullarını hazırlar.',
    'Sosyal Medya Koordinatörü': 'Hangi içeriğin hangi platforma ne zaman gideceğini planlar.',
    'Sosyal Medya Yayıncısı': 'Başlık ve paylaşım metnini hazırlar.',
    'YouTube': 'YouTube için başlık, açıklama, altyazı ve kapak hazırlar.',
    'Instagram': 'Instagram için dikey kesit ve gönderi metni hazırlar.',
    'TikTok': 'TikTok için dikey kesit ve metin hazırlar.',
    'X': 'X için kısa metin ve dizi hazırlar.',
    'Kampanya Stratejisti': 'Eserin tanıtım planını kurar.',
    'SEO ve GEO Uzmanı': 'Aramada bulunmayı sağlayan başlık ve sözcükleri seçer.',
    'ASO ve Mobil Reklam Uzmanı': 'Uygulama vitrini ve reklam denemelerini planlar.',
    'Reklam ve Bütçe Uzmanı': 'Reklam planını bütçe sınırıyla hazırlar, kendisi harcamaz.',
    'AdSense ve Gelir Uzmanı': 'Kanalın gelir kaynaklarını izler.',
    'Tanıtım İş Birlikleri Uzmanı': 'Tanıtım için uygun kişi ve kurumları önerir.',
}


def _rows(db, sql, args=()):
    try:
        return db.execute(sql, args).fetchall()
    except sqlite3.Error:  # tablo henüz açılmamış: bölüm boş kalır
        return []


def _record(db, room, agent):
    where, args = 'room=?', [room]
    if agent:
        where, args = where + ' AND agent=?', args + [agent]
    row = (_rows(db, "SELECT SUM(outcome IN ('clean','edited','fixed')) AS ok, SUM(outcome='clean') AS clean "
                     "FROM outcome_ledger WHERE domain IN ('content','comment','job') AND " + where, args) or [None])[0]
    done = int(row['ok'] or 0) if row else 0
    if not done:
        return ''
    return f"{done} iş onaylandı, {int(row['clean'] or 0)} tanesi düzeltmesiz."


def _findings(db, room, limit=3):
    out = []
    for row in _rows(db, 'SELECT r.rooms, r.note, r.deep, e.title, e.url, e.publisher FROM research_routes r '
                         'JOIN source_events e ON e.id=r.event ORDER BY r.created DESC LIMIT 60'):
        try:
            named = json.loads(row['rooms'] or '[]')
        except ValueError:
            continue
        if room not in named:
            continue
        out.append({'title': str(row['title'] or '')[:160], 'url': row['url'] or '',
                    'publisher': row['publisher'] or '', 'note': str(row['deep'] or row['note'] or '')[:240]})
        if len(out) == limit:
            break
    return out


def card(db, room, agent=''):
    if room not in studio.ROOMS:
        raise ValueError('Oda bulunamadı.')
    if agent and agent not in studio.ROOMS[room]:
        raise ValueError('Bu odada böyle bir ajan yok.')
    import ajan_isleri
    jobs = [j for j in ajan_isleri.listing(db) if j['room'] == room and (not agent or j['agent'] == agent)]
    result = {'room': room, 'agent': agent, 'work': AGENT_WORK[agent] if agent else ROOM_WORK[room],
              'record': _record(db, room, agent),
              'active': [{'id': j['id'], 'title': j['title'], 'agent': j['agent'], 'state': j['state']}
                         for j in jobs if j['active']][:5]}
    if agent:
        result['skills'] = [r['name'] for r in _rows(
            db, 'SELECT DISTINCT v.name FROM agent_skill_bindings b JOIN agent_skill_versions v '
                'ON v.sha256=b.sha256 WHERE b.enabled=1 AND b.room=? AND b.agent=? ORDER BY v.name LIMIT 6', (room, agent))]
    else:
        result['findings'] = _findings(db, room)
    return result
