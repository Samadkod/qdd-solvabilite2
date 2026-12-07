"""Catalogue des rapports : retrouver le rapport qui exporte ce que l'on cherche, et donner son lien (E44).

Principe de fiabilité (feuille de route, E44) :
1. le catalogue est **construit depuis la source**, pas écrit à la main : pour chaque rapport du serveur de rapports
   fictif (`referentiels/rapports_fictifs.csv` : dossier, nom, description, requête), les tables lues, les colonnes
   restituées et les paramètres à saisir sont lus dans la requête elle-même, et la requête est exécutée à vide sur la
   base pour prouver que le lien fonctionne ;
2. la recherche ne renvoie **que des rapports présents au catalogue** ; quand des mots importants de la question ne
   correspondent à rien (« résiliés », « bailleur »), elle répond « aucun rapport sûr » plutôt que de proposer le plus
   proche comme s'il convenait ;
3. la fiabilité est **mesurée** sur des questions de référence dont on connaît la bonne réponse
   (`referentiels/questions_rapports.csv`), dans les tests et sur la page.

Données 100 % fictives. En entreprise, la même construction se fait sur le catalogue du serveur de rapports (table
`Catalog` de la base ReportServer : chemin, description, contenu du rapport, donc ses requêtes).
"""
from __future__ import annotations

import math
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlencode

import pandas as pd

from noms_clair import segment

RACINE = Path(__file__).resolve().parent
SOURCE = RACINE / "referentiels" / "rapports_fictifs.csv"
QUESTIONS = RACINE / "referentiels" / "questions_rapports.csv"

# Paramètres reconnus dans les requêtes : libellé, type de saisie, valeur d'exemple (pour l'exécution à vide).
PARAMETRES = {
    "arrete": ("Date d'arrêté", "arrete", "2026-09-30"),
    "segment": ("Segment", "segment", None),
    "debut": ("Date de début", "date", "2026-07-01"),
    "fin": ("Date de fin", "date", "2026-09-30"),
    "depuis": ("Date d'effet minimum", "date", "2026-01-01"),
    "montant": ("Montant minimum (€)", "nombre", "500000"),
    "classe": ("Classe d'actifs", "classe", None),
    "code_activite": ("Code activité BTP", "texte", None),
}

# Mots vides et synonymes : la recherche ramène chaque mot à une forme canonique.
MOTS_VIDES = set("""a au aux avec ce ces chaque dans de des du en entre et je la le les leur leurs l d un une
pour par sur sans mon ma mes nos notre votre vos qui que quoi est sont plus moins chez cherche cherchons veux voudrais
liste lister exporter export extraire extraction donne donner trouver voir obtenir rapport rapports tableau etat
utilise utilises utilisee utilisees pour calculer mois tous toutes tout total 1er er depuis le""".split())

SYNONYMES = {
    "cotisation": "prime", "branche": "segment", "segments": "segment", "titre": "placement", "actif": "placement",
    "police": "contrat", "reserve": "provision", "be": "best", "estimate": "best",
    "declare": "declaration", "declares": "declaration", "declaree": "declaration", "declarees": "declaration",
    "survenu": "survenance", "survenus": "survenance", "nouveau": "effet", "nouveaux": "effet",
    "souscrit": "effet", "souscrits": "effet", "compta": "comptabilite", "comptable": "comptabilite",
    "comptables": "comptabilite", "comptabilise": "comptabilite", "comptabilises": "comptabilite",
    "difference": "ecart", "rapprochement": "ecart",
    "orphelin": "aucun", "orphelins": "aucun", "sans": "aucun", "dwh": "entrepot", "cession": "cession",
    "reassureur": "reassurance", "activite": "activite", "code": "activite", "naf": "activite",
    "reglement": "reglement", "paiement": "reglement", "paiements": "reglement", "regle": "reglement",
    "triangle": "triangle", "annee": "survenance", "inventaire": "inventaire", "valorisation": "valeur",
    "emise": "emise", "emises": "emise", "acquise": "acquise", "acquises": "acquise",
}


