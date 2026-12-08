#!/usr/bin/env bash
# Meczup Atölye güncellemesi — MatePad'de Termux'tan tek komut (SON_HAL 8c D5).
#
#   bash termux_guncelle.sh                 # gh ile #49 dalının son başarılı CI çıktısını indirir
#   bash termux_guncelle.sh <çıktı.zip|klasör>   # tarayıcıdan indirilen "meczup-unsigned-build" ZIP'i
#
# Yaptıkları: CI çıktısını indirir → SHA-256'yı denetler → (beklenen sürüm verildiyse) sürümü denetler →
# özgün .p12 ile imzalar → sertifikayı d21fa92d… ile doğrular → Android'in kurulum ekranını açar.
# Elle kalan tek şey Android'in "Güncelle" onayı. Anahtar ve parola cihazdan çıkmaz, dosyaya yazılmaz.
#
# Bir kez: pkg install gh unzip openjdk-17 (isteğe bağlı: aapt apksigner) ; termux-setup-storage ; gh auth login
# Betik CI çıktısının içinde de gelir: gh run download <koşu> -R meczupsanat/meczup-atolye -n meczup-unsigned-build
#   -D ~/meczup && bash ~/meczup/termux_guncelle.sh ~/meczup
# Ortam (isteğe bağlı): MECZUP_KEYSTORE_PATH (varsayılan ~/storage/shared/Meczup/meczup.p12),
#   MECZUP_KEY_ALIAS (depoda tek anahtar varsa gerekmez), MECZUP_EXPECTED_VERSION (ör. 0.86-test.1), MECZUP_BRANCH, MECZUP_RUN_ID
set -euo pipefail
REPO="meczupsanat/meczup-atolye"
ARTIFACT="meczup-unsigned-build"
BRANCH="${MECZUP_BRANCH:-docs/son-hal-plani-20261203}"
export MECZUP_EXPECTED_CERT_SHA256="${MECZUP_EXPECTED_CERT_SHA256:-d21fa92de8bf719fa9337bdcd92f1fc4acc66e03d01640918256b51973dfa29d}"
export MECZUP_KEYSTORE_PATH="${MECZUP_KEYSTORE_PATH:-$HOME/storage/shared/Meczup/meczup.p12}"
here="$(cd "$(dirname "$0")" && pwd)"
work="$(mktemp -d "${TMPDIR:-/tmp}/meczup-guncelle.XXXXXX")"
trap 'rm -rf "$work"' EXIT

say() { printf '· %s\n' "$*" >&2; }
fail() { printf 'DURDU: %s\n' "$*" >&2; exit 1; }

# 1) CI çıktısı
src="${1:-}"
if [[ -z "$src" ]]; then
    command -v gh >/dev/null 2>&1 || fail 'gh yok: pkg install gh ; gh auth login — ya da indirdiğin ZIP yolunu ver.'
    run="${MECZUP_RUN_ID:-}"
    if [[ -z "$run" ]]; then
        run="$(gh run list --repo "$REPO" --branch "$BRANCH" --workflow verify-atolye.yml --status success \
               --limit 1 --json databaseId --jq '.[0].databaseId')"
        [[ "$run" =~ ^[0-9]+$ ]] || fail "$BRANCH dalında başarılı CI koşusu bulunamadı."
    fi
    # M14: CI çıktısının saklama süresi (30 gün; eskiden 7) dolduysa koşu yeniden başlatılır ve beklenir.
    expired="$(gh api "repos/$REPO/actions/runs/$run/artifacts" \
               --jq ".artifacts[] | select(.name==\"$ARTIFACT\") | .expired" 2>/dev/null | head -1 || true)"
    if [[ "$expired" != "false" ]]; then
        say "Koşu $run'in kurulum çıktısının saklama süresi dolmuş; koşuyu yeniden başlatıyorum (~15 dk)…"
        gh run rerun "$run" --repo "$REPO" >/dev/null || fail "Koşu $run yeniden başlatılamadı (gh yetkisi?)."
        sleep 10
        gh run watch "$run" --repo "$REPO" --exit-status >/dev/null || fail "Yeniden başlatılan koşu $run başarısız bitti."
    fi
    say "CI koşusu $run indiriliyor…"
    gh run download "$run" --repo "$REPO" --name "$ARTIFACT" --dir "$work/ci" \
        || fail "Koşu $run'in kurulum çıktısı indirilemedi (saklama süresi ya da gh yetkisi)."
    src="$work/ci"
