package sanat.meczup.tablet;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.os.Build;

/**
 * K17: Automatically resumes the local Atolye service after device reboot or app update
 * whenever the owner left Atolye running (i.e., did not explicitly press Stop).
 */
public final class BootReceiver extends BroadcastReceiver {
    private static final String CHANNEL = "workshop";
    private static final String RESTART = "restartAfterInterruption";

    @Override
    public void onReceive(Context context, Intent intent) {
        if (intent == null) return;
        String action = intent.getAction();
        if (!Intent.ACTION_BOOT_COMPLETED.equals(action)
                && !Intent.ACTION_MY_PACKAGE_REPLACED.equals(action)) {
            return;
        }
        boolean shouldRestart = context.getSharedPreferences(CHANNEL, Context.MODE_PRIVATE)
                .getBoolean(RESTART, false);
        if (!shouldRestart) return;
        Intent service = new Intent(context, WorkshopService.class).setAction(WorkshopService.START);
        try {
            if (Build.VERSION.SDK_INT >= 26) {
                context.startForegroundService(service);
            } else {
                context.startService(service);
            }
        } catch (IllegalStateException | SecurityException ignored) {
            // Android 12+ may defer boot-time foreground start until app opens;
            // TabletActivity auto-starts immediately on launch.
        }
    }
}
