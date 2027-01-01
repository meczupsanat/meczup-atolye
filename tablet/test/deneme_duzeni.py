"""Sahibin yaptığı gibi deneme (ADR-030, madde 9): gerçek sunucu ayrı süreçte açılır, Gemini'nin yerinde yerel
bir taklit durur, iş **sohbetten** verilir. Veritabanına elle değer yazılmaz.

    class Deneme(unittest.TestCase):
        def test_x(self):
            with Atolye() as a:
                a.ver('Kuş evleri üzerine kısa bir yazı yaz')   # iş verir, sonucu bekler
                a.soyle('teşekkürler')                          # yalnız konuşur
                a.istemler('Danışman')                          # modele giden istemler

Dış ağ kapalıdır (vekil adresi boşa bakar); yalnız taklit modele ulaşılır.
"""
import http.server
import io
import json
import os
import re
import secrets
import socket
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

SERVER = Path(__file__).resolve().parents[1] / 'sunucu'
MODELS = ('gemini-4-hydrogen', 'gemini-3.8-flash', 'gemini-3.5-flash-lite', 'gemini-3.1-pro-preview')
FREE_KEY = 'AIzaSyDENEME-UCRETSIZ-ANAHTAR-0001FREE'  # gerçek anahtar değil
PAID_KEY = 'AIzaSyDENEME-UCRETLI-ANAHTAR-00002PAID'  # gerçek anahtar değil
LAUNCH = ("import sys; sys.path.insert(0, sys.argv[1]); import atolye; "
          "exec(sys.argv[5]) if sys.argv[5:] else None; "
          "atolye.GEMINI_MODELS_URL = sys.argv[2]; atolye.TOKEN = 'deneme-kodu'; "
          "sys.argv = ['atolye', '--port', sys.argv[3], '--data-dir', sys.argv[4]]; atolye.main()")


# `ag=True`: finans masasının sayfaları ve ansiklopedi taklitten gelir (gerçek ağ kapalı). Finans saati beklenmez; veriler
# açılıştan 45 saniye sonraki ilk turda çekilir.
AG = ("import acik_veri, finance_desk, studio_automation, urllib.parse, urllib.request; finance_desk.REPORT_HOUR = 0; SAHTE = sys.argv[2]; "
      "studio_automation.fetch_feed = acik_veri.getir = finance_desk.http_get = lambda url, *_, **__: urllib.request.build_opener(urllib.request.ProxyHandler({}))"
      ".open(SAHTE.split('/v1beta')[0] + '/sayfa?u=' + urllib.parse.quote(url), timeout=10).read()")
# Yerleşik özel günler kapalıdır: 30 Aralık–1 Ocak arasında Yeni Yıl kartı ilgisiz denemelere giriyordu. Deneme kendi gününü ekler.
TAKVIMSIZ = 'import character_engine; character_engine.SPECIAL_DAYS = ()'
KURAL = 'import meczup_dialogue; meczup_dialogue.ellerde = lambda *_: False'  # ADR-075: model bağlı değilken geçerli kelime kuralları
TEKRARSIZ = "import meczup_sesi; meczup_sesi.tekrar = lambda *_: ''"
# `sosyal=True`: X, Threads ve Facebook'a giden istekler taklide gider; gönderiler `gemini.yayinlar`da [(platform, metin)] birikir.
SOSYAL = '''
import dis_servisler, json, urllib.request
YER = sys.argv[2].split('/v1beta')[0] + '/sosyal'
def _gonder(yol, body):
    istek = urllib.request.Request(YER, json.dumps({'yol': yol, 'body': body}).encode())
    return json.loads(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(istek, timeout=10).read())
atolye.x_request = lambda path, token, body=None: _gonder('x/' + path, body)
def _http(method, url, token='', body=None, **_):
    got = _gonder(url, body if isinstance(body, dict) else None)
    if isinstance(got, dict) and got.get('izin_yok'):
        raise dis_servisler.ConnectionRequired('Servis izni reddetti (HTTP 403).')
    return got
dis_servisler.http = _http
import social_accounts, social_posts
social_posts.api_json = lambda url, token='', body=None, form=False: _gonder(url, body)
social_accounts.meta_izinleri = lambda token: ' '.join(_gonder('izinler', None).get('izinler', []))
import community_sync
_asil = community_sync._api_json
community_sync._api_json = lambda url, token='', *a, **k: _gonder('gundem/' + url, None) if 'trends/by/woeid' in url or 'chart=mostPopular' in url \
    else _asil(url, token, *a, **k)
'''
GUNDEM = {}  # `sosyal=True`: {'X': [başlık], 'YouTube': [başlık]}: platformun kendi gündemi
HABERLER = []  # haber başlığı, (başlık, adres) ya da (başlık, adres, yayın günü): Araştırmacı'nın baktığı her haber adresi bunları verir (boşken kaynak yok)
SAYFALAR = {}  # haber başlığı → haberin kendi sayfası (HTML); verilmezse sayfa açılmaz
FIYAT = {'PAXG-USD': 4321.5, 'BTC-USD': 98765.0}  # ons altın ve bitcoin, son gün
MAKALELER = {}  # konu sözü → [(ad, yıl)]: Crossref'in taklidi
ARSIV = {}  # İngilizce konu sözü → [(ad, lisans kodu)]: Wikimedia Commons'ın taklidi; lisans süzgeci gerçek kodundur
CEVIRI = {}  # Türkçe madde → İngilizce adı (Vikipedi'nin dil bağlantısı)
YAVAS = {}  # adresin bir parçası → saniye: o kaynak geç cevap verir
ISTENEN = []  # açık kaynaklara giden adresler (`ag=True`)
ANSIKLOPEDI = {'yağmur': 'Yağmur, atmosferdeki su buharının yoğunlaşıp damlalar hâlinde yeryüzüne düşmesidir.'}