def _sans_accents(texte: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texte) if unicodedata.category(c) != "Mn")


def mots(texte: str) -> list[str]:
    """Mots canoniques d'un texte : minuscules, sans accents, mots vides retirés, synonymes et pluriels ramenés.
    Les codes d'états (S.06.02, S0602, s 06 02) deviennent « s0602 »."""
    t = _sans_accents(str(texte).lower())
    t = re.sub(r"\bs\W?(\d{2})\W?(\d{2})\b", r"s\1\2", t)
    sortie = []
    for m in re.findall(r"[a-z0-9]+", t):
        if m in MOTS_VIDES or (len(m) < 3 and not m.isdigit() and m != "be") or m.isdigit():
            continue
        if m in SYNONYMES:
            m = SYNONYMES[m]
        elif len(m) > 4 and m.endswith(("s", "x")):
            m = SYNONYMES.get(m[:-1], m[:-1])
        if m in MOTS_VIDES:
            continue
        sortie.append(m)
    return sortie


MOIS = ["janvier", "fevrier", "mars", "avril", "mai", "juin", "juillet", "aout", "septembre", "octobre", "novembre",
        "decembre"]
SEGMENTS = [(r"\b(?:rc\s+)?decennale\b|\brcd\b", "RC_DECENNALE"),
            (r"\bdommages?[\s-]+ouvrage\b|\bdo\b", "DOMMAGES_OUVRAGE"),
            (r"\b(?:auto(?:mobile)?s?\s+)?flottes?(?:\s+auto(?:mobile)?s?)?\b", "AUTO_FLOTTE")]
CLASSES = [(r"\bactions?\b", "ACTIONS"), (r"\bobligations?\b", "OBLIGATIONS")]


def valeurs_reconnues(question: str, annee: int = 2026) -> tuple[str, dict]:
    """Valeurs de paramètres citées dans la question (segment, mois, code activité, classe, montant), retirées du
    texte pour ne pas compter comme des mots inconnus, et rendues pour préremplir le lien du rapport."""
    t = _sans_accents(str(question).lower())
    v: dict[str, str] = {}
    for motif, code in SEGMENTS:
        if re.search(motif, t):
            v.setdefault("segment", code)
            t = re.sub(motif, " ", t)
    for motif, code in CLASSES:
        if re.search(motif, t):
            v.setdefault("classe", code)
            t = re.sub(motif, " ", t)
    m = re.search(r"\b(\d{4}[a-z])\b", t)
    if m:
        v["code_activite"] = m.group(1).upper()
        t = t.replace(m.group(1), " ")
    m = re.search(r"(\d[\d\s.]*\d|\d)\s*(?:€|euros?|k€)", t)
    if m:
        v["montant"] = re.sub(r"\D", "", m.group(1))
        t = t.replace(m.group(0), " ")
    for i, nom in enumerate(MOIS, start=1):
        if re.search(rf"\b{nom}\b", t):
            fin = (pd.Timestamp(annee, i, 1) + pd.offsets.MonthEnd(0)).date()
            v.update({"debut": f"{annee}-{i:02d}-01", "fin": str(fin), "depuis": f"{annee}-{i:02d}-01"})
            t = re.sub(rf"\b{nom}\b", " ", t)
            break
    return t, v


def parametres_de(requete: str) -> list[dict]:
    """Paramètres d'une requête, dans l'ordre d'apparition ; facultatif si la requête prévoit « $x IS NULL »."""
    vus = []
    for nom in re.findall(r"\$(\w+)", requete):
        if nom not in vus:
            vus.append(nom)
    return [{"nom": n, "libelle": PARAMETRES.get(n, (n,))[0], "type": PARAMETRES.get(n, (n, "texte"))[1],
             "obligatoire": not re.search(rf"\${n}\s+IS\s+NULL", requete, re.I)} for n in vus]


