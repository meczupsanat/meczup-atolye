"""D10 (SON_HAL 8c) — S19 sesle talimatın yedek yolu.

Google hizmetleri olmayan MatePad'de Android'in ses tanıma ekranı (``RecognizerIntent``) çoğu zaman yoktur;
o durumda Atölye sesi WebView'da kaydeder (``MediaRecorder``) ve Gemini'nin ücretsiz katmanıyla (Meczup sohbet
modeli, Hydrogen → 0 $) yazıya çevirir. Sonuç S19'daki gibi yazma satırına düşer; kendiliğinden gönderilmez.

Kayıt saklanmaz: yalnız istek süresince bellekte durur, model defterine yalnız amaç satırı ve token sayısı düşer.
"""

MAX_BYTES = 4 * 1024 * 1024   # ~2 dk Opus; yazma satırı için yeterli, istek satır içi sınırının çok altında
MIN_BYTES = 256
MAX_TEXT = 4000               # S19 köprüsüyle aynı üst sınır
MAX_SECONDS = 90              # istemci bu süre dolunca kaydı kendisi durdurur
PURPOSE = 'Sesle talimat · yazıya çevirme (D10)'

MIME = {
    'audio/webm': 'audio/webm', 'audio/ogg': 'audio/ogg', 'audio/mp4': 'audio/mp4', 'audio/mpeg': 'audio/mp3',
    'audio/mp3': 'audio/mp3', 'audio/wav': 'audio/wav', 'audio/x-wav': 'audio/wav', 'audio/aac': 'audio/aac',
}

PROMPT = ('Bu ses kaydı Atölye sahibinin Meczup’a söylediği bir cümle ya da talimat. Söyleneni Türkçe olarak, '
          'kelimesi kelimesine yazıya dök. Yalnız söyleneni yaz: yorum, açıklama, başlık, tırnak ya da zaman damgası '
          'ekleme; noktalama doğal olsun. Kayıtta anlaşılır konuşma yoksa yalnız BOŞ yaz.')

NO_KEY = 'Sesi yazıya çevirmek için Gemini anahtarı gerekli; şimdilik klavyenin mikrofonunu kullanabilirsin.'


def mime_of(content_type):
    """İstemcinin bildirdiği türü Gemini'nin kabul ettiği ses türüne indirger (``audio/webm;codecs=opus`` → ``audio/webm``)."""
    base = str(content_type or '').split(';', 1)[0].strip().lower()
    if base not in MIME:
        raise ValueError('Ses kaydı türü desteklenmiyor (' + (base or 'tür yok') + ').')
    return MIME[base]


def check(raw, content_type):
    if not isinstance(raw, (bytes, bytearray)) or not MIN_BYTES <= len(raw) <= MAX_BYTES:
        raise ValueError('Ses kaydı çok kısa ya da 4 MB’den büyük; yeniden dene.')
    return mime_of(content_type)


def clean(answer):
    text = str(answer or '').strip().strip('"“”«»').strip()
    if text.upper().rstrip('.') in ('BOŞ', 'BOS', 'EMPTY', ''):
        return ''
    if text.lower().startswith(('transkript:', 'metin:', 'yazı:')):
        text = text.split(':', 1)[1].strip()
    return ' '.join(text.split())[:MAX_TEXT]


def transcribe(raw, content_type, *, api_key, model, ask):
    """``ask(model, prompt, purpose=..., media_parts=[...])`` Atölye'nin ``ask_gemini``'sidir (bütçe defteri,
    ücretsiz katman, model yokluğunda sıradaki model). Anahtar yoksa ağ isteği yapılmaz."""
    import base64
    mime = check(raw, content_type)
    if not api_key:
        raise ValueError(NO_KEY)
    part = {'inlineData': {'mimeType': mime, 'data': base64.b64encode(bytes(raw)).decode('ascii')}}
    text = clean(ask(model, PROMPT, purpose=PURPOSE, media_parts=[part]))
    return {'text': text, 'model': model, 'notice': '' if text else 'Ses anlaşılamadı; yeniden dene.'}
