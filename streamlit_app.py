"""Atelier QDD Solvabilité 2 — application Streamlit.

Navigation par menu latéral, en quatre rubriques :
  Pilotage QDD : Synthèse (tuiles cliquables + actions), Note & données, Contrôles, Anomalies, Lignes en anomalie,
                 Règles de contrôle, Lignage & dictionnaire
  Comprendre   : D'où sortent les chiffres, Guide terre à terre
  Se former    : SAS pratique, Révision (fiches, QCM, vrai ou faux), Atelier QDD
  Technique    : Code SAS / SQL
Le moteur Python tourne en direct sur le SI fictif ; la campagne et les paramètres se choisissent dans le menu.
Données 100 % fictives (assureur dommages BTP simulé).
"""
from __future__ import annotations

import tempfile
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

# Après une mise à jour en ligne, recharger tout le code du projet plutôt qu'un mélange ancien / nouveau
# (incident du 06/12/2026 : ImportError sur au_menu jusqu'au redémarrage de l'application).
from rechargement import recharger_si_mis_a_jour

recharger_si_mis_a_jour()

from qdd_s2.campagne import Config, lancer_campagnes
from qdd_s2.document_cadre import document_cadre
from qdd_s2.niveau2 import niveau2_par_campagne
from qdd_s2.moteur import Parametres
from qdd_s2.gouvernance import cycle_de_vie
from suivi_controles import afficher_suivi
from avancement import afficher as afficher_avancement
from assistant_qdd import afficher as afficher_assistant, cle_api
from fiche_assistant import afficher as afficher_fiche_assistant
from relances import afficher as afficher_relances
from comite import afficher as afficher_comite
from gain import afficher as afficher_gain
from constats_acpr import afficher as afficher_constats_acpr
from glossaire import afficher as afficher_glossaire
from statuts import legende as legende_statuts, tableau
from langue import LANGUES, t
from verification_sas import afficher as afficher_verification_sas
from passage_entreprise import afficher as afficher_passage_entreprise
from visite import afficher as afficher_visite
from qdd_s2.rapport_excel import ecrire_rapport
from exercices_sas import afficher_exercices
from noms_clair import point
from explications import (ETAPES_COURTES, LEGENDE_CONTROLES, LEGENDE_DONNEES, MODALITES, afficher_d_ou_sortent,
                          lire_axe, lire_variation)
from guide_terrain import afficher_guide
from assurance_style import appliquer_style, bandeau, comportement_interface, couleur_texte, entete_page
from chargement import SEUIL_VARIATION, execution as executer_controles, volumetrie
from assurance_feuille import afficher_feuille_de_route
from evaluation_projet import afficher as afficher_avis_projet
from securite import afficher as afficher_securite
from accueil import afficher as afficher_accueil
from sinistres_graves import afficher as afficher_graves
from avis_assistant import afficher_statistiques as afficher_stats_assistant
from ressources import afficher as afficher_ressources
from acces import PRIVEES, au_menu, est_dev, visible, zone_dev
from operations_qdd.ui import afficher_diagnostic, afficher_impact, afficher_resolution, afficher_dossier
from lignes_anomalie import afficher_lignes, afficher_regles, lignes as lignes_en_anomalie, referentiel
from synthese import tuiles
from assurance_synthese import afficher_synthese
from scripts.generer_donnees_btp import generer

RACINE = Path(__file__).parent
st.set_page_config(page_title="Atelier QDD Solvabilité 2", page_icon=":material/verified_user:", layout="wide")


@st.cache_resource
def base_fictive() -> Path:
    # le nom porte l'empreinte du générateur : toute évolution du SI fictif force une régénération
    import hashlib
    emp = hashlib.sha256((RACINE / "scripts" / "generer_donnees_btp.py").read_bytes()).hexdigest()[:10]
    chemin = Path(tempfile.gettempdir()) / f"btp_fictif_{emp}.duckdb"
    if not chemin.exists():
        generer(chemin)
    return chemin


@st.cache_data(show_spinner=False)
def campagnes(seuil, dscr, coef, degradation, ecart, montant):
    p = Parametres(seuil_significativite=seuil, delta_scr_max=dscr, coef_degradation=coef,
                   methode_degradation=degradation)
    cfg = Config(base=base_fictive(), methode_ecart=ecart, ponderation_montant=montant, params=p)
    camps, var = lancer_campagnes(cfg)
    n2 = niveau2_par_campagne(camps, cfg.referentiels)
    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
        ecrire_rapport(camps, var, f.name)
        xlsx = Path(f.name).read_bytes()
    out = []
    for c, niv2 in zip(camps, n2):
        ev = c.evaluation
        out.append({"campagne": c.campagne, "date": c.date_arrete, "scr": c.scr_ref, "ind": ev.indicateurs,
                    "donnees": ev.donnees.reset_index().rename(columns={"index": "donnee_id"}),
                    "controles": ev.controles,
                    "axes": {a: ev.par_axe(a).reset_index() for a in ("maille", "etape", "criteres", "responsable")},
                    "sens": c.sensibilites.reset_index(), "gouv": c.gouvernance,
                    "couverture": c.couverture, "registre": c.registre, "journal": c.journal,
                    "params": ev.params, "niveau2": niv2,
                    "document_cadre": document_cadre(c, cfg.referentiels, cfg.choc_sensibilite)})
    return out, var, xlsx


