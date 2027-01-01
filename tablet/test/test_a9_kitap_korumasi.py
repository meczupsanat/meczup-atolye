"""A9, A11, C6, ADR-080 — aynı kitap koruması: koruma eserin adına değil, sahibin kitabına ve metnine bakar.

* Adında "şiir", "kitap" ya da "meczup" geçen iş ücretsiz modelle yürür (A9); iş durursa nedeni doğru söylenir.
* Kitabın metni hangi eserden çıkarsa çıksın paylaşımda durur (A11).
* Ücretsiz modele kitabın yalnız küçük, değişmeyen bir payı gider (sahip, 1 Ocak 2027); metnin tamamını isteyen iş bekler.
* Kitaptan mı bilinmeyen şiir sorulur (C6).

Dizeler deneme için uydurulmuştur; hiçbir gerçek eserden değildir. Hepsi sohbetten."""
import unittest

from deneme_duzeni import Atolye

KITAP = 'Meczup — Bir Asıldan Arta Kalan'
SIIR = ('Bakır tasın dibinde uyuyan ay', 'Uyanmadan sordu yolunu bana', 'Kırk basamak indim sabaha karşı',
        'Her basamakta bir ad unuttum', 'Avlunun taşı soğuk ve sabırlı', 'Rüzgâr kapıyı iki kez yokladı',
        'İçeride kimse yok dedim kendime', 'İçeride kimse çoğaldı durdu', 'Terzi iğneyi tersinden tuttu',
        'Söküğü değil karanlığı dikti', 'Ben o dikişin ucunda bekledim', 'Bir ip boyu uzadı gece')
YABANCI = ('Tezgâhın üstünde yarım bir elma', 'Pazarcı güneşi ipe seriyor', 'Çocuklar taşlıyor suyun yüzünü',
           'Akşam eteğinden tutup gidiyor', 'Kimse sormuyor kaçta döneceğini')


def dizeler(prompts, siir=SIIR):
    return [p for p in prompts if any(d in p for d in siir)]


class Deneme(unittest.TestCase):
    def soyle(self, a, message):
        reply = a.soyle(message)
        self.assertNotIn('hata', reply, f'{message[:60]}: {reply}')
        print(f'> {message[:70]!r}\n  < {reply["reply"][:260]!r}')
        return reply['reply']

    def kitap(self, a):
        """Sahip kitabını Atölye'ye verir: eser açar, dosyasını yükler."""
        work = a.eser(KITAP, 'Kitap')
        # Kitap kısa kalmasın: şiirin çevresinde başka dizeler de var.
        diger = '\n'.join(f'{n}. sokağın lambası {n} kere söndü ve kimse saymadı' for n in range(1, 40))
        a.yukle(work, 'kitap-son-hal.txt', 'I\n\n' + '\n'.join(SIIR) + '\n\nII\n\n' + diger)
        return work

    def ucretsize_gitmedi(self, a, siir=SIIR):
        with a.gemini.lock:
            sizan = [c for c in a.gemini.calls if c['ucretsiz'] and any(d in c['prompt'] for d in siir)]
        self.assertEqual(len(sizan), 0, 'dizeler ücretsiz modele gitti: ' + (sizan[0]['prompt'][:200] if sizan else ''))

    def azi_gitti(self, a, siir=SIIR):
        """Bütün çağrılar birlikte sayılır: kitabın dizelerinin en çok üçte biri ücretsiz modele gitmiş olabilir."""
        with a.gemini.lock:
            giden = {d for c in a.gemini.calls if c['ucretsiz'] for d in siir if d in c['prompt']}
        print('ücretsiz modele giden dize:', len(giden), '/', len(siir))
        self.assertLessEqual(len(giden) * 3, len(siir), giden)

    def durum(self, a, seconds=45):
        """Duran işin sahibe söylenen nedeni."""
        return a.bekle(lambda: (a.oku("SELECT error FROM personal_runs WHERE state='blocked' ORDER BY rowid DESC LIMIT 1")
                                or [('',)])[0][0], seconds) or ''


