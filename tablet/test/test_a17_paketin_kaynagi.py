"""A17: güncelleme, paketin gerçekten main'den geldiğini doğrulamadan imza parolasını vermez. Betik gerçektir; GitHub'ın yerinde
aynı biçimde cevap veren sahte bir `gh` durur (cevabı gerçek `jq` süzer), imza araçları sahtedir."""
import hashlib
import json
import shutil
import sqlite3
import subprocess
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import build_info
import guncelleme
import owner_actions
import owner_waiting
import test_d5_termux_guncelle as d5

REPO = guncelleme.REPO
AKIS = '.github/workflows/verify-atolye.yml'
NOW = datetime(2026, 12, 24, 9, tzinfo=timezone.utc)


def kosu(run=4242, event='push', branch='main', repo=REPO, path=AKIS, conclusion='success', sha='a' * 40):
    return {'id': run, 'databaseId': run, 'event': event, 'head_branch': branch, 'path': path, 'conclusion': conclusion, 'head_sha': sha,
            'head_repository': {'full_name': repo}}


@unittest.skipUnless(shutil.which('jq'), 'jq yok')
class Betik(unittest.TestCase):
    setUp = d5.TermuxUpdateTests.setUp

    def paket(self, icerik=b'PK\x03\x04 sahte apk', ad='paket'):
        """CI çıktısı biçiminde bir ZIP; özet dosyası kendi içinde tutarlıdır (sahtesi de öyledir)."""
        folder = self.tmp / ad
        shutil.copytree(self.ci, folder)
        apk = next(folder.glob('*.apk'))
        apk.write_bytes(icerik)
        (folder / 'unsigned-sha256.txt').write_text(hashlib.sha256(icerik).hexdigest() + '  ' + apk.name + '\n')
        return Path(shutil.make_archive(str(self.tmp / (ad + '-zip')), 'zip', folder))

    def indirilen(self, archive, name='meczup-unsigned-build (1).zip'):
        folder = self.tmp / 'storage' / 'downloads'
        folder.mkdir(parents=True, exist_ok=True)
        shutil.copy(archive, folder / name)
        return folder / name

    def github(self, *runs, zips=None, download=True):
        """``runs``: en yeni önce. ``zips``: {koşu: ZIP}."""
        site = self.tmp / 'site'
        site.mkdir(exist_ok=True)
        (site / 'runs.json').write_text(json.dumps(list(runs)))
        for number, (run, archive) in enumerate((zips or {}).items(), 900):
            (site / f'artifacts-{run}.json').write_text(json.dumps({'artifacts': [
                {'id': 1, 'name': 'baska', 'expired': False, 'digest': 'sha256:' + '0' * 64},
                {'id': number, 'name': 'meczup-unsigned-build', 'expired': False,
                 'digest': 'sha256:' + hashlib.sha256(archive.read_bytes()).hexdigest()}]}))
            shutil.copy(archive, site / f'{number}.zip')
        d5._exe(self.bin / 'gh', f'''S={site}; q=.; event=; prev=
for a in "$@"; do [[ $prev == --jq ]] && q=$a; [[ $prev == --event ]] && event=$a; prev=$a; done
case "$1 $2" in
  "auth status") exit 0 ;;
  "run list") jq --arg e "$event" 'map(select($e == "" or .event == $e))' $S/runs.json | jq -r "$q" ;;
  api\\ */artifacts/*/zip) {'n=${2%/zip}; cat $S/${n##*/}.zip' if download else 'exit 1'} ;;
  api\\ */runs/*/artifacts) n=${{2%/artifacts}}; jq -r "$q" $S/artifacts-${{n##*/}}.json ;;
  api\\ */runs/*) jq --argjson n "${{2##*/}}" '.[] | select(.id == $n)' $S/runs.json | jq -r "$q" ;;
  "run download") dir=; prev=; for a in "$@"; do [[ $prev == --dir ]] && dir=$a; prev=$a; done; unzip -q $S/900.zip -d "$dir" ;;
  *) exit 1 ;;
esac
''')

    def calistir(self, *args, **env):
        """Atölye'nin "Güncelle"si: parola ortamda, terminal yok. Döner: (imzalandı mı, çıktı)."""
        r = d5.TermuxUpdateTests.run_script(self, *args, **{'MECZUP_FROM_ATOLYE': '1', 'MECZUP_EXPECTED_VERSION': '0.86-test.1', **env})
        signed = self.out / 'Meczup_Atolye_0.86-test.1_imzali.apk'
        made = signed.read_bytes() if signed.is_file() else None
        self.assertEqual(r.returncode == 0, made is not None, r.stderr)
        return made, r.stdout + r.stderr

    def test_mainden_gelen_paket(self):
        good = self.paket()
        self.github(kosu(), zips={4242: good})
        made, out = self.calistir()
        self.assertEqual(made, b'PK\x03\x04 sahte apk', out)
        self.assertIn('Paket doğrulandı', out)

    def test_indirilenlerdeki_sahte_paket(self):
        """GitHub'a ulaşılamıyor; İndirilenler'de kendi özetiyle tutarlı yabancı bir paket var."""
        fake = self.indirilen(self.paket(b'YABANCI', 'yabanci'))
        d5._exe(self.bin / 'gh', 'exit 1\n')
        good = self.paket(ad='asil')
        for env in ({}, {'MECZUP_EXPECTED_ZIP_SHA256': hashlib.sha256(good.read_bytes()).hexdigest()}):
            made, out = self.calistir(**env)
            print('\n ', 'özet biliniyor' if env else 'özet bilinmiyor', '→', next(line for line in out.splitlines() if 'DURDU' in line))
            self.assertIsNone(made)
        self.assertIn('imza parolası verilmedi', out)
        # Aynı klasörde asıl paket de varsa (daha eski olsa da) o bulunur.
        self.indirilen(good, 'meczup-unsigned-build.zip')
        import os
        os.utime(self.tmp / 'storage/downloads/meczup-unsigned-build.zip', (1, 1))
        made, out = self.calistir(**env)
        self.assertEqual(made, b'PK\x03\x04 sahte apk', out)
        self.assertTrue(fake.is_file())

    def test_baskasinin_ayni_adli_dali(self):
        """Yabancı deponun "main" dalından gelen istek de aynı akışı koşturur; main'in çıktısı sayılmaz."""
        good, other = self.paket(ad='asil'), self.paket(b'YABANCI', 'yabanci')
        self.github(kosu(666, 'pull_request', repo='baska/depo'), kosu(), zips={4242: good, 666: other})
        self.assertEqual(self.calistir()[0], b'PK\x03\x04 sahte apk')
        for run in (kosu(666, 'pull_request', repo='baska/depo'), kosu(666, 'push', repo='baska/depo'), kosu(666, branch='deneme'),
                    kosu(666, 'workflow_dispatch'), kosu(666, path='.github/workflows/baska.yml'), kosu(666, conclusion='failure')):
            for old in self.out.glob('*'):
                old.unlink()
            self.github(run, zips={666: other})
            made, out = self.calistir(MECZUP_RUN_ID='666')
            self.assertIsNone(made, run)
            self.assertIn('DURDU', out)

    def test_indirme_yolda_degisirse(self):
        good, other = self.paket(ad='asil'), self.paket(b'YABANCI', 'yabanci')
        self.github(kosu(), zips={4242: good})
        shutil.copy(other, self.tmp / 'site' / '900.zip')  # özet başka, gelen başka
        made, out = self.calistir()
        self.assertIsNone(made)
        self.assertIn('imza parolası verilmedi', out)

    def test_klasor_ya_da_dal_elle_verilince_parola_kendiliginden_gitmez(self):
        self.github(kosu(77, 'pull_request', 'fix/deneme'), zips={77: self.paket(ad='dal')})
        for args, env in (((str(self.ci),), {}), ((), {'MECZUP_BRANCH': 'fix/deneme'})):
            made, out = self.calistir(*args, **env)
            self.assertIsNone(made, (args, env))
            self.assertIn('imza parolası verilmedi', out)

    @unittest.skipUnless(shutil.which('script'), 'script yok')
    def test_terminalde_sahibe_sorar(self):
        """Parolasız ve terminalde: "emin değilim, yine de?" sorulur; yalnız "evet" sürdürür."""
        import os
        import shlex
        for said, expected in (('hayır', False), ('', False), ('evet', True)):
            env = {**os.environ, 'PATH': f'{self.bin}:{os.environ["PATH"]}', 'FAKE_CERT': self.cert, 'OPENED': str(self.tmp / 'opened.txt'),
                   'MECZUP_KEYSTORE_PATH': str(self.ks), 'MECZUP_OUT_DIR': str(self.out), 'HOME': str(self.tmp)}
            for name in ('ANDROID_SDK_ROOT', 'ANDROID_HOME', 'MECZUP_KEYSTORE_PASSWORD'):
                env.pop(name, None)
            command = f'bash {shlex.quote(str(d5.TABLET / "termux_guncelle.sh"))} {shlex.quote(str(self.ci))}'
            r = subprocess.run(['script', '-qec', command, '/dev/null'], env=env, input=f'{said}\nparola\n', capture_output=True, text=True, timeout=60)
            self.assertIn('main’den geldiğini doğrulayamadım', r.stdout)
            self.assertEqual(bool(list(self.out.glob('*.apk'))), expected, (said, r.stdout))


