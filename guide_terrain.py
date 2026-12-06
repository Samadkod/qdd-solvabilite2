"""Onglet « Guide terre à terre » de l'application Streamlit.

Explique le dispositif sans jargon, pour une prise de poste. Tous les chiffres cités
viennent de la campagne sélectionnée (aucune valeur recopiée à la main) : si un calcul
ou une donnée change, le texte suit. Les dates du calendrier sont calculées à partir
de la date de prise de poste saisie.

Le dépôt est public : aucun nom d'employeur, aucune information personnelle.
"""
from __future__ import annotations

import datetime as dt

import pandas as pd
import streamlit as st

from explications import ETAPES_EN_CLAIR, afficher_d_ou_sortent
from noms_clair import segment

DATE_PRISE_DE_POSTE = dt.date(2026, 11, 6)  # valeur par défaut, modifiable dans l'onglet


# missions de l'offre (reformulées) -> en clair, où les voir dans l'application, premier geste
# Missions de l'offre (formulation reprise de l'annonce, sans le nom de l'employeur ; mission QRT reformulée,
# choix du propriétaire du 05/12/2026) : ce que cela veut dire, où le
# voir (clés de pages), couverture par l'application, premier geste. Couverture : Couvert, Partiel, À développer.
MISSIONS = [
    ("Socle", "Structurer, fiabiliser et tracer les données qui alimentent les calculs Solvabilité 2",
     "Savoir d'où vient chaque donnée, ce qu'elle devient et si elle est juste, jusqu'au calcul du SCR",
     ["lignage", "donnees", "controles"], "Couvert",
     "Repérer les données critiques réelles et leur trajet"),
    ("Socle", "Vérifier que chaque état envoyé au régulateur (QRT) reprend exactement sa source",
     "Vérifier que chaque état remis au régulateur reprend exactement sa source",
     ["controles", "regles"], "Couvert",
     "Lister les QRT remis et les contrôles qui existent sur chacun"),
    ("Socle", "Relier les sources, le dictionnaire, le lignage et les contrôles",
     "Un seul dispositif cohérent : chaque donnée a sa définition, son trajet et ses contrôles",
     ["lignage", "regles", "acpr"], "Couvert",
     "Vérifier que dictionnaire, cartographie et contrôles se référencent mutuellement"),
    ("Qualité & gouvernance", "Piloter le dispositif QDD et coordonner la résolution des anomalies avec les équipes internes",
     "Savoir à tout moment quelles données sont fiables, et faire corriger les autres par les bons services",
     ["synthese", "anomalies", "relances", "resolution", "dossier"], "Couvert",
     "Tenir un registre où chaque anomalie a un propriétaire et une échéance, et relancer chaque semaine"),
    ("Qualité & gouvernance", "Produire et maintenir dictionnaire, cartographie et lignage des flux, contrôles, reporting qualité",
     "Les cartes d'identité des données, le plan des tuyaux entre les outils, la liste des vérifications, le tableau de bord",
     ["lignage", "regles", "synthese", "dossier"], "Couvert",
     "Partir de l'existant et le mettre au format des référentiels du projet"),
    ("Qualité & gouvernance", "Concevoir, développer et automatiser les traitements de fiabilisation (SAS avancé, SQL)",
     "Écrire des programmes qui vérifient les données tout seuls, à chaque arrêté, et tester les corrections",
     ["code", "regles", "resolution", "verif_sas"], "Couvert",
     "Automatiser un premier contrôle aujourd'hui fait à la main"),
    ("Qualité & gouvernance", "Sensibiliser les métiers aux enjeux data et accompagner leurs contributions",
     "Expliquer aux gestionnaires, comptables, actuaires pourquoi leurs données comptent et quoi corriger",
     ["guide", "glossaire", "assistant", "relances"], "Couvert",
     "Préparer une présentation de 15 minutes « la QDD en clair »"),
    ("Qualité & gouvernance", "Mettre à jour le corpus documentaire et contribuer aux audits internes et externes (ACPR, CAC)",
     "Prouver, documents à l'appui, comment chaque chiffre a été obtenu, contrôlé et corrigé",
     ["dossier", "acpr", "chargement"], "Couvert",
     "Lister les documents existants, leur date de mise à jour et ce que l'ACPR a relevé"),
    ("Qualité & gouvernance", "Intégrer les exigences QDD dans les projets de transformation digitale et les groupes de travail IT",
     "Quand un outil change, vérifier que les données restent justes avant, pendant et après",
     ["projet", "lignage", "resolution"], "Couvert",
     "Demander la liste des projets IT en cours qui touchent des données critiques"),
    ("Optimisation & automatisation", "Analyser les processus existants et proposer des améliorations (fiabilité, efficacité)",
     "Repérer ce qui est lent, manuel ou fragile, chiffrer le temps perdu et proposer mieux",
     ["entreprise", "chargement", "donnees"], "Couvert",
     "Remplir l'inventaire des tâches de l'équipe et chronométrer une clôture"),
    ("Optimisation & automatisation", "Déployer les bonnes pratiques de développement et de documentation",
     "Code lisible, commenté, versionné, testé, rejouable par un collègue",
     ["code", "entreprise"], "Couvert",
     "Proposer une convention simple : nommage, en-tête de programme, journal"),
    ("Optimisation & automatisation", "Apporter un appui expert sur SAS, SQL, Qlik Sense",
     "Être la personne qu'on vient voir quand un programme ou un tableau de bord coince",
     ["sas", "code", "assistant"], "Partiel",
     "Se former à Qlik Sense en s'appuyant sur Power BI (sous-onglet « Se former »)"),
    ("Travaux actuariels", "Provisions techniques, Solvabilité 2, analyses de sensibilité, réassurance",
     "Fournir aux actuaires des données fiables sur les provisions, le SCR, les sensibilités et la cession",
     ["donnees", "controles"], "Couvert",
     "Assister à une revue de provisions et noter quelles données y entrent"),
    ("Travaux actuariels", "Études prospectives (ORSA), analyses tarifaires, sinistralité grave",
     "Contribuer avec des données fiables aux projections, aux tarifs et au suivi des très gros sinistres",
     ["graves", "guide"], "Partiel",
     "Demander quelles données alimentent l'ORSA, la tarification et le suivi des sinistres graves"),
    ("Travaux actuariels", "Contribuer aux contrôles, analyses et documentation associées",
     "Mettre les contrôles et leur documentation au service des travaux de l'actuariat",
     ["regles", "dossier", "donnees"], "Couvert",
     "Proposer un contrôle de cohérence sur un livrable actuariel existant"),
]