@st.cache_data(show_spinner=False)
def lignes_cache(base: str, arrete: str) -> pd.DataFrame:
    return lignes_en_anomalie(base, arrete)


@st.cache_data(show_spinner=False)
def execution_cache(base: str, arrete: str) -> pd.DataFrame:
    return executer_controles(base, arrete, referentiel())


def pct(x, d=2):
    return "—" if x is None or pd.isna(x) else f"{x * 100:.{d}f} %".replace(".", ",")


COULEUR = {"vert": "background-color:#DCF1E4;color:#22744A", "orange": "background-color:#FBEBCB;color:#9C6400",
           "rouge": "background-color:#F8DEDE;color:#AD3030;font-weight:600"}

# page -> (rubrique, titre, icône, description)
PAGES = {
    "synthese": ("Pilotage QDD", "Synthèse", ":material/dashboard:", "Tout l'état de la campagne en un écran. Cliquez sur ↗ pour le détail."),
    "donnees": ("Pilotage QDD", "Note & données", ":material/monitoring:", "La note de chaque donnée, pourquoi elle a bougé et où sont les écarts."),
    "controles": ("Pilotage QDD", "Contrôles", ":material/fact_check:", "Liste de suivi : exécution, résultat, échéance et durée de chaque point de contrôle."),
    "anomalies": ("Pilotage QDD", "Anomalies", ":material/flag:", "Le registre : qui doit corriger quoi, pour quand."),
    "relances": ("Pilotage QDD", "Relances", ":material/campaign:",
                 "Pour chaque responsable : ce qui lui revient, et le message prêt à envoyer."),
    "lignes": ("Pilotage QDD", "Lignes en anomalie", ":material/table_rows:",
               "Chaque ligne en erreur, contrôle par contrôle : quoi corriger, exactement."),
    "graves": ("Pilotage QDD", "Sinistralité grave", ":material/priority_high:",
               "Les gros dossiers de sinistres, vérifiés un par un."),
    "regles": ("Pilotage QDD", "Règles de contrôle", ":material/rule:",
               "Le catalogue des 25 contrôles : famille, message, responsable, état dans la campagne."),
    "lignage": ("Pilotage QDD", "Lignage & dictionnaire", ":material/account_tree:",
                "Le trajet des données, les étapes sans contrôle, la carte d'identité de chaque donnée."),
    "catalogue": ("Pilotage QDD", "Catalogue des rapports", ":material/manage_search:",
                  "Trouver le rapport qui exporte ce que vous cherchez, avec ses paramètres et son lien."),
    "chargement": ("Exploitation", "Chargement & exécution", ":material/settings:",
                   "Les données sont-elles bien arrivées, et chaque contrôle a-t-il pu tourner ?"),
    "projet": ("Exploitation", "Avis QDD sur un projet", ":material/rocket_launch:",
               "Ce qu'un projet informatique touche dans le dispositif QDD, et ce que sa recette doit prouver."),
    "resolution": ("Exploitation", "Atelier de résolution", ":material/build:", "Correction sur copie, recontrôle réel et validation déclarative sur données fictives."),
    "dossier": ("Exploitation", "Dossier de campagne", ":material/folder:", "Preuves, résultats, règles et pièces manquantes de la campagne."),
    "verif_sas": ("Exploitation", "Vérification SAS", ":material/verified:",
                  "La même campagne calculée par la chaîne SAS, comparée valeur par valeur au moteur Python."),
    "assistant": ("Assistant IA", "Assistant QDD", ":material/smart_toy:",
                  "Deux assistants, chacun sa spécialité : choisissez le vôtre, puis posez votre question."),
    "stats_assistant": ("Assistant IA", "Statistiques de l'assistant", ":material/insights:",
                        "Les avis des visiteurs sur les réponses : satisfaction, raisons, commentaires."),
    "fiche_assistant": ("Assistant IA", "Fiche de l'assistant", ":material/description:",
                        "Ce qu'il fait et ne fait pas, ce qu'il lit, son budget et ses nouveautés."),
    "feuille": ("Évolutions", "Feuille de route", ":material/route:",
                "Ce qui reste à faire, ce qui attend une décision, et ce qui a été fait."),
    "ressources": ("Évolutions", "Ressources du projet", ":material/hub:",
                   "Toutes les consoles et outils qui font tourner l'application, au même endroit."),
    "accueil": ("À propos", "À propos du projet", ":material/info:",
                "Le projet et son auteur, en une minute."),
    "comprendre": ("Comprendre", "D'où sortent les chiffres", ":material/calculate:", "Le calcul pas à pas, sur les vrais chiffres."),
    "guide": ("Comprendre", "Guide terre à terre", ":material/explore:", "Le métier et les chiffres, sans jargon."),
    "glossaire": ("Comprendre", "Glossaire", ":material/dictionary:", "Tous les mots du métier et de l'application, en clair."),
    "acpr": ("Comprendre", "Constats de l'ACPR", ":material/gavel:",
             "Ce que l'ACPR relève le plus souvent, sources à l'appui, et ce que l'application couvre."),
    "visite": ("Comprendre", "Visite de l'application", ":material/map:", "Chaque page en une ligne : à quoi elle sert, quand l'ouvrir."),
    "sas": ("Se former", "SAS pratique", ":material/school:", "13 exercices progressifs, corrigés, avec le résultat attendu."),
    "revision": ("Se former", "Révision : fiches, QCM, vrai ou faux", ":material/quiz:",
                 "Fiches résumées, QCM et vrai ou faux, dont une partie sur la clôture annuelle et la remise des états."),
    "atelier": ("Se former", "Atelier QDD", ":material/science:", "Résolution fictive et atelier de révision conservé."),
    "entreprise": ("Technique", "Mise en place en entreprise", ":material/business_center:",
                   "Ce qu'il faut changer une fois, puis faire chaque trimestre, pour faire tourner la chaîne SAS sur les vraies données."),
    "securite": ("Technique", "Sécurité et passage en entreprise", ":material/shield_lock:",
                 "Ce qui protège le site public, ce qu'il ne fait pas, et ce que la version entreprise apportera."),
    "code": ("Technique", "Code SAS / SQL", ":material/terminal:", "La version production en SAS / PROC SQL et les 25 contrôles SQL."),
}