class AdaBakmaz(Deneme):
    def test_adinda_siir_kitap_gecen_is_ucretsiz_modelle_yurur(self):
        with Atolye() as a:
            self.kitap(a)
            for soz in ('Deniz feneri üzerine bir şiir yaz', 'çocuklar için kitap önerileri listesi hazırla',
                        'Meczup kelimesinin kökeni üzerine kısa bir yazı yaz', 'kitap fuarı için davet metni yaz'):
                reply, _, geldi = a.ver(soz, 60)
                print(f'> {soz}\n  < {reply.get("reply", reply)[:110]!r} | {"SONUÇ" if geldi else "SONUÇ YOK: " + self.durum(a, 1)}')
                self.assertTrue(geldi, soz)
                self.soyle(a, 'teşekkürler')
            self.assertTrue(a.ver('Kar üzerine bir şiir yaz', 60)[2])
            self.assertTrue(a.ver('düzelt, daha kısa olsun', 60)[2], 'düzeltme takıldı')  # kendi yazdığı kitap sayılmaz
            self.ucretsize_gitmedi(a)

    def test_kitabin_tanitimi_ucretsiz_modelle_yazilir(self):
        with Atolye() as a:
            self.kitap(a)
            self.assertTrue(a.ver('Bir Asıldan Arta Kalan için arka kapak yazısı yaz', 60)[2], 'iş bekledi: ' + self.durum(a, 1))
            self.assertTrue(any('kısaltılarak verildi' in p for p in a.istemler('ajanısın')), 'model metnin kısaldığını bilmiyor')
            self.assertTrue(a.ver('düzelt, daha kısa olsun', 60)[2])
            self.azi_gitti(a)

    def test_metnin_tamamini_isteyen_is_bekler(self):
        with Atolye() as a:
            self.kitap(a)
            a.gemini.metin = lambda p: 'TAM METİN GEREK' if 'kısaltılarak verildi' in p else 'Düzeltilmiş metin burada, dizeler yerli yerinde duruyor.'
            reply, _, geldi = a.ver('Bir Asıldan Arta Kalan için düzeltilmiş baskı metni hazırla', 25)
            neden = self.durum(a)
            print('neden:', neden, '|', reply.get('reply'))
            self.assertFalse(geldi)
            self.assertNotIn('Model bağlı değil', neden)
            self.assertIn('metnin tamamını istiyor', neden)
            self.azi_gitti(a)
            a.ucretli_anahtar()  # bağlanınca kendiliğinden sürer
            self.assertTrue(a.bekle(lambda: a.sonuc_sayisi() > 0, 60), 'ücretli anahtar gelince iş sürmedi')
            self.azi_gitti(a)

    def test_kitaptan_mi_bilinmeyen_metin_sorulur(self):
        with Atolye() as a:
            work = a.eser('Şiir defteri')
            a.yukle(work, 'defter.txt', '\n'.join(YABANCI))
            self.soyle(a, 'Şiir defteri için tanıtım yazısı yaz')
            self.assertIn('sordum', self.durum(a))
            card = next(i for i in a.api('/api/bugun')['items'] if i.get('need_kind') == 'book_text')
            self.assertEqual((card['work_title'], card['apply_label']), ('Şiir defteri', 'Evet, kitabımdan'))
            self.ucretsize_gitmedi(a, YABANCI)
            self.soyle(a, 'hayır')
            self.assertTrue(a.bekle(lambda: a.sonuc_sayisi() > 0, 60), '"hayır" denince iş sürmedi')
            # "Hayır" yalnız sorulan metindir: yeni dosya yeniden sorulur.
            a.yukle(work, 'yeni.txt', '\n'.join(SIIR))
            self.soyle(a, 'Şiir defteri için arka kapak yazısı yaz')
            self.assertIn('sordum', self.durum(a))
            self.ucretsize_gitmedi(a)


class MetneBakar(Deneme):
    def paylas(self, a, metin):
        a.ucretli_anahtar()  # kitabın dizelerini ancak ücretli ya da yerel model görüp yazıya koyabilir
        a.gemini.metin = lambda _: metin
        self.assertTrue(a.ver('Liman işçileri üzerine kısa bir yazı yaz')[2])
        a.gemini.metin = None
        reply = self.soyle(a, 'Liman işçileri yazısını paylaş')
        self.ucretsize_gitmedi(a)  # B7: platform metni yazılırken de
        if reply.endswith('Böyle paylaşayım mı?'):
            self.soyle(a, 'evet')
        return reply, a.oku('SELECT COUNT(*) FROM publication')[0][0]

    def test_on_iki_dize_baska_eserden_de_cikmaz(self):
        with Atolye() as a:
            self.kitap(a)
            reply, giden = self.paylas(a, 'Bugün limandan bir not.\n\n' + '\n'.join(SIIR))
            self.assertEqual(giden, 0, 'kitabın 12 dizesi başka eserden yayına verildi')
            self.assertIn('Kitap yayın koruması', reply)

    def test_satirlari_birlestirilmis_dizeler_de_durur(self):
        with Atolye() as a:
            self.kitap(a)
            _, giden = self.paylas(a, 'Not: ' + ' / '.join(d.lower().replace('â', 'a') for d in SIIR))
            self.assertEqual(giden, 0)

    def test_kisa_kesit_ve_baska_siir_paylasilir(self):
        with Atolye() as a:
            self.kitap(a)
            _, giden = self.paylas(a, '\n'.join(SIIR[:4]) + '\n\n' + '\n'.join(YABANCI * 3))
            self.assertGreater(giden, 0)