# Compétences du profil demandé, et ce que l'application permet de montrer ou d'exercer.
PROFIL = [
    ("Développement SAS (macros, automatisations)", "Chaîne SAS complète, exécutée sur SAS OnDemand (59 valeurs sur 59), "
     "13 exercices corrigés", "Couvert"),
    ("SQL", "25 contrôles en SQL ANSI, requêtes des lignes en anomalie, requête SQL de l'assistant", "Couvert"),
    ("Gouvernance des données : traçabilité / lignage", "Lignage par donnée, zones de risque, contrôles par flux", "Couvert"),
    ("Gouvernance des données : catalogue, MDM", "Dictionnaire et référentiel des codes activité ; pas de tables de "
     "correspondance maîtres (segments ↔ lignes d'activité Solvabilité 2)", "Partiel"),
    ("Données assurantielles et Solvabilité 2", "Contrats, sinistres, placements, QRT, SCR simplifié, notice ACPR", "Couvert"),
    ("Qlik Sense (ou autre outil de BI)", "Tableaux de bord Streamlit ; export et script Qlik écrits mais jamais exécutés",
     "Partiel"),
    ("Environnements hétérogènes (bases distantes, ODBC)", "Gabarit ODBC et DSN prévus dans la chaîne SAS, jamais "
     "exécutés sur une base distante", "Partiel"),
    ("Contextes audités / réglementés", "Preuves SHA-256, données en défaut conservées, document cadre, constats ACPR",
     "Couvert"),
    ("Travaux actuariels (provisions, ORSA, réassurance, tarification)", "Provisions, réassurance, sensibilités ; ORSA "
     "et tarification absents", "Partiel"),
    ("Rigueur, documentation, restitution", "Fiches, glossaire, dossier de comité, relances, feuille de route",
     "Couvert"),
]
COUVERTURES_MISSION = ["Couvert", "Partiel", "À développer"]
TITRES_PAGES = {"synthese": "Synthèse", "donnees": "Note & données", "controles": "Contrôles", "anomalies": "Anomalies",
                "relances": "Relances", "lignes": "Lignes en anomalie", "graves": "Sinistralité grave", "regles": "Règles de contrôle",
                "lignage": "Lignage & dictionnaire", "chargement": "Chargement & exécution", "projet": "Avis QDD sur un projet",
                "resolution": "Atelier de résolution", "dossier": "Dossier de campagne", "verif_sas": "Vérification SAS",
                "assistant": "Assistant QDD", "guide": "Guide terre à terre", "glossaire": "Glossaire",
                "acpr": "Constats de l'ACPR", "sas": "SAS pratique", "entreprise": "Mise en place en entreprise",
                "code": "Code SAS / SQL"}

from glossaire import GLOSSAIRE  # source unique : glossaire.py (page « Glossaire »)

POWERBI_QLIK = [
    ("Power Query (préparer les données)", "Le script de chargement (instructions LOAD … FROM …)",
     "Dans Qlik, la préparation s'écrit en script. Exemple dans le projet : app/chargement_qdd.qvs"),
    ("Modèle : relations tracées à la main", "Associations automatiques : deux tables sont liées si elles ont un champ de même nom",
     "D'où la règle du projet : seules les clés gardent leur nom, les autres champs sont préfixés (cp_, dd_…)"),
    ("Relation ambiguë", "Clé synthétique ou référence circulaire",
     "Deux tables qui partagent plusieurs champs créent une clé synthétique : à éviter"),
    ("Mesure DAX : SUM, CALCULATE", "Expression : Sum(…), et l'analyse d'ensembles Sum({<champ={valeur}>} …)",
     "L'analyse d'ensembles joue le rôle des filtres de CALCULATE"),
    ("Segment (slicer) et filtres", "Sélections : vert = sélectionné, blanc = possible, gris = exclu",
     "Cliquer n'importe où filtre toute l'application"),
    ("Page de rapport", "Feuille (sheet)", "Une application Qlik contient plusieurs feuilles"),
    ("Actualisation du jeu de données", "Rechargement (reload) de l'application", "Planifiable, comme une actualisation programmée"),
]