MARQUE_SVG = ('<svg width="22" height="22" viewBox="0 0 24 24" fill="#0E5A69" style="vertical-align:-4px;margin-right:6px">'
              '<path d="M12 1 3 5v6c0 5.6 3.8 10.7 9 12 5.2-1.3 9-6.4 9-12V5l-9-4zm-2 16-4-4 1.4-1.4L10 14.2l6.6-6.6L18 9l-8 8z"/>'
              '</svg>')
DOC = {"Comprendre", "Se former", "Technique"}  # rubriques rangées sous le bouton « Documentation »

if "page" not in st.session_state:
    from assistant_qdd import page_initiale
    try:
        _cookies = dict(st.context.cookies)
    except Exception:  # noqa: BLE001 — hors navigateur (tests)
        _cookies = {}
    demandee = page_initiale(st.query_params.get("page"), _cookies)
    st.session_state["page"] = demandee if demandee in PAGES else "synthese"
if not visible(st.session_state["page"]):  # page de développement demandée par un visiteur
    st.session_state["page"] = "synthese"


def aller(page: str, **etat) -> None:
    """Change de page (depuis un bouton d'action) en préparant éventuellement des filtres."""
    st.session_state.update(etat)
    st.session_state["page"] = page if visible(page) else "synthese"
    st.rerun()


def _choisir(page: str) -> None:
    st.session_state["page"] = page
    st.session_state["_fermer_menu"] = True  # sur téléphone, le menu se referme pour montrer la page choisie


if "langue" not in st.session_state:  # français par défaut ; ?lang=en pour partager un lien en anglais
    st.session_state["langue"] = "en" if st.query_params.get("lang") == "en" else "fr"
appliquer_style()

