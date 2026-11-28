import csv, json, re, collections, unicodedata
raw=open('/home/claude/lex/Lexique383_v2.csv','rb').read()
try: txt=raw.decode('utf-8')
except UnicodeDecodeError: txt=raw.decode('latin-1')
LEX=collections.defaultdict(lambda: {"g":collections.Counter(),"freq":0.0,"cg":set()})
for r in csv.reader(txt.splitlines()[1:], delimiter=';'):
    if len(r)<10: continue
    ortho,lemme,cg,genre=r[0],r[2],r[3],r[4]
    if r[13]!='1' and ortho!=lemme: continue   # lignes du lemme
    e=LEX[(lemme,cg)]
    try: f=float(r[6].replace(',','.'))+float(r[7].replace(',','.'))
    except: f=0
    e["freq"]=max(e["freq"],f)
    if genre: e["g"][genre]+=1
    e["cg"].add(cg)
print("lexique lemmes:",len(LEX))
rows=list(csv.DictReader(open('/tmp/fvt/data/FleLex_TT_Beacco.tsv'),delimiter='\t'))
POS={"NOM":"nom","VER":"verbe","ADJ":"adjectif","ADV":"adverbe","PRO":"pronom","PRP":"connecteur","PRP:det":"connecteur","KON":"connecteur","INT":"expression","DET:POS":"article","DET:ART":"article"}
LCG={"nom":"NOM","verbe":"VER","adjectif":"ADJ","adverbe":"ADV"}
seed=json.load(open('/home/claude/francais/data/seed.json'))['cards']
def fold(s): return ''.join(ch for ch in unicodedata.normalize('NFD',s.lower()) if unicodedata.category(ch)!='Mn')
def keys(fr):
    out=set()
    for p in re.split(r"\s*/\s*", fr.lower()):
        p=re.sub(r"\(.*?\)","",p).strip()
        p=re.sub(r"^((le|la|les|un|une|des|se)\s+|(l'|l’|s'|s’))","",p).strip().replace("œ","oe")
        if p: out.add(p)
    return out
have={}
for c in seed:
    for k in keys(c['fr']): have.setdefault(k,[]).append(c)
LV={"A1":1,"A2":2,"B1":3,"B2":4,"C1":5,"C2":6}
best={}
for r in rows:
    if r['level'] not in LV: continue
    w=r['word'].strip(); t=POS.get(r['tag'])
    if not t: continue
    k=(w.lower().replace('œ','oe'),t)
    if k not in best or LV[r['level']]<LV[best[k]['level']]: best[k]=dict(word=w,type=t,level=r['level'],tag=r['tag'])
existing_levels={}; new=[]; drop=collections.Counter()
for (wl,t),r in best.items():
    w=r['word']
    if r['level']=='C2': continue
    if wl in have:
        for c in have[wl]:
            lv=existing_levels.get(c['id'])
            if not lv or LV[r['level']]<LV[lv]: existing_levels[c['id']]=r['level']
        continue
    if len(w)<2 or re.search(r"[0-9_]|^-|-$",w) : drop['bruit']+=1; continue
    if w[0].isupper(): drop['propre']+=1; continue
    lcg=LCG.get(t)
    lx=LEX.get((w,lcg)) if lcg else None
    if lcg and not lx and ' ' not in w and "'" not in w: drop['pas_lexique']+=1; continue
    g=None
    if t=="nom" and lx:
        gm,gf=lx["g"].get("m",0),lx["g"].get("f",0)
        g="mf" if gm and gf else ("m" if gm else ("f" if gf else None))
    new.append(dict(word=w,type=t,level=r['level'],g=g,freq=round(lx["freq"],2) if lx else 0))
# même mot dans plusieurs types -> garder séparés mais signaler
new.sort(key=lambda x:(LV[x['level']],-x['freq'],x['word']))
print("existing with level:",len(existing_levels),"/",len(seed)); print("drop",drop)
print("new",len(new),collections.Counter(x['level'] for x in new)); print(collections.Counter(x['type'] for x in new))
json.dump(existing_levels,open('/home/claude/vocab/existing_levels.json','w'))
json.dump(new,open('/home/claude/vocab/new.json','w'),ensure_ascii=False)
print([ (x['word'],x['type'],x['g']) for x in new[:30]])
print([x['word'] for x in new if x['freq']==0][:40])