def _sayfa(url):
    """Coinbase günlük mumları (60 gün, son gün `FIYAT`) ve Türkçe Vikipedi araması; öteki kaynaklar yok (404)."""
    ISTENEN.append(urllib.parse.unquote_plus(url))
    time.sleep(next((v for k, v in YAVAS.items() if k in url), 0))
    if 'tr.wikipedia.org' in url:
        found = next((k for k in ANSIKLOPEDI if k in urllib.parse.unquote_plus(url).lower()), None)
        return json.dumps({'query': {'pages': [{'pageid': 1, 'index': 1, 'title': found.capitalize(), 'extract': ANSIKLOPEDI[found],
                                                **({'langlinks': [{'title': CEVIRI[found]}]} if found in CEVIRI else {}), 'fullurl': 'https://tr.wikipedia.org/wiki/' + found}] if found else []}}).encode()
    if 'commons.wikimedia.org' in url:
        found = next((v for k, v in ARSIV.items() if k in urllib.parse.unquote_plus(url).lower()), [])
        return json.dumps({'query': {'pages': [{'pageid': n, 'index': n, 'title': f'File:{ad}.jpg', 'imageinfo': [{
            'mime': 'image/jpeg', 'width': 3000, 'height': 2000, 'thumburl': f'https://upload.wikimedia.org/{n}.jpg', 'descriptionurl': f'https://commons.wikimedia.org/wiki/File:{n}',
            'extmetadata': {'License': {'value': lisans}, 'Artist': {'value': 'Deneme'}}}]} for n, (ad, lisans) in enumerate(found)]}}).encode()
    if 'upload.wikimedia.org' in url:
        return jpeg(1280, 853)
    if 'metmuseum.org' in url:
        return b'{"objectIDs": []}'
    if 'api.crossref.org' in url:
        found = next((v for k, v in MAKALELER.items() if k in urllib.parse.unquote_plus(url).lower()), [])
        return json.dumps({'message': {'items': [{'title': [t], 'DOI': f'10.1234/deneme.{n}', 'published': {'date-parts': [[y]]}, 'container-title': ['Dergi']}
                                                 for n, (t, y) in enumerate(found)]}}).encode()
    if any(x in url for x in ('api.openalex.org', 'wikidata.org', 'en.wikipedia.org')):  # bulunamadı; 404 verilse kod "ağ yok" sayıp öteki kapılara bakmaz
        return b'{"results": [], "search": []}'
    page = next((v for t, v in SAYFALAR.items() if url == f'https://example.org/{abs(hash(t))}'), None)
    if page:
        return page.encode()
    if HABERLER and ('news.google' in url or 'rss' in url.lower() or 'feed' in url.lower()):
        return ('<rss><channel>' + ''.join(
            f'<item><guid>{abs(hash(t))}</guid><title>{t}</title><link>{link or f"https://example.org/{abs(hash(t))}"}</link>'
            f'<description>Kaynağın kısa özeti.</description>{gun and f"<pubDate>{gun}</pubDate>"}</item>' for t, link, gun in (((h, '') if isinstance(h, str) else h) + ('',) * (3 - len(h) if isinstance(h, tuple) else 1) for h in HABERLER)) + '</channel></rss>').encode()
    last = next((v for k, v in FIYAT.items() if k in url), None)
    if last is None:
        return None
    now = int(time.time()) // 86400 * 86400
    return json.dumps([[now - i * 86400, 1, 1, 1, round(last * (1 - i * .001), 2), 1] for i in range(60)]).encode()


