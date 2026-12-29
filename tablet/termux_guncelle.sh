#!/usr/bin/env bash
# Meczup Atölye güncellemesi — MatePad'de Termux'tan tek komut (SON_HAL 8c D5).
#
#   bash termux_guncelle.sh                 # gh ile main'in son başarılı CI çıktısını indirir (Dİ-7);
#                                           # gh yoksa ya da GitHub'a bağlanamazsa İndirilenler'deki en yeni
#                                           # meczup-unsigned-build*.zip kullanılır (yol haritası 11)
#   bash termux_guncelle.sh <çıktı.zip|klasör>   # tarayıcıdan indirilen "meczup-unsigned-build" ZIP'i
#
# A17: imza parolası ancak paketin main'den geldiği doğrulanınca kullanılır. Ölçü paketin kendi içindeki özet değil, GitHub'ın o koşu
# için bildirdiği özettir; koşu bu deponun main'ine yapılan push'un başarılı doğrulaması olmalıdır. Özeti Atölye verir ya da betik
# gh ile sorar. Doğrulanamazsa Atölye'nin "Güncelle"sinde hiçbir şey imzalanmaz; terminalde sahibe sorulur (yalnız "evet" sürdürür).
#
# Yaptıkları: CI çıktısını indirir → kaynağını doğrular → SHA-256'yı denetler → (beklenen sürüm verildiyse) sürümü denetler →
# özgün .p12 ile imzalar → sertifikayı d21fa92d… ile doğrular → Android'in kurulum ekranını açar.
# Elle kalan tek şey Android'in "Güncelle" onayı. Anahtar ve parola cihazdan çıkmaz, dosyaya yazılmaz.
# L13: paket doğrulandıysa bu betik ve imzalayıcı çıktıdaki yeni sürümleriyle ~/meczup'ta yenilenir; imza bu koşuda da yeni
# imzalayıcıyla yapılır. Doğrulanmayan paketten hiçbir şey yenilenmez.
#
# Bir kez: pkg install gh unzip openjdk-17 (isteğe bağlı: aapt apksigner) ; termux-setup-storage ; gh auth login
# Betik CI çıktısının içinde de gelir: gh run download <koşu> -R meczupsanat/meczup-atolye -n meczup-unsigned-build
#   -D ~/meczup && bash ~/meczup/termux_guncelle.sh
# Ortam (isteğe bağlı): MECZUP_KEYSTORE_PATH (varsayılan ~/storage/shared/Meczup/meczup.p12; yoksa
#   ~/storage/downloads/Meczup_Atolye_Imza_Yedegi.p12),
#   MECZUP_KEY_ALIAS (depoda tek anahtar varsa gerekmez), MECZUP_EXPECTED_VERSION (ör. 0.86-test.1), MECZUP_BRANCH, MECZUP_RUN_ID,
#   MECZUP_EXPECTED_ZIP_SHA256 (Atölye'nin GitHub'dan okuduğu paket özeti)
set -euo pipefail
# L13: Atölye "Güncelle"de imza parolasını cihaz kasasından verir. Yalnız imzalayıcıya geçer; gh, unzip ve öteki
# alt süreçlerin ortamında bulunmaz. Yoksa imzalayıcı eskisi gibi Termux'ta sorar.
signing_password="${MECZUP_KEYSTORE_PASSWORD:-}"
unset MECZUP_KEYSTORE_PASSWORD
PAKET_DOGRULAMA=1
PAROLA_KANALI=1
if [[ "${MECZUP_PAROLA_KANALI:-}" == 3 ]]; then IFS= read -r signing_password <&3 || true; exec 3<&-; fi
unset MECZUP_PAROLA_KANALI
REPO="meczupsanat/meczup-atolye"
ARTIFACT="meczup-unsigned-build"
WORKFLOW=".github/workflows/verify-atolye.yml"
BRANCH="${MECZUP_BRANCH:-main}"
export MECZUP_EXPECTED_CERT_SHA256="${MECZUP_EXPECTED_CERT_SHA256:-d21fa92de8bf719fa9337bdcd92f1fc4acc66e03d01640918256b51973dfa29d}"
if [[ -z "${MECZUP_KEYSTORE_PATH:-}" ]]; then  # yol haritası 11: yedek dosyası İndirilenler'de de olur
    MECZUP_KEYSTORE_PATH="$HOME/storage/shared/Meczup/meczup.p12"
    for candidate in "$MECZUP_KEYSTORE_PATH" "$HOME/storage/downloads/Meczup_Atolye_Imza_Yedegi.p12"; do
        [[ -f "$candidate" ]] && { MECZUP_KEYSTORE_PATH="$candidate"; break; }
    done
