"""Export portable samples; no FFmpeg needed (speech fixture is committed)."""
import hashlib
import json
import sys
from pathlib import Path

from kurgu01_sample import sample_wave
from kurgu23_samples import speech,subtitle_sample,roughcut_plan,FIXTURE


def export(target):
    target.mkdir(parents=True,exist_ok=False)
    (target/'esik-ornek-v2.wav').write_bytes(sample_wave())
    audio,transcript,reference=subtitle_sample()
    (target/'altyazi-konusma.wav').write_bytes(audio)
    (target/'dokum.txt').write_text(transcript+'\n',encoding='utf-8')
    (target/'referans.json').write_text(json.dumps(reference,ensure_ascii=False,indent=2)+'\n')
    for index,speaker in enumerate(('A','B','C')):(target/('konusmaci-'+speaker+'.wav')).write_bytes(speech(index))
    (target/'kurgu-plani.json').write_text(json.dumps(roughcut_plan(),ensure_ascii=False,indent=2)+'\n')
    (target/'ORNEKLER.md').write_text('''# Yerel Kurgu örnekleri

KURGU-01: esik-ornek-v2.wav, 18 sn üretilmiş ton kaydı; 03–15 sn seç.
KURGU-02: altyazi-konusma.wav + dokum.txt + referans.json. Döküm iki paragraftır.
KURGU-03: konusmaci-A/B/C.wav + kurgu-plani.json. A/B/C eşlemesini koru.
Her WAV dosyasını ilgili deneme eserine ekle, ayrı ses teslimini denetle/onayla.
Dosyalar özel eser değildir. Konuşmalı örnekler İngilizce ve sentetiktir;
gerçek kişi kaydı değildir. Yerel FFmpeg flite slt/rms/awb sesleriyle üretildi.
Uygulama bu üreticiye veya FFmpeg'e ihtiyaç duymaz.

KURGU-02 otomatik konuşma tanıma değildir; verilen dökümü ölçülen sese hizalar.
WER yalnız döküm/referans tutarlılığıdır. KURGU-03 ses kesitleri ve konuşmacı
kartlı 320×180 önizleme üretir; video görüntüsü/konuşmacı tanıma yoktur.
Kalite ve anlaşılmayan sözler bağımsız dinleme bekler. Gerçek kredi/yayın yok.
''')
    files=sorted(p for p in target.iterdir() if p.is_file())
    (target/'SHA256SUMS.txt').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n' for p in files))


if __name__=='__main__':export(Path(sys.argv[1]))