SAS_DATA = """/* 1. Une bibliothèque = un dossier (ou une base, via ODBC en entreprise).
      Celle-ci est déjà déclarée par sas/00_config.sas : */
libname SI "&RACINE./sas/lib_si";

/* 2. Étape DATA : lire, filtrer, créer des colonnes */
data contrats_rc;
  set SI.gestion_contrats;
  where segment = "RC_DECENNALE";
  taux_acquisition = prime_acquise / prime_emise;
run;"""

SAS_SQL = """/* 3. PROC SQL : le SQL que vous connaissez, dans SAS */
proc sql;
  create table doublons as
  select arrete, contrat_id, count(*) as nb
  from SI.gestion_contrats
  group by arrete, contrat_id
  having count(*) > 1;
quit;"""

SAS_MACRO = """/* 4. Macro : écrire un contrôle une fois, le rejouer partout */
%macro compter_doublons(table=, cle=);
  proc sql noprint;
    select count(*) into :nb_doublons trimmed
    from (select &cle from &table group by &cle having count(*) > 1);
  quit;
  %put NOTE: &nb_doublons valeur(s) de &cle en double dans &table..;
%mend;

%compter_doublons(table=SI.gestion_contrats, cle=%str(arrete, contrat_id));
%compter_doublons(table=SI.gestion_sinistres, cle=%str(arrete, sinistre_id));"""


def _p(x, d=2):
    return "—" if x is None or pd.isna(x) else f"{x * 100:.{d}f} %".replace(".", ",")


def _pt(x):
    return f"{x * 100:+.2f} point".replace(".", ",")


def _j(d: dt.date) -> str:
    return f"{d:%d/%m/%Y}"


ONGLETS_PRIVES = {"Le poste", "Se former", "Calendrier"}


def afficher_guide(c: dict, var: pd.DataFrame | None) -> None:
    """c : campagne affichée (choisie dans le menu) ; var : variation N-1 -> N (ou None)."""
    from acces import est_dev
    dev = est_dev()  # « Le poste », « Se former » et « Calendrier » : préparation personnelle, espace développement
    st.markdown(
        "Ce guide explique **sans jargon** ce que fait l'application et ce que disent les chiffres "
        f"de la campagne **{c['campagne']}** (arrêté du {pd.Timestamp(c['date']):%d/%m/%Y})"
        + (", ce qu'attend le poste et comment s'y préparer" if dev else "")
        + ". Il est écrit pour quelqu'un qui vient de la **data** plutôt que de l'actuariat."
        + (" Les chiffres sont recalculés en direct : ils changent si vous modifiez les paramètres dans le menu "
           "(*Paramètres de la méthode*)." if dev else " Les chiffres sont recalculés en direct par le moteur."))
    onglets = [("L'essentiel", lambda: _essentiel(c)), ("D'où sortent les chiffres", lambda: afficher_d_ou_sortent(c)),
               ("Les chiffres", lambda: _chiffres(c, var)), ("Le poste", _poste),
               ("L'assurance en clair", lambda: _assurance(c)), ("Se former", _se_former),
               ("Calendrier", _calendrier), ("Glossaire", _glossaire)]
    if not dev:
        onglets = [o for o in onglets if o[0] not in ONGLETS_PRIVES]
    for onglet, (_, contenu) in zip(st.tabs([n for n, _ in onglets]), onglets):
        with onglet:
            contenu()


