"""M17-c (sahip, 8 Aralık 2026): M17 listesinde "Kendiliğinden" işaretli öğeler elle düğme olarak kalmaz.

Her öğe için önce otomatiğin gerçekten var olduğu doğrulanır; sonra elle düğme kalkar. Bu dosya parça parça
büyür (M17-c1, c2 …); kalkan düğme geri gelmez.

* c1 · "Devir özetini şimdi yenile": özet zincir olaylarıyla zaten yenileniyordu; bölüm açılınca güncel özet
  yerel kayıtlardan (0 token) kendiliğinden gelir, yalnız "kopyala" kalır.
* c1 · "Coinbase fiyatını getir": fiyat sanal portföy bölümü açılınca ve parite değişince kendisi gelir.
* c2 · önizleme ve maliyet düğmeleri (10): önizlemeler yerel ve maliyetsiz (dışarıya çağrı, harcama yok —
  sunucuda yalnız veritabanı okur); seçim değişince `kendiligindenOnizle` kendisi yazar, kapalı bölümde açılınca
  çalışır. Ücretli ya da geri alınamaz adım önizlemenin altındaki tek onay düğmesinde kalır. 2.5D HTML önizleme
  tarz onayında sunucuda kendisi üretilir, sahne değişip düştüyse ekran açılınca yenilenir.
* c3 · "Dil paketini sabitle": son dil çıktısı da onaylanınca paket kendiliğinden sabitlenir (yerel, maliyetsiz).
* c3 · "Aynı videoyu kontrol et" ve "Kalan ölçüm dönemlerini sürdür": takılan (blocked) gizli video/dil işlemi
  işçi döngüsünde bir kez kendiliğinden kurtarılır (yeni POST yok), yedekten dönüşte duraklayan ölçüm (yalnız
  okuma) kendiliğinden sürer. Kasıtlı duruş (sahibin "durdur"u, yedekten dönüşteki dış yazma duraklatması) ve
  ikinci takılma kararı çiğnenmesin diye "Elle seçenekler" satırında kalır.
* c4 · kurtarma düğmeleri (M26 ilkesi): "Yerel müzik kaydını kurtar", "Yerel sonucu kurtar", "Bu kayıtlı sonucu
  yerelden kurtar" ve "Yerel kaydı ve işlem bağlantısını tamamla": diske inmiş müzik, döküm ve elle üretim sonucu
  raporlama işçisinde kendiliğinden kaydedilir (yeni çağrı yok, her kayıt süreç başına bir kez). Sonucu bir işe
  bağlamak sahibin seçimiyse "Elle seçenekler · sonucu bir işe bağla" altında kalır.
"""
import unittest
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / 'sunucu' / 'web'


def source(name):
    return (WEB / name).read_text(encoding='utf-8')


class GoneButtons(unittest.TestCase):
    GONE = {
        'episode-studio.js': ('Devir özetini şimdi yenile',
                              'Bölümün yayın hedeflerini birlikte önizle', 'Parçaları ve toplam çeviri maliyetini gör',
                              'Seçili düzeltmenin yeni maliyetini gör', 'Tanıtım üretimini ve toplam maliyeti gör',
                              'Gerçek tanıtım yayın hedeflerini gör', '2.5D HTML önizleme üret (sıfır kredi)',
                              'Reklam planını önizle (harcama yapmaz)', 'Zamanlı yayını önizle (publishAt)',
                              'Kapak / seri değişikliğini önizle', 'Altyazı onarımını önizle',
                              'Dil paketini sabitle'),
        'calisma.js': ('Coinbase fiyatını getir', 'Yerel müzik kaydını kurtar', 'Yerel kaydı ve işlem bağlantısını tamamla'),
        'project-center.js': ('Yerel sonucu kurtar', 'Bu kayıtlı sonucu yerelden kurtar'),
    }

    def test_manual_buttons_do_not_come_back(self):
        for name, labels in self.GONE.items():
            text = source(name)
            for label in labels:
                self.assertNotIn(label, text, f'{name}: {label}')

    def test_handoff_summary_loads_when_opened(self):
        text = source('episode-studio.js')
        self.assertIn("devir.addEventListener('toggle',()=>{if(devir.open)showBrief()", text)
        self.assertIn("api(queryPath('/api/devir-ozeti',{work:work.id}))", text)
        self.assertIn("'Devir özetini kopyala'", text)

    def test_price_comes_by_itself(self):
        text = source('calisma.js')
        self.assertIn("symbol.addEventListener('change', () => void quote());", text)
        self.assertIn("section.addEventListener('toggle', () => { if (section.open) void quote(); });", text)


