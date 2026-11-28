"""Ajoute les mots FLELex (A1–C1) rédigés à la main dans sources/flelex/out/cNN.txt.
Format d'une ligne :  mot|affichage|traduction turque|mot de base (famille)|exemple FR|exemple TR
  affichage '=' -> le mot lui-même ; '-' -> ignorer.  Les colonnes d'exemple sont facultatives.
Utilisé par build_seed.py : add(cards_dict, order_list)."""
import json, re, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent / "sources" / "flelex"
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from grammar import gender
TYPES = {"nom":"nom","ver":"verbe","adj":"adjectif","adv":"adverbe","pro":"pronom","con":"connecteur","exp":"expression","art":"article"}
def keys(fr):
    out = set()
    for p in re.split(r"\s*/\s*", fr.lower()):
        p = re.sub(r"\(.*?\)", "", p).strip()
        p = re.sub(r"^((le|la|les|un|une|des|se)\s+|(l'|l’|s'|s’))", "", p).strip().replace("œ", "oe")
        if p: out.add(p)
    return out
def slug(s):
    import unicodedata
    s = "".join(ch for ch in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:40]
def load():
    rows = []; errors = []
    for ch in sorted(ROOT.glob("chunks/c*.txt")):
        out = ROOT / "out" / ch.name
        if not out.exists(): continue
        meta = [l.split("|") for l in ch.read_text().splitlines() if l.strip()]
        lines = [l for l in out.read_text().splitlines() if l.strip()]
        if len(lines) != len(meta): errors.append(f"{ch.name}: {len(lines)} satır / {len(meta)} beklenen")
        for i, (m, l) in enumerate(zip(meta, lines)):
            f = l.split("|")
            if f[0].strip() != m[0]: errors.append(f"{ch.name}:{i+1} '{f[0]}' != '{m[0]}'"); continue
            if len(f) < 3: errors.append(f"{ch.name}:{i+1} eksik alan"); continue
            rows.append(dict(word=m[0], type=TYPES[m[1]], g=m[2] or None, level=m[3], disp=f[1].strip(), tr=f[2].strip(),
                             base=(f[3].strip() if len(f) > 3 else ""), exfr=(f[4].strip() if len(f) > 4 else ""), extr=(f[5].strip() if len(f) > 5 else "")))
    return rows, errors
def add(cards, order):
    rows, errors = load()
    for e in errors: print("  FLELEX HATA:", e)
    levels = json.loads((ROOT / "existing_levels.json").read_text())
    for cid, lv in levels.items():
        if cid in cards: cards[cid]["lv"] = lv
    index = {}
    for c in cards.values():
        for k in keys(c["fr"]): index.setdefault(k, []).append(c["id"])
    added = []; skipped = 0
    for r in rows:
        if r["disp"] == "-": skipped += 1; continue
        disp = r["word"] if r["disp"] == "=" else r["disp"]
        if any(k in index for k in keys(disp)):
            for k in keys(disp):
                for cid in index.get(k, []):
                    if not cards[cid].get("lv"): cards[cid]["lv"] = r["level"]
            skipped += 1; continue
        cid = "fl-" + slug(disp) + "-" + r["type"][:3]
        n = 2
        while cid in cards: cid = f"fl-{slug(disp)}-{r['type'][:3]}{n}"; n += 1
        c = {"id": cid, "fr": disp, "tr": r["tr"], "type": r["type"], "tags": [], "rel": [], "ex": [], "lv": r["level"]}
        if r["exfr"]: c["ex"].append({"fr": r["exfr"], "tr": r["extr"]})
        if r["type"] == "nom":
            g = gender(disp)
            if " / " in disp and not g: g = "mf"
            c["g"] = g or r["g"] or None
            if not c["g"]: del c["g"]
        cards[cid] = c; order.append(cid); added.append((c, r["base"]))
        for k in keys(disp): index.setdefault(k, []).append(cid)
    links = 0
    for c, base in added:
        if not base: continue
        for b in re.split(r"\s*,\s*", base):
            for k in keys(b):
                for tid in index.get(k, [])[:3]:
                    if tid == c["id"]: continue
                    t = cards[tid]
                    if tid not in c["rel"]: c["rel"].append(tid); links += 1
                    if c["id"] not in t.setdefault("rel", []): t["rel"].append(c["id"])
    print(f"  FLELex: {len(added)} yeni kelime, {skipped} atlandı, {links} aile bağlantısı, {len(levels)} mevcut kelimeye seviye")
    return added
