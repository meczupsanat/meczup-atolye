package sanat.meczup.tablet;

import android.content.Intent;

import java.util.regex.Pattern;

/**
 * Yol haritası 24 + L13: "Güncelle" dokunuşunun Termux komutu. Atölye imzalamaz; Termux'taki
 * {@code ~/meczup/termux_guncelle.sh} CI çıktısını indirir, denetler, özgün anahtarla imzalar ve Android'in
 * kurulum ekranını açar.
 *
 * <p>L13 (sahip kararı 2): imza deposu parolası cihaz kasasındadır; {@link WorkshopService} onu kasadan okuyup
 * buraya verir (parola arayüz sürecine ve sayfaya hiç girmez). Parola komut satırına değil bash'in konum
 * argümanına girer; ilk satırda ortam değişkenine alınır ve {@code exec} ile süreç argümanları silinir. Betik onu
 * yalnız imzalayıcıya geçirir. Kasada parola yoksa boş gider; imzalayıcı Termux'ta eskisi gibi sorar.
 * Başarıda Termux penceresi kendiliğinden kapanır; durursa "Kapatmak için Enter" ile hata ekranda kalır.
 */
final class TermuxUpdate {
    static final String TERMUX = "com.termux";
    static final String TERMUX_RUN = "com.termux.permission.RUN_COMMAND";
    /** Sunucudaki guncelleme.VERSION_RE ile aynı desen; kabuğa başka hiçbir değer girmez. */
    static final Pattern UPDATE_VERSION = Pattern.compile("[0-9A-Za-z][0-9A-Za-z.\\-]{0,31}");

    private static final Pattern RUN = Pattern.compile("[0-9]{1,20}");
    private static final Pattern DIGEST = Pattern.compile("[0-9a-f]{64}");

    private TermuxUpdate() {
    }

    static boolean valid(String version) {
        return version != null && UPDATE_VERSION.matcher(version).matches();
    }

    /** A17: {@code run} ve {@code digest} main'in doğrulanmış koşusu ve paketinin özetidir. İkisi yoksa parola verilmez. */
    static Intent intent(String version, String password, String run, String digest) {
        if (!valid(version)) throw new IllegalArgumentException("Geçersiz sürüm.");
        boolean verified = run != null && RUN.matcher(run).matches() && digest != null && DIGEST.matcher(digest).matches();
        String source = verified ? " MECZUP_RUN_ID=" + run + " MECZUP_EXPECTED_ZIP_SHA256=" + digest : "";
        String inner = "f=~/meczup/termux_guncelle.sh; if [ ! -f \"$f\" ]; then echo \"Güncelleme betiği yok: $f\";"
                + " elif ! grep -q ^PAKET_DOGRULAMA=1 \"$f\"; then echo \"Güncelleme betiği eski; imza parolasını vermedim.\";"
                + " else MECZUP_FROM_ATOLYE=1 MECZUP_EXPECTED_VERSION=" + version + source + " bash \"$f\" && exit 0; fi;"
                + " echo; read -r -p \"Kapatmak için Enter.\" _";
        String script = "[ -n \"$1\" ] && export MECZUP_KEYSTORE_PASSWORD=\"$1\"; exec bash -c '" + inner + "'";
        return new Intent("com.termux.RUN_COMMAND")
                .setClassName(TERMUX, "com.termux.app.RunCommandService")
                .putExtra("com.termux.RUN_COMMAND_PATH", "/data/data/com.termux/files/usr/bin/bash")
                .putExtra("com.termux.RUN_COMMAND_ARGUMENTS",
                        new String[]{"-lc", script, "meczup-guncelle", verified && password != null ? password : ""})
                .putExtra("com.termux.RUN_COMMAND_WORKDIR", "/data/data/com.termux/files/home")
                .putExtra("com.termux.RUN_COMMAND_BACKGROUND", false)
                .putExtra("com.termux.RUN_COMMAND_SESSION_ACTION", "0");
    }
}