# ---------------------------------------------------------------- menu latéral
with st.sidebar:
    st.markdown('<div class="qdd-marque">' + MARQUE_SVG + 'Atelier QDD<span>' + t('Solvabilité 2 · données fictives') + '</span></div>',
                unsafe_allow_html=True)
    st.segmented_control("Langue · Language", list(LANGUES), format_func=LANGUES.get, key="langue",
                         label_visibility="collapsed")
    campagne_slot = st.container()
    en_doc = PAGES[st.session_state["page"]][0] in DOC
    if en_doc:
        st.markdown("#### :material/menu_book: " + t("Documentation"))
        st.button(t("Retour à l'atelier QDD"), key="menu_retour", on_click=_choisir, args=("synthese",),
                  width="stretch", type="secondary", icon=":material/arrow_back:")
    rubrique = None
    for cle, (rub, titre, icone, _) in PAGES.items():
        if (rub in DOC) != en_doc or not au_menu(cle):
            continue
        if rub != rubrique:
            st.markdown(f'<div class="qdd-rubrique">{t(rub)}</div>', unsafe_allow_html=True)
            rubrique = rub
        st.button(t(titre), key=f"menu_{cle}", on_click=_choisir, args=(cle,), width="stretch", icon=icone,
                  type="primary" if st.session_state["page"] == cle else "tertiary")
    if not en_doc:
        st.divider()
        st.button(t("Documentation"), key="menu_documentation", on_click=_choisir, args=("guide",), width="stretch",
                  type="secondary", icon=":material/menu_book:", help="Comprendre (guide, explication des chiffres), se former (SAS, atelier) et "
                                         "code technique.")
    st.divider()
    # valeurs de référence ; seul l'espace développement permet de les changer
    seuil, dscr, coef, degradation, ecart, montant = 0.01, 0.005, 0.05, "simple", "memoire", True
    if est_dev():
        with st.expander(t("Paramètres de la méthode"), icon=":material/tune:"):
            st.caption("Les valeurs par défaut redonnent les chiffres de référence.")
            seuil = st.number_input("Seuil de significativité (%)", 0.1, 20.0, 1.0, 0.1) / 100
            dscr = st.number_input("ΔSCR max par donnée (%)", 0.0, 20.0, 0.5, 0.05) / 100
            coef = st.number_input("Coefficient de dégradation (%)", 0.0, 100.0, 5.0, 1.0) / 100
            degradation = st.radio("Dégradation", ["simple", "composee"],
                                   format_func={"simple": "Simple", "composee": "Composée"}.get, horizontal=True)
            ecart = st.radio("Écart de rapprochement", ["memoire", "symetrique"],
                             format_func={"memoire": "Mémoire (max/min − 1)", "symetrique": "Symétrique borné"}.get)
            montant = st.toggle("Ratio d'anomalies pondéré en montant", value=True)
            st.caption("Contrôle de cohérence (éq. 12) : ΔSCR max doit rester sous le seuil.")
    zone_dev()
    comportement_interface(st.session_state.pop("_fermer_menu", False))

PAGES_VISIBLES = {k: v for k, v in PAGES.items() if au_menu(k)}
page = st.session_state["page"]
st.query_params["page"] = page
if page != "catalogue":  # paramètres d'un rapport ouvert : inutiles ailleurs
    for _k in [k for k in st.query_params if k not in ("page", "lang")]:
        del st.query_params[_k]
if st.session_state.get("langue") == "en":
    st.query_params["lang"] = "en"
elif "lang" in st.query_params:
    del st.query_params["lang"]

if dscr >= seuil:
    st.error(f"Paramètres incohérents : ΔSCR max ({pct(dscr)}) doit être inférieur au seuil de significativité "
             f"({pct(seuil)}) — éq. 12.")
    st.stop()

# Message d'attente explicite (retour d'un visiteur, 09/12/2026 : environ 30 s à la première ouverture, sans
# savoir pourquoi). Au premier passage, la base fictive est créée puis les 3 campagnes calculées ; ensuite, le
# résultat est gardé en mémoire et les pages s'ouvrent en quelques secondes.
with st.spinner(t("Calcul des 3 campagnes (et, à la première ouverture, création des données fictives). Cela peut "
                  "prendre une demi-minute ; les pages suivantes s'ouvrent ensuite en quelques secondes."), show_time=True):
    camps, var, xlsx = campagnes(seuil, dscr, coef, degradation, ecart, montant)
noms = [f"{c['campagne']} · {pd.Timestamp(c['date']):%d/%m/%Y}" for c in camps]
with campagne_slot:
    choix = st.selectbox(t("Campagne affichée"), noms, index=len(noms) - 1, key="campagne")
k = noms.index(choix)
c, prev = camps[k], camps[k - 1] if k > 0 else None

rub, titre, icone, description = PAGES[page]
if page == "synthese":
    bandeau(c["campagne"], pd.Timestamp(c["date"]))
elif page == "accueil":
    pass  # la page d'accueil a son propre en-tête (forme de la fiche de l'assistant), traduit
else:
    entete_page(t(rub), t(titre), t(description), f"{t('Campagne')} {c['campagne']} · {pd.Timestamp(c['date']):%d/%m/%Y}",
                c["campagne"], pd.Timestamp(c["date"]))
    if st.session_state.get("langue") == "en":
        st.caption(":material/translate: " + t("Contenu détaillé de cette page en français ; l'anglais couvre le menu, "
                                               "les en-têtes, la Synthèse et les statuts."))


# ================================================================ pages
def _contexte(camp: dict, precedente: dict | None):
    base = str(base_fictive())
    return (lignes_cache(base, camp["date"]), volumetrie(camp, precedente), execution_cache(base, camp["date"]))


def page_synthese() -> None:
    lig, vol, exe = _contexte(c, prev)
    precedentes = None
    if prev is not None:
        avant = camps[k - 2] if k >= 2 else None
        precedentes = tuiles(prev, avant, *_contexte(prev, avant))
    afficher_synthese(c, prev, xlsx, aller, lig, vol, exe, precedentes, base=base_fictive(), methode={"methode_ecart": ecart, "ponderation_montant": montant})