# ====================================================================== L'essentiel
def _essentiel(c: dict) -> None:
    st.header("Le problème, en 30 secondes")
    st.markdown(
        "- Un assureur doit prouver chaque trimestre et chaque année qu'il a **assez d'argent de côté** "
        "pour payer les sinistres, même après une très mauvaise année. Ce montant exigé s'appelle le **SCR**.\n"
        "- Le SCR est calculé à partir de **données** : primes, provisions pour sinistres, placements, réassurance…\n"
        "- **Si les données sont fausses, le SCR est faux.** L'assureur peut alors se croire solide sans l'être, "
        "ou immobiliser trop de capital. Le régulateur (l'ACPR) le sait et demande des preuves.\n"
        "- **Le métier QDD** consiste à vérifier ces données, à mesurer leur fiabilité par une note, "
        "à faire corriger les erreurs par les bons services, et à **automatiser** tout cela pour que ce soit "
        "rapide, répétable et traçable.")
    scr = f"{c['scr']:.1f}".replace(".", ",")
    st.info(f"Dans l'application, l'assureur est **fictif** (spécialisé BTP) et son SCR simplifié vaut "
            f"**{scr} M€**.", icon=":material/apartment:")

    st.header("L'image à garder en tête : le contrôle technique")
    st.markdown(
        "| Contrôle technique d'une voiture | Qualité des données |\n"
        "|---|---|\n"
        "| Les pièces de la voiture (freins, pneus, phares) | Les **données** (provisions, primes, placements…) |\n"
        "| Les freins comptent plus que l'autoradio | Les données qui pèsent lourd dans le SCR comptent plus (**sensibilité**) |\n"
        "| Les tests du contrôleur | Les **contrôles** (doublons, rapprochements, cohérence…) |\n"
        "| Le résultat de chaque test | Le **résultat** du contrôle, de 0 à 100 % |\n"
        "| Un test fait il y a 2 ans ne prouve plus rien | Un contrôle ancien est **pénalisé** (dégradation) |\n"
        "| « Favorable » ou « contre-visite » | **Vert / orange / rouge** par donnée |\n"
        "| Le carnet d'entretien | Le **registre des anomalies** et le **journal** |")

    st.header("Une campagne, étape par étape")
    from acces import est_dev
    etapes = [
        ("Paramétrer et se connecter", "Date d'arrêté, seuils, accès aux bases (ODBC en production)", "`00_config.sas`"),
        ("Récupérer les données", "Ici, les fichiers fictifs ; en entreprise, les bases de gestion, comptabilité, "
         "actuariat", "`01_import_demo.sas`"),
        ("Lancer les contrôles", "Les 25 contrôles tournent tout seuls", "`02_controles.sas`"),
        ("Calculer les notes", "Note par donnée, note globale, comparaison aux minimums, explication de la variation",
         "`03_campagne.sas`, `04_variation.sas`"),
        ("Ouvrir ou fermer les anomalies", "Nouveau problème : on l'ouvre. Problème corrigé et recontrôlé : on le "
         "ferme", "`06_gouvernance.sas`"),
        ("Publier", "Rapport, tableau de bord Qlik, journal d'exécution", "`05_rapport.sas`, `07_export_qlik.sas`"),
        ("Faire agir", "Envoyer à chaque propriétaire ses anomalies, suivre les échéances, présenter en comité",
         "*humain*"),
    ]
    dev = est_dev()  # la colonne des programmes SAS et le renvoi au code sont réservés à l'espace développement
    entete = ("Voici ce qui se passe, et le programme SAS qui le fait (*Documentation → Code SAS / SQL*) :"
              if dev else "Voici ce qui se passe :")
    lignes = ["| # | Ce qu'on fait | En clair |" + (" Programme |" if dev else ""),
              "|---|---|---|" + ("---|" if dev else "")]
    lignes += [f"| {k} | {a} | {b} |" + (f" {c} |" if dev else "") for k, (a, b, c) in enumerate(etapes, 1)]
    st.markdown("Une **campagne**, c'est le contrôle complet à une date d'arrêté (fin de trimestre). " + entete
                + "\n\n" + "\n".join(lignes) + "\n")
    st.caption("Les étapes 1 à 6 sont faites pour tourner sans intervention, à chaque arrêté : c'est là que se "
               "joue l'automatisation. L'étape 7 reste humaine : c'est là que se joue le rôle de pilote.")

    st.header("Lire la Synthèse en 1 minute")
    st.markdown(
        "1. **Bloc « le chargement et l'exploitation » d'abord** : si une table est en alerte de volume ou un contrôle "
        "en échec technique, les résultats sont à prendre avec prudence tant que ce n'est pas expliqué.\n"
        "2. **La note et l'objectif** : au-dessus de l'objectif, c'est bien, mais ce n'est pas suffisant.\n"
        "3. **« Données critiques hors tolérance »** : tout ce qui n'est pas 0 doit être expliqué ; ↗ ouvre la liste.\n"
        "4. **Sous chaque chiffre, l'évolution depuis N-1** : en rouge si ça se dégrade, en vert si ça s'améliore.\n"
        "5. **« Contrôles en rouge » et « en retard »** : ↗ ouvre la liste, ou le panneau Actions mène à la page "
        "Contrôles déjà filtrée.\n"
        "6. **Les anomalies** : chaque anomalie a-t-elle un propriétaire et une échéance ? Le Top 5 des messages dit "
        "par où commencer.\n"
        "7. **Exportez** le registre ou le rapport Excel pour le partager ou le présenter.")


