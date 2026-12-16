package sanat.meczup.tablet;

import java.io.File;
import java.io.FileOutputStream;
import java.io.OutputStreamWriter;
import java.io.Writer;
import java.nio.charset.StandardCharsets;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;
import java.util.TimeZone;

/**
 * S16/S20 — Android yerel (Java) çökmelerini Atölye'nin hata kaydına taşır.
 *
 * Çökme anında yalnız istisna sınıfı, iletisi ve en çok 12 yığın satırı ("Sınıf.yöntem:satır")
 * {@code Meczup/android-crash.txt} dosyasına bir blok olarak eklenir; ardından sistemin kendi
 * işleyicisi çalışır (uygulama her zamanki gibi kapanır). Atölye bir sonraki açılışta dosyayı
 * okur ({@code error_log.import_android_crashes}), özel içeriği ayıklar ve siler.
 * Yalnız java.* kullanır; Android SDK olmadan da derlenip denetlenebilir.
 */
final class CrashLog {
    static final String FILE = "android-crash.txt";
    private static final long MAX_BYTES = 64 * 1024;
    private static volatile boolean installed;

    private CrashLog() {}

    static synchronized void install(File dataDir) {
        if (installed || dataDir == null) return;
        installed = true;
        final Thread.UncaughtExceptionHandler previous = Thread.getDefaultUncaughtExceptionHandler();
        Thread.setDefaultUncaughtExceptionHandler((thread, error) -> {
            try {
                write(dataDir, thread, error);
            } catch (Throwable ignored) {
                // Kayıt hiçbir zaman asıl çökmeyi gölgelemez.
            }
            if (previous != null) previous.uncaughtException(thread, error);
        });
    }

    /**
     * L15 (Ö52): yakalanan ama sahibe genel bir cümleyle gösterilen hata (ör. ZIP dışa/içe aktarım)
     * da hata kaydına gider. Uygulama kapanmaz; blok bir sonraki açılışta okunur. Kayıt hiçbir zaman
     * çağıranı düşürmez.
     */
    static void caught(File dataDir, String where, Throwable error) {
        if (dataDir == null || error == null) return;
        try {
            write(dataDir, where, error);
        } catch (Throwable ignored) {
            // Kayıt yardımcıdır.
        }
    }

    static void write(File dataDir, Thread thread, Throwable error) throws Exception {
        write(dataDir, thread == null ? "?" : thread.getName(), error);
    }

    private static void write(File dataDir, String label, Throwable error) throws Exception {
        if (!dataDir.isDirectory() && !dataDir.mkdirs()) return;
        File target = new File(dataDir, FILE);
        if (target.length() > MAX_BYTES) return;
        SimpleDateFormat format = new SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss'Z'", Locale.ROOT);
        format.setTimeZone(TimeZone.getTimeZone("UTC"));
        StringBuilder block = new StringBuilder();
        if (target.length() > 0) block.append("\n---\n");
        block.append(format.format(new Date())).append('\n');
        block.append(label == null || label.isEmpty() ? "?" : label.replace('\n', ' ')).append('\n');
        Throwable root = error;
        String message = root.getMessage();
        block.append(root.getClass().getName()).append(": ")
             .append(message == null ? "" : message.replace('\n', ' ')).append('\n');
        StackTraceElement[] frames = root.getStackTrace();
        for (int i = 0; i < frames.length && i < 12; i++) {
            StackTraceElement f = frames[i];
            String cls = f.getClassName();
            block.append(cls.substring(cls.lastIndexOf('.') + 1)).append('.').append(f.getMethodName())
                 .append(':').append(f.getLineNumber()).append('\n');
        }
        Throwable cause = root.getCause();
        if (cause != null && cause != root) {
            block.append("Neden: ").append(cause.getClass().getName()).append('\n');
        }
        try (Writer out = new OutputStreamWriter(new FileOutputStream(target, true), StandardCharsets.UTF_8)) {
            out.write(block.toString());
        }
    }
}
