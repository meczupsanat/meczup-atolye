#!/usr/bin/env bash
# Özgün anahtarla imzalar ve kurulu APK'nın sertifikasıyla eşleştiğini doğrular.
# Masaüstü Android SDK'sında da Termux'ta da çalışır (SON_HAL 8c D5):
#   araçlar sırasıyla  $ANDROID_SDK_ROOT/build-tools/35.0.0  →  PATH (Termux: pkg install aapt apksigner)
#   →  APK'nın yanındaki apksigner.jar (CI çıktısıyla gelir; java -jar, Termux: pkg install openjdk-17)
# Parola ortam değişkeninde yoksa (Termux) ekrana yazılmadan sorulur; dosyaya ya da geçmişe yazılmaz.
# L13: Atölye'nin "Güncelle"si parolayı cihaz kasasından verir (termux_guncelle.sh yalnız buraya geçirir).
set -euo pipefail
if [[ $# != 2 ]]; then
    echo 'Kullanım: bash imzala_test_apk.sh app-release-unsigned.apk test-signed.apk' >&2
    exit 2
fi
: "${MECZUP_KEYSTORE_PATH:?Özgün imza deposunun (.p12) dosya yolu gerekli}"
: "${MECZUP_EXPECTED_CERT_SHA256:?Kurulu APK sertifikasının SHA-256 özeti gerekli}"
PAROLA_KANALI=1
if [[ "${MECZUP_PAROLA_KANALI:-}" == 3 ]]; then IFS= read -r MECZUP_KEYSTORE_PASSWORD <&3 || true; exec 3<&-; fi
unset MECZUP_PAROLA_KANALI
if [[ -z "${MECZUP_KEYSTORE_PASSWORD:-}" ]]; then
    [[ -t 0 ]] || { echo 'İmza deposu parolası gerekli (MECZUP_KEYSTORE_PASSWORD).' >&2; exit 2; }
    read -r -s -p 'İmza deposu parolası: ' MECZUP_KEYSTORE_PASSWORD; echo >&2
fi
export -n MECZUP_KEYSTORE_PASSWORD
[[ -f "$1" && -f "$MECZUP_KEYSTORE_PATH" ]] || { echo 'APK veya imza deposu bulunamadı.' >&2; exit 2; }
[[ ! -e "$2" ]] || { echo 'Çıktı dosyası zaten var; yeni bir ad seç.' >&2; exit 2; }
expected="$(printf '%s' "$MECZUP_EXPECTED_CERT_SHA256" | tr -d ':[:space:]' | tr '[:upper:]' '[:lower:]')"
[[ "$expected" =~ ^[0-9a-f]{64}$ ]] || { echo 'Sertifika özeti geçersiz.' >&2; exit 2; }

sdk="${ANDROID_SDK_ROOT:-${ANDROID_HOME:-}}"
sdk_tools="${sdk:+$sdk/build-tools/35.0.0}"
tool() {  # tool <ad>: SDK → PATH; bulunamazsa boş
    if [[ -n "$sdk_tools" && -x "$sdk_tools/$1" ]]; then printf '%s' "$sdk_tools/$1"
    elif command -v "$1" >/dev/null 2>&1; then command -v "$1"
    fi
}
zipalign_bin="$(tool zipalign)"
aapt_bin="$(tool aapt)"
apksigner_cmd=()
if [[ -n "$(tool apksigner)" ]]; then
    apksigner_cmd=("$(tool apksigner)")
elif [[ -f "$(dirname "$1")/apksigner.jar" ]] && command -v java >/dev/null 2>&1; then
    apksigner_cmd=(java -jar "$(dirname "$1")/apksigner.jar")
else
    echo 'apksigner bulunamadı. Termux: pkg install apksigner (ya da openjdk-17 ve CI çıktısındaki apksigner.jar).' >&2
    exit 2
fi
alias=()
[[ -z "${MECZUP_KEY_ALIAS:-}" ]] || alias=(--ks-key-alias "$MECZUP_KEY_ALIAS")  # depoda tek anahtar varsa gerekmez
ks_type=()
case "${MECZUP_KEYSTORE_PATH,,}" in *.p12|*.pfx) ks_type=(--ks-type PKCS12) ;; esac

stage="$(mktemp -d "${TMPDIR:-/tmp}/meczup-imza.XXXXXX")"
trap 'rm -rf "$stage"' EXIT
if [[ -n "$zipalign_bin" ]]; then
    "$zipalign_bin" -p -f 4 "$1" "$stage/aligned.apk"
else
    cp "$1" "$stage/aligned.apk"  # CI çıktısı zaten hizalı (zipalign -c ile doğrulandı)
fi
MECZUP_KEYSTORE_PASSWORD="$MECZUP_KEYSTORE_PASSWORD" MECZUP_KEY_PASSWORD="${MECZUP_KEY_PASSWORD:-$MECZUP_KEYSTORE_PASSWORD}" "${apksigner_cmd[@]}" sign --ks "$MECZUP_KEYSTORE_PATH" "${ks_type[@]}" "${alias[@]}" \
    --ks-pass env:MECZUP_KEYSTORE_PASSWORD --key-pass env:MECZUP_KEY_PASSWORD \
    --out "$stage/signed.apk" "$stage/aligned.apk"
"${apksigner_cmd[@]}" verify --verbose --print-certs "$stage/signed.apk" > "$stage/verify.txt"
# Yol haritası 11: apksigner sürümleri satırı farklı yazar ("Signer #1 …", "Signer (minSdkVersion=…) …", iki
# nokta ya da boşluklu onaltılık, Windows satır sonu). İlk imzacının özeti biçimden bağımsız okunur.
actual="$(tr -d '\r' < "$stage/verify.txt" | grep -i 'Signer.*certificate SHA-256 digest:' | grep -vi 'stamp' | head -1 \
          | sed 's/^.*digest:[[:space:]]*//' | tr -d ':[:space:]' | tr '[:upper:]' '[:lower:]' || true)"
[[ "$actual" =~ ^[0-9a-f]{64}$ ]] || { echo 'İmzalı APK sertifika özeti okunamadı (apksigner çıktısı beklenmedik).' >&2; exit 1; }
[[ "$actual" == "$expected" ]] || { echo "Sertifika kurulu APK ile eşleşmedi (okunan: $actual)." >&2; exit 1; }
version_code="${MECZUP_EXPECTED_VERSION_CODE:-}"
if [[ -z "$version_code" && -f "$(dirname "$0")/app/build.gradle" ]]; then
    version_code="$(sed -nE 's/^[[:space:]]*versionCode ([0-9]+)[[:space:]]*$/\1/p' "$(dirname "$0")/app/build.gradle")"
fi
if [[ -n "$aapt_bin" ]]; then
    badging="$("$aapt_bin" dump badging "$stage/signed.apk")"
    [[ "$version_code" =~ ^[0-9]+$ && "$badging" == *"name='sanat.meczup.atolye'"* && "$badging" == *"versionCode='$version_code'"* ]] || {
        echo 'Paket kimliği veya test sürümü beklenen değerle eşleşmedi.' >&2; exit 1;
    }
else
    echo 'Not: aapt yok; paket kimliği CI’daki android-badging.txt ile denetlendi sayılır.' >&2
fi
cp "$stage/signed.apk" "$2"
sha256sum "$2"
printf 'Sertifika SHA-256: %s\n' "$actual"
printf 'İmza doğrulandı. Paket kimliği sanat.meczup.atolye, sürüm kodu %s.\n' "${version_code:-?}"