# ====================================================================== Les chiffres
def _chiffres(c: dict, var: pd.DataFrame | None) -> None:
    I, g = c["ind"], c["gouv"]
    donnees = c["donnees"]
    critiques = donnees[donnees["critique"]].sort_values("sensibilite", ascending=False)
    ctrl = c["controles"]

    st.header("Ce que disent les chiffres de cette campagne")
    ok = I["note"] >= I["note_min"]
    st.markdown(
        f"**La note globale est de {_p(I['note'])} pour un objectif de {_p(I['note_min'])}** : "
        + ("l'objectif est **atteint**" if ok else "l'objectif **n'est pas atteint**")
        + f", avec un écart de {_pt(I['ecart_objectif'])}.")
    if ok and I["nb_donnees_hors_tolerance"]:
        st.warning(
            f"Attention : la note globale passe, mais **{I['nb_donnees_hors_tolerance']} donnée(s) critique(s) "
            f"sur {I['nb_donnees_critiques']}** n'atteignent pas leur propre minimum. Une moyenne correcte "
            "peut cacher un vrai problème : il faut toujours regarder le détail.", icon=":material/warning:")

    st.subheader("Les données qui posent problème")
    a_traiter = critiques[critiques["statut"] != "vert"]
    if a_traiter.empty:
        st.success("Toutes les données critiques atteignent leur note minimum.")
    for _, d in a_traiter.iterrows():
        pire = ctrl[(ctrl["donnee_id"] == d["donnee_id"]) & ctrl["statut"].isin(["rouge", "orange"]) & ctrl["inclus_note"]]
        causes = " ; ".join(
            f"« {r.libelle} » ({_p(r.resultat)} pour un seuil de {_p(r.seuil)}"
            + (", contrôle en retard" if r.anteriorite > 0 else "") + ")"
            for r in pire.itertuples())
        icone = ":red[:material/cancel:]" if d["statut"] == "rouge" else ":orange[:material/error:]"
        st.markdown(
            f"{icone} **{d['libelle']}** — propriétaire : {d['proprietaire']}\n"
            f"- Elle pèse **{_p(d['sensibilite'], 1)}** dans le SCR, donc on exige au moins "
            f"**{_p(d['note_min'])}**. Elle obtient **{_p(d['note'])}**.\n"
            + (f"- Contrôles en cause : {causes}.\n" if causes else ""))
    leger = critiques.sort_values("sensibilite").iloc[0]
    lourd = critiques.iloc[0]
    tol = (1 - lourd["note_min"]) * lourd["sensibilite"]  # erreur tolérée sur le SCR pour une donnée
    st.caption(
        f"Pourquoi exiger plus de certaines données ? « {lourd['libelle']} » pèse {_p(lourd['sensibilite'], 1)} "
        f"du SCR : on lui demande {_p(lourd['note_min'])}. « {leger['libelle']} » ne pèse que "
        f"{_p(leger['sensibilite'], 1)} : {_p(leger['note_min'])} suffit. Règle : note minimum = "
        f"100 % − (erreur tolérée sur le SCR pour une donnée, soit {_p(tol)}, ÷ sensibilité).")

    st.subheader("Les tableaux envoyés au régulateur (QRT)")
    qrt = ctrl[pd.to_numeric(ctrl["seuil_fixe"], errors="coerce").notna()]  # vérifications des états QRT
    ko = qrt[qrt["statut"] != "vert"]
    st.markdown(
        f"**{len(qrt) - len(ko)} vérification(s) conforme(s) sur {len(qrt)}.** Ces vérifications comparent "
        "les chiffres des états officiels aux outils internes. Elles sont jugées en oui / non et ne comptent "
        "pas dans la note, pour qu'un bon résultat ici ne masque pas un problème sur une donnée.")
    for r in ko.itertuples():
        st.markdown(f"- :red[:material/cancel:] « {r.libelle} » ({segment(r.maille)}) : {_p(r.resultat)} de concordance pour {_p(r.seuil)} exigé.")

    st.subheader("Les problèmes en cours (anomalies)")
    reg = c["registre"]
    ouv = reg[reg["statut"] != "Clôturée"]
    st.markdown(
        f"**{g['nb_anomalies_ouvertes']} anomalie(s) ouverte(s)**, dont **{g['nb_anomalies_haute']} grave(s)** "
        f"et **{g['nb_anomalies_en_retard']} dont l'échéance est dépassée**. "
        f"Anomalies réglées depuis l'ouverture du registre : {g['nb_anomalies_cloturees']}.")
    hautes = ouv[ouv["gravite"] == "Haute"]
    if not hautes.empty:
        st.markdown("Les plus graves, et qui doit agir :")
        for r in hautes.itertuples():
            st.markdown(f"- **{r.libelle}** → {r.proprietaire}, échéance {pd.Timestamp(r.echeance):%d/%m/%Y} "
                        f"({r.statut.lower()}).")

    st.subheader("Les trous dans la raquette (étapes à risque sans contrôle)")
    cv = c["couverture"]
    trous = cv[cv["zone_risque"] & cv["critique"] & ~cv["couvert"]].drop_duplicates("flux_id")
    if trous.empty:
        st.markdown(f"**{_p(g['taux_couverture_zones_risque'], 0)} des étapes à risque sont contrôlées** : chaque "
                    "passage d'une donnée critique par une étape à risque est vérifié par au moins un contrôle.")
    else:
        st.markdown(
            f"**{_p(g['taux_couverture_zones_risque'], 0)} des étapes à risque sont contrôlées.** "
            "Les étapes suivantes ne sont vérifiées par aucun contrôle : une erreur pourrait y passer inaperçue.")
    for r in trous.itertuples():
        st.markdown(f"- **{r.flux_id}** : {r.traitement} ({r.systeme_source} → {r.systeme_cible})")

    if var is not None and c["campagne"] == var["etape"].iloc[-1].split()[-1]:
        st.subheader("Pourquoi la note a bougé depuis la campagne précédente")
        debut, fin = var["note"].iloc[0], var["note"].iloc[-1]
        st.markdown(f"La note passe de **{_p(debut)}** à **{_p(fin)}** ({_pt(fin - debut)}). Ce qui a joué :")
        for r in var[var["impact"].notna() & (var["impact"].abs() > 1e-6)].itertuples():
            st.markdown(f"- {ETAPES_EN_CLAIR.get(r.etape, r.etape)} : **{_pt(r.impact)}**")

    st.header("Les trois familles de contrôles, avec des exemples de la vraie vie")
    k1, k2, k3 = st.columns(3)
    with k1, st.container(border=True):
        st.markdown(
            "**Cohérence (C01 à C10)**  \nOn regarde **une seule base** et on cherche l'impossible.\n\n"
            "- Le même contrat saisi deux fois : ses primes sont comptées deux fois.\n"
            "- Un sinistre survenu **avant** le début du contrat : erreur de date, ou dossier à examiner.\n"
            "- Un placement sans code ISIN : on ne sait plus ce qu'on détient.")
    with k2, st.container(border=True):
        st.markdown(
            "**Rapprochement (R01 à R06)**  \nOn compare **le même chiffre dans deux outils**.\n\n"
            "- La gestion dit 10 M€ de primes, la comptabilité 9,8 M€ : qui a raison ?\n"
            "- Les provisions de l'outil de gestion, de l'entrepôt et de l'actuariat doivent être égales.\n"
            "- Les placements du dépositaire doivent correspondre à la comptabilité.")
    with k3, st.container(border=True):
        st.markdown(
            "**Restitution QRT (Q01 à Q04)**  \nOn vérifie **ce qui part chez le régulateur**.\n\n"
            "- Le total du bilan S.02.01 doit être égal à la somme de la liste des actifs S.06.02.\n"
            "- Les provisions déclarées en S.17.01 doivent être celles de l'outil de provisionnement.\n"
            "- Statut oui / non : le moindre écart est un problème.")


