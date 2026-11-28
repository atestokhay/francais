"""Aynı kökten kelimeleri otomatik bağlar (bağı az olan kartlar için)."""
import re, unicodedata
from collections import defaultdict

SUF = sorted("""ement ment ation ition tion sion age eur euse rice trice ité isme iste able ible
ive if eux euse er ir re ier ière ance ence ure esse erie aire ique iser ifier al ale el elle
ois oise ais aise ien ienne é ée u ue ant ante ent ente oir oire ette et at ade""".split(), key=len, reverse=True)
ART = re.compile(r"^(le |la |les |l'|un |une |se |s')")

def bare(s):
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(ch for ch in s if unicodedata.category(ch) != "Mn")

def words(fr):
    out = []
    for part in fr.split("/"):
        p = ART.sub("", part.strip().lower())
        p = re.sub(r"\(.*?\)", "", p).strip()
        if p and " " not in p and "-" not in p and len(p) >= 4: out.append(p)
    return out

def stems(w):
    b = bare(w)
    res = {b}
    for s in SUF:
        if b.endswith(s) and len(b) - len(s) >= 6: res.add(b[:-len(s)])
    # doubled consonant: personnel/personne, etc.
    res |= {x[:-1] for x in list(res) if len(x) >= 6 and x[-1] == x[-2]}
    return res

def link_roots(cards, order, link, maxrel=2, group_cap=7):
    idx = defaultdict(set)
    for cid in order:
        for w in words(cards[cid]["fr"]):
            for st in stems(w):
                if len(st) >= 6: idx[st].add(cid)
    n = 0
    for cid in order:
        c = cards[cid]
        if len(c["rel"]) >= maxrel: continue
        cands = []
        for w in words(c["fr"]):
            for st in stems(w):
                g = idx.get(st, ())
                if 1 < len(g) <= group_cap:
                    cands += [o for o in g if o != cid and o not in c["rel"]]
        seen = []
        for o in cands:
            if o not in seen: seen.append(o)
        for o in seen[:4]:
            link(cid, o); n += 1
    return n
