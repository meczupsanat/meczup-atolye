"""L20 (Ö27) · Atölye'nin kendiliğinden yaptığı işler tek listede: ne, ne zaman, en son ne zaman.

Yalnız var olan kayıtları okur; zamanlamayı değiştirmez. Tablo henüz açılmadıysa o satırın "son" bilgisi boş kalır.
"""
import sqlite3


def _one(db, sql, *args):
    try:
        row = db.execute(sql, args).fetchone()
    except sqlite3.OperationalError:
        return None
    return row


def _last(db, sql, *args):
    row = _one(db, sql, *args)
    return (row[0] or '') if row else ''


def rows(db, settings):
    radar = _one(db, 'SELECT enabled, interval_minutes, last_scanned FROM tasari_radar_state WHERE id=1')
    out = [{
        'name': 'Gündem ve kaynak taraması', 'room': 'Tasarı Odası',
        'when': f'{radar[1]} dakikada bir' if radar and radar[0] else 'kapalı',
        'last': radar[2] if radar else ''}]
    out.append({'name': 'Piyasa özeti', 'room': 'Finans', 'when': 'her gün 08:00’den sonra',
                'last': _last(db, 'SELECT MAX(created) FROM finance_reports')})
    out.append({'name': 'Gece yedeği', 'room': '', 'when': 'her gece',
                'last': _last(db, 'SELECT last_ok FROM nightly_backup LIMIT 1')})
    out.append({'name': 'Öğrenme ve hafıza bakımı', 'room': '', 'when': 'her gece',
                'last': _last(db, 'SELECT MAX(started) FROM night_learning_runs')})
    if _last(db, 'SELECT COUNT(*) FROM youtube_tracking WHERE enabled=1'):
        out.append({'name': 'Video ölçümleri', 'room': 'Analiz Masası', 'when': 'her gün',
                    'last': _last(db, 'SELECT MAX(last_success) FROM youtube_tracking')})
    if settings['enabled']:
        for key, kind, name, when in (('daily', 'daily_summary', 'Günlük özet', 'her gün 08:00’den sonra'),
                                      ('weekly', 'weekly_plan', 'Haftalık iş yükü', 'haftada bir')):
            if settings[key]:
                out.append({'name': name, 'room': '', 'when': when,
                            'last': _last(db, 'SELECT MAX(created) FROM studio_jobs WHERE kind=?', kind)})
    return out
