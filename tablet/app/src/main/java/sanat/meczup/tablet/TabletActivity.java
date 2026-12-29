package sanat.meczup.tablet;

import android.Manifest;
import android.app.AlertDialog;
import android.content.ActivityNotFoundException;
import android.content.ComponentName;
import android.content.Intent;
import android.content.ServiceConnection;
import android.content.SharedPreferences;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.content.res.ColorStateList;
import android.graphics.Color;
import android.database.Cursor;
import android.net.Uri;
import android.provider.OpenableColumns;
import android.widget.Toast;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.Message;
import android.os.Messenger;
import android.os.PowerManager;
import android.provider.Settings;
import android.os.RemoteException;
import android.speech.RecognizerIntent;
import android.view.View;
import android.webkit.JsResult;
import android.webkit.PermissionRequest;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

import androidx.activity.ComponentActivity;
import androidx.activity.OnBackPressedCallback;
import androidx.activity.result.ActivityResultLauncher;
import androidx.activity.result.contract.ActivityResultContracts;
import androidx.webkit.JavaScriptReplyProxy;
import androidx.webkit.WebViewCompat;
import androidx.webkit.WebViewFeature;

import org.json.JSONException;
import org.json.JSONObject;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLEncoder;
import java.security.SecureRandom;
import java.nio.charset.StandardCharsets;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Date;
import java.util.Locale;
import java.util.regex.Pattern;

public final class TabletActivity extends ComponentActivity {
    private TextView status;
    private Button start;
    private Button importButton;
    private WebView panel;
    private Uri localPage;
    /** M15: bildirime dokunulunca açılacak Onay satırının anahtarı (sayfa yüklenince iletilir). */
    private String pendingOpen;
    private String adminCode;
    /** Yol haritası 26: "Paylaş → Meczup Atölye" ile gelen dosyalar (sunucu hazır olunca Meczup sohbetine gider). */
    private final ArrayList<Uri> pendingShares = new ArrayList<>();
    /** L21 (Ö39): paylaşılan metin ya da bağlantı (dosya değil); Meczup sohbetine tek tur olarak gider. */
    private String pendingText = null;
    private String pendingSubject = "";
    private static final int SHARE_TEXT_MAX = 4000;
    private static final int SHARE_LIMIT = 20;
    private boolean openChatAfterShare;
    private static final long SHARE_MAX_BYTES = 128L * 1024 * 1024;
    private SaveRequest pendingSave;
    private ValueCallback<Uri[]> pendingFiles;
    private Messenger server;
    private boolean bound;
    private boolean front;
    private boolean exporting;
    private boolean backupPickerOpen;
    private boolean stopRequested;
    private boolean autoStartAttempted;
    private boolean userStopped;
    private String exportMessage = "";