def cevap(run=None, digest='sha256:' + 'c' * 64, expired=False, code=None):
    def fetch(url, token='', raw=False):
        if '/artifacts' in url:
            return {'artifacts': [{'name': 'meczup-unsigned-build', 'expired': expired, 'digest': digest}]}
        if '/runs?' in url:
            return {'workflow_runs': run if isinstance(run, list) else [run or kosu()]}
        return f"VERSION='0.99-test.1'\nVERSION_CODE={code or build_info.VERSION_CODE + 1}\n"
    return fetch


class Atolye(unittest.TestCase):
    """Atölye tarafı: hangi koşu sayılır, parola ne zaman kasadan çıkar, emin değilse ne sorulur."""

    def setUp(self):
        self.files = Path(self.enterContext(tempfile.TemporaryDirectory()))
        data = self.files / 'Meczup'
        data.mkdir()
        self.db = sqlite3.connect(data / 'atolye.sqlite3')
        self.addCleanup(self.db.close)
        self.db.row_factory = sqlite3.Row
        owner_actions.initialize(self.db)
        guncelleme.initialize(self.db)
        guncelleme.save_signing_password(data, 'kasa-parolasi')

    def bak(self, fetch, now=NOW):
        guncelleme.record(self.db, guncelleme.latest(fetch=fetch), now)
        self.db.commit()
        return next(iter(owner_actions.pending(self.db, 'tablet')), None)

    def ver(self, version='0.99-test.1'):
        return json.loads(guncelleme.paket(str(self.files), version))

    def test_yalniz_mainin_kendi_kosusu(self):
        stranger = kosu(666, 'pull_request', repo='baska/depo')
        self.assertEqual(guncelleme.latest(fetch=cevap([stranger, kosu()]))['run_id'], 4242)
        for bad in (stranger, kosu(branch='deneme'), kosu(repo='baska/depo'), kosu(event='workflow_dispatch'), kosu(path='.github/workflows/x.yml'),
                    {**kosu(), 'head_repository': None}):
            with self.assertRaises(ValueError):
                guncelleme.latest(fetch=cevap(bad))

    def test_ozet_biliniyorsa_tek_dokunus(self):
        item = self.bak(cevap())
        self.assertEqual((item['title'], item['apply_label']), ('Yeni sürüm 0.99-test.1 hazır: güncellensin mi?', 'Güncelle'))
        self.assertEqual(self.ver(), {'password': 'kasa-parolasi', 'run': '4242', 'digest': 'c' * 64})
        self.assertEqual(self.ver('0.98-test.1')['password'], '')  # doğrulanan sürüm bu değil

    def test_ozet_bilinmiyorsa_meczup_sorar_parola_cikmaz(self):
        for no, fetch in enumerate((cevap(digest=None), cevap(digest='sha256:kisa'), cevap(expired=True))):
            item = self.bak(fetch, NOW + timedelta(hours=7 * no))
            self.assertIn('doğrulayamadım', item['title'])
            self.assertNotEqual(item['apply_label'], 'Güncelle')
            self.assertEqual(item['client_device'], 'update')
            self.assertEqual(self.ver()['password'], '')
            self.assertEqual(len(owner_actions.pending(self.db, 'tablet')), 1)
            self.assertTrue([i for i in owner_waiting.decisions(self.db) if 'doğrulayamadım' in i['title'] and 'Otomasyon' not in i['title']])
        print('\n  Meczup:', item['title'], '\n         ', item['detail'], f"\n          [{item['apply_label']}] [Hayır]")
        item = self.bak(cevap(), NOW + timedelta(hours=40))  # sonra doğrulandı: soru kalkar, tek dokunuş gelir
        self.assertEqual([i['apply_label'] for i in owner_actions.pending(self.db, 'tablet')], ['Güncelle'])
        item = self.bak(cevap(expired=True), NOW + timedelta(hours=47))
        self.assertEqual(self.ver()['password'], '')
        self.assertEqual(len(owner_actions.pending(self.db, 'tablet')), 1)

    def test_eski_kayit_dogrulanmis_sayilmaz(self):
        """Önceki sürümün yazdığı satırda özet yok."""
        self.db.execute('DROP TABLE update_checks')
        self.db.execute("CREATE TABLE update_checks(id INTEGER PRIMARY KEY CHECK(id=1), checked TEXT NOT NULL, version TEXT NOT NULL DEFAULT '', "
                        "code INTEGER NOT NULL DEFAULT 0, run_id INTEGER NOT NULL DEFAULT 0, error TEXT NOT NULL DEFAULT '')")
        self.db.execute("INSERT INTO update_checks VALUES(1,?,'0.99-test.1',999,4242,'')", (NOW.isoformat(),))
        self.db.commit()
        self.assertEqual(self.ver()['password'], '')

    def test_termux_komutu(self):
        base = d5.TABLET / 'app/src/main/java/sanat/meczup/tablet'
        java, service = ((base / f'{n}.java').read_text(encoding='utf-8') for n in ('TermuxUpdate', 'WorkshopService'))
        self.assertIn('callAttr("paket"', service)
        self.assertNotIn('callAttr("signing_password"', service)
        self.assertIn('[0-9a-f]{64}', java)
        script = (d5.TABLET / 'termux_guncelle.sh').read_text(encoding='utf-8')
        marker = 'PAKET_DOGRULAMA=1'
        self.assertIn('\n' + marker + '\n', script)
        self.assertIn('grep -q ^' + marker, java)  # doğrulamayı bilmeyen eski betiğe parola gitmez

    @unittest.skipUnless(shutil.which('javac') and shutil.which('java'), 'Java yok')
    def test_komut_gercekten_calisinca(self):
        """TermuxUpdate'in kurduğu komut kabukta çalıştırılır (Android'in Intent sınıfı yerine küçük bir tutucu)."""
        work = self.files / 'java'
        (work / 'android/content').mkdir(parents=True)
        (work / 'android/content/Intent.java').write_text(
            'package android.content; public class Intent { public String[] args; public Intent(String a) {}\n'
            ' public Intent setClassName(String a, String b) { return this; } public Intent putExtra(String k, String v) { return this; }\n'
            ' public Intent putExtra(String k, boolean v) { return this; } public Intent putExtra(String k, String[] v) { args = v; return this; } }')
        (work / 'Dene.java').write_text(
            'package sanat.meczup.tablet; public class Dene { public static void main(String[] a) {\n'
            ' for (String x : TermuxUpdate.intent(a[0], a[1], a[2], a[3]).args) System.out.print(x + "\\0"); } }')
        java = d5.TABLET / 'app/src/main/java/sanat/meczup/tablet/TermuxUpdate.java'
        subprocess.run(['javac', '-encoding', 'UTF-8', '-d', str(work / 'out'), str(java), str(work / 'Dene.java'), str(work / 'android/content/Intent.java')],
                       check=True, capture_output=True)
        home = self.files / 'ev'
        (home / 'meczup').mkdir(parents=True)

        def dokun(run, digest, script):
            (home / 'meczup/termux_guncelle.sh').write_text(script)
            made = subprocess.run(['java', '-cp', str(work / 'out'), 'sanat.meczup.tablet.Dene', '0.99-test.1', "p a'r$", run, digest],
                                  check=True, capture_output=True, text=True).stdout.split('\0')[:-1]
            return subprocess.run(['bash', *made], env={'PATH': '/usr/bin:/bin', 'HOME': str(home)}, input='\n', capture_output=True, text=True).stdout
        body = 'echo "parola=[$MECZUP_KEYSTORE_PASSWORD] kosu=[$MECZUP_RUN_ID] ozet=[$MECZUP_EXPECTED_ZIP_SHA256] surum=[$MECZUP_EXPECTED_VERSION]"\n'
        new = 'PAKET_DOGRULAMA=1\n' + body
        self.assertEqual(dokun('4242', 'c' * 64, new).strip(), f"parola=[p a'r$] kosu=[4242] ozet=[{'c' * 64}] surum=[0.99-test.1]")
        for run, digest in (('', ''), ('4242', ''), ('', 'c' * 64), ('4242', 'c' * 63), ('4242; id', 'c' * 64)):
            self.assertEqual(dokun(run, digest, new).strip(), 'parola=[] kosu=[] ozet=[] surum=[0.99-test.1]', (run, digest))
        old = dokun('4242', 'c' * 64, body)  # doğrulamayı bilmeyen eski betik hiç başlatılmaz
        self.assertIn('Güncelleme betiği eski', old)
        self.assertNotIn('parola=[', old)


if __name__ == '__main__':
    unittest.main()