def page_chargement() -> None:
    _, vol, exe = _contexte(c, prev)
    st.subheader("Volumétrie des tables sources")
    st.markdown(
        f"Avant de lire un résultat, on vérifie que les données sont **arrivées entières**. Une table vide est "
        f"**bloquante**. Une table dont le nombre de lignes varie de plus de **{SEUIL_VARIATION * 100:.0f} %** depuis le "
        "trimestre précédent est **à expliquer** avant toute conclusion. Pour les petites tables (moins de 50 lignes, "
        "une par segment ou par poste), tout changement du nombre de lignes est à expliquer.")
    tableau(vol, formats={"Variation": lambda v: "—" if pd.isna(v) else f"{v:+.1%}".replace(".", ",")},
            hide_index=True, width="stretch")
    with st.expander("Pourquoi un seuil de 10 % ?"):
        st.markdown(
            "- **Ce qui est normal** : sur le SI fictif, d'un trimestre à l'autre, les tables bougent d'au plus "
            "**+1,2 %** (portefeuille stable : affaires nouvelles moins résiliations).\n"
            "- **Ce qu'on veut attraper** : un chargement partiel ou doublé — un segment manquant, un mois oublié, un "
            "filtre en trop. Ces incidents font bouger les volumes de bien plus de 10 %.\n"
            "- **Le compromis** : 10 %, c'est plus de huit fois la variation normale, donc **pas de fausse alerte**, "
            "tout en restant assez bas pour voir un vrai incident.\n"
            "- **En entreprise** : recalibrer sur l'historique réel (la plus forte variation observée sur 8 trimestres, "
            "plus une marge), le justifier dans la politique QDD, et prévoir un seuil propre aux tables saisonnières.")
    st.subheader("Exécution des contrôles")
    st.caption("Chaque requête de contrôle est rejouée sur les données de l'arrêté. Un contrôle en échec technique ne "
               "dit rien de la qualité : ce n'est ni une anomalie, ni un résultat conforme.")
    tableau(exe, hide_index=True, width="stretch")
    st.subheader("Journal d'exécution (piste d'audit)")
    st.json(c["journal"], expanded=False)


