import pdfplumber, json, re
pdf=pdfplumber.open('pdfin/defter.pdf')
rows=[]
def level(col):
    if not col or len(col)<3: return "liste"
    r,g,b=col[:3]
    if r>0.99 and b<0.9: return "base"      # sarı
    if b>0.97 and r<0.9: return "avance"    # mavi
    return "liste"
for p in pdf.pages:
    ws=p.extract_words(); h={}
    for w in ws:
        if w['text'] in ('Fransızca','Tür','Türkçe','Örnek') and w['text'] not in h: h[w['text']]=w['x0']
    if len(h)<4: continue
    xs=[34,h['Tür']-6,h['Türkçe']-3,h['Örnek']-3,561]
    st={'vertical_strategy':'explicit','explicit_vertical_lines':xs,'horizontal_strategy':'lines'}
    for tb in p.find_tables(st):
        for row in tb.rows:
            cells=[(p.crop(c).extract_text() if c else '') for c in row.cells]
            r=[(c or '').replace('\n',' ').strip() for c in cells]
            if len(r)<4 or not r[0] or r[0].startswith('Fransızca') or re.match(r'^[A-Z]\s*\(\d+\)$',r[0]) or not r[1]: continue
            y=(row.bbox[1]+row.bbox[3])/2; col=None
            for rc in p.rects:
                if rc['top']-0.5<=y<=rc['bottom']+0.5 and rc['x1']-rc['x0']>400: col=rc.get('non_stroking_color')
            rows.append(r+[level(col)])
print(len(rows))
from collections import Counter
print(Counter(r[4] for r in rows))
json.dump(rows,open('francais/sources/kelime_defteri.json','w'),ensure_ascii=False,indent=0)
