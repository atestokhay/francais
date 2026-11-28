"""Genre des noms (m / f / mf, + pl) pour seed.json.  Utilisé par build_seed.py et seul :  python3 tools/grammar.py"""
import json, re, pathlib
M = "m"; F = "f"; MF = "mf"; MPL = "mpl"; FPL = "fpl"
MANUAL = {
 "l'être":M,"l'avoir":M,"l'aller":M,"l'allée":F,"l'aller-retour":M,"les devoirs":MPL,"l'apprentissage":M,"l'avenir":M,"l'arrivée":F,
 "l'amour":M,"l'amitié":F,"l'amant(e)":MF,"l'écriture":F,"l'écrivain(e)":MF,"l'inscription":F,"l'attente":F,"l'entente":F,"l'échange":M,
 "les restes":MPL,"l'ouverture":F,"l'entrée":F,"les descendants":MPL,"l'achat":M,"l'acheteur / l'acheteuse":MF,"l'arrêt":M,"l'explication":F,
 "l'incompréhension":F,"l'apprenti(e)":MF,"l'oubli":M,"les souvenirs":MPL,"l'essai":M,"l'utilisation":F,"l'utilisateur / l'utilisatrice":MF,
 "l'aide":F,"l'aide-soignant(e)":MF,"l'écoute":F,"les pleurs":MPL,"l'espoir":M,"l'espérance":F,"l'acceptation":F,"l'envoi":M,
 "les préparatifs":MPL,"l'offre":F,"l'agrandissement":M,"l'aspirateur":M,"l'aspiration":F,"l'arrosage":M,"l'arrosoir":M,"l'élevage":M,
 "l'habit":M,"l'habillement":M,"les chaussons":MPL,"l'allongement":M,"l'accélération":F,"l'accélérateur":M,"les dépenses":FPL,"l'économie":F,
 "les économies":FPL,"l'emprunt":M,"l'emprunteur":M,"l'annulation":F,"l'invitation":F,"l'invité(e)":MF,"l'excuse":F,"les félicitations":FPL,
 "l'ennui":M,"l'amusement":M,"un(e) proche":MF,"un(e) connaissance":F,"un(e) colocataire":MF,"un(e) collègue":MF,"l'ail":M,"l'huile":F,
 "les pâtes":FPL,"les céréales":FPL,"l'eau":F,"l'addition":F,"l'adresse":F,"l'aéroport":M,"l'Afrique":F,"l'âge":M,"l'agriculture":F,
 "l'Algérie":F,"l'Allemagne":F,"l'Amérique":F,"l'ami(e)":MF,"l'Angleterre":F,"l'animal":M,"l'année":F,"l'anniversaire":M,"août":M,
 "l'appartement":M,"l'application":F,"l'après-midi":M,"l'arbre":M,"l'argent":M,"l'argent de poche":M,"l'Argentine":F,"l'argument":M,
 "l'armoire":F,"l'arrêt de bus":M,"l'ascenseur":M,"l'Asie":F,"l'athlétisme":M,"l'Australie":F,"l'automne":M,"l'Autriche":F,
 "l'avantage / l'inconvénient":M,"l'avion":M,"avril":M,"les cartes":FPL,"les chaussettes":FPL,"les chaussures":FPL,"les cheveux":MPL,
 "les courses":FPL,"décembre":M,"les déchets":MPL,"dimanche":M,"l'e-mail / le mail":M,"l'écharpe":F,"les échecs":MPL,"l'école":F,
 "l'école primaire":F,"l'écran":M,"l'éducation":F,"l'église":F,"l'Égypte":F,"l'électricien / l'électricienne":MF,"l'élève":MF,"l'emploi":M,
 "l'énergie":F,"l'enfant":MF,"l'entreprise":F,"l'environnement":M,"l'épaule":F,"l'épicerie":F,"l'équipe":F,"l'équitation":F,"l'escalade":F,
 "l'escalier":M,"l'escrime":F,"l'Espagne":F,"l'est":M,"l'étage":M,"les États-Unis":MPL,"l'été":M,"l'étranger":M,
 "l'étudiant / l'étudiante":MF,"l'euro":M,"l'Europe":F,"l'examen":M,"l'exercice":M,"l'expérience":F,"l'exposé":M,"février":M,"les gants":MPL,
 "les gens":MPL,"les grands-parents":MPL,"l'heure":F,"l'histoire":F,"l'hiver":M,"l'homme":M,"l'homme d'affaires / la femme d'affaires":MF,
 "l'hôpital":M,"l'hôtel":M,"l'idée":F,"l'identité":F,"l'île":F,"l'immeuble":M,"l'impôt":M,"l'Inde":F,"l'industrie":F,"l'information":F,
 "l'informatique":F,"l'internet":M,"l'Italie":F,"janvier":M,"jeudi":M,"les jeux vidéos":MPL,"juillet":M,"juin":M,"lundi":M,"les lunettes":FPL,
 "mai":M,"mardi":M,"mars":M,"les mathématiques / les maths":FPL,"les médias":MPL,"mercredi":M,"midi":M,"minuit":M,"novembre":M,"octobre":M,
 "l'œil / les yeux":M,"l'œuf":M,"l'œuf poché":M,"l'oiseau":M,"l'oncle":M,"l'opinion":F,"l'orage":M,"l'ordinateur":M,"l'ordonnance":F,
 "l'oreille":F,"l'ouest":M,"les parents":MPL,"les Pays-Bas":MPL,"samedi":M,"septembre":M,"des taches de rousseur":FPL,"les toilettes":FPL,
 "l'université":F,"les vacances":FPL,"vendredi":M,
"l'adulte":MF,"l'office":M,"les soldes":MPL,"l'auteur / l'autrice":MF,"les spaghettis":MPL,"les mathématiques":FPL,"les céréales":FPL,"les beaux-arts":MPL,"l'archéologue":MF,"l'esclave":MF,"le / la maire":MF,
"l'amateur":MF,
"l'imbécile":MF,"l'auto":F,"l'aveugle":MF,"l'ancêtre":MF,"l'aîné / l'aînée":MF,
 "l'interprète":MF, "l'interprete":MF,
 "l'adepte":MF, "l'automobiliste":MF,
 "l'arabe":MF, "l'adversaire":MF, 
 "l'aigle":M, "l'enseigne":F, 
 "l'hymne":M, "l'arbitre":MF, 
 "l'intermédiaire":MF, 
 "l'aristocrate":MF, "l'automate":M, "l'aubergiste":MF, 
 "l'actionnaire":MF, "l'ado":MF, "l'analyste":MF, 
 "l'alpiniste":MF, "l'idéaliste":MF, "l'autochtone":MF, 
 "l'astronome":MF, "l'astrologue":MF, "écolo":MF, 
 "l'économiste":MF, "l'ethnologue":MF, "l'homologue":MF, 
 "l'extraterrestre":MF, 
 "l'auxiliaire":M, "l'ocre":F, "l'après-guerre":M, 
 "borgne":MF, "l'énergumène":MF, "l'entomologiste":MF, 
 "l'extrémiste":MF, 
 "l'humoriste":MF, "l'insomniaque":MF, "l'agronome":MF, "l'homonyme":M, "l'urbaniste":MF, "presbyte":MF, 
 "l'égyptologue":MF, "l'épidémiologiste":MF, "l'océanographe":MF, 
 "l'ombre":F,"l'œuvre":F,"l'espace":M,
 "le sentiment / l'émotion":MF,"le courage / la patience":MF,"la mémoire / le souvenir":MF,"la qualité / le défaut":MF,"la paix / la guerre":F,
 "le métier / la profession":MF,"le but / l'objectif":M,"le bus / l'autobus":M,"le devoir / les devoirs":M,"le français / l'anglais / le turc":M,
}
def gender(fr):
    if fr in MANUAL: return MANUAL[fr]
    s = fr.strip().lower()
    gs = set()
    for part in s.split("/"):
        p = part.strip()
        if re.match(r"(le|un)\b", p): gs.add("m")
        elif re.match(r"(la|une)\b", p): gs.add("f")
    if not gs:
        return MF if re.match(r"(l'|l’)[^/]+/\s*(l'|l’)", s) else None
    if " / " in s and re.match(r"(l'|l’)", s): return MF
    if gs == {"m"} and re.search(r"\((e|ne|euse|rice|ère|le)\)", s): return MF
    return MF if len(gs) == 2 else gs.pop()
def apply(cards):
    miss = []
    for c in cards:
        if c.get("type") != "nom" or c.get("g"): continue
        g = gender(c["fr"])
        if g: c["g"] = g
        else: miss.append(c["fr"])
    return miss
if __name__ == "__main__":
    p = pathlib.Path(__file__).resolve().parent.parent / "data" / "seed.json"
    d = json.loads(p.read_text())
    miss = apply(d["cards"])
    p.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")))
    print("sans genre:", miss)