# ====================================================================== Le poste
def _poste() -> None:
    st.header("Les missions de la qualité des données, une par une")
    st.markdown("Pour chaque mission : ce que cela veut dire concrètement, où la voir dans "
                "l'application, ce qui est couvert, et un premier geste possible en arrivant.")
    m = pd.DataFrame(MISSIONS, columns=["Bloc", "Mission", "En clair", "Pages", "Couverture", "Premier geste"])
    m["Dans l'application"] = m["Pages"].map(lambda ks: " · ".join(TITRES_PAGES.get(k, k) for k in ks))
    compte = m["Couverture"].value_counts()
    st.caption(" · ".join(f"{compte.get(cv, 0)} {cv.lower()}" for cv in COUVERTURES_MISSION) + f" sur {len(m)} missions.")
    st.dataframe(m[["Bloc", "Mission", "Couverture", "En clair", "Dans l'application", "Premier geste"]],
                 hide_index=True, width="stretch")
    st.markdown("**Les compétences du profil**")
    st.dataframe(pd.DataFrame(PROFIL, columns=["Compétence demandée", "Ce que l'application montre", "Couverture"]),
                 hide_index=True, width="stretch")

    st.header("Le rôle en trois verbes")
    r1, r2, r3 = st.columns(3)
    with r1, st.container(border=True):
        st.markdown("**Fiabiliser**\n\n- Savoir quelles données sont critiques, et pourquoi.\n"
                    "- Avoir un contrôle sur chaque étape à risque.\n"
                    "- Faire corriger les erreurs par leurs propriétaires, dans les délais.")
    with r2, st.container(border=True):
        st.markdown("**Automatiser**\n\n- Remplacer les copier-coller Excel par des programmes SAS rejoués à chaque arrêté.\n"
                    "- Écrire chaque contrôle une seule fois, en macro SAS ou en SQL.\n"
                    "- Produire automatiquement le registre, le journal et le tableau de bord.")
    with r3, st.container(border=True):
        st.markdown("**Optimiser**\n\n- Réduire le temps entre l'arrêté et les résultats.\n"
                    "- Réduire les ressaisies manuelles, principale source d'erreurs.\n"
                    "- Mesurer le temps gagné et le nombre d'anomalies évitées.")

    st.header("Les questions à poser dès l'arrivée")
    st.markdown(
        "- Existe-t-il une **politique de qualité des données** écrite ? Qui l'a validée, et quand a-t-elle été revue ?\n"
        "- Quelles données sont considérées comme **critiques** aujourd'hui, et comment ce choix a-t-il été fait ?\n"
        "- Quels **contrôles** existent déjà ? Lesquels sont automatiques, lesquels sont faits à la main ?\n"
        "- Où sont le **dictionnaire des données** et la **cartographie des flux** actuels, et de quand datent-ils ?\n"
        "- Qui est **propriétaire** de chaque grande famille de données ?\n"
        "- D'où viennent les données des **contrats apportés par les courtiers**, et qui les contrôle ?\n"
        "- Quel est le **calendrier** des remises trimestrielles et annuelles, et où sont les goulots d'étranglement ?\n"
        "- Qu'ont dit le dernier **rapport de la fonction actuarielle**, l'**audit interne**, les **commissaires "
        "aux comptes** et l'**ACPR** sur les données ?\n"
        "- Quels **projets informatiques** en cours touchent des données critiques ?\n"
        "- Quels outils sont disponibles : version de **SAS** (Enterprise Guide ?), accès **ODBC**, **Qlik Sense**, "
        "planificateur de tâches, outil de gestion de versions ?\n"
        "- Quelles sont les **attentes prioritaires** de mon responsable pour les 3 et 6 premiers mois ?")