class Sohbet(Deneme):
    def test_yapistirilan_kitap_siirinin_azi_gider(self):
        with Atolye() as a:
            self.kitap(a)
            reply = self.soyle(a, 'Şu şiir sence nasıl olmuş?\n\n' + '\n'.join(SIIR[:8]))
            self.assertIn('tamamını değil', reply)  # gördüğü kadarını gördüğünü söyler
            self.soyle(a, 'merhaba, bugün nasılsın?')  # sonraki sözle geçmişten de gitmez
            self.azi_gitti(a)
            self.assertTrue(a.istemler('bugün nasılsın'), 'sohbet kilitlendi')
            a.ucretli_anahtar()
            self.soyle(a, 'Peki bunu nasıl buldun?\n\n' + '\n'.join(SIIR[:8]))
            self.assertTrue(all(any(d in p for p in a.istemler('"yeni_mesaj"')) for d in SIIR[:8]), 'ücretli anahtar varken Meczup şiiri görmeli')
            self.azi_gitti(a)

    def test_kitap_kayitli_degilken_sorar(self):
        with Atolye() as a:
            reply = self.soyle(a, 'Şu dizelere bir bak:\n\n' + '\n'.join(SIIR[:8]))
            self.assertIn('kitab', reply.lower())
            self.assertTrue(reply.rstrip().endswith('?'), reply)
            self.soyle(a, 'evet')
            self.soyle(a, 'ikinci kıtası sence nasıl?')
            self.soyle(a, 'bir daha bakar mısın:\n' + '\n'.join(SIIR[:8]))
            self.azi_gitti(a)

    def test_kitaptan_degilse_konusur(self):
        with Atolye() as a:
            reply = self.soyle(a, 'Şu dizelere bir bak:\n\n' + '\n'.join(YABANCI))
            self.assertTrue(reply.rstrip().endswith('?'), reply)
            self.ucretsize_gitmedi(a, YABANCI)
            self.soyle(a, 'hayır, kitaptan değil')
            self.assertTrue(dizeler(a.istemler('"yeni_mesaj"'), YABANCI), '"hayır" denince Meczup şiire bakmadı')
            reply = self.soyle(a, 'Peki şimdi nasıl:\n\n' + '\n'.join(YABANCI))
            self.assertNotIn('kitab', reply.lower())  # aynı metin ikinci kez sorulmaz

    def test_siirle_verilen_ceviri_bekler(self):
        with Atolye() as a:
            self.kitap(a)
            a.gemini.metin = lambda p: 'TAM METİN GEREK'
            a.ver('Şu şiirin İngilizce çevirisini yaz:\n\n' + '\n'.join(SIIR[:8]), 15)
            neden = self.durum(a)
            print('neden:', neden)
            self.assertIn('metnin tamamını istiyor', neden)
            self.azi_gitti(a)

    def test_kitaptan_mi_bilinmeyen_siirle_is(self):
        with Atolye() as a:
            reply = self.soyle(a, 'Şu şiiri İngilizceye çevir:\n\n' + '\n'.join(YABANCI))
            self.assertTrue(reply.rstrip().endswith('?'), reply)
            self.assertIn('sordum', self.durum(a))
            self.azi_gitti(a, YABANCI)
            self.soyle(a, 'hayır, kitaptan değil')
            self.assertTrue(a.bekle(lambda: a.sonuc_sayisi() > 0, 60), '"hayır" denince iş sürmedi')

    def test_dizesi_olmayan_seri_isi_hemen_baslar(self):
        """17 karar yüklü olduğu için "Eşik" kendiliğinden seriye bağlıdır; bu onu bekletmez."""
        with Atolye() as a:
            a.eser('Eşik', 'Video', ('Kurgu',))
            self.assertTrue(a.ver('Eşik için tanıtım yazısı yaz', 60)[2], 'iş bekledi: ' + self.durum(a, 1))

    def test_oda_sohbetinde_de_azi_gider(self):
        with Atolye() as a:
            self.kitap(a)
            work = a.eser('Liman notları')
            for soz in ('Şuna bakar mısın:\n' + '\n'.join(SIIR[:6]), 'bugün nasılsın?'):
                self.assertNotIn('hata', a.api('/api/sohbet', {'work': work, 'room': 'Redaktör', 'agent': 'Yazar',
                                                               'mode': 'local', 'message': soz}))
            self.azi_gitti(a)
            self.assertTrue(a.istemler('bugün nasılsın'))


if __name__ == '__main__':
    unittest.main()