fi
# 27: betik aşağıda paketin klasörüne geçer; göreli verilen her yol, başlatıldığı klasöre göre şimdiden tam yola çevrilir.
tam_yol() { [[ -z "$1" || "$1" == /* ]] && printf '%s' "$1" || printf '%s/%s' "$PWD" "$1"; }
MECZUP_KEYSTORE_PATH="$(tam_yol "$MECZUP_KEYSTORE_PATH")"
MECZUP_OUT_DIR="$(tam_yol "${MECZUP_OUT_DIR:-}")"
export MECZUP_KEYSTORE_PATH
ACTIONS_URL="https://github.com/$REPO/actions/workflows/verify-atolye.yml?query=branch%3A$BRANCH+is%3Asuccess"
here="$(cd "$(dirname "$0")" && pwd)"
self="$here/$(basename "$0")"
work="$(mktemp -d "${TMPDIR:-/tmp}/meczup-guncelle.XXXXXX")"
verified=""  # A17: paketin özeti main'in koşusununkiyle aynı
known="${MECZUP_EXPECTED_ZIP_SHA256:-}"
[[ "$known" =~ ^[0-9a-f]{64}$ ]] || known=""
trap 'rm -rf "$work"' EXIT

say() { printf '· %s\n' "$*" >&2; }
fail() { printf 'DURDU: %s\n' "$*" >&2; exit 1; }

sha_of() { sha256sum "$1" | awk '{print $1}'; }
downloaded_zip() {  # İndirilenler'deki CI ZIP'i: özeti tutan; özet bilinmiyorsa en yenisi (Chrome "(1)" ekini de tanır)
    local dir="$HOME/storage/downloads" zip newest=""
    [[ -d "$dir" ]] || return 0
    while IFS= read -r zip; do
        [[ -n "$newest" ]] || newest="$zip"
        [[ -n "$known" && "$(sha_of "$zip")" == "$known" ]] && { printf '%s' "$zip"; return 0; }
    done < <(ls -t "$dir"/meczup-unsigned-build*.zip 2>/dev/null)
    printf '%s' "$newest"
}
limited() {  # tabletten GitHub bağlantısı kopabiliyor: gh çağrısı sonsuza dek beklemesin
    if command -v timeout >/dev/null 2>&1; then timeout "${MECZUP_GH_TIMEOUT:-90}" "$@"; else "$@"; fi
}

main_run() {  # koşu bu deponun main'ine yapılan push'un başarılı doğrulaması mı
    [[ "$(limited gh api "repos/$REPO/actions/runs/$1" --jq \
        '[.event,.head_branch,(.head_repository.full_name // "-"),.path,.conclusion]|join(" ")' 2>/dev/null || true)" \
        == "push main $REPO $WORKFLOW success" ]]
}
package_of() {  # koşunun kurulum çıktısı: "<kimlik> <özet>"
    limited gh api "repos/$REPO/actions/runs/$1/artifacts" \
        --jq ".artifacts[]|select(.name==\"$ARTIFACT\" and .expired==false)|\"\(.id) \(.digest)\"" 2>/dev/null | head -1 || true
}

# 1) CI çıktısı
src="$(tam_yol "${1:-}")"
if [[ -z "$src" ]]; then
    run="${MECZUP_RUN_ID:-}"
    if command -v gh >/dev/null 2>&1 && [[ -z "$run" ]]; then
        pushed=()
        [[ "$BRANCH" != main ]] || pushed=(--event push)  # A17: başkasının aynı adlı dalından gelen istek main sayılmaz
        run="$(limited gh run list --repo "$REPO" --branch "$BRANCH" "${pushed[@]}" --workflow verify-atolye.yml --status success \
               --limit 1 --json databaseId --jq '.[0].databaseId' 2>/dev/null || true)"
    fi
    if ! command -v gh >/dev/null 2>&1 || ! [[ "$run" =~ ^[0-9]+$ ]]; then
        zip="$(downloaded_zip)"
        if [[ -n "$zip" ]]; then
            say "GitHub'a buradan ulaşılamadı; İndirilenler'deki $(basename "$zip") kullanılıyor."
            src="$zip"
        else
            hint=""
            if command -v gh >/dev/null 2>&1 && ! limited gh auth status >/dev/null 2>&1; then
                hint=" (Termux'ta GitHub oturumu yok: bir kez 'gh auth login'; depo gizli olunca gerekir.)"
            fi
            fail "GitHub'a buradan ulaşılamadı ve İndirilenler'de meczup-unsigned-build ZIP'i yok.$hint Chrome'da $ACTIONS_URL adresinde son yeşil koşudan meczup-unsigned-build'i indir, betik onu kendisi bulur."
        fi
    fi
fi
if [[ -z "$src" ]]; then
    # M14: CI çıktısının saklama süresi (30 gün; eskiden 7) dolduysa koşu yeniden başlatılır ve beklenir.
    expired="$(limited gh api "repos/$REPO/actions/runs/$run/artifacts" \
               --jq ".artifacts[] | select(.name==\"$ARTIFACT\") | .expired" 2>/dev/null | head -1 || true)"
    if [[ "$expired" != "false" ]]; then
        say "Koşu $run'in kurulum çıktısının saklama süresi dolmuş; koşuyu yeniden başlatıyorum (~15 dk)…"
        gh run rerun "$run" --repo "$REPO" >/dev/null || fail "Koşu $run yeniden başlatılamadı (gh yetkisi?)."
        sleep 10
        gh run watch "$run" --repo "$REPO" --exit-status >/dev/null || fail "Yeniden başlatılan koşu $run başarısız bitti."
    fi
    say "CI koşusu $run indiriliyor…"
    read -r package digest < <(package_of "$run") || true
    if [[ "${digest:-}" =~ ^sha256:[0-9a-f]{64}$ ]] && main_run "$run"; then
        known="${digest#sha256:}"  # GitHub'ın şu an bildirdiği özet, Atölye'nin önceden okuduğunun yerine geçer (koşu yenilenmiş olabilir)
    fi
    if ! [[ "${package:-}" =~ ^[0-9]+$ ]] || ! limited gh api "repos/$REPO/actions/artifacts/$package/zip" > "$work/indirilen.zip"; then
        zip="$(downloaded_zip)"
        [[ -n "$zip" ]] || fail "Koşu $run'in kurulum çıktısı indirilemedi. Chrome'da $ACTIONS_URL adresinden meczup-unsigned-build'i indir, betik onu kendisi bulur."
        say "İndirme yarıda kaldı; İndirilenler'deki $(basename "$zip") kullanılıyor."
        src="$zip"
    else
        src="$work/indirilen.zip"
    fi
fi
if [[ -f "$src" ]]; then
    command -v unzip >/dev/null 2>&1 || fail 'unzip yok: pkg install unzip'
    [[ "$src" == "$work/indirilen.zip" ]] || cp "$src" "$work/indirilen.zip"  # ortak klasördeki dosya denetimden sonra değişemesin
    [[ -z "$known" || "$(sha_of "$work/indirilen.zip")" != "$known" ]] || verified=1
    unzip -q "$work/indirilen.zip" -d "$work/ci" || fail 'Paket açılamadı; yarım inmiş olabilir.'
    src="$work/ci"
fi
[[ -d "$src" ]] || fail "CI çıktısı bulunamadı: $src"
if [[ -n "$verified" ]]; then
    say "Paket doğrulandı: main'in çıktısı."
else
    where="$ACTIONS_URL"
    [[ -z "${run:-}" ]] || where="https://github.com/$REPO/actions/runs/$run"
    if [[ -n "$signing_password" || ! -t 0 ]]; then
        fail "Bu paketin main'den geldiğini doğrulayamadım; imza parolası verilmedi, hiçbir şey imzalanmadı. Asıl paket: $where (meczup-unsigned-build)."
    fi
    say "Bu paketin main’den geldiğini doğrulayamadım. Sen indirmediysen ya da emin değilsen dur."
    read -r -p 'Yine de imzalansın mı? Sürmek için evet yaz, durmak için Enter: ' answer || answer=""
    [[ "$answer" == evet ]] || fail 'Durduruldu; hiçbir şey imzalanmadı.'
fi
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
# L13: paket doğrulandıysa önce çıktıdaki (yeni) imzalayıcı kullanılır.
signer=""
signers=("$here/imzala_test_apk.sh" "$src/imzala_test_apk.sh")
[[ -z "$verified" ]] || signers=("$src/imzala_test_apk.sh" "$here/imzala_test_apk.sh")
for candidate in "${signers[@]}"; do
    [[ -f "$candidate" ]] && { signer="$candidate"; break; }
done
[[ -n "$signer" ]] || fail 'imzala_test_apk.sh bulunamadı (bu betiğin yanında ya da CI çıktısında olmalı).'
imzala() {
    export MECZUP_EXPECTED_VERSION_CODE="$code"
    if grep -q '^PAROLA_KANALI=1' "$signer"; then MECZUP_PAROLA_KANALI=3 bash "$signer" "$src/$apk" "$signed" 3<<<"$signing_password"
    else MECZUP_KEYSTORE_PASSWORD="$signing_password" bash "$signer" "$src/$apk" "$signed"; fi
}
if [[ -n "$signing_password" ]]; then
    imzala || fail "İmza tamamlanmadı (neden yukarıda). İmza parolası değiştiyse iki saat sonra Bugün'e yeniden gelen güncelleme kartına yeni parolayı yaz."
else
    MECZUP_EXPECTED_VERSION_CODE="$code" bash "$signer" "$src/$apk" "$signed"
fi
signing_password=""

# 4) Kurulum ekranı (Android'in "Güncelle" onayı sende)
# Yol haritası 11: Huawei'de türü verilen açma bazen reddedilir; türsüz bir kez daha denenir, ikisi de olmazsa yol söylenir.
opened=""
if command -v termux-open >/dev/null 2>&1; then
    if termux-open --content-type application/vnd.android.package-archive "$signed" 2>/dev/null \
            || termux-open "$signed" 2>/dev/null; then
        opened=1
    fi
fi
if [[ -n "$opened" ]]; then
    say 'Kurulum ekranı açıldı: “Güncelle”ye bas. Kaldırma yok; veriler yerinde kalır, yeni sürüm ilk açılışta kendi kopyasını alır.'
    say "Ekran gelmediyse aynı dosya burada: $signed"
else
    say "İmzalı APK hazır: $signed — Dosyalar uygulamasında İndirilenler'den aç ve “Güncelle”ye bas."
    # L13: Atölye'den başlatılan pencere başarıda kendiliğinden kapanır; kurulum ekranı açılmadıysa yol okunsun.
    if [[ -n "${MECZUP_FROM_ATOLYE:-}" && -t 0 ]]; then read -r -p 'Kapatmak için Enter.' _ || true; fi
fi

# 5) Yol haritası 24: Atölye'deki "Güncelle" dokunuşu bir dahaki sefere bu betiği Termux'ta kendisi başlatsın.
#    Betik ve imza betiği ~/meczup'a kopyalanır; Termux'un dış uygulama komutlarına izni (allow-external-apps)
#    yoksa açılır. Komutu yalnız Termux izni verilmiş uygulama gönderebilir; Atölye bu izni ilk dokunuşta ister.
keep="$HOME/meczup"
mkdir -p "$keep"
renewed=""
if [[ -n "$verified" ]]; then
    # L13 (Ö56): Atölye'nin "Güncelle"si ~/meczup'taki betiği başlatır; betik ve imzalayıcı yeni CI çıktısından
    # yenilenir ki betik düzeltmeleri cihaza bir sonraki elle çalıştırmayı beklemeden ulaşsın. Sözdizimi bozuk
    # dosya yazılmaz; yazım geçici adla yapılıp yerine taşınır (yarım dosya kalmaz).
    for name in termux_guncelle.sh imzala_test_apk.sh; do
        new="$src/$name"
        [[ -f "$new" ]] && bash -n "$new" 2>/dev/null || continue
        if ! cmp -s "$new" "$keep/$name" 2>/dev/null; then
            cp -f "$new" "$keep/.$name.yeni" && mv -f "$keep/.$name.yeni" "$keep/$name" && renewed="$renewed $name"
        fi
    done
    [[ -z "$renewed" ]] || say "Güncelleme betikleri yenilendi:$renewed (bir dahaki “Güncelle” bunları kullanır)."
fi
for file in "$self" "$signer"; do
    [[ -f "$keep/$(basename "$file")" ]] && [[ -n "$verified" ]] && continue  # yeni sürüm yerinde
    [[ "$(cd "$(dirname "$file")" && pwd)" == "$keep" ]] || cp -f "$file" "$keep/" 2>/dev/null || true
done
props="$HOME/.termux/termux.properties"
if ! grep -Eqs '^[[:space:]]*allow-external-apps[[:space:]]*=[[:space:]]*true' "$props"; then
    mkdir -p "$HOME/.termux"
    printf '\n# Meczup Atölye: "Güncelle" dokunuşu bu betiği başlatabilsin\nallow-external-apps = true\n' >> "$props"
    command -v termux-reload-settings >/dev/null 2>&1 && termux-reload-settings || true
    say 'Termux ayarı açıldı: Atölye artık güncellemeyi kendisi başlatabilir.'
fi