def tables_de(requete: str, tables_connues: set[str]) -> list[str]:
    """Tables lues par une requête : identifiants qui suivent FROM ou JOIN et existent dans la base."""
    trouvees = re.findall(r"\b(?:FROM|JOIN)\s+([A-Za-z_][\w]*)", requete, re.I)
    return sorted({t for t in trouvees if t in tables_connues})


def _valeurs_exemple(params: list[dict]) -> dict:
    return {p["nom"]: PARAMETRES.get(p["nom"], (None, None, None))[2] for p in params}


def executer(base, requete: str, valeurs: dict) -> pd.DataFrame:
    """Exécute un rapport en lecture seule ; les paramètres facultatifs vides valent NULL."""
    import duckdb
    params = parametres_de(requete)
    v = {p["nom"]: (valeurs.get(p["nom"]) or None) for p in params}
    manquants = [p["libelle"] for p in params if p["obligatoire"] and v[p["nom"]] is None]
    if manquants:
        raise ValueError("Paramètre(s) à saisir : " + ", ".join(manquants))
    con = duckdb.connect(str(base), read_only=True)
    try:
        df = con.execute(requete, v).df()
    finally:
        con.close()
    for col in df.select_dtypes(include="datetime").columns:  # dates sans heure, à l'affichage comme à l'export
        df[col] = df[col].dt.date
    return df


@lru_cache(maxsize=4)
def catalogue(base: str) -> pd.DataFrame:
    """Catalogue construit depuis la source : un rapport par ligne, avec chemin, paramètres, tables, colonnes et la
    preuve qu'il s'exécute sur la base (nombre de lignes avec les valeurs d'exemple)."""
    import duckdb
    src = pd.read_csv(SOURCE, sep=";", dtype=str).fillna("")
    con = duckdb.connect(str(base), read_only=True)
    try:
        connues = {t for (t,) in con.execute("SELECT table_name FROM information_schema.tables").fetchall()}
        lignes = []
        for r in src.itertuples(index=False):
            params = parametres_de(r.requete)
            try:
                res = con.execute(r.requete, _valeurs_exemple(params))
                colonnes = [d[0] for d in res.description]
                nb, erreur = len(res.fetchall()), ""
            except Exception as e:  # noqa: BLE001 — un rapport cassé reste au catalogue, signalé
                colonnes, nb, erreur = [], None, str(e).splitlines()[0]
            lignes.append({"rapport_id": r.rapport_id, "chemin": f"{r.dossier}/{r.nom}", "dossier": r.dossier,
                           "nom": r.nom, "description": r.description, "requete": r.requete,
                           "parametres": params, "tables": tables_de(r.requete, connues), "colonnes": colonnes,
                           "lignes_exemple": nb, "erreur": erreur})
    finally:
        con.close()
    return pd.DataFrame(lignes)


def lien(rapport_id: str, valeurs: dict | None = None) -> str:
    """Lien vers la page du catalogue, rapport ouvert et paramètres préremplis."""
    q = {"page": "catalogue", "rapport": rapport_id}
    q.update({k: v for k, v in (valeurs or {}).items() if v})
    return "?" + urlencode(q)


# Poids des champs dans la recherche : le nom compte plus que la description, qui compte plus que les colonnes.
CHAMPS = {"nom": 3.0, "description": 2.0, "dossier": 1.5, "technique": 1.0}
CONFIANCE_MIN = 0.6
ECART_EX_AEQUO = 0.9


def _rapprocher(m: str, idf: dict) -> str:
    """Mot du catalogue de la même famille que m (même début sur au moins 6 lettres), sinon m lui-même."""
    if m in idf or len(m) < 6:
        return m
    proches = sorted(v for v in idf if len(v) >= 6 and v[:6] == m[:6])
    return proches[0] if proches else m


