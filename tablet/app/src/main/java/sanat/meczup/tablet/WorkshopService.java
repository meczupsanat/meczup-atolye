package sanat.meczup.tablet;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.HandlerThread;
import android.os.IBinder;
import android.os.Looper;
import android.os.Message;
import android.os.Messenger;
import android.os.PowerManager;
import android.os.Process;
import android.os.RemoteException;
import android.provider.DocumentsContract;

import com.chaquo.python.PyObject;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;

import org.json.JSONException;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.List;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;

public final class WorkshopService extends Service {
    static final String START = "sanat.meczup.tablet.START";
    static final String STOP = "sanat.meczup.tablet.STOP";
    static final int OBSERVE = 1;
    static final int UNOBSERVE = 2;
    static final int STATE = 3;
    // L13: "Güncelle" — sürüm etkinlikten gelir; imza parolasını hizmet (Python süreci) kasadan okur ve Termux'u
    // kendisi başlatır. Parola arayüz sürecine, sayfaya ve iletiye hiç girmez; cevap yalnız başladı/başlamadı.
    static final int RUN_UPDATE = 4;
    static final int UPDATE_RESULT = 5;
    // C18: uygulama öne geldi (arg1=1) / arkaya gitti (arg1=0). Hizmet ayrı süreçte; bu bilgi yalnız iletiyle gelir.
    static final int PANEL = 6;
    // 20b: WakeReceiver cihazı saati gelen iş için uyandırdı; hizmet çalışmıyorsa önce açılır.
    static final String WAKE = "sanat.meczup.tablet.WAKE";
    static final String IMPORT = "sanat.meczup.tablet.IMPORT";
    static final String EXPORT = "sanat.meczup.tablet.EXPORT";
    private static final int NOTIFICATION = 1;
    private static final String CHANNEL = "workshop";
    private static final String RESTART = "restartAfterInterruption";
    // M15: sahibin kararını bekleyen yeni bir şey olunca ayrı kanalda bildirim (dokununca Onay açılır).
    static final String OPEN_TARGET = "hedef";
    static final String OPEN_KEY = "anahtar";
    static final String OPEN_DECISIONS = "onay";
    private static final int DECISION_NOTIFICATION = 2;
    private static final String DECISION_CHANNEL = "kararlar";
    private static final long NOTICE_MS = 30000;
    /** Uygulama önde mi (TabletActivity onResume/onPause iletisi). Önde ve ekran açıkken bildirim gelmez. */
    private final PanelWatch panel = new PanelWatch();
    private HandlerThread noticeThread;
    private volatile Handler noticeHandler;

    private final Handler main = new Handler(Looper.getMainLooper());
    private final List<Messenger> observers = new ArrayList<>();
    private final Messenger inbox = new Messenger(new Handler(Looper.getMainLooper(), this::handle));
    private String state = "idle";
    private String exportState = "";
    private String startupError = "";
    private String importError = "";
    private String exportError = "";
    private String adminUrl;
    private String adminCode;
    private boolean wakeDue;

    private boolean handle(Message message) {
        if (message.replyTo == null) return false;
        if (message.what == OBSERVE) {
            if (!observers.contains(message.replyTo)) observers.add(message.replyTo);
            if (!sendState(message.replyTo)) observers.remove(message.replyTo);
        } else if (message.what == UNOBSERVE) {
            observers.remove(message.replyTo);
            panelChanged(false, message.replyTo);
        } else if (message.what == PANEL) {
            panelChanged(message.arg1 == 1, message.replyTo);
        } else if (message.what == RUN_UPDATE) {
            String version = message.getData().getString("version", "");
            Messenger reply = message.replyTo;
            new Thread(() -> runUpdate(version, reply), "atolye-guncelle").start();
        } else {
            return false;
        }
        return true;
    }

    /** Öne gelince duran bildirim kalkar; arkaya giderken (ekran hâlâ açıksa) o ana dek görülenler sonradan bildirilmez. */
    private void panelChanged(boolean front, Messenger from) {
        IBinder screen = from.getBinder();
        if (!panel.tell(front, screen::pingBinder)) return;
        Handler handler = noticeHandler;
        if (handler != null) handler.post(() -> checkNotice(front || screenOn()));
    }