elif [[ -f "$src" ]]; then
    command -v unzip >/dev/null 2>&1 || fail 'unzip yok: pkg install unzip'
    unzip -q "$src" -d "$work/ci"
    src="$work/ci"
fi
[[ -d "$src" ]] || fail "CI çıktısı bulunamadı: $src"
[[ -f "$MECZUP_KEYSTORE_PATH" ]] || fail "İmza deposu yok: $MECZUP_KEYSTORE_PATH (MECZUP_KEYSTORE_PATH ile ver)."

# 2) SHA-256 ve kayıt
cd "$src"
apk="$(ls Meczup_Atolye_*_aligned-unsigned.apk 2>/dev/null | head -1)"
[[ -n "$apk" && -f unsigned-sha256.txt && -f build-record.txt ]] || fail 'Çıktıda APK, unsigned-sha256.txt ya da build-record.txt eksik.'
# M14: kayıttaki yol öneki (eski CI'da "delivery/…") önemsizdir; yalnız SHA değeri karşılaştırılır.
expected="$(awk 'NR==1{print $1}' unsigned-sha256.txt)"
actual="$(sha256sum "$apk" | awk '{print $1}')"
[[ "$expected" =~ ^[0-9a-f]{64}$ && "$actual" == "$expected" ]] \
    || fail 'İmzasız APK SHA-256 CI kaydıyla uyuşmuyor; dosya bozuk ya da değişmiş.'
version="$(sed -n 's/^VERSION=//p' build-record.txt)"
commit="$(sed -n 's/^SOURCE_COMMIT=//p' build-record.txt)"
grep -qx 'PACKAGE_IS_UNSIGNED=true' build-record.txt || fail 'build-record imzasız paket demiyor.'
if [[ -n "${MECZUP_EXPECTED_VERSION:-}" && "$version" != "$MECZUP_EXPECTED_VERSION" ]]; then
    fail "Sürüm $version; beklenen $MECZUP_EXPECTED_VERSION."
fi
code="$(sed -nE "s/.*versionCode='([0-9]+)'.*/\1/p" android-badging.txt 2>/dev/null | head -1)"
grep -q "name='sanat.meczup.atolye'" android-badging.txt 2>/dev/null || fail 'android-badging.txt paket kimliğini doğrulamıyor.'
say "Sürüm $version (kod ${code:-?}) · kaynak ${commit:0:7} · SHA tamam"

# 3) İmza + sertifika (imzala_test_apk.sh: SDK → Termux PATH → apksigner.jar)
out_dir="${MECZUP_OUT_DIR:-$HOME/storage/downloads}"
[[ -d "$out_dir" ]] || out_dir="$HOME"
signed="$out_dir/Meczup_Atolye_${version}_imzali.apk"
[[ ! -e "$signed" ]] || mv -f "$signed" "$signed.eski"
# M14: imza betiği bu betiğin yanında ya da CI çıktısının içinde (betik tek başına indirildiyse) aranır.
signer=""
for candidate in "$here/imzala_test_apk.sh" "$src/imzala_test_apk.sh"; do
    [[ -f "$candidate" ]] && { signer="$candidate"; break; }
done
[[ -n "$signer" ]] || fail 'imzala_test_apk.sh bulunamadı (bu betiğin yanında ya da CI çıktısında olmalı).'
MECZUP_EXPECTED_VERSION_CODE="$code" bash "$signer" "$src/$apk" "$signed"

# 4) Kurulum ekranı (Android'in "Güncelle" onayı sende)
if command -v termux-open >/dev/null 2>&1; then
    termux-open --content-type application/vnd.android.package-archive "$signed"
    say 'Kurulum ekranı açıldı: “Güncelle”ye bas. Kaldırma yok; veriler yerinde kalır, yeni sürüm ilk açılışta kendi kopyasını alır.'
else
    say "İmzalı APK: $signed — dosya yöneticisinden aç ve “Güncelle”ye bas."
fi