def _index(cat: pd.DataFrame) -> tuple[list[dict], dict]:
    docs = []
    for r in cat.itertuples(index=False):
        docs.append({"nom": set(mots(r.nom)), "description": set(mots(r.description)), "dossier": set(mots(r.dossier)),
                     "technique": set(mots(" ".join(r.tables + r.colonnes).replace("_", " ")))})
    n = len(docs)
    vocab = set().union(*[set().union(*d.values()) for d in docs])
    idf = {m: math.log(1 + n / sum(1 for d in docs if any(m in s for s in d.values()))) for m in vocab}
    return docs, idf


def chercher(question: str, base, n: int = 3, table: str = "") -> dict:
    """Rapports du catalogue qui répondent à la question, du plus pertinent au moins pertinent.

    table : table déjà établie dans la conversation (« je veux la télécharger » après « gestion_sinistres ») ; les
    rapports qui la lisent passent devant, ceux qui ne lisent qu'elle d'abord (retour du propriétaire, 07/12/2026 :
    la fiche ouverte n'était pas celle que l'assistant recommandait).

    « trouve » n'est vrai que si les mots importants de la question sont reconnus (confiance ≥ 60 %) : sinon on
    renvoie les candidats comme pistes à vérifier, et les mots non reconnus, jamais un lien présenté comme sûr."""
    cat = catalogue(str(base))
    docs, idf = _index(cat)
    texte, valeurs = valeurs_reconnues(question)
    q = list(dict.fromkeys(mots(texte)))
    table = (table or "").strip().lower()
    if not q and not valeurs and not table:
        return {"question": question, "trouve": False, "confiance": 0.0, "mots_non_reconnus": [], "valeurs": valeurs,
                "resultats": []}
    # Un mot de la question est rapproché d'un mot du catalogue de la même famille (même début sur 6 lettres :
    # « comptabilisees » et « comptabilite », « actuaires » et « actuariat »).
    q = [_rapprocher(m, idf) for m in q]
    q = list(dict.fromkeys(q))
    idf_max = max(idf.values())
    poids_q = {m: idf.get(m, idf_max) for m in q}
    inconnus = [m for m in q if m not in idf]
    total = sum(poids_q.values())
    scores = []
    for i, d in enumerate(docs):
        s = sum(poids_q[m] * max((w for ch, w in CHAMPS.items() if m in d[ch]), default=0.0) for m in q)
        couverts = sum(poids_q[m] for m in q if any(m in d[ch] for ch in CHAMPS))
        # Une valeur citée (« obligations », « 4120A ») désigne les rapports qui ont ce paramètre.
        noms_params = {p["nom"] for p in cat.iloc[i].parametres} - {"arrete"}
        bonus = sum(1.0 for k in valeurs if k in noms_params)
        tables_r = list(cat.iloc[i].tables)
        bonus_table = (2.0 + (0.5 if tables_r == [table] else 0.0)) if table and table in tables_r else 0.0
        scores.append((s + (bonus + bonus_table) * idf_max,
                       (couverts / total) if total else (1.0 if bonus else 0.0), i))
    scores.sort(key=lambda x: (-x[0], x[2]))
    meilleurs = [x for x in scores if x[0] > 0][:n]
    confiance = meilleurs[0][1] if meilleurs else 0.0
    # Deux rapports presque à égalité : on ne tranche pas au hasard, on propose le choix.
    ambigu = len(meilleurs) > 1 and meilleurs[1][0] >= ECART_EX_AEQUO * meilleurs[0][0]
    resultats = []
    for s, couv, i in meilleurs:
        r = cat.iloc[i]
        resultats.append({"rapport_id": r.rapport_id, "chemin": r.chemin, "description": r.description,
                          "parametres": [f"{p['libelle']}{'' if p['obligatoire'] else ' (facultatif)'}"
                                         for p in r.parametres],
                          "tables": r.tables, "colonnes": r.colonnes,
                          "lien": lien(r.rapport_id, {p["nom"]: valeurs.get(p["nom"]) for p in r.parametres}),
                          "score": round(s, 3), "confiance": round(couv, 3)})
    return {"question": question, "trouve": bool(meilleurs) and confiance >= CONFIANCE_MIN and not ambigu,
            "ambigu": ambigu,
            "confiance": round(confiance, 3), "mots_non_reconnus": inconnus, "valeurs": valeurs,
            "resultats": resultats}