    private void runUpdate(String version, Messenger reply) {
        String reason = "";
        if (!TermuxUpdate.valid(version)) {
            reason = "Geçersiz sürüm.";
        } else if (checkSelfPermission(TermuxUpdate.TERMUX_RUN) != android.content.pm.PackageManager.PERMISSION_GRANTED) {
            reason = "Termux’ta komut çalıştırma izni verilmedi.";
        } else {
            // A17: parola ancak paketin main'den geldiği biliniyorsa kasadan çıkar; koşu ve özet betiğe de gider.
            String password = "", run = "", digest = "";
            try {
                if (!Python.isStarted()) Python.start(new AndroidPlatform(this));
                JSONObject known = new JSONObject(Python.getInstance().getModule("guncelleme")
                        .callAttr("paket", getFilesDir().getAbsolutePath(), version).toString());
                password = known.optString("password");
                run = known.optString("run");
                digest = known.optString("digest");
            } catch (RuntimeException | JSONException failure) {
                password = "";  // okunamadı: betik paketi kendisi doğrular, parolayı Termux'ta sorar
            }
            Intent intent = TermuxUpdate.intent(version, password, run, digest);
            password = null;
            try {
                if (Build.VERSION.SDK_INT >= 26) startForegroundService(intent);
                else startService(intent);
            } catch (SecurityException | IllegalStateException failure) {
                reason = "Termux komutu kabul etmedi.";
            }
        }
        Bundle values = new Bundle();
        values.putBoolean("started", reason.isEmpty());
        values.putString("reason", reason);
        Message message = Message.obtain(null, UPDATE_RESULT);
        message.setData(values);
        try {
            if (reply != null) reply.send(message);
        } catch (RemoteException ignored) {
            // etkinlik kapandı
        }
    }

    private boolean sendState(Messenger observer) {
        Bundle values = new Bundle();
        values.putString("state", state);
        values.putString("url", adminUrl);
        values.putString("code", adminCode);
        values.putString("export", exportState);
        values.putString("startupError", startupError);
        values.putString("importError", importError);
        values.putString("exportError", exportError);
        Message message = Message.obtain(null, STATE);
        message.setData(values);
        try {
            observer.send(message);
            return true;
        } catch (RemoteException ignored) {
            return false;
        }
    }

    private void notifyState() {
        observers.removeIf(observer -> !sendState(observer));
    }

    @Override
    public IBinder onBind(Intent intent) {
        return inbox.getBinder();
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int id) {
        CrashLog.install(new File(getFilesDir(), "Meczup"));  // S16/S20: yerel çökmeler hata kaydına
        var settings = getSharedPreferences(CHANNEL, MODE_PRIVATE);
        if (intent == null && !settings.getBoolean(RESTART, false)) {
            stopSelf();
            return START_NOT_STICKY;
        }
        String action = intent == null ? START : intent.getAction();
        if (WAKE.equals(action)) {
            wakeDue = true;
            action = START;
        }
        if (STOP.equals(action)) {
            if (!"running".equals(state) || "exporting".equals(exportState)) {
                notifyState();
                return START_STICKY;
            }
            settings.edit().putBoolean(RESTART, false).commit();
            state = "stopping";
            getSystemService(NotificationManager.class)
                    .notify(NOTIFICATION, notification("Atölye durduruluyor…"));
            notifyState();
            main.postDelayed(this::finishStop, 17000);
            new Thread(() -> {
                try {
                    Python.getInstance().getModule("android_atolye").callAttr("stop_tablet");
                } catch (Exception | LinkageError ignored) {
                    // Startup recovery handles work that could not finish.
                } finally {
                    main.post(this::finishStop);
                }
            }, "atolye-shutdown").start();
            return START_NOT_STICKY;
        }
        if (EXPORT.equals(action)) {
            if (!"running".equals(state) || "exporting".equals(exportState)) return START_STICKY;
            Uri uri = intent.getData();
            if (uri == null || !"content".equals(uri.getScheme())) {
                exportState = "export_error";
                notifyState();
                return START_STICKY;
            }
            exportState = "exporting";
            notifyState();
            new Thread(() -> exportBackup(uri), "atolye-export").start();
            return START_STICKY;
        }
        if (IMPORT.equals(action)) {
            Uri uri = intent.getData();
            if ("running".equals(state) || "starting".equals(state)
                    || "importing".equals(state) || "stopping".equals(state)) {
                return START_NOT_STICKY;
            }
            startForeground(NOTIFICATION, notification("Atölye yedeği aktarılıyor"));
            if (uri == null || !"content".equals(uri.getScheme())) {
                stopForeground(STOP_FOREGROUND_REMOVE);
                stopSelf();
                return START_NOT_STICKY;
            }
            state = "importing";
            importError = "";
            notifyState();
            String archivePassword = intent.getStringExtra("archivePassword");
            intent.removeExtra("archivePassword");
            new Thread(() -> importBackup(uri, archivePassword == null ? "" : archivePassword), "atolye-import").start();
            return START_NOT_STICKY;
        }
        if (!START.equals(action)) return START_NOT_STICKY;
        if ("stopping".equals(state)) {
            WakeReceiver.release();
            return START_NOT_STICKY;
        }

        startForeground(NOTIFICATION, notification("Atölye başlatılıyor"));
        if ("running".equals(state)) {
            updateNotification();
            runDue();
            return START_STICKY;
        }
        if ("starting".equals(state)) return START_STICKY;
        if ("importing".equals(state)) return START_NOT_STICKY;
        settings.edit().putBoolean(RESTART, true).commit();
        state = "starting";
        startupError = "";
        notifyState();
        new Thread(this::startPython, "atolye-bootstrap").start();
        return START_STICKY;
    }

