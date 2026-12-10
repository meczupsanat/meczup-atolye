"""D7 (SON_HAL 8c): pil iyileştirmesi muafiyeti.

Huawei/EMUI arka plan servisini kapatabilir; gece yedeği (S7), 08:00 finans özeti (S10) ve radar durur.
Muafiyet isteğini Android tarafı (`TabletActivity`) ilk açılışta kendiliğinden ister; burada yalnız
durum okunur (0 token) ve kabul sihirbazına kanıt olarak verilir.

Huawei'nin kendi "Uygulama başlatma" yöneticisi standart API'ye bağlı değildir; Huawei cihazda muafiyet
verilmiş olsa bile tek satırlık elle adım hatırlatılır.
"""


def status():
    """{'android': bool, 'exempt': bool|None, 'manufacturer': str, 'line': str, 'huawei_step': str}"""
    try:
        from java import jclass
    except ImportError:
        return {'android': False, 'exempt': None, 'manufacturer': '', 'huawei_step': '',
                'line': 'Masaüstü: pil kısıtı yok.'}
    try:
        context = jclass('com.chaquo.python.Python').getPlatform().getApplication()
        Context = jclass('android.content.Context')
        manager = context.getSystemService(Context.POWER_SERVICE)
        exempt = bool(manager.isIgnoringBatteryOptimizations(context.getPackageName()))
        manufacturer = str(jclass('android.os.Build').MANUFACTURER or '')
    except Exception:
        return {'android': True, 'exempt': None, 'manufacturer': '', 'huawei_step': '',
                'line': 'Pil muafiyeti okunamadı.'}
    huawei = manufacturer.lower() in ('huawei', 'honor')
    step = ('Huawei: Ayarlar → Pil → Uygulama başlatma → Meczup Atölye → "Elle yönet" '
            '(otomatik başlatma, ikincil başlatma, arka planda çalış açık).') if huawei else ''
    line = ('Pil iyileştirmesi muaf: gece işleri uyutulmaz.' if exempt else
            'Pil iyileştirmesi açık: gece yedeği ve 08:00 özeti kaçabilir. Atölye açılışta muafiyet ister.')
    return {'android': True, 'exempt': exempt, 'manufacturer': manufacturer, 'huawei_step': step, 'line': line}
