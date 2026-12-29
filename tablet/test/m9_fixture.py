"""M9 ekran metni taraması için zengin deneme verisi (yalnız sahte kayıt; ağ ve model yok).

Bilinen sızıntı örneklerinin hepsi burada üretilir: takvim son eşitlemesi, kaynak kartının son başarılı
taraması, Rutinler'deki bildirim türleri (son başvuru, günlük özet), model kimliği taşıyan defter satırı,
ham JSON gösterilen kayıtlar.
"""
import atexit
import json

import atolye
from test_phone_deliveries import PhoneDeliveriesTest


def seed():
    f = PhoneDeliveriesTest()
    f.setUp()
    atexit.register(f.doCleanups)
    fx = f.fx
    api = fx.api
    api('/api/eser', {'id': fx.work, 'title': 'Eşik', 'kind': 'Video',
                      'rooms': ['Müzisyen', 'Kurgu', 'Redaktör', 'finance', 'ledger', 'analysis', 'marketing']})
    api('/api/rutin-islem', {'action': 'feed', 'name': 'Kurul', 'url': 'https://www.example.org/rss',
                             'kind': 'Resmi veri', 'region': 'TR', 'enabled': True})
    with atolye.database() as db:
        now = atolye.studio.stamp()
        db.execute("UPDATE source_feeds SET last_success=?", (now,))
        import studio_automation
        studio_automation.enqueue(db, 'summary:test', 'daily_summary', '', {}, now)
        studio_automation.enqueue(db, 'opp-due:test:3d', 'deadline', fx.work, {'title': 'Deneme çağrısı', 'due': now[:10]}, now)
        try:
            import dis_servisler
            dis_servisler._set_state(db, 'calendar_last', now)
        except Exception:  # takvim durumu yoksa tarama yine sürer
            pass
        # Cihazda görülen (5 Aralık 16:41): Meczup cevabına istemin bölüm adları ve model kimliği kaçmıştı.
        db.execute("INSERT INTO meczup_conversation(id,request_id,message,answer,mode,model,shared_context,digest,created) "
                   "VALUES(?,?,?,?,?,?,0,'',?)",
                   (atolye.studio.identifier(), atolye.studio.identifier(), 'Elinde neler var?',
                    'meczup_görevleri listesinde iki iş var; güncel_kararlar da gemini-3.1-pro-preview ile '
                    + now + ' tarihinde okundu. Çalışma tercihlerini paylaş [kural].', 'gemini',
                    'gemini-3.1-pro-preview', now))  # M27: istem etiketi de kaçıyordu (cihaz 7 Aralık)
        # Tur 3 (G11): 0.87-test.2'nin yazdığı bildirim; son söz alttaki Meczup kutusunda da görünür.
        db.execute("INSERT INTO meczup_conversation(id,request_id,message,answer,mode,model,shared_context,digest,created) "
                   "VALUES(?,?,'',?,'bildirim','',0,'',?)",
                   (atolye.studio.identifier(), atolye.studio.identifier(),
                    'Günlük piyasa özeti hazır (2026-12-28): Gümüş günü %-9,63 ile kapattı', atolye.studio.stamp()))
    return {'phone': f.address, 'admin': fx.address, 'code': f.code, 'token': atolye.TOKEN, 'works': ['Eşik']}