    /** 20b: saati gelen işi yapar, sıradaki saati kurar, cihazı bırakır. */
    private void runDue() {
        if (!wakeDue) return;
        wakeDue = false;
        new Thread(() -> {
            try {
                waitForNetwork();
                WakeReceiver.plan(this, Python.getInstance().getModule("android_atolye").callAttr("saati_geldi").toLong());
            } catch (Exception | LinkageError failure) {
                CrashLog.caught(new File(getFilesDir(), "Meczup"), "saati gelen iş", failure);
            } finally {
                WakeReceiver.release();
            }
        }, "atolye-saatli").start();
    }

    /** Uykudan kalkan cihazda Wi-Fi birkaç saniye sonra bağlanır; en çok bir dakika beklenir. */
    private void waitForNetwork() throws InterruptedException {
        android.net.ConnectivityManager network = (android.net.ConnectivityManager) getSystemService(CONNECTIVITY_SERVICE);
        for (int i = 0; i < 30 && network != null && network.getActiveNetwork() == null; i++) Thread.sleep(2000);
    }

    private void finishStop() {
        WakeReceiver.plan(this, 0);
        stopNotices();
        stopForeground(STOP_FOREGROUND_REMOVE);
        stopSelf();
        // Give the next launch a fresh Python runtime, including its session key.
        Process.killProcess(Process.myPid());
    }

    private void startPython() {
        String step = "Python";
        try {
            if (!Python.isStarted()) Python.start(new AndroidPlatform(this));
            step = "Sunucu";
            PyObject bridge = Python.getInstance().getModule("android_atolye");
            PyObject result = bridge.callAttr("start_tablet", getFilesDir().getAbsolutePath());
            step = "Bağlantı";
            String url = result.callAttr("__getitem__", "admin_url").toString();
            String code = result.callAttr("__getitem__", "admin_code").toString();
            main.post(() -> {
                adminUrl = url;
                adminCode = code;
                state = "running";
                updateNotification();
                notifyState();
                startNotices();
                runDue();
            });
        } catch (Exception | LinkageError failure) {
            String reason = step + " / " + failure.getClass().getSimpleName();
            if (failure instanceof com.chaquo.python.PyException) {
                String detail = failure.getMessage();
                if (detail != null) {
                    java.util.regex.Matcher type = java.util.regex.Pattern
                            .compile("^([A-Za-z][A-Za-z0-9_.]{0,70}):").matcher(detail);
                    if (type.find()) reason = step + " / " + type.group(1);
                }
            }
            String diagnostic = reason;
            main.post(() -> {
                startupError = diagnostic;
                state = "error";
                notifyState();
                WakeReceiver.release();
                stopForeground(STOP_FOREGROUND_REMOVE);
                stopSelf();
            });
        }
    }