def _goal(prompt):
    found = re.search(r'"kullanici_ana_hedefi": ?"(.*?)"', prompt)
    return (found.group(1) if found else 'konu')[:90]


def _text(prompt):
    return (f"Bu metin '{_goal(prompt)}' talimatı için yazıldı. İnsan bir konuyu ele alırken önce onun nereden "
            'geldiğine bakar, sonra bugün neye dokunduğuna. Kısa, sade ve anlaşılır bir anlatım seçildi; okurun ilk '
            'cümlede konuyu yakalaması amaçlandı. Son paragraf okuru kendi deneyimine çağırır ve yazıyı açık bir '
            'soruyla kapatır.')


ROOMS = (('gider', 'ledger'), ('performans', 'analysis'), ('kampanya', 'marketing'), ('teklif', 'mail'),
         ('takvim', 'social'), ('altın', 'finance'), ('şarkı', 'Müzisyen'), ('klip', 'Kurgu'), ('kapak', 'Kurgu'),
         ('afiş', 'Kurgu'), ('araştır', 'Tasarı'))


PLATFORM_METNI = {'X': 'Geceyi ışıkla ölçen bir adam.', 'Threads': 'Bugün bir defter okudum, içim ısındı. Siz ne okudunuz?',
                  'Instagram': 'Kıyıda tek başına duran o taş kule.', 'Facebook': 'Kasabanın yaşlıları bu hikâyeyi hâlâ anlatır.',
                  'YouTube': 'Bu videoda eski bir mesleğin son günü var.', 'TikTok': 'Lamba yanarsa gemi döner.'}


def _platformlar(prompt):
    return re.findall(r'^- (X|Threads|Instagram|Facebook|YouTube|TikTok):', prompt, re.M)


def answer(prompt):
    """Taklit modelin cevabı: istemin türüne göre beklenen biçim, içerik hep aynı düz metin."""
    if 'ajanısın' in prompt[:200] and '## Düzeltilmiş teslim' not in prompt[:1500]:
        return _text(prompt)
    if 'ÇIKTI BİÇİMİ (JSON)' in prompt and 'açılmayanlar' in prompt:
        found = re.search(r'"sahibin_talimatı": ?"(.*?)"', prompt)
        said = (found.group(1) if found else prompt[-400:]).lower()
        room = next((r for word, r in ROOMS if word in said), 'Redaktör')
        return json.dumps({'odalar': [{'oda': room, 'ajan': '', 'kademe': 'flash', 'neden': 'iş bu odanın',
                                       'bekler': [], 'not': ''}], 'açılmayanlar': [], 'özet': 'tek oda', 'öneri': ''},
                          ensure_ascii=False)
    if 'Danışmanısın' in prompt:
        return 'DANISMAN-CEVABI: A, çünkü not kısalığa odaklanıyor.'
    if 'kullanici_duzeltme_talimati' in prompt and 'Düzeltilmiş teslim' in prompt[:1500]:
        return 'TEŞHİS: son paragraf uzundu.\n## Düzeltilmiş teslim\n' + _text(prompt)
    if 'KARAR: HAZIR' in prompt:
        return 'KARAR: HAZIR\n- Metin talimata uygun, eksik yok.'
    if 'KARAR: GEÇTİ' in prompt[:2500]:
        return 'KARAR: GEÇTİ\nTeslim hedefe uygun.'
    if "Sen Meczup'sun" in prompt:
        return 'Seni duydum; bunu birlikte düşünelim.'
    if '## Düzeltilmiş teslim' in prompt:
        return '## Eleştiri\n- Giriş daha net olabilir.\n\n## Düzeltilmiş teslim\n' + _text(prompt)
    return _text(prompt)