class PreviewsComeByThemselves(unittest.TestCase):
    """c2: her önizleme yeri kendiliğinden çalışır; onay düğmeleri yerinde kalır."""
    APPROVALS = ('Listelenen yayın kapsamını tek kararla planla', 'Bu parçalı çeviri kapsamını başlat',
                 'Yalnız bu parça düzeltmelerini başlat', 'Bu kapsamla mevcut işlerde tanıtım üret',
                 'Bu tanıtım metni ve dosyalarını tek kararla planla', 'Sınırlı reklam planını mühürle (harcama yapmaz)',
                 'Zamanlı yayını onayla ve uygula', 'Kapak / seri işlemini onayla ve uygula',
                 'Tek dil altyazı onarımını uygula')

    def test_helper_waits_for_closed_section_and_debounces(self):
        text = source('calisma.js')
        self.assertIn('function kendiligindenOnizle(alan, onizle, {bekle = 500, hazir = () => true} = {})', text)
        self.assertIn("alan.closest('details:not([open])')", text)
        self.assertIn("kapali.addEventListener('toggle', yenile, {once: true})", text)

    def test_every_preview_site_uses_helper_and_keeps_its_approval(self):
        text = source('episode-studio.js')
        self.assertGreaterEqual(text.count('kendiligindenOnizle('), 9)
        for label in self.APPROVALS:
            self.assertIn(label, text, label)

    def test_previews_are_local_only(self):
        import ast, re
        root = WEB.parent
        targets = {'episode_release.py': ['preview'], 'episode_translation.py': ['preview', 'revision_preview'],
                   'promotion_production.py': ['preview', 'revision_preview', 'publication_preview'],
                   'youtube_extras.py': ['preview_schedule', 'preview_extras', 'preview_caption_repair']}
        for name, functions in targets.items():
            src = (root / name).read_text(encoding='utf-8')
            for node in ast.walk(ast.parse(src)):
                if isinstance(node, ast.FunctionDef) and node.name in functions:
                    body = ast.get_source_segment(src, node)
                    self.assertFalse(re.search(r'urlopen|requests\.|http\.client|ask_gemini|upload', body), name + ':' + node.name)

    def test_25d_preview_built_on_style_approval(self):
        server = (WEB.parent / 'atolye.py').read_text(encoding='utf-8')
        self.assertIn("board=cinecode_studio.approve_style_frames(db,data)", server)
        self.assertIn("cinecode_studio.build_film_html(db,asset_root(),board['work'],board['id'])", server)
        text = source('episode-studio.js')
        self.assertIn('cinecodeOnizlemeIstendi', text)


class StuckWorkRecoversItself(unittest.TestCase):
    """c3: takılan iş kendisi kurtarılır; kasıtlı duruş Elle seçeneklerde kalır."""

    def test_worker_runs_recovery_and_measurement_resume(self):
        server = (WEB.parent / 'atolye.py').read_text(encoding='utf-8')
        self.assertIn('youtube_recovery.automatic(db,asset_root());youtube_extras.automatic_feedback_resume(db)', server)

    def test_manual_rows_live_under_elle_secenekler(self):
        text = source('episode-studio.js')
        self.assertIn("companyDetails('Elle seçenekler · durdurulan işlemi aynı videoda yeniden kontrol et')", text)
        self.assertIn("companyDetails('Elle seçenekler · durdurduğun ölçümü sürdür')", text)
        release = (WEB.parent / 'episode_release.py').read_text(encoding='utf-8')
        self.assertIn('youtube_recovery.manual_needed(db,', release)

    def test_package_freezes_on_last_review(self):
        package = (WEB.parent / 'episode_package.py').read_text(encoding='utf-8')
        self.assertIn('frozen = freeze_when_ready(db, work, root)', package)


class LocalResultsRecoverThemselves(unittest.TestCase):
    def test_worker_calls_self_recovery(self):
        server = (WEB.parent / 'atolye.py').read_text(encoding='utf-8')
        self.assertIn('kendiliginden_kurtar()  # M17-c4', server)
        self.assertIn('KENDILIGINDEN_DENENDI.add(key)', server)

    def test_binding_choice_stays_under_elle(self):
        self.assertIn("companyDetails('Elle seçenekler · sonucu bir işe bağla')", source('calisma.js'))


if __name__ == '__main__':
    unittest.main()