    private void importBackup(Uri uri, String password) {
        File archive = null;
        boolean imported = false;
        String reason = "";
        try {
            archive = File.createTempFile("atolye-aktarim-", ".zip", getCacheDir());
            try (InputStream input = getContentResolver().openInputStream(uri);
                 FileOutputStream output = new FileOutputStream(archive)) {
                if (input == null) throw new IOException("Yedek açılamadı.");
                byte[] buffer = new byte[65536];
                long total = 0;
                for (int count; (count = input.read(buffer)) != -1;) {
                    total += count;
                    if (total > 8L * 1024 * 1024 * 1024) throw new IOException("Yedek çok büyük.");
                    output.write(buffer, 0, count);
                }
            }
            if (!Python.isStarted()) Python.start(new AndroidPlatform(this));
            Python.getInstance().getModule("backup_archive").callAttr("import_private_archive",
                    archive.getAbsolutePath(), new File(getFilesDir(), "Meczup").getAbsolutePath(), password);
            imported = true;
        } catch (Exception | LinkageError failure) {
            // Keep the original data. Only Atölye's own Turkish ValueError text reaches the screen;
            // other failures stay generic so file details are never exposed.
            reason = importReason(failure);
            if (reason.isEmpty()) CrashLog.caught(new File(getFilesDir(), "Meczup"), "yedek içe aktarma", failure);
        } finally {
            if (archive != null) archive.delete();
        }
        String result = imported ? "imported" : "import_error";
        String why = reason;
        main.post(() -> {
            importError = why;
            state = result;
            notifyState();
            stopForeground(STOP_FOREGROUND_REMOVE);
            stopSelf();
        });
    }

    /** Python'un kendi ValueError iletisini (Türkçe, dosya yolu içermez) tek satır olarak verir. */
    static String importReason(Throwable failure) {
        String detail = failure == null ? null : failure.getMessage();
        if (detail == null) return "";
        java.util.regex.Matcher match = java.util.regex.Pattern
                .compile("^(?:[A-Za-z_.]*\\.)?ValueError: ([^\\n/\\\\]{1,200})").matcher(detail);
        return match.find() ? match.group(1).trim() : "";
    }

    private void exportBackup(Uri uri) {
        File stage = null;
        boolean saved = false;
        String reason = "";
        try {
            stage = File.createTempFile("atolye-yedek-", ".meczup", getCacheDir());
            // L2 (Ö52): şifresiz yedek yok; gece yedeği parolasıyla şifreli .meczup yazılır.
            Python.getInstance().getModule("backup_archive").callAttr("stage_encrypted_archive",
                    new File(getFilesDir(), "Meczup").getAbsolutePath(), stage.getAbsolutePath());
            try (InputStream input = new FileInputStream(stage);
                 OutputStream output = getContentResolver().openOutputStream(uri, "wt")) {
                if (output == null) throw new IOException("Yedek yazılamadı.");
                byte[] buffer = new byte[65536];
                for (int count; (count = input.read(buffer)) != -1;) output.write(buffer, 0, count);
            }
            saved = true;
        } catch (Exception | LinkageError failure) {
            reason = importReason(failure);
            // L15 (Ö52): Atölye'nin kendi Türkçe nedeni yoksa asıl hata yutulmaz, hata kaydına gider.
            if (reason.isEmpty()) CrashLog.caught(new File(getFilesDir(), "Meczup"), "yedek dışa aktarma", failure);
            try {
                DocumentsContract.deleteDocument(getContentResolver(), uri);
            } catch (Exception ignoredDelete) {
                // Some document providers do not support deletion.
            }
        } finally {
            if (stage != null) stage.delete();
        }
        String result = saved ? "exported" : "export_error";
        String why = reason;
        main.post(() -> {
            exportError = why;
            exportState = result;
            notifyState();
        });
    }

    private void startNotices() {
        if (noticeThread != null) return;
        noticeThread = new HandlerThread("atolye-kararlar");
        noticeThread.start();
        noticeHandler = new Handler(noticeThread.getLooper());
        noticeHandler.postDelayed(this::pollNotice, NOTICE_MS);
    }

