#!/usr/bin/env python3
"""Kaynak TXT dosyalarından data/seed.json üretir.

Kullanım:  python3 tools/build_seed.py sources data/seed.json
"""
import json, re, sys, unicodedata
from pathlib import Path

SRC = Path(sys.argv[1] if len(sys.argv) > 1 else "sources")
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "data/seed.json")

cards = {}          # id -> card
by_key = {}         # normalized fr -> id
order = []


def norm_space(s):
    s = re.sub(r"\s*/\s*", " / ", s.strip())
    return re.sub(r"\s+", " ", s)


def key(fr):
    return norm_space(fr).lower().replace("’", "'")


def strip_acc(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").lower()


def merge_tr(a, b):
    if not a: return b
    if not b or b == a: return a
    if strip_acc(b) in strip_acc(a): return a
    if strip_acc(a) in strip_acc(b): return b
    return f"{a}, {b}"


def add(fr, tr, typ, tags, note=""):
    fr = norm_space(fr)
    k = key(fr)
    if k in by_key:
        c = cards[by_key[k]]
        c["tr"] = merge_tr(c["tr"], tr)
        for t in tags:
            if t not in c["tags"]: c["tags"].append(t)
        if note and note not in c["note"]:
            c["note"] = (c["note"] + " · " + note).strip(" ·")
        return c["id"]
    cid = f"s{len(order)+1:04d}"
    cards[cid] = {"id": cid, "fr": fr, "tr": tr.strip(), "type": typ, "tags": list(tags),
                  "rel": [], "ex": [], "note": note}
    by_key[k] = cid
    order.append(cid)
    return cid


def link(a, b):
    if a == b: return
    if b not in cards[a]["rel"]: cards[a]["rel"].append(b)
    if a not in cards[b]["rel"]: cards[b]["rel"].append(a)


ARTICLES = re.compile(r"^(le/la|le|la|les|l'|un|une|un\(e\)|du|de la|des)\s*", re.I)


def infer_type(fr, label):
    f = fr.strip()
    low = f.lower()
    if label == "İsim":
        return "nom"
    has_art = bool(re.match(r"^(le/la |le |la |les |l'|un |une |un\(e\) )", low))
    if has_art:
        return "nom"
    if label == "Sıfat/Zarf":
        return "adverbe" if low.endswith("ment") and " " not in low else "adjectif"
    if low.startswith("se ") or low.startswith("s'"):
        return "verbe"
    if low.endswith("ment") and " " not in low:
        return "adverbe"
    if " " in low.replace(" / ", "/"):
        return "expression"
    if "(e)" in low or "(le)" in low or "/" in low:
        return "adjectif"
    if re.search(r"(er|ir|re|oir)$", low):
        return "verbe"
    return "expression"


# ---------------------------------------------------------------- manuel düzeltmeler
# "→" ile türetilen ama anlamı yazılmamış kelimeler ve "(eş anlam)" gibi anlamsız notlar
MANUAL_TR = {
    "la compréhension": "anlayış, kavrayış",
    "l'apprentissage": "öğrenim, çıraklık",
    "le souvenir": "anı, hatıra",
    "le partage": "paylaşım",
    "le pardon": "af, bağışlama",
    "la reconnaissance": "tanıma; minnettarlık",
    "la survie": "hayatta kalma",
    "la description": "tasvir, betimleme",
    "l'inscription": "kayıt",
    "l'échange": "takas, değişim",
    "la permission": "izin",
    "la promesse": "söz, vaat",
    "la découverte": "keşif",
    "la rentrée": "okulların açılışı; eve dönüş",
    "le parcours": "güzergâh, parkur",
    "la définition": "tanım",
    "le sourire": "gülümseme",
    "la destruction": "yıkım",
    "la reproduction": "çoğaltma; üreme",
    "la démonstration": "kanıtlama, gösterim",
    "l'agrandissement": "büyütme, genişletme",
    "le dérangement": "rahatsızlık",
    "la respiration": "solunum, nefes",
    "le rejet": "ret, geri çevirme",
    "l'élevage": "hayvan yetiştiriciliği",
    "la pose": "koyma, yerleştirme; poz",
    "l'allongement": "uzama, uzatma",
    "le repas": "yemek, öğün",
    "le sommeil": "uyku",
    "le siège": "koltuk, oturak",
    "attentif": "dikkatli, özenli",
}
NOTE_PAT = re.compile(r"^(eş anlam|yakın anlam|zıttı|dikkat|argo|kök değişir)(?:\s*:\s*(.*))?$", re.I)


def parse_item(raw):
    """'le fait (gerçek, olgu)' -> (fr, tr, note)"""
    raw = raw.strip()
    m = re.match(r"^(.*\S)\s+\(([^()]*)\)\s*$", raw)
    if not m:
        return raw, "", ""
    fr, inner = m.group(1).strip(), m.group(2).strip()
    # "(e)" gibi cinsiyet ekleri parantez sayılmasın
    if inner in ("e", "le", "ne", "euse"):
        return raw, "", ""
    nm = NOTE_PAT.match(inner)
    if nm:
        label = nm.group(1).lower()
        note = {"eş anlam": "eş anlamlı (kökten türemez)", "yakın anlam": "yakın anlamlı",
                "zıttı": "zıt anlamlı", "dikkat": "dikkat: farklı anlam", "argo": "argo",
                "kök değişir": "kök değişir"}[label]
        return fr, (nm.group(2) or "").strip(), note
    return fr, inner, ""


def split_top(s, sep=" / "):
    parts, depth, cur, i = [], 0, "", 0
    while i < len(s):
        ch = s[i]
        if ch == "(": depth += 1
        if ch == ")": depth -= 1
        if depth == 0 and s.startswith(sep, i):
            parts.append(cur); cur = ""; i += len(sep); continue
        cur += ch; i += 1
    parts.append(cur)
    # "amoureux / amoureuse (aşık)" -> tek öğe: parantezsiz parça bir sonrakine yapışır
    out, buf = [], ""
    for p in parts:
        p = p.strip()
        if buf:
            p = buf + " / " + p; buf = ""
        if "(" not in p and "→" not in p and p is not parts[-1]:
            buf = p; continue
        out.append(p)
    if buf: out.append(buf)
    return out


# ---------------------------------------------------------------- fiiller
verb_txt = (SRC / "Bildigim_Tum_Fiiller.txt").read_text(encoding="utf-8")
verb_txt += """
[164] convaincre (ikna etmek)
      • İsim         : la conviction (inanç, kanaat)
      • Sıfat/Zarf   : convaincant(e) (ikna edici) / convaincu(e) (ikna olmuş)
      • Ek Türev     : se convaincre (kendini ikna etmek)
"""
blocks = re.split(r"\n(?=\[\d{3}\])", "\n" + verb_txt)
verb_blocks = []
for b in blocks:
    b = b.strip()
    m = re.match(r"\[(\d{3})\]\s*(.*?)\s*\((.*?)\)\s*$", b.splitlines()[0]) if b else None
    if not m: continue
    num, vfr, vtr = m.groups()
    items = []
    for line in b.splitlines()[1:]:
        lm = re.match(r"\s*•\s*(İsim|Sıfat/Zarf|Ek Türev)\s*:\s*(.*)$", line)
        if lm: items.append((lm.group(1), lm.group(2)))
    verb_blocks.append((num, vfr, vtr, items))

TAG_V = "Mes verbes"
TAG_D = "Familles de mots"
verb_ids = {}
# 1) önce tüm fiiller (türev olarak geçen fiiller aynı kartı kullansın)
for num, vfr, vtr, items in verb_blocks:
    verb_ids[num] = add(vfr, vtr, "verbe", [TAG_V])

family = {}   # num -> {label: [ids]}
for num, vfr, vtr, items in verb_blocks:
    vid = verb_ids[num]
    family[num] = {"İsim": [], "Sıfat/Zarf": [], "Ek Türev": [], "all": []}
    for label, value in items:
        for chunk in split_top(value):
            chain = [c.strip() for c in chunk.split("→")]
            prev = None
            for ci, piece in enumerate(chain):
                fr, tr, note = parse_item(piece)
                if not tr:
                    tr = MANUAL_TR.get(key(fr), "")
                lab = label if ci == 0 else "İsim"
                typ = infer_type(fr, lab)
                cid = add(fr, tr, typ, [TAG_D], note=note)
                link(vid, cid)
                if prev: link(prev, cid)
                prev = cid
                family[num][lab].append(cid)
                family[num]["all"].append(cid)

# ---------------------------------------------------------------- örnek cümleler
STOP = {"le", "la", "les", "l", "un", "une", "de", "du", "des", "a", "à", "se", "s", "etre", "être",
        "sans", "en", "au", "aux", "d"}


def head_words(fr):
    f = strip_acc(re.sub(r"\((e|le|ne|euse)\)", "", fr)).replace("'", " ")
    words = [w for w in re.findall(r"[a-zœæ\-]+", f) if w not in STOP and len(w) >= 3]
    if not words:  # "l'être", "né(e)"
        words = [w for w in re.findall(r"[a-zœæ\-]+", f) if len(w) >= 2 and w not in ("le", "la", "les", "un", "une")]
    return words


def score(fr, sentence):
    """Başlık kelimesi ile cümledeki bir kelimenin ortak ön ek uzunluğu (en iyisi)."""
    toks = re.findall(r"[a-zœæ\-]+", strip_acc(sentence).replace("'", " "))
    best = 0
    for w in head_words(fr):
        need = min(len(w), 4) if len(w) > 3 else len(w)
        for t in toks:
            cp = len(__import__("os").path.commonprefix([w, t]))
            if cp >= need and (len(w) > 3 or t == w or t.startswith(w)):
                best = max(best, cp)
    return best


ex_txt = (SRC / "Ornek_Cumleler.txt").read_text(encoding="utf-8")
ex_txt = ex_txt.replace("Bu détail fotoğrafta", "Bu detay fotoğrafta")
LAB = {"İ": "İsim", "S": "Sıfat/Zarf", "E": "Ek Türev"}
unmatched = []
for b in re.split(r"\n(?=\[\d{3}\])", "\n" + ex_txt):
    b = b.strip()
    m = re.match(r"\[(\d{3})\]", b)
    if not m: continue
    num = m.group(1)
    if num not in family: continue
    vid = verb_ids[num]
    for line in b.splitlines()[1:]:
        lm = re.match(r"\s*\[(İ|S|E)\]\s*(.*?)\s*»\s*(.*)$", line)
        if not lm: continue
        tag, fr, tr = lm.groups()
        cands = family[num][LAB[tag]]
        target, best = None, 0
        for pool in (cands, family[num]["all"]):
            for cid in pool:
                sc = score(cards[cid]["fr"], fr)
                if sc > best: best, target = sc, cid
            if target: break
        if not target:
            target = vid; unmatched.append((num, fr))
        ex = {"fr": fr.strip(), "tr": tr.strip()}
        if ex not in cards[target]["ex"]:
            cards[target]["ex"].append(ex)

# ---------------------------------------------------------------- tematik listeler (yazım hataları düzeltilmiş)
def theme(tag, rows):
    """rows: (fr, tr, type, [sub-rows (fr, tr, type)], note)"""
    ids = []
    for row in rows:
        fr, tr, typ = row[:3]
        subs = row[3] if len(row) > 3 else []
        note = row[4] if len(row) > 4 else ""
        cid = add(fr, tr, typ, [tag], note=note)
        ids.append(cid)
        for s in subs:
            if s[0] == "EX":
                ex = {"fr": s[1], "tr": s[2]}
                if ex not in cards[cid]["ex"]: cards[cid]["ex"].append(ex)
                continue
            sid = add(s[0], s[1], s[2], [tag])
            link(cid, sid)
    return ids


theme("Relations", [
    ("un(e) proche", "yakın (akraba / yakın arkadaş)", "nom"),
    ("un(e) connaissance", "tanıdık", "nom"),
    ("un(e) colocataire", "ev arkadaşı", "nom", [], "Kısaltma: un(e) coloc"),
    ("un(e) collègue", "iş arkadaşı / okul arkadaşı", "nom"),
    ("le/la fiancé(e)", "nişanlı", "nom"),
    ("le/la conjoint(e)", "eş (resmî dil)", "nom"),
    ("célibataire", "bekâr", "adjectif"),
    ("en couple", "ilişkisi olan, sevgilisi olan", "expression"),
    ("marié(e)", "evli", "adjectif"),
    ("divorcé(e)", "boşanmış", "adjectif"),
    ("un coup de foudre", "ilk görüşte aşk", "expression"),
    ("faire connaissance (avec)", "tanışmak", "expression"),
    ("s'entendre bien / mal avec qqn", "biriyle iyi / kötü anlaşmak", "expression"),
    ("tomber amoureux / amoureuse de qqn", "birine âşık olmak", "expression"),
    ("sortir avec qqn", "biriyle çıkmak, sevgili olmak", "expression"),
    ("rompre (avec)", "ayrılmak (ilişkiyi bitirmek)", "verbe"),
    ("se séparer (de)", "ayrılmak", "verbe"),
    ("se disputer (avec)", "tartışmak, kavga etmek", "verbe"),
    ("se réconcilier (avec)", "barışmak", "verbe"),
    ("faire confiance à qqn", "birine güvenmek", "expression",
     [("avoir confiance en", "güven duymak", "expression")]),
    ("trahir", "ihanet etmek", "verbe"),
    ("soutenir", "desteklemek", "verbe"),
    ("partager", "paylaşmak", "verbe"),
    ("respecter", "saygı duymak", "verbe"),
    ("se moquer de qqn", "biriyle dalga geçmek", "expression"),
])

for sub, rows in [
    ("Santé", [("un médecin / une médecin", "doktor"), ("un infirmier / une infirmière", "hemşire"),
               ("un dentiste / une dentiste", "diş hekimi"), ("un pharmacien / une pharmacienne", "eczacı"),
               ("un vétérinaire / une vétérinaire", "veteriner")]),
    ("Éducation & Science", [("un professeur / une professeure", "öğretmen (ortaokul-lise), profesör"),
               ("un enseignant / une enseignante", "öğretmen, eğitimci"),
               ("un ingénieur / une ingénieure", "mühendis"), ("un chercheur / une chercheuse", "araştırmacı"),
               ("un scientifique / une scientifique", "bilim insanı")]),
    ("Droit & Sécurité", [("un avocat / une avocate", "avukat"), ("un juge / une juge", "hâkim"),
               ("un policier / une policière", "polis"), ("un pompier / une pompière", "itfaiyeci"),
               ("un facteur / une factrice", "postacı")]),
    ("Art & Médias", [("un journaliste / une journaliste", "gazeteci"), ("un architecte / une architecte", "mimar"),
               ("un écrivain / une écrivaine", "yazar"), ("un acteur / une actrice", "oyuncu, aktör"),
               ("un chanteur / une chanteuse", "şarkıcı"), ("un artiste / une artiste", "sanatçı"),
               ("un photographe / une photographe", "fotoğrafçı")]),
    ("Gastronomie", [("un cuisinier / une cuisinière", "aşçı"), ("un boulanger / une boulangère", "fırıncı"),
               ("un pâtissier / une pâtissière", "pastacı"), ("un boucher / une bouchère", "kasap")]),
    ("Commerce & Services", [("un coiffeur / une coiffeuse", "kuaför, berber"), ("un pilote / une pilote", "pilot"),
               ("un agriculteur / une agricultrice", "çiftçi"), ("un vendeur / une vendeuse", "satıcı, tezgâhtar"),
               ("un commerçant / une commerçante", "esnaf, tüccar"), ("un directeur / une directrice", "müdür, yönetici")]),
]:
    theme(f"Professions · {sub}", [(fr, tr, "nom") for fr, tr in rows])

theme("Émotions", [
    ("heureux / heureuse", "mutlu", "adjectif", [("être heureux de + infinitif", "bir şeyi yapmaktan mutlu olmak", "expression")]),
    ("triste", "üzgün", "adjectif"),
    ("en colère", "öfkeli, sinirli", "expression", [("se mettre en colère", "sinirlenmek", "expression")]),
    ("fâché(e)", "kızgın, küs", "adjectif", [("être fâché contre qqn", "birine kızgın olmak", "expression")]),
    ("inquiet / inquiète", "endişeli, kaygılı", "adjectif", [("s'inquiéter pour qqch", "bir şey için endişelenmek", "expression")]),
    ("soulagé(e)", "rahatlamış", "adjectif", [("Quel soulagement !", "Oh be, ne rahatlık!", "expression")]),
    ("déçu(e)", "hayal kırıklığına uğramış", "adjectif", [("être déçu par qqn", "biri tarafından hayal kırıklığına uğratılmak", "expression")]),
    ("fier / fière", "gururlu", "adjectif", [("être fier de qqch", "bir şeyle gurur duymak", "expression")]),
    ("jaloux / jalouse", "kıskanç", "adjectif", [("être jaloux de qqn / qqch", "birini / bir şeyi kıskanmak", "expression")]),
    ("surpris(e)", "şaşırmış", "adjectif"),
    ("étonné(e)", "hayret etmiş, şaşkın", "adjectif"),
    ("effrayé(e)", "korkmuş", "adjectif", [("avoir peur de qqn / qqch", "birinden / bir şeyden korkmak", "expression")]),
    ("honteux / honteuse", "utanmış", "adjectif", [("avoir honte de qqn / qqch", "birinden / bir şeyden utanmak", "expression")]),
    ("ému(e)", "duygulanmış", "adjectif"),
    ("stressé(e)", "stresli, bunalmış", "adjectif"),
    ("angoissé(e)", "kaygılı, bunalmış", "adjectif"),
    ("épuisé(e)", "bitkin, aşırı yorgun", "adjectif"),
    ("ravi(e)", "çok memnun, sevinçli", "adjectif", [("Ravi de vous rencontrer !", "Tanıştığımıza memnun oldum!", "expression")]),
])

C = "Cuisine"
theme(f"{C} · Aliments", [(a, b, "nom") for a, b in [
    ("le pain", "ekmek"), ("le fromage", "peynir"), ("le beurre", "tereyağı"), ("le poulet", "tavuk"),
    ("le poisson", "balık"), ("le riz", "pirinç"), ("l'ail", "sarımsak"), ("la viande", "et"),
    ("la soupe", "çorba"), ("la confiture", "reçel"), ("l'huile", "yağ"), ("les pâtes", "makarna"),
    ("les céréales", "kahvaltılık gevrek")]])
# eril/dişil notları
for fr, n in [("l'ail", "eril (masculin)"), ("l'huile", "dişil (féminin)")]:
    cards[by_key[key(fr)]]["note"] = n
theme(f"{C} · Boissons", [(a, b, "nom") for a, b in [
    ("le café", "kahve"), ("le thé", "çay"), ("le lait", "süt"), ("le jus de fruits", "meyve suyu"),
    ("le chocolat", "çikolata"), ("l'eau", "su"), ("la limonade", "limonata"), ("la glace", "dondurma; buz")]])
cards[by_key[key("l'eau")]]["note"] = "dişil (féminin)"
theme(f"{C} · Légumes", [(a, b, "nom") for a, b in [
    ("une tomate", "domates"), ("une pomme de terre", "patates"), ("une carotte", "havuç"),
    ("une salade", "salata, marul"), ("une courgette", "kabak"), ("une aubergine", "patlıcan"),
    ("un poivron", "biber"), ("un champignon", "mantar"), ("un chou", "lahana"), ("un oignon", "soğan")]])
theme(f"{C} · Fruits", [(a, b, "nom") for a, b in [
    ("une pomme", "elma"), ("une banane", "muz"), ("une fraise", "çilek"), ("une orange", "portakal"),
    ("une pistache", "antep fıstığı"), ("une cacahuète", "yer fıstığı"), ("une noix", "ceviz"),
    ("une noisette", "fındık"), ("une amande", "badem"), ("un citron", "limon"), ("un raisin", "üzüm")]])
theme(f"{C} · Cuisson", [
    ("frit(e)", "kızarmış", "adjectif", [("EX", "du poulet frit", "kızarmış tavuk"), ("EX", "des aubergines frites", "kızarmış patlıcan")]),
    ("au four", "fırında", "expression", [("EX", "des pommes de terre au four", "fırında patates")]),
    ("grillé(e)", "ızgara", "adjectif", [("EX", "du poisson grillé", "ızgara balık"), ("EX", "de la viande grillée", "ızgara et")]),
    ("à la poêle", "tavada, sote", "expression", [("EX", "des champignons à la poêle", "tavada mantar")]),
    ("rôti(e)", "fırınlanmış, rosto", "adjectif", [("EX", "du bœuf rôti", "rosto dana eti"), ("EX", "de la viande rôtie", "rosto et")]),
    ("frais / fraîche", "taze", "adjectif", [("EX", "des légumes frais", "taze sebzeler"), ("EX", "des tomates fraîches", "taze domatesler")]),
    ("congelé(e)", "dondurulmuş", "adjectif"),
])
theme(f"{C} · Ustensiles", [(a, b, "nom") for a, b in [
    ("une casserole", "tencere"), ("une marmite", "derin tencere"), ("une poêle", "tava"),
    ("une planche à découper", "kesme tahtası"), ("une assiette", "tabak"), ("une fourchette", "çatal"),
    ("une cuillère", "kaşık"), ("une serviette", "peçete; havlu"), ("un four", "fırın"),
    ("un couteau de chef", "şef bıçağı"), ("un verre", "bardak")]])
theme(f"{C} · Assaisonnement", [(a, b, "nom") for a, b in [
    ("le sel", "tuz"), ("le poivre", "karabiber"), ("le persil", "maydanoz"), ("la menthe", "nane"),
    ("le basilic", "fesleğen")]])
theme(f"{C} · Emballages", [
    ("une bouteille de", "bir şişe …", "expression"), ("une tablette de", "bir tablet …", "expression"),
    ("une part de", "bir parça / dilim …", "expression"), ("un pot de", "bir kavanoz / kap …", "expression"),
    ("un paquet de", "bir paket …", "expression"),
    ("un verre de lentilles", "bir bardak mercimek", "expression", [],
     "Ölçü biriminden sonra artikel gelmez, sadece de / d' gelir: une cuillère d'huile."),
])
theme(f"{C} · Verbes", [(a, b, "verbe") for a, b in [
    ("éplucher", "soymak"), ("couper", "kesmek"), ("hacher", "doğramak, kıymak"), ("râper", "rendelemek"),
    ("mélanger", "karıştırmak"), ("verser", "dökmek"), ("ajouter", "eklemek"), ("chauffer", "ısıtmak"),
    ("préchauffer", "(fırını) önceden ısıtmak"), ("faire bouillir", "kaynatmak"), ("faire cuire", "pişirmek"),
    ("faire frire", "kızartmak"), ("faire griller", "ızgara yapmak"), ("faire fondre", "eritmek"),
    ("mijoter", "ağır ateşte pişirmek"), ("assaisonner", "baharatlamak, tatlandırmak"), ("saler", "tuzlamak"),
    ("poivrer", "karabiber eklemek"), ("goûter", "tatmak"), ("servir", "servis yapmak"), ("égoutter", "süzmek"),
    ("remuer", "karıştırmak, çevirmek"), ("battre", "çırpmak (yumurta)"), ("laisser reposer", "dinlendirmek")]])
for fr in ("faire bouillir", "faire cuire", "faire frire", "faire griller", "faire fondre", "laisser reposer"):
    cards[by_key[key(fr)]]["type"] = "expression"

pos = [("sympathique", "sempatik, cana yakın", "Kısaltma: sympa"), ("gentil / gentille", "nazik, kibar, iyi kalpli", ""),
       ("généreux / généreuse", "cömert", ""), ("honnête", "dürüst", ""), ("sincère", "samimi, içten", ""),
       ("fidèle", "sadık, vefalı", ""), ("patient(e)", "sabırlı", ""), ("courageux / courageuse", "cesur", ""),
       ("travailleur / travailleuse", "çalışkan", ""), ("sérieux / sérieuse", "ciddi", ""),
       ("ouvert(e) d'esprit", "açık fikirli", ""), ("drôle", "komik", ""), ("amusant(e)", "eğlenceli", ""),
       ("ambitieux / ambitieuse", "hırslı, tutkulu", ""), ("sensible", "hassas, duyarlı", ""),
       ("raisonnable", "mantıklı, makul", "")]
neg = [("égoïste", "bencil", ""), ("têtu(e)", "inatçı", ""), ("paresseux / paresseuse", "tembel", ""),
       ("menteur / menteuse", "yalancı", ""), ("avare", "cimri", ""), ("radin(e)", "cimri", "Günlük dilde"),
       ("bavard(e)", "geveze, konuşkan", ""), ("timide", "utangaç, çekingen", ""),
       ("nerveux / nerveuse", "gergin, asabi", ""), ("arrogant(e)", "kibirli", ""), ("hypocrite", "ikiyüzlü", ""),
       ("naïf / naïve", "saf, kolay kanan", ""), ("maladroit(e)", "sakar, beceriksiz", ""),
       ("méchant(e)", "kötü kalpli, acımasız", "")]
theme("Caractère", [(a, b, "adjectif", [], n) for a, b, n in pos])
ids = theme("Caractère", [(a, b, "adjectif", [], n) for a, b, n in neg])
for cid in ids:
    c = cards[cid]
    if "olumsuz" not in c["note"]:
        c["note"] = ("Olumsuz özellik · " + c["note"]).strip(" ·")
link(by_key[key("avare")], by_key[key("radin(e)")])

# ---------------------------------------------------------------- kelime defteri (PDF, 1377 madde)
PDF_TYPE = {"v": "verbe", "vp": "verbe", "i": "nom", "s": "adjectif", "z": "adverbe", "b": "connecteur",
            "zm": "pronom", "sy": "nombre", "tan": "article", "kalıp": "expression"}
PDF_TAG = {"liste": "Defter — ma liste", "base": "Defter — base", "avance": "Defter — avancé B1-B2"}
ART = re.compile(r"^(le/la |le |la |les |l'|un\(e\) |un |une )", re.I)


def loose(fr):
    parts = []
    for part in norm_space(fr).lower().replace("’", "'").split(" / "):
        part = ART.sub("", part.strip())
        parts.append(part.strip())
    return " / ".join(parts)


loose_idx = {}
for cid in order:
    loose_idx.setdefault(loose(cards[cid]["fr"]), cid)

pdf_rows = json.loads((SRC / "kelime_defteri.json").read_text(encoding="utf-8"))
merged = 0
for fr, t, tr, ex, lvl in pdf_rows:
    fr = norm_space(fr)
    tag = PDF_TAG[lvl]
    cid = by_key.get(key(fr)) or loose_idx.get(loose(fr))
    if cid:
        merged += 1
        c = cards[cid]
        c["tr"] = merge_tr(c["tr"], tr)
        if tag not in c["tags"]: c["tags"].append(tag)
    else:
        cid = add(fr, tr, PDF_TYPE.get(t, "expression"), [tag])
        loose_idx.setdefault(loose(fr), cid)
    if ex and not any(strip_acc(e["fr"]) == strip_acc(ex) for e in cards[cid]["ex"]):
        cards[cid]["ex"].append({"fr": ex, "tr": ""})
print("PDF: birleşen", merged, "yeni", len(pdf_rows) - merged)

# ---------------------------------------------------------------- otomatik aile bağları
single = {}
for cid in order:
    lk = loose(cards[cid]["fr"])
    if " " not in lk and "/" not in lk: single.setdefault(lk, cid)


def forms(fr):
    out = set()
    for part in loose(fr).split(" / "):
        m = re.match(r"^(\w+)\((\w+)\)$", part)
        if m:
            out.add(m.group(1)); out.add(m.group(1) + m.group(2))
        else:
            out.add(part)
    return out


auto = 0
for cid in list(order):
    c = cards[cid]
    lk = loose(c["fr"])
    # se laver <-> laver
    m = re.match(r"^(se |s')(.+)$", lk)
    if m and m.group(2) in single and single[m.group(2)] != cid:
        link(cid, single[m.group(2)]); auto += 1
    # actuellement <-> actuel(le)
    if c["type"] == "adverbe" and lk.endswith("ment"):
        stem = lk[:-4]
        for oid in order:
            o = cards[oid]
            if o["type"] == "adjectif" and stem in forms(o["fr"]):
                link(cid, oid); auto += 1; break
    # "l'arrêt de bus" -> "l'arrêt" ; "un aller simple" -> "aller" (en fazla 3)
    if " " in lk and c["type"] in ("nom", "expression", "connecteur", "adverbe"):
        n = 0
        for tok in re.findall(r"[a-zàâäéèêëîïôöùûüçœ\-]+", lk):
            if len(tok) >= 4 and tok in single and single[tok] != cid and n < 3:
                link(cid, single[tok]); n += 1; auto += 1
print("otomatik bağ:", auto)

# ---------------------------------------------------------------- kontrol
missing = [c for c in cards.values() if not c["tr"]]
print(f"kart: {len(cards)}  örnek: {sum(len(c['ex']) for c in cards.values())}  "
      f"anlamsız: {len(missing)}  eşleşmeyen cümle: {len(unmatched)}")
for c in missing: print("  ANLAM YOK:", c["fr"])
for u in unmatched: print("  CÜMLE→FİİL:", u)
from collections import Counter
print(Counter(c["type"] for c in cards.values()))

sys.path.insert(0, str(Path(__file__).resolve().parent))
from grammar import apply as apply_gender
from add_flelex import add as add_flelex
add_flelex(cards, order)
print("sans genre:", apply_gender(cards.values()))
from themes import apply as apply_themes
print("temasız:", apply_themes(cards.values()))
from roots import link_roots
print("kök bağı:", link_roots(cards, order, link))
for c in cards.values(): c["tags"] = [t for t in c.get("tags", []) if not t.startswith("Defter")]
EXTR = {}
for f in sorted((Path(__file__).resolve().parent.parent / "sources" / "extr").glob("e??.txt")):
    t = f.with_name(f.stem + ".tr.txt")
    if t.exists():
        A, B = f.read_text(encoding="utf-8").splitlines(), t.read_text(encoding="utf-8").splitlines()
        if len(A) != len(B): print("EXTR HATA", f.name, len(A), len(B))
        else: EXTR.update(zip(A, B))
for c in cards.values():
    for e in c["ex"]:
        if not e["tr"] and e["fr"] in EXTR: e["tr"] = EXTR[e["fr"]]
print("çevirisiz örnek:", sum(1 for c in cards.values() for e in c["ex"] if not e["tr"]))
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps({"version": 1, "cards": [cards[i] for i in order]}, ensure_ascii=False, separators=(",", ":")),
               encoding="utf-8")
print("yazıldı:", OUT, OUT.stat().st_size, "bayt")