def fiabilite(base, fichier: Path | None = None) -> pd.DataFrame:
    """Rejoue des questions de référence : rapport attendu (vide = aucun rapport ne convient) contre rapport trouvé.

    Colonnes : « sur » (la recherche se dit sûre), « juste » (réponse sûre égale à l'attendu, ou « aucun » quand rien
    ne convient), « erreur_sure » (un mauvais rapport donné comme sûr : le cas à éviter absolument), « dans_pistes »
    (le rapport attendu est parmi les 3 pistes proposées, que l'assistant lit pour choisir)."""
    qs = pd.read_csv(fichier or QUESTIONS, sep=";", dtype=str).fillna("")
    lignes = []
    for r in qs.itertuples(index=False):
        res = chercher(r.question, base)
        pistes = [x["rapport_id"] for x in res["resultats"]]
        trouve = pistes[0] if res["trouve"] else ""
        lignes.append({"question": r.question, "attendu": r.attendu or "aucun", "trouve": trouve or "aucun",
                       "sur": res["trouve"], "juste": trouve == r.attendu,
                       "erreur_sure": res["trouve"] and trouve != r.attendu,
                       "dans_pistes": (r.attendu in pistes) if r.attendu else not res["trouve"],
                       "pistes": ", ".join(pistes), "confiance": res["confiance"]})
    return pd.DataFrame(lignes)


# ------------------------------------------------------------------ page « Catalogue des rapports »
JEUX = [("questions_rapports", "Réglage", "questions qui ont servi à régler la recherche (score flatteur)"),
        ("questions_rapports_controle", "Contrôle", "questions neuves qui ont révélé des défauts, corrigés ensuite"),
        ("questions_rapports_test", "Test", "questions neuves passées une seule fois, sans retouche : la mesure honnête")]
CHOIX = {"segment": ["", "RC_DECENNALE", "DOMMAGES_OUVRAGE", "AUTO_FLOTTE"], "classe": ["", "ACTIONS", "OBLIGATIONS"],
         "arrete": ["2026-09-30", "2026-06-30", "2026-03-31"]}


def mesures(base) -> pd.DataFrame:
    """Une ligne par jeu de questions : justes, erreurs sûres, bon rapport parmi les pistes."""
    lignes = []
    for fichier, nom, sens in JEUX:
        f = fiabilite(base, RACINE / "referentiels" / f"{fichier}.csv")
        lignes.append({"Jeu": nom, "Questions": len(f), "Sûres et justes": int(f["juste"].sum()),
                       "Erreurs sûres": int(f["erreur_sure"].sum()), "Bon rapport parmi les pistes":
                       int(f["dans_pistes"].sum()), "Ce que c'est": sens})
    return pd.DataFrame(lignes)


def _saisie(st, p: dict, defaut, cle: str):
    t = p["type"]
    etiquette = p["libelle"] + ("" if p["obligatoire"] else " (facultatif)")
    if t in CHOIX:
        options = CHOIX[t]
        i = options.index(defaut) if defaut in options else 0
        return st.selectbox(etiquette, options, index=i, key=cle, format_func=lambda x: segment(x) if x else "Tous")
    if t == "date":
        return str(st.date_input(etiquette, value=pd.Timestamp(defaut or "2026-09-30").date(), key=cle))
    if t == "nombre":
        return str(int(st.number_input(etiquette, value=float(defaut or 500000), step=50000.0, key=cle)))
    return st.text_input(etiquette, value=defaut or "", key=cle).strip().upper()


LIBELLES_VALEURS = {"segment": "segment", "code_activite": "code activité", "montant": "montant minimum (€)",
                    "classe": "classe d'actifs"}