    private void stopNotices() {
        if (noticeThread == null) return;
        noticeHandler.removeCallbacksAndMessages(null);
        noticeThread.quitSafely();
        noticeThread = null;
        noticeHandler = null;
    }

    /** 30 sn'de bir: yeni karar bekleyen şey varsa ve sahip uygulamaya bakmıyorsa bildirim (0 token, yerel). */
    private void pollNotice() {
        Handler handler = noticeHandler;
        if (handler == null || !"running".equals(state)) return;
        checkNotice(panel.visible(screenOn()));
        if (noticeHandler == handler) handler.postDelayed(this::pollNotice, NOTICE_MS);
    }

    private boolean screenOn() {
        PowerManager power = (PowerManager) getSystemService(POWER_SERVICE);
        return power != null && power.isInteractive();
    }

    private void checkNotice(boolean visible) {
        if (!"running".equals(state)) return;
        try {
            String raw = Python.getInstance().getModule("android_atolye")
                    .callAttr("owner_notice", visible).toString();
            JSONObject notice = new JSONObject(raw);
            if (notice.has("uyan")) WakeReceiver.plan(this, notice.optLong("uyan"));
            NotificationManager manager = getSystemService(NotificationManager.class);
            if (notice.optBoolean("show")) {
                manager.notify(DECISION_NOTIFICATION, decisionNotification(
                        notice.optString("title", "Kararını bekleyen bir şey var"),
                        notice.optString("text", ""), notice.optString("key", ""), notice.optInt("count", 1)));
            } else if (notice.optBoolean("clear")) {
                manager.cancel(DECISION_NOTIFICATION);
            }
        } catch (Exception | LinkageError ignored) {
            // Bildirim yardımcıdır; okunamazsa bir sonraki turda yeniden denenir.
        }
    }

    private Notification decisionNotification(String title, String text, String key, int count) {
        NotificationManager manager = getSystemService(NotificationManager.class);
        Notification.Builder builder;
        if (Build.VERSION.SDK_INT >= 26) {
            manager.createNotificationChannel(new NotificationChannel(
                    DECISION_CHANNEL, "Kararını bekleyenler", NotificationManager.IMPORTANCE_DEFAULT));
            builder = new Notification.Builder(this, DECISION_CHANNEL);
        } else {
            builder = new Notification.Builder(this);
        }
        Intent target = new Intent(this, TabletActivity.class)
                .addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP)
                .putExtra(OPEN_TARGET, OPEN_DECISIONS).putExtra(OPEN_KEY, key);
        PendingIntent open = PendingIntent.getActivity(this, 2, target,
                PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
        builder.setSmallIcon(android.R.drawable.stat_notify_chat)
                .setContentTitle(title).setContentText(text)
                .setStyle(new Notification.BigTextStyle().bigText(text))
                .setContentIntent(open).setAutoCancel(true).setNumber(Math.max(1, count));
        return builder.build();
    }

    private void updateNotification() {
        getSystemService(NotificationManager.class)
                .notify(NOTIFICATION, notification("Atölye çalışıyor"));
    }

    private Notification notification(String text) {
        NotificationManager manager = getSystemService(NotificationManager.class);
        Notification.Builder builder;
        if (Build.VERSION.SDK_INT >= 26) {
            manager.createNotificationChannel(new NotificationChannel(
                    CHANNEL, "Atölye sunucusu", NotificationManager.IMPORTANCE_LOW));
            builder = new Notification.Builder(this, CHANNEL);
        } else {
            builder = new Notification.Builder(this);
        }
        int immutable = PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT;
        PendingIntent open = PendingIntent.getActivity(this, 0,
                new Intent(this, TabletActivity.class).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP), immutable);
        PendingIntent stop = PendingIntent.getService(this, 1,
                new Intent(this, WorkshopService.class).setAction(STOP), immutable);
        builder.setSmallIcon(android.R.drawable.stat_notify_sync_noanim)
                .setContentTitle("Meczup Atölye").setContentText(text)
                .setContentIntent(open).setOngoing(true).setOnlyAlertOnce(true);
        if ("running".equals(state)) {
            builder.addAction(new Notification.Action.Builder(null, "Durdur", stop).build());
        }
        return builder.build();
    }
}