def page_donnees() -> None:
    st.subheader("Les données et leur note")
    d = c["donnees"][["libelle", "donnee_id", "proprietaire", "sensibilite", "critique", "note", "note_min",
                      "statut", "criteres_couverts", "nb_controles"]].sort_values(
        ["critique", "sensibilite"], ascending=False)
    legende_statuts()
    tableau(
        d, formats={"sensibilite": pct, "note": pct, "note_min": pct},
        hide_index=True, width="stretch",
        column_config={"libelle": "Donnée", "donnee_id": "Identifiant", "proprietaire": "Propriétaire",
                       "sensibilite": "Sensibilité SCR", "critique": "Critique", "note": "Note QDD",
                       "note_min": "Note min", "statut": "Statut", "criteres_couverts": "E/X/P",
                       "nb_controles": "Contrôles"})
    st.caption(LEGENDE_DONNEES)

    st.subheader("Pourquoi la note a bougé depuis la campagne précédente")
    debut, fin = var["note"].iloc[0], var["note"].iloc[-1]
    st.markdown(f"**{pct(debut)}** (N-1) → **{pct(fin)}** (N) : **{(fin - debut) * 100:+.2f} point**".replace(".", ","))
    v = var[var["impact"].notna() & (var["impact"].abs() > 1e-6)].copy()
    v["cause"] = v["etape"].map(ETAPES_COURTES).fillna(v["etape"])
    v["points"] = v["impact"] * 100
    v["sens"] = v["points"].map(lambda x: "Hausse" if x >= 0 else "Baisse")
    v["texte"] = v["points"].map(lambda x: f"{x:+.2f} pt".replace(".", ","))
    ordre = v.reindex(v["points"].abs().sort_values(ascending=False).index)["cause"].tolist()
    base = alt.Chart(v).encode(y=alt.Y("cause:N", sort=ordre, title=None,
                                       axis=alt.Axis(labelLimit=320, labelFontSize=13, labelOverlap=False),
                                       scale=alt.Scale(paddingInner=0.35)))
    bornes = [min(0.0, v["points"].min()) * 1.35, max(0.0, v["points"].max()) * 1.35]  # place pour les étiquettes
    barres = base.mark_bar(cornerRadius=4).encode(
        x=alt.X("points:Q", title="Effet sur la note (points)", scale=alt.Scale(domain=bornes, nice=False),
                axis=alt.Axis(format="+.2f", grid=True, tickCount=6)),
        color=alt.Color("sens:N", scale=alt.Scale(domain=["Hausse", "Baisse"], range=["#22744A", "#AD3030"]),
                        legend=None),
        tooltip=[alt.Tooltip("cause:N", title="Cause"), alt.Tooltip("texte:N", title="Effet")])
    etiquettes = (base.transform_filter("datum.points < 0").mark_text(align="right", dx=-6, fontSize=13, color=couleur_texte())
                  .encode(x="points:Q", text="texte:N")
                  + base.transform_filter("datum.points >= 0").mark_text(align="left", dx=6, fontSize=13, color=couleur_texte())
                  .encode(x="points:Q", text="texte:N"))
    zero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color="#566370").encode(x="x:Q")
    st.altair_chart((barres + etiquettes + zero).properties(height=alt.Step(44)), width="stretch")
    st.info(lire_variation(var), icon=":material/menu_book:")

    st.subheader("Où sont les problèmes ? Écart au minimum, par groupe")
    axe = st.selectbox("Regrouper par", ["maille", "etape", "criteres", "responsable"],
                       format_func={"maille": "Segment / classe d'actif", "etape": "Étape de la chaîne",
                                    "criteres": "Critère de qualité", "responsable": "Responsable"}.get)
    a = c["axes"][axe].rename(columns={axe: "modalite"}).dropna(subset=["note"])
    a["groupe"] = a["modalite"].map(lambda x: MODALITES.get(x, x))
    a["points"] = a["ecart_objectif"] * 100
    a["statut"] = a.apply(lambda r: "Au-dessus du minimum" if r.note >= r.note_min else
                          ("Juste en dessous" if r.note >= r.note_min - 0.02 else "Nettement en dessous"), axis=1)
    a["texte"] = a["points"].map(lambda x: f"{x:+.2f} pt".replace(".", ","))
    a["note_txt"], a["min_txt"] = a["note"].map(pct), a["note_min"].map(pct)
    base = alt.Chart(a).encode(y=alt.Y("groupe:N", sort=a.sort_values("points")["groupe"].tolist(), title=None,
                                       axis=alt.Axis(labelLimit=320, labelFontSize=13, labelOverlap=False),
                                       scale=alt.Scale(paddingInner=0.35)))
    barres = base.mark_bar(cornerRadius=4).encode(
        x=alt.X("points:Q", title="Note − note minimum (points)", axis=alt.Axis(format="+.1f")),
        color=alt.Color("statut:N", scale=alt.Scale(domain=["Au-dessus du minimum", "Juste en dessous",
                                                            "Nettement en dessous"],
                                                    range=["#22744A", "#C98A10", "#AD3030"]),
                        legend=alt.Legend(title=None, orient="top")),
        tooltip=[alt.Tooltip("groupe:N", title="Groupe"), alt.Tooltip("note_txt:N", title="Note"),
                 alt.Tooltip("min_txt:N", title="Minimum"), alt.Tooltip("texte:N", title="Écart")])
    etiquettes = (base.transform_filter("datum.points >= 0").mark_text(align="left", dx=6, fontSize=12, color=couleur_texte())
                  .encode(x="points:Q", text="texte:N")
                  + base.transform_filter("datum.points < 0").mark_text(align="right", dx=-6, fontSize=12, color=couleur_texte())
                  .encode(x="points:Q", text="texte:N"))
    st.altair_chart((barres + etiquettes + zero).properties(height=alt.Step(40)), width="stretch")
    st.info(lire_axe(a, axe), icon=":material/menu_book:")

    with st.expander("Sensibilités du SCR et test de linéarité"):
        s = c["sens"]
        st.dataframe(s.style.format({col: pct for col in s.columns if col.startswith("s") or col == "non_linearite"}),
                     hide_index=True, width="stretch")
        st.caption(
            f"SCR (formule standard simplifiée, non réglementaire) : {c['scr']:.1f} M€. ".replace(".", ",", 1)
            + "**Lire le tableau.** *valeur* : le montant de la donnée (M€, ou taux pour la cession). *sensibilite* : "
            "on augmente la donnée de 15 % et on mesure de combien le SCR bouge (en %), puis on divise par 15 %. "
            "Les colonnes *s_choc_…* refont le calcul avec d'autres chocs (−15 %, +5 %, +30 %) : si elles restent "
            "proches, la sensibilité est fiable (*lineaire* = vrai). Au-delà de 10 % d'écart (*non_linearite*), "
            "il faut la manier avec prudence.")
    st.divider()
    afficher_gain(c, c["params"])
    st.download_button("Rapport Excel de la campagne", xlsx, icon=":material/download:", file_name="rapport_qdd.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


def page_controles() -> None:
    afficher_avancement(c)
    afficher_suivi(c, execution_cache(str(base_fictive()), c["date"]), aller, COULEUR, camps[:k + 1])
    _niveau2()
    with st.expander("Tableau technique (toutes les colonnes du moteur)"):
        _tableau_technique()


def _niveau2() -> None:
    """Contrôle de niveau 2 : constats calculés sur le dispositif lui-même (qdd_s2/niveau2.py)."""
    n2 = c["niveau2"]
    st.markdown(f"#### {t('Contrôle de niveau 2')}")
    st.caption("Les contrôles de niveau 1 sont-ils complets, à jour et bien placés ? Chaque ligne applique une règle "
               "écrite aux référentiels et aux résultats des campagnes ; aucune note d'« efficacité » n'est inventée. "
               "« À revoir » signale un contrôle à réexaminer, pas une défaillance.")
    vue = n2.rename(columns={"indicateur": "Indicateur", "valeur": "Valeur", "nb_ecarts": "Écarts",
                             "statut": "Statut", "regle": "Règle", "detail": "Détail"})
    tableau(vue[["Indicateur", "Valeur", "Écarts", "Statut", "Règle", "Détail"]], hide_index=True, width="stretch")
    st.download_button("Exporter le contrôle de niveau 2 (CSV)", icon=":material/download:",
                       data=n2.to_csv(index=False, sep=";").encode("utf-8-sig"),
                       file_name=f"controle_niveau2_{c['campagne']}.csv", mime="text/csv", key="niveau2_csv")


def _tableau_technique() -> None:
    ctrl = c["controles"]
    cols = ["controle_id", "libelle", "donnee_id", "etape", "responsable", "resultat_brut", "anteriorite",
            "resultat", "seuil", "statut", "detail"]
    tableau(ctrl[cols].assign(controle_id=ctrl["controle_id"].map(point)), formats={"resultat_brut": pct, "resultat": pct, "seuil": pct}, hide_index=True, width="stretch")
    st.caption(LEGENDE_CONTROLES)


def page_anomalies() -> None:
    reg = c["registre"]
    st.markdown("#### Cycle de vie du registre")
    cycle = cycle_de_vie(reg, [(x["campagne"], x["date"]) for x in camps[:k + 1]])
    st.dataframe(cycle, hide_index=True, width="content")
    st.caption("Une anomalie naît quand un contrôle passe sous son seuil ; elle devient « Récurrente » si elle est "
               "encore là à la campagne suivante ; elle est clôturée quand le contrôle est refait et revient au vert. "
               "Les clôtures datent de leur campagne : filtrez sur « Clôturée » pour les voir.")
    st.markdown("#### Registre")
    f1, f2 = st.columns(2)
    statuts = f1.multiselect("Statut", ["Ouverte", "Récurrente", "Clôturée"], default=["Ouverte", "Récurrente"])
    gravites = f2.multiselect("Gravité", sorted(reg["gravite"].dropna().unique()), placeholder="Toutes")
    vue = reg[reg["statut"].isin(statuts)] if statuts else reg
    if gravites:
        vue = vue[vue["gravite"].isin(gravites)]
    st.caption(f"{len(vue)} anomalie(s) affichée(s) sur {len(reg)}. « Récurrente » : déjà présente à la campagne "
               "précédente. Une anomalie se clôture quand le contrôle est refait à temps et revient au vert.")
    vue_aff = vue.assign(objet=vue["objet"].map(point), **{col: pd.to_datetime(vue[col]).dt.strftime("%d/%m/%Y").fillna("")
                            for col in ("echeance", "date_detection", "date_cloture")})
    tableau(vue_aff, hide_index=True, width="stretch",
            column_order=["anomalie_id", "statut", "gravite", "libelle", "proprietaire", "echeance", "type",
                          "objet", "donnee_id", "constat", "action_attendue", "campagne_detection", "date_detection",
                          "nb_campagnes", "derniere_campagne", "date_cloture"],
            column_config={"anomalie_id": "Anomalie", "statut": "Statut", "gravite": "Gravité", "libelle": "Libellé",
                           "proprietaire": "Propriétaire", "echeance": "Échéance", "type": "Type", "objet": "Objet",
                           "donnee_id": "Donnée", "constat": "Constat", "action_attendue": "Action attendue",
                           "campagne_detection": "Détectée en", "date_detection": "Détectée le",
                           "nb_campagnes": "Campagnes", "derniere_campagne": "Dernière campagne",
                           "date_cloture": "Clôturée le"})
    st.download_button("Exporter ces anomalies (CSV)", icon=":material/download:", data=vue.to_csv(index=False, sep=";").encode("utf-8-sig"),
                       file_name=f"anomalies_{c['campagne']}.csv", mime="text/csv")


def page_lignage() -> None:
    afficher_impact(c)
    st.subheader("Lignage et couverture des zones de risque")
    cv = c["couverture"]
    seul = st.toggle("Seulement les zones de risque non couvertes (données critiques)", value=True)
    if seul:
        cv = cv[cv["zone_risque"] & cv["critique"] & ~cv["couvert"]]
    if seul and cv.empty:
        st.success("Toutes les zones de risque des données critiques sont couvertes par au moins un contrôle. "
                   "Désactivez le filtre pour voir chaque passage et ses contrôles.", icon=":material/verified:")
    else:
            st.dataframe(cv[["donnee_id", "ordre", "flux_id", "systeme_source", "systeme_cible", "traitement", "mode",
                         "couvert", "controles", "proprietaire"]], hide_index=True, width="stretch")
    st.subheader("Dictionnaire des données")
    st.dataframe(c["donnees"][["donnee_id", "libelle", "proprietaire", "regle_gestion", "format_attendu",
                               "etats_qrt", "frequence_maj", "critique"]], hide_index=True, width="stretch")
    st.subheader("Journal d'exécution (piste d'audit)")
    st.json(c["journal"], expanded=False)


def _page_revision_html() -> None:
    html = (RACINE / "app" / "atelier_qdd_s2.html").read_text(encoding="utf-8")
    page_html = ('<!doctype html><html lang="fr"><head><meta charset="utf-8">'
                 '<meta name="viewport" content="width=device-width,initial-scale=1">'
                 '<style>[hidden]{display:none!important}</style></head><body>' + html + "</body></html>")
    st.iframe(page_html, height=1500)


def page_revision() -> None:
    """Fiches, QCM et vrai ou faux, en page à part de « Se former » (retour du propriétaire, 08/12/2026 : rangée depuis
    le 30/11 derrière un bouton de l'Atelier QDD, il ne la retrouvait plus). Espace développement seulement."""
    st.caption("Ouvrez l'onglet Fiches, QCM ou Vrai / faux en haut de l'atelier ; la partie « Clôture annuelle » "
               "prépare l'arrêté du 31/12 et la remise des états.")
    _page_revision_html()


def page_atelier() -> None:
    mode = st.radio("Espace de travail", ["Résolution QDD", "Révision historique"], horizontal=True)
    if mode == "Résolution QDD":
        afficher_resolution(c, base_fictive(), {"methode_ecart": ecart, "ponderation_montant": montant})
        return
    _page_revision_html()


def page_code() -> None:
    st.markdown("**La version production est en SAS / PROC SQL.** Le Python sert de référence testée ; "
                "le SAS reprend les mêmes formules (voir `sas/README_SAS.md`).")
    sas = sorted((RACINE / "sas").glob("*.sas")) + [RACINE / "app" / "chargement_qdd.qvs"]
    fichier = st.selectbox("Programme SAS", sas, format_func=lambda p: p.name)
    st.code(fichier.read_text(encoding="utf-8"), language="sql", line_numbers=True)
    st.divider()
    sql = sorted((RACINE / "sql" / "controles").glob("*.sql"))
    q = st.selectbox("Contrôle SQL (ANSI, testé sur DuckDB)", sql, format_func=lambda p: p.stem)
    st.code(q.read_text(encoding="utf-8"), language="sql")


RENDUS = {
    "resolution": lambda: afficher_resolution(c, base_fictive(), {"methode_ecart": ecart, "ponderation_montant": montant}),
    "dossier": lambda: afficher_comite(c, prev, var if k == len(camps) - 1 else None) or afficher_dossier(c, prev, *_contexte(c, prev), xlsx, base_fictive(), {"methode_ecart": ecart, "ponderation_montant": montant}, ouvert=True),
    "synthese": page_synthese,
    "accueil": lambda: afficher_accueil(c, aller, PAGES_VISIBLES),
    "chargement": page_chargement,
    "projet": lambda: afficher_avis_projet(c),
    "verif_sas": afficher_verification_sas,
    "feuille": afficher_feuille_de_route,
    "ressources": afficher_ressources,
    "relances": lambda: afficher_relances(c),
    "assistant": lambda: afficher_assistant(c, camps[:k + 1], var, base_fictive()),
    "fiche_assistant": lambda: afficher_fiche_assistant(aller, bool(cle_api())),
    "stats_assistant": afficher_stats_assistant,
    "lignes": lambda: afficher_lignes(c, base_fictive()),
    "graves": lambda: afficher_graves(c, base_fictive(), aller),
    "regles": lambda: afficher_regles(c, base_fictive()),
    "donnees": page_donnees,
    "controles": page_controles,
    "anomalies": page_anomalies,
    "lignage": page_lignage,
    "catalogue": lambda: __import__("catalogue_rapports").afficher(c, base_fictive()),
    "comprendre": lambda: afficher_d_ou_sortent(c),
    "guide": lambda: afficher_guide(c, var),
    "sas": afficher_exercices,
    "revision": page_revision,
    "atelier": page_atelier,
    "code": page_code,
    "visite": lambda: afficher_visite(PAGES_VISIBLES, aller),
    "acpr": lambda: afficher_constats_acpr(c, aller, PAGES_VISIBLES),
    "glossaire": lambda: afficher_glossaire(aller, PAGES),
    "entreprise": afficher_passage_entreprise,
    "securite": afficher_securite,
}
RENDUS[page]()

# Pied de page unique : aide, charte et auteur au même endroit (retour d'une bêta-testeuse, 04/12/2026). L'aide
# s'ouvre dans une fenêtre par-dessus la page : on la referme et l'on retrouve son travail (retour du 06/12/2026).
if page != "accueil":
    from pied_page import afficher as afficher_pied
    afficher_pied(_choisir, t, PAGES_VISIBLES, page_courante=page, rendus=RENDUS)