# ====================================================================== L'assurance en clair
def _assurance(c: dict) -> None:
    st.header("L'assurance dommages, pour quelqu'un qui vient de la data")
    st.markdown(
        "**Le cycle d'un contrat, en 5 mots**\n\n"
        "1. **Prime émise** : ce que le client doit payer pour la période couverte par le contrat.\n"
        "2. **Prime acquise** : la part de cette prime qui correspond à la période déjà écoulée. Un contrat "
        "annuel signé le 1er juillet n'a « gagné » que la moitié de sa prime au 31 décembre.\n"
        "3. **Sinistre** : un dommage couvert. On retient trois dates : la **survenance** (le jour du dommage), "
        "la **déclaration** (le jour où l'assureur l'apprend), puis les **règlements** (les paiements).\n"
        "4. **Provision** : l'argent mis de côté pour ce qu'il reste à payer. Le gestionnaire estime chaque "
        "dossier (provision dossier) ; l'actuaire ajoute ce qui n'est pas encore connu, par exemple les sinistres "
        "déjà survenus mais pas encore déclarés.\n"
        "5. **Réassurance** : l'assureur s'assure lui-même auprès d'un réassureur et lui cède une part de ses "
        "risques (le **taux de cession**).")
    st.markdown(
        "**Le triangle, l'outil de base de l'actuaire**\n\n"
        "Un tableau où chaque ligne est une année de survenance et chaque colonne une année de développement. "
        "On y voit comment les paiements d'une année de sinistres s'étalent dans le temps, et on prolonge la "
        "tendance pour estimer ce qu'il reste à payer. C'est ce que contient l'état **S.19.01**. "
        "Une erreur de date de survenance range un sinistre dans la mauvaise ligne : c'est pour cela que la "
        "date de survenance est une donnée critique.")
    st.markdown(
        "**Pourquoi le BTP est particulier**\n\n"
        "- La **responsabilité décennale** couvre les constructeurs pendant **10 ans** après la réception des "
        "travaux. Des sinistres peuvent donc apparaître des années après la prime : les provisions sont "
        "importantes et longues à se dénouer.\n"
        "- La **dommages-ouvrage** permet au propriétaire d'être remboursé vite, avant de savoir qui est responsable.\n"
        "- Conséquence dans l'application : les provisions RC décennale pèsent "
        f"**{_p(c['donnees'].set_index('donnee_id')['sensibilite'].get('provisions_sinistres_RC_DECENNALE'), 1)}** "
        "du SCR fictif : c'est la donnée la plus surveillée.")
    st.markdown(
        "**Le courtage**\n\n"
        "Une partie des contrats peut être apportée par des **courtiers** (des intermédiaires). Leurs données "
        "arrivent alors de l'extérieur, dans leurs propres formats : ce sont des **données externes**, à "
        "contrôler à l'entrée comme les autres.")
    st.markdown(
        "**Solvabilité 2 en trois piliers**\n\n"
        "| Pilier | En clair | Exemples |\n|---|---|---|\n"
        "| 1. Chiffres | Combien de capital faut-il ? | Provisions (Best Estimate), SCR, MCR |\n"
        "| 2. Gouvernance | Comment l'assureur est-il piloté ? | ORSA, fonctions clés (actuarielle, risques, conformité, audit interne), **qualité des données** |\n"
        "| 3. Reporting | Que dit-on au régulateur et au public ? | QRT trimestriels et annuels, SFCR (public), RSR (régulateur) |\n")
    st.markdown(
        "**Les travaux actuariels, en une ligne chacun**\n\n"
        "- **Provisions techniques** : estimer ce qu'il reste à payer sur les sinistres.\n"
        "- **ORSA** : projeter la solvabilité sur plusieurs années, avec des scénarios défavorables.\n"
        "- **Tarification** : fixer le prix des contrats à partir de la sinistralité passée.\n"
        "- **Sinistralité grave** : suivre à part les très gros sinistres, qui faussent les moyennes.\n"
        "- **Réassurance** : choisir et vérifier ce qu'on cède au réassureur.\n"
        "- **Analyses de sensibilité** : mesurer de combien un résultat bouge quand une hypothèse bouge "
        "(c'est ce que fait l'application pour classer les données critiques).")
    st.caption("Dans tous ces travaux, l'équipe QDD fournit la même chose : des données dont on sait prouver "
               "qu'elles sont justes.")


# ====================================================================== Se former
def _se_former() -> None:
    st.header("SAS : de la base aux macros")
    st.markdown(
        "Ces exemples utilisent les vraies tables fictives du projet. Pour les essayer : créer un compte "
        "**SAS OnDemand for Academics** (gratuit pour apprendre), y déposer le projet et lancer "
        "`sas/99_executer.sas`, qui déclare la bibliothèque `SI` et y charge les tables.")
    st.code(SAS_DATA, language="sql")
    st.code(SAS_SQL, language="sql")
    st.code(SAS_MACRO, language="sql")
    st.markdown(
        "**Les réflexes à prendre**\n\n"
        "- **Lire le journal (log) après chaque exécution.** `ERROR` = arrêt, `WARNING` = à comprendre, "
        "`NOTE` = à lire : par exemple, une NOTE de conversion de type signale souvent un problème de données.\n"
        "- **Une macro par contrôle**, avec des paramètres : c'est ce qui permet d'automatiser. Modèle dans "
        "`sas/02_controles.sas`.\n"
        "- **Les dates sont des nombres** (jours depuis le 1er janvier 1960) : on les compare et on les "
        "soustrait directement. `INTCK('qtr', debut, fin)` compte les fins de trimestre entre deux dates.\n"
        "- **Ne jamais écrire un mot de passe dans un programme** : en entreprise, on passe par un DSN ODBC "
        "ou un `authdomain` (voir `sas/00_config.sas`).")

    st.header("De Power BI à Qlik Sense")
    st.markdown("Les deux outils font la même chose. Voici les équivalences pour transposer ce que vous savez déjà.")
    st.dataframe(pd.DataFrame(POWERBI_QLIK, columns=["Dans Power BI", "Dans Qlik Sense", "À savoir"]),
                 hide_index=True, width="stretch")
    st.caption("Pour pratiquer : le site de formation de Qlik propose des parcours en ligne ; vérifiez l'offre "
               "gratuite du moment.")

    st.header("SQL : ce que vous savez déjà sert directement")
    st.markdown(
        "Les 25 contrôles du projet sont écrits en SQL standard, sans fonctions exotiques "
        "(dossier `sql/controles/`, *Documentation → Code SAS / SQL*). Ils tournent tels quels dans PROC SQL. "
        "Un bon exercice : les lire dans l'ordre C01 → R06 → Q04 et, pour chacun, dire en une phrase "
        "quelle erreur il attrape.")