class FakeGemini:
    """Yerel taklit. `calls`: modele giden istemler. `delay`: (istem → saniye). `status`: (istem → HTTP kodu).
    `metin`: (istem → ajanın yazacağı metin ya da ''): işin çıktısı belli bir metin olsun diye.
    `sohbet`: (sahibin sözü → Meczup'un sohbet cevabı; gizli kayıt satırı burada verilir).
    `haber`: (haber başlığı → gideceği yerler, ör. ['is', 'paylasim']; boşsa elenir): Araştırmacı'nın taraması.
    `platform`: (platform, istem → o platformun metni, {'soz': …, 'metin': …} ya da {'uymuyor': neden}); verilmezse her biri ayrı bir metin alır.
    `denetim`: (istem → {platform: neden}): Meczup'un yayından önceki okumasında kalan metinler; verilmezse hepsi geçer.
    `ret`: (platforma giden yol → HTTP kodu ya da 0): platform gönderiyi kabul etmesin diye.
    `gorsel`: (istem → sahibin eklediği görselin tarifi): işe verilen görsel sözle anlatılırken.
    `yer`: (istem → {'yer_nedeni': …, 'konu_turu': …}): Meczup yerini kendi seçerken yazdığı neden ve konunun türü.
    `tepki`: (model → (kaç saniye sonra, HTTP kodu)): modelin kendisi geç kalsın ya da hata versin diye.
    `niyet`: (sahibin sözü → 'iş' / 'düzelt' / … ya da ''): sohbette niyet sorulunca modelin vereceği karar.
    `anlar`: model açık iş emrini görünce gizli satırla işi başlatır (False: yalnız `sohbet`in dediği).
    `dusunce`: modelin cevaptan önce harcadığı düşünme tokenı; gerçekte olduğu gibi çıktı sınırına (`maxOutputTokens`) dahildir ve
    sınıra sığmayan cevap yarıda kesilir (`MAX_TOKENS`). Verilmezse sınır uygulanmaz."""

    def __init__(self):
        self.calls, self.delay, self.status, self.lock = [], None, None, threading.Lock()
        self.tepki, self.modeller, self.dusunce = None, MODELS, None
        self.niyet = self.metin = self.din = self.sohbet = self.haber = self.platform = self.denetim = None
        self.gorsel, self.ret, self.anlar = None, None, True
        self.profil, self.profil_izni, self.hesap_onerisi = {}, True, None  # platformdaki ayarlar · yazma izni · fn(istem) → {ayar: (yeni, neden)}
        self.altyazi = None  # fn(istem) → [(başlangıç ms, bitiş ms, söz)]
        self.gonderiler, self.izinler = [], []  # `sosyal=True`: [(yol, gövde)]; Meta'nın verdiği izinler
        self.yayinlar, self.yer, self.cizim = [], None, ''  # `cizim`: "ÇİZİM TARİFİ" istemine verilecek JSON
        outer = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def _send(self, code, data):
                self.send_response(code)
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):
                if self.path.startswith('/sayfa?u='):
                    data = _sayfa(urllib.parse.unquote(self.path[9:]))
                    return self._send(200 if data else 404, data or b'')
                self._send(200, json.dumps({'models': [
                    {'name': 'models/' + m, 'supportedGenerationMethods': ['generateContent']} for m in outer.modeller]}).encode())

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers['Content-Length'])) or b'{}')
                if self.path == '/sosyal':
                    if outer.ret and outer.ret(body['yol']):  # platform gönderiyi geri çevirir
                        return self._send(outer.ret(body['yol']), b'{}')
                    return self._send(200, json.dumps(outer._sosyal(body['yol'], body['body'] or {})).encode())
                prompt = '\n'.join(p.get('text', '') for c in body.get('contents', []) for p in c.get('parts', []))
                model, action = self.path.split('/')[-1].split(':', 1)
                if action.startswith('countTokens'):
                    return self._send(200, json.dumps({'totalTokens': len(prompt) // 4}).encode())
                if prompt == '.' and self.headers.get('x-goog-api-key') == FREE_KEY:
                    return self._send(429, b'{}')  # faturalama denetimi: ücretsiz anahtarın projesinde Pro yoktur
                with outer.lock:
                    outer.calls.append({'model': model, 'prompt': prompt,
                                        'gorsel': sum('inlineData' in p for c in body.get('contents', []) for p in c.get('parts', [])),
                                        'dusunme': (body.get('generationConfig') or {}).get('thinkingConfig'),
                                        'ucretsiz': self.headers.get('x-goog-api-key') == FREE_KEY})
                if outer.delay:
                    time.sleep(outer.delay(prompt) or 0)
                code = (outer.status(prompt) if outer.status else 200) or 200
                if outer.tepki:
                    wait, code = outer.tepki(model)
                    time.sleep(wait)
                if code != 200:
                    return self._send(code, b'{}')
                text = answer(prompt)
                if outer.haber and 'Bulgular:' in prompt:
                    found = [(int(n), outer.haber(t)) for n, t in re.findall(r'^(\d+)\. Başlık: (.+?) \|', prompt, re.M)]
                    text = json.dumps({'items': [{'no': n, 'alaka': 8 if to else 1, 'keep': bool(to), 'rooms': ['Tasarı'], 'hedef': to,
                                                  'eser': '', 'note': 'Gündemde konuşuluyor.',
                                                  'oneri': 'Bu yöntem Atölye’de denensin.' if 'gelisim' in to else ''} for n, to in found]}, ensure_ascii=False)
                elif outer.haber and '"social_copy"' in prompt:
                    text = json.dumps({'social_copy': 'Bugün bunu konuşuyoruz.', 'tasari_frame': 'Kısa düşünce.', 'kurgu_angle': 'Metin.'}, ensure_ascii=False)
                elif outer.haber and '"option_a"' in prompt:
                    title = re.search(r'Başlık: (.+)', prompt).group(1)
                    text = json.dumps({'title': 'Öneri: ' + title, 'commentary': 'Bizim için önemli.', 'option_a': 'Kısa bir araştırma', 'option_b': 'Beklet'},
                                      ensure_ascii=False)
                if 'PLATFORM METİNLERİ' in prompt:
                    own_text = {p: outer.platform(p, prompt) if outer.platform else PLATFORM_METNI[p] for p in _platformlar(prompt)}
                    if '"soz"' not in prompt:  # yeri sahip seçti: yalnız metin istenir
                        own_text = {p: t['metin'] if isinstance(t, dict) and 'metin' in t else t for p, t in own_text.items()}
                    if '"social_copy"' in prompt or '"soz"' in prompt:
                        text = json.dumps({'metinler': own_text, 'tasari_frame': 'Kısa düşünce.', 'kurgu_angle': 'Metin.',
                                           **(outer.yer(prompt) if outer.yer else {})}, ensure_ascii=False)
                    else:
                        text = json.dumps(own_text, ensure_ascii=False)
                if outer.gorsel and prompt.startswith('GÖRSEL TARİFİ'):
                    text = outer.gorsel(prompt)
                if prompt.startswith('HESAP AYARI'):
                    text = json.dumps({'ayarlar': [{'ayar': k, 'yeni': y, 'neden': n} for k, (y, n) in (outer.hesap_onerisi(prompt) if outer.hesap_onerisi else {}).items()]}, ensure_ascii=False)
                if prompt.startswith('ALTYAZI'):  # ADR-082: döküm, çeviri, düzeltme
                    text = json.dumps({'cues': [{'start_ms': a, 'end_ms': b, 'text': t} for a, b, t in (outer.altyazi(prompt) if outer.altyazi else [])]}, ensure_ascii=False)
                if prompt.startswith('ÇİZİM TARİFİ'):
                    text = outer.cizim
                if prompt.startswith('PAYLAŞIM DENETİMİ'):
                    kalan = outer.denetim(prompt) if outer.denetim else {}
                    text = json.dumps({p: {'gecer': p not in kalan, 'neden': kalan.get(p, '')} for p in PLATFORM_METNI if f'[{p}]' in prompt}, ensure_ascii=False)
                if 'DİNÎ HÜKÜM DENETİMİ' in prompt:  # güvenle gidecek paylaşım: `din(istem)` → 'VAR' / 'YOK' / ''
                    text = outer.din(prompt) if outer.din else 'YOK'
                own = outer.metin(prompt) if outer.metin and _text(prompt) in text else ''
                if own:
                    text = text.replace(_text(prompt), own)
                heard = outer.sohbet and "Sen Meczup'sun" in prompt and re.search(r'"yeni_mesaj":\s?(".*?(?<!\\\\)")', prompt)
                text = (outer.sohbet(json.loads(heard.group(1))) if heard else '') or text
                said = outer.niyet and ('⟦istek|' in prompt or 'ELLERİN (gizli satır)' in prompt) and re.search(r'"yeni_mesaj":\s?(".*?(?<!\\\\)")', prompt)
                wish = outer.niyet(json.loads(said.group(1))) if said else ''
                yeni = re.search(r'"yeni_mesaj":\s?(".*?(?<!\\\\)")', prompt) if 'ELLERİN (gizli satır)' in prompt and outer.anlar and not wish and not re.search('[İi]ş (?:başlatma|açma)[,.]', prompt) and '⟦yap' not in text else None
                if yeni:  # anlayan model: açık iş emrini satıra döker
                    import meczup_intent
                    soz = json.loads(yeni.group(1))
                    emir = next((s for s in (soz, *soz.splitlines()) if meczup_intent.classify(s)['kind'] == 'instruction'), '')
                    if emir:
                        text = f'⟦yap|iş||{emir}⟧'
                if wish and 'ELLERİN (gizli satır)' in prompt:  # ADR-075: kararı işe çeviren satır
                    soz = json.loads(said.group(1))
                    text += f'\n⟦yap|iş||{soz}⟧' if wish == 'iş' else '\n⟦yap|' + {'teşekkür': 'bitti'}.get(wish, wish) + f'|1|{soz if wish == "düzelt" else ""}⟧'
                elif wish:
                    text += f'\n⟦istek|{wish}⟧'
                finish = 'STOP'
                dusunce = outer.dusunce(prompt) if callable(outer.dusunce) else outer.dusunce
                if dusunce is not None:
                    left = max(0, ((body.get('generationConfig') or {}).get('maxOutputTokens') or 65536) - dusunce) * 4  # 4 harf ~ 1 token
                    text, finish = text[:left], 'MAX_TOKENS' if len(text) > left else 'STOP'
                data = json.dumps({'candidates': [{'content': {'parts': [{'text': text}]}, 'finishReason': finish}],
                                   'usageMetadata': {'promptTokenCount': len(prompt) // 4,
                                                     'candidatesTokenCount': len(text) // 4, 'thoughtsTokenCount': dusunce or 0,
                                                     'totalTokenCount': (len(prompt) + len(text)) // 4}})
                self._send(200, (f'data: {data}\n\n' if action.startswith('stream') else data).encode())

        self.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.server.handle_error = lambda *_: None  # öldürülen Atölye'ye yarım kalan cevap
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f'http://127.0.0.1:{self.server.server_port}/v1beta/models'

    def _sosyal(self, path, body):
        if path.startswith('gundem/'):
            return {'data': [{'trend_name': t} for t in GUNDEM.get('X', [])]} if 'woeid' in path else {
                'items': [{'id': f'v{n}', 'snippet': {'title': t}} for n, t in enumerate(GUNDEM.get('YouTube', []))]}
        if path == 'izinler':
            return {'izinler': self.izinler}
        if body:
            with self.lock:
                self.gonderiler.append((path, body))
        if 'brandingSettings' in path or '/2/users/me' in path or 'about' in path or 'biography' in path or body and re.search(r'v24.0/\d+$', path):  # ADR-083: profil ayarı
            return self._profil(path, body)
        if '?fields=images' in path:
            return {'images': [{'source': 'https://scontent.fbcdn.net/gorsel.jpg'}]}
        if 'instagram_business_account' in path:
            return {'instagram_business_account': {'id': '42', 'username': 'meczupsanat'}}
        if 'status_code' in path:
            return {'status_code': 'FINISHED'}
        if path.endswith('/media_publish'):
            with self.lock:
                self.yayinlar.append(('Instagram', next((b.get('caption', '') for p, b in reversed(self.gonderiler) if p.endswith('/media')), '')))
        if path == 'x/tweets' or path.endswith(('/threads', '/feed')):
            with self.lock:
                self.yayinlar.append(('X' if path[:2] == 'x/' else 'Threads' if path.endswith('/threads') else 'Facebook', body.get('text') or body.get('message')))
        return {'data': {'id': '42', 'username': 'meczupsanat'}, 'id': '42', 'access_token': 'sayfa'}

    def _profil(self, path, body):
        if body:
            if self.profil_izni is False:
                return {'izin_yok': True}
            self.profil.update(((body.get('brandingSettings') or {}).get('channel')) or body)
            return {'success': True}
        if 'brandingSettings' in path:
            return {'items': [{'id': 'UC1', 'brandingSettings': {'channel': dict(self.profil)}}]}
        return {'data': dict(self.profil)} if '/2/users/me' in path else dict(self.profil)

    def close(self):
        self.server.shutdown()
        self.server.server_close()


def _free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def eski_kod(commit, target):
    """O sürümün gerçek kodu (`git archive`). Döner: `sunucu` klasörü; geçmişte yoksa None."""
    root = SERVER.parents[1]
    got = subprocess.run(['git', '-C', str(root), 'archive', commit, 'tablet/sunucu'], capture_output=True)
    if got.returncode:
        return None
    with tarfile.open(fileobj=io.BytesIO(got.stdout)) as tar:
        tar.extractall(target, filter='data')
    return Path(target) / 'tablet' / 'sunucu'


class Atolye:
    """Boş veriyle açılan gerçek Atölye süreci. `key=False`: model bağlanmaz. `ag=True`: finans ve ansiklopedi taklitten.
    `sosyal=True`: X, Threads, Facebook taklitten (`hesap` ile bağlanır).
    `delay`: açılışın ilk çağrısından itibaren geçerli bekletme (sonradan ``a.gemini.delay``).
    `tekrar=True`: Meczup kendi son metinlerini tekrarlayan yazıyı geçirmez. Taklit model her habere aynı cümleyi yazdığı için yalnız
    bunu sınayan denemede açılır (`test_t3_tekrar`).
    `kural=True`: ne istendiğine model değil, yedekteki kelime kuralları karar verir (ADR-075).
    `kod`: başka bir sürümün `sunucu` klasörü (`eski_kod`): eski veriyi o sürümün kendisi yazsın diye."""

    def __init__(self, key=True, data=None, ag=False, kod=None, sosyal=False, delay=None, tekrar=False, kural=False):
        self.kod = Path(kod or SERVER)
        self.extra = ['\n'.join([TAKVIMSIZ] + [KURAL] * (kural and not kod) + [AG] * ag + [SOSYAL] * sosyal + [TEKRARSIZ] * (sosyal and not tekrar and not kod))]
        self.delay = delay
        self.key, self.temp = key, None if data else tempfile.TemporaryDirectory()
        self.data = Path(data or Path(self.temp.name) / 'Meczup')

    def __enter__(self):
        self.gemini, self.port = FakeGemini(), _free_port()
        self.gemini.delay = self.delay
        dead = 'http://127.0.0.1:9'
        env = {**os.environ, 'HTTPS_PROXY': dead, 'https_proxy': dead, 'HTTP_PROXY': dead, 'http_proxy': dead,
               'NO_PROXY': '127.0.0.1', 'no_proxy': '127.0.0.1', 'PYTHONDONTWRITEBYTECODE': '1'}
        self.log = tempfile.TemporaryFile()
        self.process = subprocess.Popen([sys.executable, '-c', LAUNCH, str(self.kod), self.gemini.url, str(self.port),
                                         str(self.data), *self.extra], stdout=self.log, stderr=subprocess.STDOUT, env=env)
        try:
            if not self.bekle(self._ready, 60):
                self.log.seek(0)
                raise RuntimeError('Atölye açılmadı: ' + self.log.read().decode()[-1500:])
            if self.key:
                self.api('/api/gemini-oturum', {'key': FREE_KEY})
        except BaseException:
            self.__exit__()
            raise
        return self

    def __exit__(self, *_):
        self.process.terminate()
        try:
            self.process.wait(15)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
        self.log.close()
        self.gemini.close()
        if self.temp:
            self.temp.cleanup()

    def _ready(self):
        try:
            return 'hata' not in self.api('/api/atolye')
        except OSError:
            return False

    def api(self, path, data=None):
        request = urllib.request.Request(
            f'http://127.0.0.1:{self.port}{path}', data=None if data is None else json.dumps(data).encode(),
            headers={'Authorization': 'Bearer deneme-kodu', 'Content-Type': 'application/json'})
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            with opener.open(request, timeout=120) as reply:
                return json.loads(reply.read() or b'{}')
        except urllib.error.HTTPError as error:
            return {'hata': error.code, 'neden': error.read().decode()[:400]}

    def soyle(self, message):
        return self.api('/api/meczup-sohbet', {
            'mode': 'gemini' if self.key else 'local', 'message': message, 'request_id': secrets.token_hex(16),
            'include_shared': True, 'auto_intent': True, 'k4_direct': True})

    def odaya(self, work, room, agent, message):
        """Sahibin oda ya da ajan sohbetinden verdiği söz (ekrandaki aynı işlem)."""
        return self.api('/api/sohbet', {'work': work, 'room': room, 'agent': agent, 'mode': 'local', 'model': 'auto', 'message': message})

    def eser(self, title, kind='Diğer', rooms=('Redaktör',)):
        """Sahibin eser açması (ekrandaki aynı işlem). Döner: eser kimliği."""
        return self.api('/api/eser', {'title': title, 'kind': kind, 'rooms': list(rooms)})['id']

    def yukle(self, work, name, text):
        """Sahibin esere dosya yüklemesi (ekrandaki aynı işlem)."""
        body = text if isinstance(text, bytes) else text.encode()
        request = urllib.request.Request(
            f'http://127.0.0.1:{self.port}/api/eser-dosya?' + urllib.parse.urlencode({'work': work, 'name': name}), data=body,
            headers={'Authorization': 'Bearer deneme-kodu', 'Content-Type': 'application/octet-stream'})
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(request, timeout=60) as reply:
            return json.loads(reply.read())['id']

    def ucretli_anahtar(self):
        return self.api('/api/gemini-oturum', {'slot': 'paid', 'key': PAID_KEY, 'remember': False})

    def hesap(self, *providers, sayfa=''):
        """Sahibin sosyal hesap bağlaması (ekrandaki aynı işlem); `sosyal=True` ile gönderiler taklide gider."""
        for provider in providers:
            out = self.api('/api/sosyal-hesaplar', {'action': 'save', 'provider': provider, 'account_id': '42', 'label': '@meczupsanat',
                                                    'access_token': 'deneme', 'expires_in': 90 * 86400, **({'page_id': sayfa} if sayfa else {})})
            assert 'hata' not in out, out

    def oku(self, sql, *args):
        """Yalnız okur."""
        db = sqlite3.connect((self.data / 'atolye.sqlite3').as_uri() + '?mode=ro', uri=True, timeout=20)
        try:
            return db.execute(sql, args).fetchall()
        finally:
            db.close()

    def yaz(self, sql, *args):
        """Yalnız saat ve ayar gibi, ekranda beklemeyi gerektirecek değişiklik için."""
        db = sqlite3.connect(self.data / 'atolye.sqlite3', timeout=20)
        try:
            with db:
                db.execute(sql, args)
        finally:
            db.close()

    def gun_gecsin(self, days=2, tablolar=('meczup_conversation', 'chain_results', 'anlama_kaydi')):
        """Ertesi gün: sohbetin ve sonuçların saatini geri alır (yalnız saat; başka değere dokunulmaz)."""
        db = sqlite3.connect(self.data / 'atolye.sqlite3', timeout=20)
        try:
            with db:
                for table in tablolar:
                    if not db.execute('SELECT 1 FROM sqlite_master WHERE name=?', (table,)).fetchone():
                        continue
                    for identity, created in db.execute(f'SELECT rowid,created FROM {table}').fetchall():
                        back = datetime.fromisoformat(created) - timedelta(days=days)
                        db.execute(f'UPDATE {table} SET created=? WHERE rowid=?',
                                   (back.isoformat(timespec='microseconds'), identity))
        finally:
            db.close()

    @staticmethod
    def bekle(ready, seconds=60):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            value = ready()
            if value:
                return value
            time.sleep(.3)
        return None

    def sonuc_sayisi(self):
        if not self.oku("SELECT 1 FROM sqlite_master WHERE name='chain_results'"):
            return 0
        return self.oku('SELECT COALESCE(SUM(round),0)+COUNT(*) FROM chain_results')[0][0]

    def ver(self, message, seconds=90):
        """İşi (ya da düzeltmeyi) sohbetten verir, sonucu bekler. Döner: (cevap, cevap süresi, sonuç geldi mi)."""
        before, start = self.sonuc_sayisi(), time.monotonic()
        reply = self.soyle(message)
        took = time.monotonic() - start
        return reply, took, bool(self.bekle(lambda: self.sonuc_sayisi() > before, seconds))

    def istemler(self, text):
        with self.gemini.lock:
            return [c['prompt'] for c in self.gemini.calls if text in c['prompt']]


def jpeg(en, boy):
    """Verilen ölçüde geçerli başlıklı, küçük bir JPEG (içeriği boş kare; ölçüyü okuyan yer için)."""
    return (b'\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00' + b'\xff\xc0\x00\x0b\x08' + boy.to_bytes(2, 'big') + en.to_bytes(2, 'big')
            + b'\x01\x01\x11\x00' + b'\xff\xda\x00\x08\x01\x01\x00\x00?\x00' + b'\x00' * 64 + b'\xff\xd9')


class Ekran:
    """Tabletin açık ekranı yerine: `/api/cizim`'den sıradaki kareyi alır, o ölçüde bir JPEG yollar. `kareler`: aldığı kareler."""

    def __init__(self, a):
        self.a, self.kareler, self.dur = a, [], threading.Event()

    def __enter__(self):
        self.a.api('/api/cizim')
        self.is_ = threading.Thread(target=self._dongu, daemon=True)
        self.is_.start()
        return self

    def __exit__(self, *_):
        self.dur.set()
        self.is_.join(10)

    def yolla(self, istek, raw):
        request = urllib.request.Request(f"http://127.0.0.1:{self.a.port}/api/cizim-sonuc?" + urllib.parse.urlencode({'id': istek['id'], 'no': istek['no']}), data=raw,
                                         headers={'Authorization': 'Bearer deneme-kodu', 'Content-Type': 'application/octet-stream'})
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=30) as reply:
                return json.loads(reply.read())
        except urllib.error.HTTPError as error:
            return {'hata': error.code, 'neden': error.read().decode()[:300]}

    def _dongu(self):
        while not self.dur.wait(.3):
            try:
                istek = self.a.api('/api/cizim').get('istek')
            except OSError:
                return
            if istek:
                self.kareler.append(istek['kare'])
                self.yolla(istek, jpeg(istek['kare']['en'], istek['kare']['boy']))