    private final Messenger inbox = new Messenger(new Handler(Looper.getMainLooper(), this::receive));
    private final ActivityResultLauncher<String> permission = registerForActivityResult(
            new ActivityResultContracts.RequestPermission(), ignored -> startWorkshop());
    private final ActivityResultLauncher<String[]> backupPicker = registerForActivityResult(
            new ActivityResultContracts.OpenDocument(), this::importBackup);
    private final ActivityResultLauncher<String> backupSavePicker = registerForActivityResult(
            new ActivityResultContracts.CreateDocument("application/octet-stream"), this::exportBackup);
    private final ActivityResultLauncher<Intent> savePicker = registerForActivityResult(
            new ActivityResultContracts.StartActivityForResult(), result -> {
                SaveRequest request = pendingSave;
                pendingSave = null;
                if (request != null && result.getResultCode() == RESULT_OK && result.getData() != null
                        && result.getData().getData() != null) {
                    Uri destination = result.getData().getData();
                    new Thread(() -> saveDocument(request, destination), "atolye-save").start();
                }
            });
    // S19: sesle talimat — Android'in yerel ses tanıma ekranı (ücretsiz); metin sohbetin yazma satırına döner.
    private JavaScriptReplyProxy voiceReply;
    private final ActivityResultLauncher<Intent> voicePicker = registerForActivityResult(
            new ActivityResultContracts.StartActivityForResult(), result -> {
                JavaScriptReplyProxy reply = voiceReply;
                voiceReply = null;
                if (reply == null) return;
                String text = "";
                if (result.getResultCode() == RESULT_OK && result.getData() != null) {
                    ArrayList<String> matches = result.getData().getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS);
                    if (matches != null && !matches.isEmpty() && matches.get(0) != null) text = matches.get(0);
                }
                if (text.length() > 4000) text = text.substring(0, 4000);
                try {
                    reply.postMessage(new JSONObject().put("text", text).toString());
                } catch (JSONException | IllegalStateException ignored) {
                    // sayfa değiştiyse cevap düşer
                }
            });
    // D10: tanıma ekranı yoksa mikrofon izni (WebView kaydı için çalışma zamanı izni); sonuç sayfaya döner.
    private JavaScriptReplyProxy micReply;
    // Yol haritası 24: "Güncelle" dokunuşu Termux'ta mevcut güncelleme betiğini başlatır. Atölye imzalamaz;
    // betik CI çıktısını indirir, denetler, özgün anahtarla imzalar ve Android'in kurulum ekranını açar.
    // L13: komutu hizmet başlatır (imza parolası kasadan orada okunur; bu sürece girmez) — TermuxUpdate.
    private static final String TERMUX = TermuxUpdate.TERMUX;
    private static final String TERMUX_RUN = TermuxUpdate.TERMUX_RUN;
    private static final Pattern UPDATE_VERSION = TermuxUpdate.UPDATE_VERSION;
    private JavaScriptReplyProxy updateReply;
    private JavaScriptReplyProxy runningUpdate;
    private String updateVersion;
    private final ActivityResultLauncher<String> termuxPermission = registerForActivityResult(
            new ActivityResultContracts.RequestPermission(), granted -> {
                JavaScriptReplyProxy reply = updateReply;
                String version = updateVersion;
                updateReply = null;
                updateVersion = null;
                if (reply == null) return;
                if (Boolean.TRUE.equals(granted)) runTermuxUpdate(reply, version);
                else replyUpdate(reply, false, "Termux’ta komut çalıştırma izni verilmedi.");
            });
    private final ActivityResultLauncher<String> micPermission = registerForActivityResult(
            new ActivityResultContracts.RequestPermission(), granted -> {
                JavaScriptReplyProxy reply = micReply;
                micReply = null;
                if (reply != null) replyMic(reply, Boolean.TRUE.equals(granted));
            });
    private final ActivityResultLauncher<Intent> filePicker = registerForActivityResult(
            new ActivityResultContracts.StartActivityForResult(), result -> {
                ValueCallback<Uri[]> callback = pendingFiles;
                pendingFiles = null;
                if (callback != null) callback.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(
                        result.getResultCode(), result.getData()));
            });

    private final ServiceConnection connection = new ServiceConnection() {
        @Override public void onServiceConnected(ComponentName name, IBinder binder) {
            server = new Messenger(binder);
            observe(WorkshopService.OBSERVE);
            tellFront();
        }

        @Override public void onServiceDisconnected(ComponentName name) {
            server = null;
            showWaiting("Atölye durdu.");
        }
    };

    @Override
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        CrashLog.install(new java.io.File(getFilesDir(), "Meczup"));  // S16/S20: yerel çökmeler hata kaydına
        float dp = getResources().getDisplayMetrics().density;
        int pad = Math.round(20 * dp);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(Color.rgb(16, 24, 33));
        getWindow().setStatusBarColor(Color.rgb(16, 24, 33));
        getWindow().setNavigationBarColor(Color.rgb(16, 24, 33));
        status = new TextView(this);
        status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        status.setTextSize(15f);
        status.setPadding(pad, Math.round(18 * dp), pad, Math.round(12 * dp));
        start = new Button(this);
        start.setText("Atölye’yi başlat");
        start.setOnClickListener(view -> {
            userStopped = false;
            rememberUserStop(false);
            if (Build.VERSION.SDK_INT >= 33
                    && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
                permission.launch(Manifest.permission.POST_NOTIFICATIONS);
            } else {
                startWorkshop();
            }
        });
        importButton = new Button(this);
        importButton.setText("Atölye yedeğini içe aktar");
        importButton.setOnClickListener(view -> backupPicker.launch(new String[]{"application/zip", "application/octet-stream"}));
        panel = new WebView(this);
        panel.setBackgroundColor(Color.rgb(16, 24, 33));  // sayfa çizilene kadar beyaz görünmesin
        WebSettings settings = panel.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setMediaPlaybackRequiresUserGesture(false);
        settings.setCacheMode(WebSettings.LOAD_NO_CACHE);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        panel.clearCache(true);
        panel.setWebViewClient(new WebViewClient() {
            @Override
            public void onPageFinished(WebView view, String url) {
                if (isLocal(Uri.parse(url))) {
                    renderDeviceControls();
                    deliverOpenRequest();
                    deliverChatOpen();
                }
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                if (!request.isForMainFrame()) return true;
                Uri destination = request.getUrl();
                if (isLocal(destination)) return false;
                if (request.hasGesture() && "https".equals(destination.getScheme())) {
                    try {
                        startActivity(new Intent(Intent.ACTION_VIEW, destination));
                    } catch (ActivityNotFoundException ignored) {
                        status.setText("Bağlantıyı açacak tarayıcı bulunamadı.");
                    }
                }
                return true;
            }
        });
        panel.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onPermissionRequest(PermissionRequest request) {
                Uri origin = request.getOrigin();
                if (origin != null && isLocal(origin)) {
                    request.grant(request.getResources());
                } else {
                    request.deny();
                }
            }

            // M8: güvenlik ağı. Sayfa artık window.confirm/alert kullanmıyor (sayfa içi onay satırı); yine de biri
            // kalırsa WebView onu sessizce "hayır" saymasın, yerel pencereyle sorulsun.
            @Override
            public boolean onJsAlert(WebView view, String url, String message, JsResult result) {
                new AlertDialog.Builder(TabletActivity.this)
                        .setMessage(message)
                        .setPositiveButton("Tamam", (dialog, which) -> result.confirm())
                        .setOnCancelListener(dialog -> result.cancel())
                        .show();
                return true;
            }

            @Override
            public boolean onJsConfirm(WebView view, String url, String message, JsResult result) {
                new AlertDialog.Builder(TabletActivity.this)
                        .setMessage(message)
                        .setPositiveButton("Evet", (dialog, which) -> result.confirm())
                        .setNegativeButton("Vazgeç", (dialog, which) -> result.cancel())
                        .setOnCancelListener(dialog -> result.cancel())
                        .show();
                return true;
            }

            @Override
            public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback, FileChooserParams params) {
                if (pendingFiles != null) pendingFiles.onReceiveValue(null);
                pendingFiles = callback;
                try {
                    filePicker.launch(params.createIntent());
                } catch (ActivityNotFoundException ignored) {
                    pendingFiles = null;
                    callback.onReceiveValue(null);
                }
                return true;
            }
        });
        android.graphics.drawable.GradientDrawable primaryBg = new android.graphics.drawable.GradientDrawable();
        primaryBg.setColor(Color.rgb(232, 186, 118));
        primaryBg.setCornerRadius(12 * dp);
        primaryBg.setStroke(Math.max(1, Math.round(dp)), Color.rgb(246, 220, 176));
        start.setAllCaps(false);
        start.setTextColor(Color.rgb(36, 23, 12));
        start.setBackground(primaryBg);
        start.setPadding(pad, Math.round(12 * dp), pad, Math.round(12 * dp));

        android.graphics.drawable.GradientDrawable secondaryBg = new android.graphics.drawable.GradientDrawable();
        secondaryBg.setColor(Color.rgb(36, 50, 63));
        secondaryBg.setCornerRadius(12 * dp);
        secondaryBg.setStroke(Math.max(1, Math.round(dp)), Color.rgb(92, 112, 128));
        importButton.setAllCaps(false);
        importButton.setTextColor(Color.rgb(244, 239, 229));
        importButton.setBackground(secondaryBg);
        importButton.setPadding(pad, Math.round(12 * dp), pad, Math.round(12 * dp));

        status.setTextColor(Color.rgb(244, 239, 229));
        LinearLayout.LayoutParams btnParams = new LinearLayout.LayoutParams(-1, -2);
        btnParams.setMargins(pad, Math.round(6 * dp), pad, Math.round(6 * dp));
        root.addView(status);
        root.addView(start, btnParams);
        root.addView(importButton, btnParams);
        root.addView(panel, new LinearLayout.LayoutParams(-1, 0, 1));
        setContentView(root);
        getOnBackPressedDispatcher().addCallback(this, new OnBackPressedCallback(true) {
            @Override
            public void handleOnBackPressed() {
                goBack();
            }
        });
        showWaiting("Meczup Atölye · Sunucu hazır olduğunda çalışma ekranı açılır.");
        takeOpenRequest(getIntent());
        takeShare(getIntent());
    }

    /** 19: geri hareketi önce sayfada en üstte açık olanı kapatır; yoksa uygulama kapanmaz, arkaya gider. */
    private void goBack() {
        if (localPage == null) {
            moveTaskToBack(true);
            return;
        }
        panel.evaluateJavascript("!!(window.atolyeBack && window.atolyeBack())", closed -> {
            if (!"true".equals(closed)) moveTaskToBack(true);
        });
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        takeOpenRequest(intent);
        deliverOpenRequest();
        takeShare(intent);
        deliverShares();
    }

    @Override
    protected void onResume() {
        super.onResume();
        front = true;
        tellFront();
    }

    @Override
    protected void onPause() {
        front = false;
        tellFront();
        super.onPause();
    }

    private void takeOpenRequest(Intent intent) {
        if (intent == null || !WorkshopService.OPEN_DECISIONS.equals(intent.getStringExtra(WorkshopService.OPEN_TARGET))) return;
        String key = intent.getStringExtra(WorkshopService.OPEN_KEY);
        pendingOpen = key == null ? "" : key;
        intent.removeExtra(WorkshopService.OPEN_TARGET);
    }

    /** Yol haritası 26: paylaşılan dosyaların adresleri alınır; niyet bir daha işlenmesin diye boşaltılır. */
    @SuppressWarnings("deprecation")
    private void takeShare(Intent intent) {
        if (intent == null) return;
        String action = intent.getAction();
        ArrayList<Uri> found = new ArrayList<>();
        String sharedText = null;
        String sharedSubject = "";
        if (Intent.ACTION_SEND.equals(action)) {
            Uri one = intent.getParcelableExtra(Intent.EXTRA_STREAM);
            if (one != null) found.add(one);
            CharSequence text = intent.getCharSequenceExtra(Intent.EXTRA_TEXT);
            if (one == null && text != null && text.toString().trim().length() > 0) {
                sharedText = text.toString().trim();
                if (sharedText.length() > SHARE_TEXT_MAX) sharedText = sharedText.substring(0, SHARE_TEXT_MAX);
                CharSequence subject = intent.getCharSequenceExtra(Intent.EXTRA_SUBJECT);
                if (subject != null) sharedSubject = subject.toString().trim();
            }
        } else if (Intent.ACTION_SEND_MULTIPLE.equals(action)) {
            ArrayList<Uri> many = intent.getParcelableArrayListExtra(Intent.EXTRA_STREAM);
            if (many != null) for (Uri uri : many) if (uri != null) found.add(uri);
        } else {
            return;
        }
        intent.setAction(Intent.ACTION_MAIN);
        intent.removeExtra(Intent.EXTRA_STREAM);
        intent.removeExtra(Intent.EXTRA_TEXT);
        if (sharedText != null) {
            pendingText = sharedText;
            pendingSubject = sharedSubject;
            if (localPage == null) Toast.makeText(this, "Atölye açılınca Meczup sohbetine gelecek.", Toast.LENGTH_SHORT).show();
            return;
        }
        if (found.isEmpty()) {
            Toast.makeText(this, "Paylaşılan şey okunamadı.", Toast.LENGTH_LONG).show();
            return;
        }
        for (Uri uri : found) {
            if (pendingShares.size() >= SHARE_LIMIT) break;
            if ("content".equals(uri.getScheme()) || "file".equals(uri.getScheme())) pendingShares.add(uri);
        }
        if (localPage == null) Toast.makeText(this, "Atölye açılınca dosya Meczup sohbetine gelecek.", Toast.LENGTH_SHORT).show();
    }

    /** Paylaşılan dosyalar yerel sunucuya sohbet eki olarak gider; eseri sunucu bulur ya da Meczup sorar. */
    private void deliverShares() {
        deliverSharedText();
        if (pendingShares.isEmpty() || localPage == null || adminCode == null) return;
        ArrayList<Uri> uris = new ArrayList<>(pendingShares);
        pendingShares.clear();
        Uri base = localPage;
        String code = adminCode;
        new Thread(() -> {
            int sent = 0;
            int failed = 0;
            for (Uri uri : uris) {
                if (uploadShare(base, code, uri)) sent++;
                else failed++;
            }
            int ok = sent;
            int bad = failed;
            runOnUiThread(() -> {
                if (ok > 0) {
                    openChatAfterShare = true;
                    deliverChatOpen();
                }
                String text = bad == 0 ? (ok == 1 ? "Dosya Meczup sohbetine geldi." : ok + " dosya Meczup sohbetine geldi.")
                        : bad + " dosya alınamadı (128 MB'tan büyük ya da okunamıyor).";
                Toast.makeText(this, text, bad == 0 ? Toast.LENGTH_SHORT : Toast.LENGTH_LONG).show();
            });
        }, "atolye-share").start();
    }

    /** L21 (Ö39): paylaşılan metin/bağlantı yerel sunucuya; Meczup ne olduğunu söyleyip ne yapılacağını sorar. */
    private void deliverSharedText() {
        if (pendingText == null || localPage == null || adminCode == null) return;
        String text = pendingText;
        String subject = pendingSubject;
        pendingText = null;
        pendingSubject = "";
        Uri base = localPage;
        String code = adminCode;
        new Thread(() -> {
            boolean ok = postSharedText(base, code, text, subject);
            runOnUiThread(() -> {
                if (ok) {
                    openChatAfterShare = true;
                    deliverChatOpen();
                } else {
                    Toast.makeText(this, "Paylaşılan metin alınamadı.", Toast.LENGTH_LONG).show();
                }
            });
        }, "atolye-share-text").start();
    }

    private boolean postSharedText(Uri base, String code, String text, String subject) {
        HttpURLConnection connection = null;
        try {
            byte[] random = new byte[16];
            new SecureRandom().nextBytes(random);
            StringBuilder request = new StringBuilder();
            for (byte b : random) request.append(String.format(Locale.ROOT, "%02x", b));
            JSONObject body = new JSONObject();
            body.put("text", text);
            body.put("subject", subject);
            body.put("request_id", request.toString());
            byte[] data = body.toString().getBytes(StandardCharsets.UTF_8);
            connection = (HttpURLConnection) new URL(base + "api/paylasim-metin").openConnection();
            connection.setInstanceFollowRedirects(false);
            connection.setConnectTimeout(5000);
            connection.setReadTimeout(30000);
            connection.setDoOutput(true);
            connection.setRequestMethod("POST");
            connection.setFixedLengthStreamingMode(data.length);
            connection.setRequestProperty("Authorization", "Bearer " + code);
            connection.setRequestProperty("Content-Type", "application/json; charset=utf-8");
            try (OutputStream output = connection.getOutputStream()) {
                output.write(data);
            }
            return connection.getResponseCode() == 200;
        } catch (IOException | JSONException | SecurityException | IllegalArgumentException failure) {
            return false;
        } finally {
            if (connection != null) connection.disconnect();
        }
    }

    /** Sayfa hazırsa Meczup sohbetini açar; değilse sayfa yüklenince yeniden denenir. */
    private void deliverChatOpen() {
        if (!openChatAfterShare || localPage == null) return;
        panel.evaluateJavascript("(function(){if(!window.atolyeOpen||!window.atolyeHazir)return false;window.atolyeOpen('meczup','');return true;})()",
                value -> { if ("true".equals(value)) openChatAfterShare = false; });
    }

    private boolean uploadShare(Uri base, String code, Uri uri) {
        String name = "paylasilan-dosya";
        try (Cursor cursor = getContentResolver().query(uri, new String[]{OpenableColumns.DISPLAY_NAME}, null, null, null)) {
            if (cursor != null && cursor.moveToFirst() && !cursor.isNull(0)) name = cursor.getString(0);
        } catch (RuntimeException ignored) {
            // adı okunamazsa genel ad kalır
        }
        if (name == null && uri.getLastPathSegment() != null) name = uri.getLastPathSegment();
        name = (name == null ? "" : name).replaceAll("[/\\\\\\p{Cntrl}]", "_").trim();
        if (name.isEmpty() || ".".equals(name) || "..".equals(name)) name = "paylasilan-dosya";
        if (name.length() > 200) name = name.substring(name.length() - 200);
        File copy = null;
        HttpURLConnection connection = null;
        try {
            copy = File.createTempFile("paylasim", ".bin", getCacheDir());
            long size = 0;
            try (InputStream input = getContentResolver().openInputStream(uri);
                 OutputStream output = new FileOutputStream(copy)) {
                if (input == null) return false;
                byte[] buffer = new byte[65536];
                for (int count; (count = input.read(buffer)) != -1;) {
                    size += count;
                    if (size > SHARE_MAX_BYTES) return false;
                    output.write(buffer, 0, count);
                }
            }
            if (size == 0) return false;
            byte[] random = new byte[16];
            new SecureRandom().nextBytes(random);
            StringBuilder request = new StringBuilder();
            for (byte b : random) request.append(String.format(Locale.ROOT, "%02x", b));
            URL url = new URL(base + "api/eser-dosya?name=" + URLEncoder.encode(name, "UTF-8")
                    + "&chat_attach=1&share=1&request_id=" + request);
            connection = (HttpURLConnection) url.openConnection();
            connection.setInstanceFollowRedirects(false);
            connection.setConnectTimeout(5000);
            connection.setReadTimeout(60000);
            connection.setDoOutput(true);
            connection.setRequestMethod("POST");
            connection.setFixedLengthStreamingMode(size);
            connection.setRequestProperty("Authorization", "Bearer " + code);
            connection.setRequestProperty("Content-Type", "application/octet-stream");
            try (InputStream input = new FileInputStream(copy); OutputStream output = connection.getOutputStream()) {
                byte[] buffer = new byte[65536];
                for (int count; (count = input.read(buffer)) != -1;) output.write(buffer, 0, count);
            }
            return connection.getResponseCode() == 200;
        } catch (IOException | SecurityException | IllegalArgumentException failure) {
            return false;
        } finally {
            if (connection != null) connection.disconnect();
            if (copy != null && !copy.delete()) copy.deleteOnExit();
        }
    }

    /** M15: Bugün açılır, "Onay bekliyor" bölümü genişler, bildirimdeki satıra gidilir. */
    private void deliverOpenRequest() {
        if (pendingOpen == null || localPage == null) return;
        String key = pendingOpen;
        // 20: istek, sayfa "açtım" diyene kadar durur. Sayfa hazır olunca "hazir" der ve yeniden yollanır.
        panel.evaluateJavascript("(function(){if(!window.atolyeOpen||!window.atolyeHazir)return false;window.atolyeOpen('onay'," + JSONObject.quote(key) + ");return true;})()",
                value -> { if ("true".equals(value) && key.equals(pendingOpen)) pendingOpen = null; });
    }

    @Override
    protected void onStart() {
        super.onStart();
        bound = bindService(new Intent(this, WorkshopService.class), connection, BIND_AUTO_CREATE);
    }

    @Override
    protected void onStop() {
        observe(WorkshopService.UNOBSERVE);
        if (bound) unbindService(connection);
        bound = false;
        server = null;
        super.onStop();
    }

    /** C18: hizmet ayrı süreçte; uygulamanın önde olup olmadığı ona iletiyle söylenir (bağlanınca ve her değişimde). */
    private void tellFront() {
        observe(WorkshopService.PANEL, front ? 1 : 0);
    }

    private void observe(int action) {
        observe(action, 0);
    }

    private void observe(int action, int value) {
        if (server == null) return;
        Message message = Message.obtain(null, action, value, 0);
        message.replyTo = inbox;
        try {
            server.send(message);
        } catch (RemoteException ignored) {
            showWaiting("Atölye hizmetine ulaşılamadı.");
        }
    }

    private void startWorkshop() {
        Intent intent = new Intent(this, WorkshopService.class).setAction(WorkshopService.START);
        try {
            if (Build.VERSION.SDK_INT >= 26) startForegroundService(intent);
            else startService(intent);
            showWaiting("Atölye başlatılıyor…");
            start.setEnabled(false);
        } catch (IllegalStateException | SecurityException failure) {
            showWaiting("Atölye başlatılamadı. Uygulama açıkken tekrar dene.");
        }
    }

    private void importBackup(Uri uri) {
        if (uri == null) return;
        android.widget.EditText password = new android.widget.EditText(this);
        password.setInputType(android.text.InputType.TYPE_CLASS_TEXT | android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD);
        password.setHint("Yedek parolası (eski şifresiz ZIP için boş bırak)");
        new AlertDialog.Builder(this).setTitle("Özel yedeği geri yükle")
                .setMessage("Gece yedeği parolasını gir. Yalnız boş Atölye’ye aktarılır; mevcut eserler değiştirilmez. Atölye açıkken Ayarlar → Gece yedeği’nden de geri getirebilirsin.")
                .setView(password).setNegativeButton("Vazgeç", (dialog, which) -> password.setText(""))
                .setPositiveButton("Geri yükle", (dialog, which) -> {
                    String value = password.getText().toString();
                    password.setText("");
                    importBackupWithPassword(uri, value);
                }).show();
    }

    private void importBackupWithPassword(Uri uri, String password) {
        Intent intent = new Intent(this, WorkshopService.class).setAction(WorkshopService.IMPORT)
                .setData(uri).putExtra("archivePassword", password).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        try {
            if (Build.VERSION.SDK_INT >= 26) startForegroundService(intent);
            else startService(intent);
            showWaiting("Yedek aktarılıyor…");
            start.setEnabled(false);
            importButton.setEnabled(false);
        } catch (IllegalStateException | SecurityException failure) {
            showWaiting("Yedek açılamadı. Dosyayı yeniden seç.");
        }
    }

    private void exportBackup(Uri uri) {
        backupPickerOpen = false;
        if (uri == null) {
            if (localPage != null) renderDeviceControls();
            return;
        }
        Intent intent = new Intent(this, WorkshopService.class).setAction(WorkshopService.EXPORT)
                .setData(uri).addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION);
        try {
            startService(intent);
            showExportState("exporting");
        } catch (IllegalStateException | SecurityException failure) {
            showExportState("export_error");
        }
    }

    private String exportReason = "";

    private void showExportState(String exportState) {
        exporting = "exporting".equals(exportState);
        switch (exportState) {
            case "exporting": exportMessage = "Atölye yedeği hazırlanıyor…"; break;
            case "exported": exportMessage = "Atölye yedeği kaydedildi."; break;
            case "export_error": exportMessage = exportReason.isEmpty()
                    ? "Yedek kaydedilemedi. Boş alanı ve seçtiğin konumu kontrol edip tekrar dene."
                    : "Yedek kaydedilemedi: " + exportReason; break;
            default: exportMessage = "";
        }
        renderDeviceControls();
    }

    private boolean receive(Message message) {
        if (message.what == WorkshopService.UPDATE_RESULT) {
            JavaScriptReplyProxy reply = runningUpdate;
            runningUpdate = null;
            if (reply != null) replyUpdate(reply, message.getData().getBoolean("started", false),
                    message.getData().getString("reason", ""));
            return true;
        }
        if (message.what != WorkshopService.STATE) return false;
        Bundle values = message.getData();
        String state = values.getString("state", "");
        if ("running".equals(state)) {
            Uri url = Uri.parse(values.getString("url", ""));
            String code = values.getString("code", "");
            if (!"http".equals(url.getScheme()) || !"127.0.0.1".equals(url.getHost())
                    || url.getPort() < 1 || !code.matches("[A-Za-z0-9_-]{16}")) {
                showWaiting("Atölye bağlantısı doğrulanamadı.");
                return true;
            }
            if (!url.equals(localPage) || !code.equals(adminCode)) {
                localPage = url;
                adminCode = code;
                installDeviceListeners();
                panel.loadUrl(url + "#baglan=" + code);
            }
            status.setVisibility(View.GONE);
            start.setVisibility(View.GONE);
            requestBatteryExemptionOnce();
            deliverShares();
            exportReason = values.getString("exportError", "");
            showExportState(values.getString("export", ""));
            importButton.setVisibility(View.GONE);
            panel.setVisibility(View.VISIBLE);
        } else {
            switch (state) {
                case "error":
                    showWaiting("Atölye başlatılamadı. " + values.getString("startupError", ""));
                    break;
                case "starting": showWaiting("Atölye başlatılıyor…"); break;
                case "stopping": showWaiting("Atölye durduruluyor…"); break;
                case "importing": showWaiting("Yedek aktarılıyor…"); break;
                case "imported": showWaiting("Yedek aktarıldı. Atölye’yi başlatabilirsin."); break;
                case "import_error": {
                    String why = values.getString("importError", "");
                    showWaiting(why.isEmpty()
                            ? "Yedek aktarılamadı. Geçerli bir Atölye ZIP’i ve boş uygulama verisi gerekir."
                            : "Yedek aktarılamadı: " + why);
                    break;
                }
                default:
                    if (!autoStartAttempted && !userStopped && !stoppedByUser()
                            && (Build.VERSION.SDK_INT < 33
                            || checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED)) {
                        autoStartAttempted = true;
                        startWorkshop();
                    } else {
                        showWaiting("Atölye sunucusu duruyor.");
                    }
            }
            boolean busy = "starting".equals(state) || "importing".equals(state) || "stopping".equals(state);
            start.setEnabled(!busy);
            importButton.setEnabled(!busy);
        }
        return true;
    }

    /**
     * Sunucu durdurulunca işlem kapanıp ekran yeniden açılabilir; kullanıcının durdurma kararı
     * hatırlanmazsa Atölye kendiliğinden yeniden başlar ve temiz kurulumda yedek aktarımına sıra gelmez.
     */
    private boolean stoppedByUser() {
        return getSharedPreferences("atolye-cihaz", MODE_PRIVATE).getBoolean("kullanici_durdurdu", false);
    }

    private void rememberUserStop(boolean stopped) {
        getSharedPreferences("atolye-cihaz", MODE_PRIVATE).edit().putBoolean("kullanici_durdurdu", stopped).apply();
    }

    /** D7: her yeni sürümün ilk açılışında, muaf değilse bir kez pil iyileştirmesi muafiyeti ister. */
    private void requestBatteryExemptionOnce() {
        PowerManager power = (PowerManager) getSystemService(POWER_SERVICE);
        if (power == null || power.isIgnoringBatteryOptimizations(getPackageName())) return;
        long version = 0;
        try {
            PackageInfo info = getPackageManager().getPackageInfo(getPackageName(), 0);
            version = Build.VERSION.SDK_INT >= 28 ? info.getLongVersionCode() : info.versionCode;
        } catch (PackageManager.NameNotFoundException ignored) {
            // sürüm okunamazsa bir kez sorulur
        }
        SharedPreferences prefs = getSharedPreferences("atolye-cihaz", MODE_PRIVATE);
        if (prefs.getLong("pil_muafiyeti_soruldu", -1) == version) return;
        prefs.edit().putLong("pil_muafiyeti_soruldu", version).apply();
        try {
            startActivity(new Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS,
                    Uri.parse("package:" + getPackageName())));
        } catch (ActivityNotFoundException | SecurityException first) {
            try {
                startActivity(new Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS));
            } catch (ActivityNotFoundException | SecurityException ignored) {
                // cihaz bu ekranı vermiyor; sihirbaz durumu gösterir
            }
        }
    }

    private boolean isLocal(Uri destination) {
        return localPage != null && "http".equals(destination.getScheme())
                && "127.0.0.1".equals(destination.getHost())
                && localPage.getPort() == destination.getPort()
                && destination.getUserInfo() == null;
    }

    private void showWaiting(String text) {
        if (localPage != null) panel.loadUrl("about:blank");
        localPage = null;
        adminCode = null;
        panel.setVisibility(View.GONE);
        status.setText(text);
        status.setVisibility(View.VISIBLE);
        start.setVisibility(View.VISIBLE);
        exporting = false;
        stopRequested = false;
        exportMessage = "";
        importButton.setVisibility(View.VISIBLE);
        importButton.setEnabled(true);
        start.setEnabled(true);
    }

    private void renderDeviceControls() {
        if (localPage == null) return;
        String arguments = (exporting || backupPickerOpen || stopRequested) + "," + JSONObject.quote(exportMessage);
        panel.evaluateJavascript("window.atolyeDeviceState && window.atolyeDeviceState(" + arguments + ")", null);
    }

    private void requestDeviceAction(String action) {
        if ("hazir".equals(action)) {  // sayfa Atölye'ye bağlandı: açılırken bekleyen istekler şimdi yollanır
            deliverOpenRequest();
            deliverChatOpen();
            return;
        }
        if (localPage == null || exporting || backupPickerOpen || stopRequested || action == null) return;
        if ("backup".equals(action)) {
            try {
                backupPickerOpen = true;
                exportMessage = "";
                renderDeviceControls();
                String date = new SimpleDateFormat("yyyy-MM-dd", Locale.ROOT).format(new Date());
                backupSavePicker.launch("Meczup_Atolye_" + date + ".meczup");
            } catch (ActivityNotFoundException | IllegalStateException failure) {
                backupPickerOpen = false;
                exportMessage = "Dosya kaydetme ekranı açılamadı.";
                renderDeviceControls();
            }
        } else if ("stop".equals(action)) {
            new AlertDialog.Builder(this)
                    .setTitle("Sunucu durdurulsun mu?")
                    .setMessage("Bağlı telefonların bağlantısı kesilir.")
                    .setNegativeButton("Vazgeç", null)
                    .setPositiveButton("Sunucuyu durdur", (dialog, choice) -> {
                        if (localPage == null || exporting || backupPickerOpen || stopRequested) return;
                        stopRequested = true;
                        userStopped = true;
                        rememberUserStop(true);
                        renderDeviceControls();
                        try {
                            startService(new Intent(this, WorkshopService.class).setAction(WorkshopService.STOP));
                        } catch (IllegalStateException | SecurityException failure) {
                            stopRequested = false;
                            userStopped = false;
                            rememberUserStop(false);
                            exportMessage = "Durdurma isteği gönderilemedi.";
                            renderDeviceControls();
                        }
                    }).show();
        }
    }

    private void installDeviceListeners() {
        if (!WebViewFeature.isFeatureSupported(WebViewFeature.WEB_MESSAGE_LISTENER)) return;
        String origin = "http://127.0.0.1:" + localPage.getPort();
        WebViewCompat.removeWebMessageListener(panel, "AtolyeFiles");
        WebViewCompat.addWebMessageListener(panel, "AtolyeFiles", Collections.singleton(origin),
                (view, message, source, isMainFrame, reply) -> {
                    if (isMainFrame && isLocal(source)) requestSave(message.getData());
                });
        // S19: köprü yalnız cihazda bir ses tanıma ekranı varsa kurulur; yoksa sohbette düğme hiç görünmez.
        WebViewCompat.removeWebMessageListener(panel, "AtolyeVoice");
        WebViewCompat.removeWebMessageListener(panel, "AtolyeMic");
        if (!getPackageManager().queryIntentActivities(voiceIntent(), 0).isEmpty()) {
            WebViewCompat.addWebMessageListener(panel, "AtolyeVoice", Collections.singleton(origin),
                    (view, message, source, isMainFrame, reply) -> {
                        if (isMainFrame && isLocal(source) && "listen".equals(message.getData())) requestVoice(reply);
                    });
        } else {
            // D10: yedek yol — sayfa sesi kendisi kaydeder, Gemini ücretsiz katmanıyla yazıya çevrilir.
            WebViewCompat.addWebMessageListener(panel, "AtolyeMic", Collections.singleton(origin),
                    (view, message, source, isMainFrame, reply) -> {
                        if (isMainFrame && isLocal(source) && "permit".equals(message.getData())) requestMic(reply);
                    });
        }
        WebViewCompat.removeWebMessageListener(panel, "AtolyeUpdate");
        WebViewCompat.addWebMessageListener(panel, "AtolyeUpdate", Collections.singleton(origin),
                (view, message, source, isMainFrame, reply) -> {
                    if (isMainFrame && isLocal(source)) requestUpdate(reply, message.getData());
                });
        WebViewCompat.removeWebMessageListener(panel, "AtolyeDevice");
        WebViewCompat.addWebMessageListener(panel, "AtolyeDevice", Collections.singleton(origin),
                (view, message, source, isMainFrame, reply) -> {
                    if (isMainFrame && isLocal(source)) requestDeviceAction(message.getData());
                });
    }

    private static Intent voiceIntent() {
        return new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
                .putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                .putExtra(RecognizerIntent.EXTRA_LANGUAGE, "tr-TR")
                .putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1)
                .putExtra(RecognizerIntent.EXTRA_PROMPT, "Meczup’a söyle");
    }

    private void requestMic(JavaScriptReplyProxy reply) {
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) {
            replyMic(reply, true);
            return;
        }
        if (micReply != null) return;
        micReply = reply;
        try {
            micPermission.launch(Manifest.permission.RECORD_AUDIO);
        } catch (IllegalStateException failure) {
            micReply = null;
            replyMic(reply, false);
        }
    }

    private void requestUpdate(JavaScriptReplyProxy reply, String version) {
        if (version == null || !UPDATE_VERSION.matcher(version).matches()) {
            replyUpdate(reply, false, "Geçersiz sürüm.");
            return;
        }
        try {
            getPackageManager().getPackageInfo(TERMUX, 0);
        } catch (PackageManager.NameNotFoundException missing) {
            replyUpdate(reply, false, "Bu tablette Termux bulunamadı; güncelleme Termux’la yapılır.");
            return;
        }
        if (checkSelfPermission(TERMUX_RUN) == PackageManager.PERMISSION_GRANTED) {
            runTermuxUpdate(reply, version);
            return;
        }
        if (updateReply != null) return;
        updateReply = reply;
        updateVersion = version;
        try {
            termuxPermission.launch(TERMUX_RUN);
        } catch (IllegalStateException failure) {
            updateReply = null;
            updateVersion = null;
            replyUpdate(reply, false, "Termux izni istenemedi.");
        }
    }

    private void runTermuxUpdate(JavaScriptReplyProxy reply, String version) {
        // Sürüm yukarıda sıkı biçimde denetlendi (hizmet yeniden denetler); kabuğa başka hiçbir değer girmez.
        // L13: Termux'u hizmet başlatır; imza parolasını kasadan o okur (TermuxUpdate.intent). Cevap receive()'de.
        if (server == null) {
            replyUpdate(reply, false, "Atölye hizmetine ulaşılamadı.");
            return;
        }
        if (runningUpdate != null) return;
        Bundle values = new Bundle();
        values.putString("version", version);
        Message message = Message.obtain(null, WorkshopService.RUN_UPDATE);
        message.setData(values);
        message.replyTo = inbox;
        runningUpdate = reply;
        try {
            server.send(message);
        } catch (RemoteException failure) {
            runningUpdate = null;
            replyUpdate(reply, false, "Atölye hizmetine ulaşılamadı.");
        }
    }

    private static void replyUpdate(JavaScriptReplyProxy reply, boolean started, String reason) {
        try {
            reply.postMessage(started ? "{\"started\":true}"
                    : "{\"started\":false,\"reason\":\"" + reason.replace("\"", "'") + "\"}");
        } catch (IllegalStateException ignored) {
            // sayfa kapandı
        }
    }

    private static void replyMic(JavaScriptReplyProxy reply, boolean granted) {
        try {
            reply.postMessage(granted ? "{\"granted\":true}" : "{\"granted\":false}");
        } catch (IllegalStateException ignored) {
            // sayfa kapandı
        }
    }

    private void requestVoice(JavaScriptReplyProxy reply) {
        if (voiceReply != null) return;
        voiceReply = reply;
        try {
            voicePicker.launch(voiceIntent());
        } catch (ActivityNotFoundException | IllegalStateException failure) {
            voiceReply = null;
            try {
                reply.postMessage("{\"error\":\"Bu cihazda ses tanıma bulunamadı; klavyenin mikrofonunu kullanabilirsin.\"}");
            } catch (IllegalStateException ignored) {
                // sayfa kapandı
            }
        }
    }

    private void requestSave(String data) {
        if (data == null || localPage == null) return;
        try {
            JSONObject payload = new JSONObject(data);
            String id = payload.optString("asset");
            String text = payload.optString("text");
            String refusal = SaveGate.refusal(pendingSave != null, text.length(), id);
            if (!refusal.isEmpty()) {
                Toast.makeText(this, refusal, Toast.LENGTH_LONG).show();
                return;
            }
            String name = payload.optString("name", "atolye-dosyasi").replaceAll("[/\\\\\\p{Cntrl}]", "_").trim();
            if (name.isEmpty() || ".".equals(name) || "..".equals(name)) name = "atolye-dosyasi";
            pendingSave = new SaveRequest(localPage, adminCode, id, text);
            Intent intent = new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
                    .setType(SaveGate.type(id, name))
                    .putExtra(Intent.EXTRA_TITLE, name);
            savePicker.launch(intent);
        } catch (JSONException | ActivityNotFoundException ignored) {
            pendingSave = null;
            Toast.makeText(this, "Kaydetme ekranı açılamadı.", Toast.LENGTH_LONG).show();
        }
    }

    private void saveDocument(SaveRequest request, Uri destination) {
        HttpURLConnection connection = null;
        try {
            if (!request.asset.isEmpty()) {
                URL url = new URL(request.base + "api/eser-indir?id=" + request.asset);
                connection = (HttpURLConnection) url.openConnection();
                connection.setInstanceFollowRedirects(false);
                connection.setConnectTimeout(5000);
                connection.setReadTimeout(30000);
                connection.setRequestProperty("Authorization", "Bearer " + request.code);
                if (connection.getResponseCode() != 200) throw new IOException("Dosya açılamadı.");
            }
            try (InputStream input = connection == null ? null : connection.getInputStream();
                 OutputStream output = getContentResolver().openOutputStream(destination, "wt")) {
                if (output == null) throw new IOException("Dosya yazılamadı.");
                if (input == null) output.write(request.text.getBytes(StandardCharsets.UTF_8));
                else {
                    byte[] buffer = new byte[65536];
                    for (int count; (count = input.read(buffer)) != -1;) output.write(buffer, 0, count);
                }
            }
            runOnUiThread(() -> Toast.makeText(this, "Dosya kaydedildi.", Toast.LENGTH_SHORT).show());
        } catch (IOException | SecurityException failure) {
            runOnUiThread(() -> Toast.makeText(this, "Dosya kaydedilemedi.", Toast.LENGTH_LONG).show());
        } finally {
            if (connection != null) connection.disconnect();
        }
    }

    private static final class SaveRequest {
        final Uri base;
        final String code, asset, text;

        SaveRequest(Uri base, String code, String asset, String text) {
            this.base = base;
            this.code = code;
            this.asset = asset;
            this.text = text;
        }
    }

    @Override
    protected void onDestroy() {
        if (pendingFiles != null) pendingFiles.onReceiveValue(null);
        panel.destroy();
        super.onDestroy();
    }
}