def fiche(c: dict, base, rapport_id: str, valeurs_initiales: dict | None, cle: str, apercu: int = 200) -> None:
    """La fiche d'un rapport : nom, chemin, description, paramètres préremplis et modifiables, aperçu, export CSV.

    Le rapport est exécuté par l'application sur la base, pas par l'assistant : l'assistant désigne le rapport et les
    valeurs reconnues ; la fiche, l'aperçu et le fichier ne coûtent aucun jeton (retour du propriétaire, 06/12/2026).
    En entreprise, l'équivalent est l'export du serveur de rapports par son adresse (format CSV demandé dans le lien).
    """
    import streamlit as st
    from acces import est_dev

    cat = catalogue(str(base))
    if rapport_id not in set(cat["rapport_id"]):
        st.warning(f"Rapport inconnu du catalogue : {rapport_id}.")
        return
    r = cat.set_index("rapport_id").loc[rapport_id]
    st.markdown(f"#### {r['nom']}")
    st.caption(f"{r['chemin']} · tables lues : {', '.join(r['tables'])}")
    st.write(r["description"])
    valeurs = {}
    params = r["parametres"]
    cols = st.columns(max(1, len(params)))
    for col, p in zip(cols, params):
        defaut = (valeurs_initiales or {}).get(p["nom"]) or (str(c["date"])[:10] if p["nom"] == "arrete" else None)
        with col:
            valeurs[p["nom"]] = _saisie(st, p, defaut, f"{cle}_{rapport_id}_{p['nom']}")
    # Une valeur reconnue dans la question que ce rapport ne sait pas filtrer : on le dit, au lieu de laisser croire
    # que le fichier est déjà filtré (ex. « dommages-ouvrage » pour un rapport sans paramètre de segment).
    noms = {p["nom"] for p in params}
    ignorees = {k: v for k, v in (valeurs_initiales or {}).items() if v and k not in noms and k in LIBELLES_VALEURS}
    if ignorees:
        st.warning("Ce rapport ne filtre pas sur : " + ", ".join(f"{LIBELLES_VALEURS[k]} = {segment(v)}"
                                                                for k, v in ignorees.items())
                   + ". Le fichier contient toutes les valeurs : filtrez-le après téléchargement.",
                   icon=":material/filter_alt_off:")
    try:
        df = executer(base, r["requete"], valeurs)
    except ValueError as e:
        st.warning(str(e))
        df = None
    if df is not None:
        st.caption(f"{len(df)} ligne(s) avec ces paramètres" + (f" · aperçu des {apercu} premières" if len(df) > apercu
                                                                  else ""))
        st.dataframe(df.head(apercu), hide_index=True, width="stretch")
        st.download_button(f"Télécharger le fichier complet (CSV, {len(df)} lignes)",
                           df.to_csv(index=False, sep=";").encode("utf-8-sig"),
                           file_name=f"{rapport_id}.csv", mime="text/csv", icon=":material/download:",
                           type="primary", key=f"{cle}_export_{rapport_id}")
    if est_dev():
        with st.expander("Requête du rapport (espace dev)", icon=":material/code:"):
            st.code(r["requete"], language="sql")


