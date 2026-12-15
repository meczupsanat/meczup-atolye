#!/usr/bin/env python3
"""M3 — Ekran envanteri: sahibe görünen her denetimi (düğme, form, pencere, tarayıcı onayı) çıkarır.

Kaynak: tablet/sunucu/web altındaki JS ve index.html. Çıktı: dosya, satır, tür, etiket.
Kullanım: python3 scripts/ekran_envanteri.py [--json | --md | --butce]
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "tablet" / "sunucu" / "web"
SKIP = {"three.core.js", "three.module.js", "telefon-qr.js"}

# Yardımcı adı → tür. İlk argüman etikettir.
HELPERS = {
    "studioButton": "düğme",
    "button": "düğme",
    "studioForm": "form",
    "adjustableWindow": "pencere",
}
BROWSER_DIALOGS = ("confirm", "prompt", "alert")


def _first_arg(text: str, start: int) -> str:
    """`start` açılan parantezden hemen sonra; ilk argümanın ham metni."""
    depth = 0
    i = start
    out = []
    quote = ""
    while i < len(text):
        ch = text[i]
        if quote:
            out.append(ch)
            if ch == "\\" and i + 1 < len(text):
                out.append(text[i + 1])
                i += 2
                continue
            if ch == quote:
                quote = ""
            i += 1
            continue
        if ch in "'\"`":
            quote = ch
            out.append(ch)
        elif ch in "([{":
            depth += 1
            out.append(ch)
        elif ch in ")]}":
            if depth == 0:
                break
            depth -= 1
            out.append(ch)
        elif ch == "," and depth == 0:
            break
        else:
            out.append(ch)
        i += 1
    return re.sub(r"\s+", " ", "".join(out)).strip()


def _strings(raw: str):
    out = []
    for a, b, c in re.findall(r"'((?:[^'\\]|\\.)*)'|\"((?:[^\"\\]|\\.)*)\"|`((?:[^`\\]|\\.)*)`", raw):
        piece = re.sub(r"\$\{[^}]*\}", "…", a or b or c)
        out.append(piece.replace("\\'", "'").replace('\\"', '"'))
    return out


def label_text(raw: str) -> str:
    """Ham ifadeden okunur etiket. Koşullu ifadede seçenekler " / " ile; değişken parça «…»."""
    pieces = _strings(raw)
    if not pieces:
        return "«" + raw[:60] + "»"
    bare = re.sub(r"'(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\"|`(?:[^`\\]|\\.)*`", "", raw)
    if "?" in bare:
        # a ? 'X' : 'Y' — iç anahtar gibi görünen (boşluksuz, küçük harf/alt çizgi) parçalar atılır
        options = [p for p in pieces if p.strip() and not re.fullmatch(r"[a-z_]+", p.strip())]
        return " / ".join(dict.fromkeys(o.strip() for o in options)) or "«…»"
    label = "".join(pieces).strip()
    if re.search(r"[\w)\]]\s*\+|\+\s*[\w(]", bare):
        label += " «…»"
    return label or "«boş»"


def scan_js(path: Path):
    text = path.read_text(encoding="utf-8")
    line_starts = [0]
    for m in re.finditer("\n", text):
        line_starts.append(m.end())

    def line_of(pos: int) -> int:
        lo, hi = 0, len(line_starts)
        while lo + 1 < hi:
            mid = (lo + hi) // 2
            if line_starts[mid] <= pos:
                lo = mid
            else:
                hi = mid
        return lo + 1

    names = "|".join(HELPERS)
    for m in re.finditer(r"(?<![\w.$])(" + names + r")\(", text):
        if text[max(0, m.start() - 9):m.start()].endswith("function "):
            continue
        raw = _first_arg(text, m.end())
        if m.group(1) == "adjustableWindow":
            label = raw
        else:
            label = label_text(raw)
        yield {"dosya": "web/" + path.name, "satır": line_of(m.start()), "tür": HELPERS[m.group(1)], "etiket": label}
    for m in re.finditer(r"(?<![\w$])(?:window\.)?(" + "|".join(BROWSER_DIALOGS) + r")\(", text):
        before = text[max(0, m.start() - 12):m.start()]
        if re.search(r"(function |\.\s*|async )$", before) and "window." not in text[m.start():m.start() + 7]:
            continue
        yield {"dosya": "web/" + path.name, "satır": line_of(m.start()), "tür": "tarayıcı penceresi",
               "etiket": m.group(1)}


def scan_html(path: Path):
    text = path.read_text(encoding="utf-8")
    for m in re.finditer(r"<button\b([^>]*)>(.*?)</button>", text, re.S):
        attrs, inner = m.group(1), m.group(2)
        label = re.sub(r"<[^>]+>", "", inner)
        label = re.sub(r"\s+", " ", label).strip()
        aria = re.search(r'aria-label="([^"]*)"', attrs)
        ident = re.search(r'\bid="([^"]*)"', attrs)
        if not label and aria:
            label = aria.group(1)
        if ident:
            label = f"{label} #{ident.group(1)}"
        yield {"dosya": "web/" + path.name, "satır": text.count("\n", 0, m.start()) + 1, "tür": "düğme",
               "etiket": label or "«boş»"}
    for m in re.finditer(r"<(dialog|form)\b([^>]*)>", text):
        ident = re.search(r'\bid="([^"]*)"', m.group(2))
        yield {"dosya": "web/" + path.name, "satır": text.count("\n", 0, m.start()) + 1,
               "tür": "pencere" if m.group(1) == "dialog" else "form",
               "etiket": "#" + (ident.group(1) if ident else "?")}


def inventory():
    items = []
    for path in sorted(WEB.glob("*.js")):
        if path.name in SKIP:
            continue
        items.extend(scan_js(path))
    items.extend(scan_html(WEB / "index.html"))
    return items


def budget(items=None):
    """Yol haritası 22: ekran bütçesi. Sahibin açtığı pencere (studioSection çağrısı, ayarlanabilir pencere,
    <dialog>) ve form sayısı; her sürümde `butce` listesine yazılır, önceki sürümü gerekçesiz aşamaz."""
    items = items if items is not None else inventory()
    sections = 0
    for path in sorted(WEB.glob("*.js")):
        if path.name in SKIP:
            continue
        text = path.read_text(encoding="utf-8")
        sections += len(re.findall(r"(?<![\w.$])studioSection\(", text)) - len(re.findall(r"function studioSection\(", text))
    return {"pencere": sections + sum(1 for i in items if i["tür"] == "pencere"),
            "form": sum(1 for i in items if i["tür"] == "form")}


KARARLAR = ROOT / "docs" / "m3_ekran_kararlari.json"
RAPOR = ROOT / "docs" / "M3_EKRAN_ENVANTERI.md"


def load_rules():
    return json.loads(KARARLAR.read_text(encoding="utf-8"))


def classify(items, rules=None):
    """Her öğeye ilk eşleşen kuralın kararını ekler; eşleşmeyenin kararı None."""
    rules = rules or load_rules()
    compiled = [(r, re.compile(r["etiket"])) for r in rules["kurallar"]]
    out = []
    for item in items:
        name = item["dosya"].removeprefix("web/")
        hit = None
        for rule, pattern in compiled:
            if rule["dosya"] not in ("*", name):
                continue
            if rule.get("tür") and rule["tür"] != item["tür"]:
                continue
            if pattern.search(item["etiket"]):
                hit = rule
                break
        out.append({**item, "karar": hit["karar"] if hit else None,
                    "madde": (hit or {}).get("madde", ""), "gerekce": (hit or {}).get("gerekce", "")})
    return out


def removed_still_present(items, rules=None):
    rules = rules or load_rules()
    present = {(i["dosya"].removeprefix("web/"), i["etiket"]) for i in items}
    return [r for r in rules["kaldirilanlar"] if (r["dosya"], r["etiket"]) in present]


def _cell(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


def report(rows, rules):
    from collections import Counter
    by_karar = Counter(r["karar"] for r in rows)
    by_madde = Counter(r["madde"] for r in rows if r["madde"])
    lines = ["# M3 · Ekran envanteri", "",
             "Bu dosya `python3 scripts/ekran_envanteri.py --md` ile üretilir; elle düzenleme. Kararlar "
             "`docs/m3_ekran_kararlari.json` içinde; `tablet/test/test_m3_ekran_envanteri.py` her öğenin "
             "sınıflandığını ve kaldırılanların geri gelmediğini denetler.", "",
             f"Toplam **{len(rows)}** öğe (düğme, form, pencere, tarayıcı onay penceresi); M3'ten bu yana **{len(rules['kaldirilanlar'])}** öğe kalktı.", "",
             "Sahibin karşısına çıkan öğe sayısı yalnız azalabilir (M3b, sahip 21:35): "
             + " → ".join(f"{t['adım']} **{t['sayı']}**" for t in rules.get("tavan", [])) + ".", "",
             "Ekran bütçesi, sürüm başına (yol haritası 22; önceki sürümü gerekçesiz aşamaz): "
             + " → ".join(f"{b['sürüm']} **{b['pencere']}** pencere, **{b['form']}** form"
                          for b in rules.get("butce", [])) + ".", "",
             "| Karar | Sayı | Anlamı |", "|---|---|---|"]
    for key, meaning in rules["kararlar"].items():
        lines.append(f"| {key} | {by_karar.get(key, 0)} | {_cell(meaning)} |")
    lines += ["", "| Sonraki madde | Sayı |", "|---|---|"]
    for key, count in sorted(by_madde.items()):
        lines.append(f"| {key} | {count} |")
    lines += ["", "## Kalkanlar", "", "| Dosya | Öğe | Neden |", "|---|---|---|"]
    for r in rules["kaldirilanlar"]:
        lines.append(f"| {r['dosya']} | {_cell(r['etiket'])} | {_cell(r['gerekce'])} |")
    lines += ["", "## Gerekçeler", ""]
    seen = {}
    for r in rules["kurallar"]:
        key = (r["karar"], r.get("madde", ""), r["gerekce"])
        seen.setdefault(key, len(seen) + 1)
    for (karar, madde, gerekce), n in seen.items():
        lines.append(f"- **G{n}** · {karar}{(' · ' + madde) if madde else ''}: {gerekce}")
    lines += ["", "## Öğeler", "", "| Yer | Tür | Etiket | Karar | Gerekçe |", "|---|---|---|---|---|"]
    for row in rows:
        n = seen.get((row["karar"], row["madde"], row["gerekce"]), "?")
        tag = row["karar"] + ((" · " + row["madde"]) if row["madde"] else "")
        lines.append(f"| {row['dosya']}:{row['satır']} | {row['tür']} | {_cell(row['etiket'])} | {tag} | G{n} |")
    return "\n".join(lines) + "\n"


def main(argv):
    items = inventory()
    if "--md" in argv:
        rules = load_rules()
        rows = classify(items, rules)
        missing = [r for r in rows if not r["karar"]]
        if missing:
            for r in missing:
                print(f"SINIFLANMADI {r['dosya']}:{r['satır']}\t{r['etiket']}", file=sys.stderr)
            return 1
        RAPOR.write_text(report(rows, rules), encoding="utf-8")
        print(f"{RAPOR.relative_to(ROOT)} yazıldı ({len(rows)} öğe)")
        return 0
    if "--butce" in argv:
        counts = budget(items)
        print(f"{counts['pencere']} pencere, {counts['form']} form")
        return 0
    if "--json" in argv:
        json.dump(items, sys.stdout, ensure_ascii=False, indent=1)
        print()
        return 0
    for item in items:
        print(f"{item['dosya']}:{item['satır']}\t{item['tür']}\t{item['etiket']}")
    print(f"# toplam {len(items)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
