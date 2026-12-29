package sanat.meczup.tablet;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.os.Build;
import android.os.PowerManager;

/**
 * 20b (ADR-054): saati gelen iş (08:00 özeti, gece yedeği, onaylı paylaşım) için uyuyan cihazı uyandırır. Saati Python hesaplar,
 * hizmet kurar; Android o an bu alıcıyı çağırır. Süreç kapatılmış olsa da saat kurulu kalır ve hizmeti yeniden başlatır.
 * Cihaz yalnız iş sürerken uyanık tutulur. Alıcı hizmetle aynı süreçtedir (manifest), uyanıklığı hizmet bırakır.
 */
public final class WakeReceiver extends BroadcastReceiver {
    private static final long HOLD_MS = 15 * 60 * 1000;  // iş takılırsa Android kendisi bırakır
    private static PowerManager.WakeLock awake;
    private static long planned;

    @Override
    public void onReceive(Context context, Intent intent) {
        synchronized (WakeReceiver.class) {
            planned = 0;
        }
        // Sahip "Durdur" dediyse kurulu kalmış saat Atölye'yi açmaz.
        if (!context.getSharedPreferences("workshop", Context.MODE_PRIVATE).getBoolean("restartAfterInterruption", false)) return;
        hold(context);
        Intent service = new Intent(context, WorkshopService.class).setAction(WorkshopService.WAKE);
        try {
            if (Build.VERSION.SDK_INT >= 26) context.startForegroundService(service);
            else context.startService(service);
        } catch (IllegalStateException | SecurityException refused) {
            release();  // Android arka planda başlatmadı; açılınca hizmet saati yeniden kurar
        }
    }

    /** Sıradaki saat (epoch, ms); 0: kurulu saati kaldır. Aynı saat yeniden kurulmaz. */
    static synchronized void plan(Context context, long at) {
        if (at == planned) return;
        planned = at;
        AlarmManager alarms = (AlarmManager) context.getSystemService(Context.ALARM_SERVICE);
        if (alarms == null) return;
        PendingIntent wake = PendingIntent.getBroadcast(context, 3, new Intent(context, WakeReceiver.class),
                PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
        if (at <= 0) {
            alarms.cancel(wake);
            return;
        }
        try {
            if (Build.VERSION.SDK_INT < 31 || alarms.canScheduleExactAlarms()) {
                alarms.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, wake);
                return;
            }
        } catch (SecurityException denied) {
            // kesin saat verilmedi: aşağıdaki yaklaşık saat
        }
        alarms.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, wake);
    }

    private static synchronized void hold(Context context) {
        PowerManager power = (PowerManager) context.getSystemService(Context.POWER_SERVICE);
        if (power == null) return;
        if (awake == null) {
            awake = power.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "MeczupAtolye:saatli-is");
            awake.setReferenceCounted(false);
        }
        awake.acquire(HOLD_MS);
    }

    static synchronized void release() {
        if (awake != null && awake.isHeld()) awake.release();
    }
}