def afficher(c: dict, base) -> None:
    import streamlit as st
    from acces import est_dev

    cat = catalogue(str(base))
    qp = st.query_params
    if not est_dev():
        # Visiteur : pas de liste à parcourir, c'est l'assistant qui trouve (retour du propriétaire, 06/12/2026).
        # Le lien qu'il donne ouvre ici la fiche du seul rapport trouvé.
        choisi = qp.get("rapport")
        st.info("Les rapports se retrouvent avec l'**Assistant Catalogue** : décrivez ce que vous cherchez, il désigne "
                "le rapport et sa fiche s'affiche dans la conversation, prête à télécharger.",
                icon=":material/smart_toy:")
        if choisi in set(cat["rapport_id"]):
            fiche(c, base, choisi, {k: qp.get(k) for k in qp if k not in ("page", "rapport", "q", "lang")},
                  "catalogue")
        return
    st.markdown(
        f"Le serveur de rapports fictif compte **{len(cat)} rapports** rangés par dossier. Ce catalogue est construit "
        "**à partir de leurs requêtes** : les tables lues, les colonnes et les paramètres ne sont pas écrits à la main, "
        "et chaque rapport est exécuté sur la base pour prouver que son lien fonctionne. Décrivez ce que vous cherchez : "
        "la recherche ne propose **que des rapports du catalogue**, et dit « pas sûr » plutôt que de deviner.")
    question = st.text_input("Que voulez-vous exporter ?", value=qp.get("q", ""), key="catalogue_q",
                             placeholder="Ex. : les sinistres déclarés en août en dommages-ouvrage")
    choisi = qp.get("rapport")
    if question.strip():
        res = chercher(question, base)
        if res["trouve"]:
            st.success(f"Rapport trouvé : **{res['resultats'][0]['chemin']}**", icon=":material/check_circle:")
        elif res["resultats"] and res["mots_non_reconnus"]:
            st.warning("Aucun rapport du catalogue ne semble l'exporter : "
                       + ", ".join(f"« {m} »" for m in res["mots_non_reconnus"])
                       + " ne correspond à aucun rapport. Rapports les plus proches, sans garantie :",
                       icon=":material/search_off:")
        elif res["resultats"]:
            raison = ("plusieurs rapports correspondent presque autant" if res.get("ambigu") else
                      "la question correspond mal aux rapports")
            st.warning(f"Pas sûr ({raison}). Pistes à vérifier :", icon=":material/help:")
        else:
            st.info("Aucun rapport du catalogue ne correspond.", icon=":material/search_off:")
        for i, r in enumerate(res["resultats"]):
            with st.container(border=True, key=f"catalogue_piste_{i}"):
                g, d = st.columns([5, 1], vertical_alignment="center")
                g.markdown(f"**{r['chemin']}**  \n{r['description']}  \n"
                           f"<small>Paramètres : {', '.join(r['parametres']) or 'aucun'} · Tables : "
                           f"{', '.join(r['tables'])}</small>", unsafe_allow_html=True)
                if d.button("Ouvrir", key=f"catalogue_ouvrir_{r['rapport_id']}", icon=":material/open_in_new:"):
                    st.query_params.update({"rapport": r["rapport_id"],
                                            **{k: v for k, v in res["valeurs"].items()}})
                    st.rerun()

    if choisi in set(cat["rapport_id"]):
        st.divider()
        fiche(c, base, choisi, {k: qp.get(k) for k in qp if k not in ("page", "rapport", "q", "lang")}, "catalogue")

    with st.expander("Fiabilité mesurée de la recherche", icon=":material/verified:"):
        st.markdown(
            "Trois jeux de questions dont on connaît la bonne réponse (ou « aucun rapport ne convient »). La mesure qui "
            "compte est le jeu **Test** : des questions écrites après les réglages et passées une seule fois. "
            "**Erreur sûre** = un mauvais rapport présenté comme sûr, le cas à éviter absolument. Quand la recherche "
            "n'est pas sûre, l'Assistant QDD lit les pistes et demande laquelle convient.")
        st.dataframe(mesures(base), hide_index=True, width="stretch")
    with st.expander(f"Tout le catalogue ({len(cat)} rapports)", icon=":material/list:"):
        st.dataframe(pd.DataFrame({
            "Rapport": cat["rapport_id"], "Chemin": cat["chemin"], "Description": cat["description"],
            "Paramètres": cat["parametres"].map(lambda ps: ", ".join(p["libelle"] for p in ps)),
            "Tables lues": cat["tables"].map(", ".join), "Lignes (exemple)": cat["lignes_exemple"],
            "État": cat["erreur"].map(lambda e: "Erreur : " + e if e else "S'exécute")}),
            hide_index=True, width="stretch")
