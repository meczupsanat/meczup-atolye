#!/usr/bin/env bash
# Sign only with an explicitly supplied original key and verify the v55 signer.
set -euo pipefail
if [[ $# != 2 ]]; then
    echo 'Kullanım: bash imzala_test_apk.sh app-release-unsigned.apk test-signed.apk' >&2
    exit 2
fi
: "${MECZUP_KEYSTORE_PATH:?Özgün imza deposunun dosya yolu gerekli}"
: "${MECZUP_KEYSTORE_PASSWORD:?İmza deposu parolası güvenli ortam değişkeninde gerekli}"
: "${MECZUP_KEY_ALIAS:?İmza anahtarı alias değeri gerekli}"
: "${MECZUP_EXPECTED_CERT_SHA256:?Kurulu v55 sertifikasının SHA-256 özeti gerekli}"
sdk="${ANDROID_SDK_ROOT:-${ANDROID_HOME:-}}"
: "${sdk:?Android SDK yolu gerekli}"
tools="$sdk/build-tools/35.0.0"
[[ -f "$1" && -f "$MECZUP_KEYSTORE_PATH" ]] || { echo 'APK veya imza deposu bulunamadı.' >&2; exit 2; }
[[ ! -e "$2" ]] || { echo 'Çıktı dosyası zaten var; yeni bir ad seç.' >&2; exit 2; }
expected="$(printf '%s' "$MECZUP_EXPECTED_CERT_SHA256" | tr -d ':[:space:]' | tr '[:upper:]' '[:lower:]')"
[[ "$expected" =~ ^[0-9a-f]{64}$ ]] || { echo 'Sertifika özeti geçersiz.' >&2; exit 2; }
stage="$(mktemp -d "${TMPDIR:-/tmp}/meczup-imza.XXXXXX")"
trap 'rm -rf "$stage"' EXIT
"$tools/zipalign" -p -f 4 "$1" "$stage/aligned.apk"
export MECZUP_KEY_PASSWORD="${MECZUP_KEY_PASSWORD:-$MECZUP_KEYSTORE_PASSWORD}"
"$tools/apksigner" sign --ks "$MECZUP_KEYSTORE_PATH" --ks-key-alias "$MECZUP_KEY_ALIAS" \
    --ks-pass env:MECZUP_KEYSTORE_PASSWORD --key-pass env:MECZUP_KEY_PASSWORD \
    --out "$stage/signed.apk" "$stage/aligned.apk"
"$tools/apksigner" verify --verbose --print-certs "$stage/signed.apk" > "$stage/verify.txt"
actual="$(sed -n 's/^Signer #1 certificate SHA-256 digest: //p' "$stage/verify.txt" | tr '[:upper:]' '[:lower:]')"
[[ "$actual" == "$expected" ]] || { echo 'Sertifika v55 ile eşleşmedi; imzalı çıktı teslim edilmedi.' >&2; exit 1; }
badging="$("$tools/aapt" dump badging "$stage/signed.apk")"
[[ "$badging" == *"name='sanat.meczup.atolye'"* && "$badging" == *"versionCode='59'"* ]] || {
    echo 'Paket kimliği veya test sürümü beklenen değerle eşleşmedi.' >&2; exit 1;
}
cp "$stage/signed.apk" "$2"
sha256sum "$2"
printf 'Sertifika SHA-256: %s\n' "$actual"
echo 'İmza doğrulandı; paket kimliği sanat.meczup.atolye, sürüm kodu 59.'
