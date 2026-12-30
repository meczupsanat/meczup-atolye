package sanat.meczup.tablet;

/** 20 (ADR-055): sayfanın kaydetme isteği. Reddedilen istek sessiz kalmaz, nedeni sahibe söylenir. */
final class SaveGate {
    static final int MAX = 1000000;  // köprüden tek iletide geçen metin (calisma.js downloadBlob aynı sınırı söyler)

    private SaveGate() {}

    /** Neden kaydedilemeyeceği; kaydedilebilirse boş. ``asset``: eserdeki dosyanın kimliği (metin kaydında boş). */
    static String refusal(boolean busy, int size, String asset) {
        if (busy) return "Önce açık olan kaydetme ekranını bitir.";
        if (size > MAX) return "Metin tek seferde kaydedilemeyecek kadar uzun.";
        if (!asset.isEmpty() && !asset.matches("[a-f0-9]{32}")) return "Dosya bulunamadı.";
        return "";
    }

    /** Dosya türü adıyla uyuşmazsa Android adın sonuna ikinci bir uzantı ekler. */
    static String type(String asset, String name) {
        if (!asset.isEmpty()) return "application/octet-stream";
        if (name.endsWith(".csv")) return "text/csv";
        return name.endsWith(".json") ? "application/json" : "text/plain";
    }
}
