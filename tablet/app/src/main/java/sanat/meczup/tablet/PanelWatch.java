package sanat.meczup.tablet;

/**
 * C18: sahip şu an Atölye'ye bakıyor mu? Ekran (TabletActivity) ile hizmet (WorkshopService) ayrı süreçtedir; ortak bir
 * alan paylaşamazlar. Ekran önde olduğunu iletiyle söyler, hizmet burada tutar. Ekranın süreci söyleyemeden ölürse
 * ({@link Panel#alive}) "bakıyor" sayılmaz, bildirim susmaz.
 */
final class PanelWatch {
    interface Panel {
        boolean alive();
    }

    private Panel looking;

    /** Ekran öne geldi ya da arkaya gitti. Döner: durum değişti mi. */
    synchronized boolean tell(boolean front, Panel panel) {
        boolean before = looking != null;
        looking = front ? panel : null;
        return before != front;
    }

    /** Bildirim turu: uygulama önde, süreci yaşıyor ve ekran açık mı. */
    synchronized boolean visible(boolean screenOn) {
        if (looking != null && !looking.alive()) looking = null;
        return looking != null && screenOn;
    }
}
