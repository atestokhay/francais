"""Tematik kategoriler (c["th"]).

python3 tools/themes.py chunk   → kurala uymayan kartları sources/themes/chunks/tNN.txt dosyalarına böler (id|fr|tr)
apply(cards)                    → kurallar + sources/themes/out/tNN.txt (fr|kod[+kod]) ile c["th"] doldurur
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "sources" / "themes"

THEMES = {
    "ev": ("Maison & objets", "Ev & Eşya"),
    "yi": ("Alimentation", "Yiyecek & İçecek"),
    "vu": ("Corps & santé", "Vücut & Sağlık"),
    "gi": ("Vêtements & apparence", "Giyim & Görünüş"),
    "ai": ("Famille & relations", "Aile & İlişkiler"),
    "du": ("Émotions & caractère", "Duygular & Karakter"),
    "do": ("Nature, météo & géographie", "Doğa, Hava & Coğrafya"),
    "hy": ("Animaux & plantes", "Hayvanlar & Bitkiler"),
    "ze": ("Temps & calendrier", "Zaman & Takvim"),
    "sh": ("Ville & lieux", "Şehir & Mekânlar"),
    "ul": ("Transports & voyages", "Ulaşım & Seyahat"),
    "is": ("Travail & métiers", "İş & Meslekler"),
    "ek": ("Économie & commerce", "Ekonomi & Ticaret"),
    "eg": ("Éducation & langue", "Eğitim & Dil"),
    "bi": ("Sciences & techniques", "Bilim & Teknoloji"),
    "mz": ("Matériaux & outils", "Malzeme & Aletler"),
    "sa": ("Arts, culture & médias", "Sanat, Kültür & Medya"),
    "sp": ("Sports & loisirs", "Spor & Eğlence"),
    "to": ("Société & politique", "Toplum & Siyaset"),
    "ta": ("Histoire, religion & guerre", "Tarih, Din & Savaş"),
    "hu": ("Droit, crime & sécurité", "Hukuk, Suç & Güvenlik"),
    "dn": ("Pays & peuples", "Ülkeler & Halklar"),
    "ds": ("Pensée & communication", "Düşünce & İletişim"),
    "ey": ("Actions & mouvements", "Eylem & Hareket"),
    "ni": ("Qualités, quantités & mesures", "Nitelik, Miktar & Ölçü"),
    "dl": ("Mots grammaticaux", "Dilbilgisi sözcükleri"),
    "ka": ("Expressions & interjections", "Kalıplar & Ünlemler"),
}

SUB = {"Santé": "vu", "Art & Médias": "sa", "Droit & Sécurité": "hu", "Éducation & Science": "eg",
       "Commerce & Services": "ek", "Gastronomie": "yi"}


def rule(c):
    t, tags = c["type"], c.get("tags") or []
    if t in ("connecteur", "pronom", "article"): return ["dl"]
    if t == "nombre": return ["ni"]
    if t == "expression": return ["ka"]
    for tg in tags:
        p = tg.split(" · ")
        if p[0] == "Cuisine": return ["yi"]
        if p[0] == "Professions": return ["is"] + ([SUB[p[1]]] if len(p) > 1 and p[1] in SUB else [])
        if p[0] in ("Émotions", "Caractère"): return ["du"]
        if p[0] == "Relations": return ["ai"]
    return None


EXS = {}
def load_out():
    res = {}
    for ch in sorted((DIR / "chunks").glob("[tu]*.txt")):
        out = DIR / "out" / ch.name
        if not out.exists(): continue
        a = [l.split("|") for l in ch.read_text(encoding="utf-8").splitlines() if l.strip()]
        b = [l.split("|") for l in out.read_text(encoding="utf-8").splitlines() if l.strip()]
        if len(a) != len(b):
            print(f"TEMA HATA {ch.name}: {len(a)} satır vs {len(b)}"); continue
        for i, (x, y) in enumerate(zip(a, b)):
            w = y[0].strip()
            if w and w.lower() not in x[1].lower():
                print(f"TEMA HATA {ch.name}:{i+1} '{w}' ≠ '{x[1]}'"); break
            codes = [k for k in re.split(r"[+ ,]", y[1].strip()) if k]
            bad = [k for k in codes if k not in THEMES]
            if bad or not codes:
                print(f"TEMA HATA {ch.name}:{i+1} kod {y[1]!r}"); continue
            res[x[0]] = codes
            if len(y) >= 4 and y[2].strip():
                EXS[x[0]] = {"fr": y[2].strip(), "tr": y[3].strip()}
    extra = DIR / "extra_ex.txt"
    if extra.exists():
        for l in extra.read_text(encoding="utf-8").splitlines():
            p = l.split("|")
            if len(p) == 3: EXS.setdefault(p[0].strip(), {"fr": p[1].strip(), "tr": p[2].strip()})
    return res


def apply(cards):
    out, miss = load_out(), 0
    for c in cards:
        th = out.get(c["id"]) or rule(c)
        if th: c["th"] = th
        else: miss += 1
        if not c["ex"] and c["id"] in EXS: c["ex"] = [EXS[c["id"]]]
    return miss


if __name__ == "__main__" and sys.argv[1:] == ["chunk2"]:
    cards = json.loads((ROOT / "data" / "seed.json").read_text(encoding="utf-8"))["cards"]
    done = load_out()
    todo = [c for c in cards if rule(c) is None and c["id"] not in done]
    for f in (DIR / "chunks").glob("t*.txt"):
        if not (DIR / "out" / f.name).exists(): f.unlink()
    N = 300
    for i in range(0, len(todo), N):
        lines = [f'{c["id"]}|{c["fr"]}|{c["tr"][:45]}|{"" if c["ex"] else "E"}' for c in todo[i:i + N]]
        (DIR / "chunks" / f"u{i // N + 1:02d}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(len(todo), "kart,", sum(1 for c in todo if not c["ex"]), "örneksiz,", (len(todo) + N - 1) // N, "parça")
    noex_done = [c["fr"] for c in cards if c["id"] in done and not c["ex"]]
    print("temalı ama örneksiz:", len(noex_done))

if __name__ == "__main__" and sys.argv[1:] == ["chunk"]:
    cards = json.loads((ROOT / "data" / "seed.json").read_text(encoding="utf-8"))["cards"]
    todo = [c for c in cards if rule(c) is None]
    (DIR / "chunks").mkdir(parents=True, exist_ok=True); (DIR / "out").mkdir(parents=True, exist_ok=True)
    N = 600
    for i in range(0, len(todo), N):
        lines = [f'{c["id"]}|{c["fr"]}|{c["tr"][:40]}' for c in todo[i:i + N]]
        (DIR / "chunks" / f"t{i // N + 1:02d}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(len(todo), "kart,", (len(todo) + N - 1) // N, "parça")