# ====================================================================== Calendrier
def _calendrier() -> None:
    st.header("Calendrier de préparation et de prise de poste")
    debut = st.date_input("Date de prise de poste", DATE_PRISE_DE_POSTE, format="DD/MM/YYYY")
    j = lambda n: debut + dt.timedelta(days=n)  # noqa: E731
    cloture = dt.date(debut.year, 12, 31)
    remise_trim, remise_ann = cloture + dt.timedelta(weeks=5), cloture + dt.timedelta(weeks=14)
    st.info(
        f"Le prochain arrêté annuel est le **{_j(cloture)}**. Les délais réglementaires de remise sont de "
        f"5 semaines pour les QRT trimestriels (vers le **{_j(remise_trim)}**) et de 14 semaines pour les QRT "
        f"annuels (vers le **{_j(remise_ann)}**). Le calendrier interne fixe des jalons plus tôt : à demander "
        "dès l'arrivée. Votre première clôture annuelle tombera donc pendant vos premiers mois : c'est le "
        "meilleur moment pour observer tout le circuit.", icon=":material/event:")

    etapes = [
        (f"Avant le premier jour (du {_j(j(-19))} au {_j(j(-1))})", True, [
            "Semaine 1 — **Comprendre le métier** : les sous-onglets « L'essentiel » et « L'assurance en clair », "
            "le parcours « Comprendre la méthode pas à pas » de l'*Atelier (révision)*, puis les QCM.",
            "Semaine 2 — **SAS** : créer le compte SAS OnDemand, lancer `sas/99_executer.sas`, lire le journal, "
            "refaire les exemples du sous-onglet « Se former », puis écrire une macro de contrôle à soi.",
            "Semaine 3 — **Qlik Sense** à partir de Power BI (tableau d'équivalences), et relecture du glossaire "
            "jusqu'à pouvoir expliquer la note QDD à voix haute en 2 minutes.",
        ]),
        (f"Semaines 1 et 2 : écouter et cartographier (du {_j(debut)} au {_j(j(13))})", False, [
            "Rencontrer : actuariat, fonction actuarielle, gestion des risques, comptabilité, gestion des contrats "
            "et des sinistres, informatique, contrôle interne.",
            "Récupérer l'existant : politique QDD, données critiques, contrôles en place, dictionnaire, cartographie "
            "des flux, calendrier des remises, dernier rapport de la fonction actuarielle, remarques d'audit.",
            "Obtenir les accès : SAS, bases de données (ODBC), Qlik, dossiers partagés.",
            "Ne rien changer encore : comprendre comment les choses se font et pourquoi.",
        ]),
        (f"Semaines 3 à 6 : faire l'état des lieux (du {_j(j(14))} au {_j(j(41))})", False, [
            "Recenser les contrôles existants au format du référentiel du projet "
            "(`referentiels/referentiel_controles.csv`) : qui, quoi, quand, quel seuil.",
            "Dessiner le lignage des données critiques et repérer les étapes à risque sans contrôle.",
            "Repérer **un** contrôle manuel, long et répétitif, et l'automatiser en SAS : premier gain visible.",
        ]),
        (f"Semaines 7 à 12 : première campagne réelle (du {_j(j(42))} au {_j(j(83))})", False, [
            f"Observer la clôture du {_j(cloture)} et la préparation des remises : noter chaque étape manuelle "
            "et le temps qu'elle prend.",
            "Lancer une campagne sur un périmètre restreint (par exemple une seule ligne d'activité).",
            "Ouvrir le registre des anomalies, avec un propriétaire et une échéance pour chacune.",
            "Publier un premier tableau de bord Qlik.",
            "Présenter les résultats en comité, avec la justification de chaque paramètre (seuil, tolérance, "
            "pénalité de retard).",
        ]),
    ]
    for titre, ouvert, points in etapes:
        with st.expander(titre, expanded=ouvert):
            st.markdown("\n".join(f"- {p}" for p in points))
    st.markdown(
        f"**Vers le {_j(j(90))} (3 mois), on devrait pouvoir montrer :** une liste validée des données critiques, "
        "un inventaire des contrôles, un premier contrôle automatisé, une première note QDD sur un périmètre réel, "
        "et un registre des anomalies suivi.")
    st.caption("Proposition à adapter avec votre responsable : ses priorités passent avant ce plan.")


# ====================================================================== Glossaire
def _glossaire() -> None:
    st.header("Les mots du métier, en clair")
    st.dataframe(pd.DataFrame(GLOSSAIRE, columns=["Mot", "En clair"]), hide_index=True, width="stretch")

    st.header("Ce que cette application n'est pas")
    st.markdown(
        "- **Les données sont fictives.** Elles servent à apprendre et à montrer la méthode. "
        "Les vraies données de l'entreprise ne doivent **jamais** être mises dans ce dépôt public.\n"
        "- **Le SCR est simplifié** et ne remplace pas le calcul réglementaire.\n"
        "- **Le code SAS n'a pas encore été exécuté** : il a été écrit et relu, et il faut le faire tourner une "
        "première fois (`sas/99_executer.sas`) pour le valider.\n"
        "- **Les paramètres** (seuil, tolérance, pénalité de retard) sont des valeurs d'exemple : en entreprise, "
        "chacun devra être justifié et validé.")
