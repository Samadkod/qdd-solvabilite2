"""Langue de l'interface : français par défaut, anglais pour la navigation, les en-têtes, la Synthèse et les statuts.

Le contenu détaillé (guide, explications pas à pas, exercices SAS, documentation) reste en français ; une ligne
le signale sur chaque page en mode anglais. t(texte) renvoie la traduction anglaise si elle existe, sinon le
texte français : un oubli de traduction affiche du français, jamais une erreur.
"""
from __future__ import annotations

import re

LANGUES = {"fr": "Français", "en": "English"}

EN = {
    "Calcul des 3 campagnes (et, à la première ouverture, création des données fictives). Cela peut prendre une "
    "demi-minute ; les pages suivantes s'ouvrent ensuite en quelques secondes.":
        "Computing the 3 campaigns (and, on first opening, creating the fictitious data). This can take half a "
        "minute; the next pages then open in a few seconds.",
    # rubriques et menu
    "Pilotage QDD": "Data quality steering", "Exploitation": "Operations", "Évolutions": "Roadmap",
    "Comprendre": "Understand", "Se former": "Learn", "Technique": "Technical",
    "Campagne affichée": "Campaign shown", "Documentation": "Documentation",
    "Retour à l'atelier QDD": "Back to the DQ workshop", "Paramètres de la méthode": "Method parameters",
    "Langue": "Language", "Campagne": "Campaign",
    # pages : titres
    "Synthèse": "Overview", "Note & données": "Score & data", "Contrôles": "Controls", "Anomalies": "Issues", "Relances": "Follow-ups", "Constats de l'ACPR": "ACPR findings", "Glossaire": "Glossary",
    "Tous les mots du métier et de l'application, en clair.": "Every business and app term, in plain words.",
    "Ce que l'ACPR relève le plus souvent, sources à l'appui, et ce que l'application couvre.":
        "What the ACPR most often points out, with sources, and what the app covers.",
    "Pour chaque responsable : ce qui lui revient, et le message prêt à envoyer.":
        "For each owner: what is theirs to act on, and a ready-to-send message.",
    "Lignes en anomalie": "Failing rows", "Règles de contrôle": "Control rules",
    "Lignage & dictionnaire": "Lineage & data dictionary", "Chargement & exécution": "Loading & execution",
    "Avis QDD sur un projet": "DQ opinion on a project", "Sinistralité grave": "Large claims", "Ressources du projet": "Project resources",
    "Toutes les consoles et outils qui font tourner l'application, au même endroit.": "All the consoles and tools that run the application, in one place.", "Statistiques de l'assistant": "Assistant statistics",
    "Les avis des visiteurs sur les réponses : satisfaction, raisons, commentaires.": "Visitor feedback on answers: satisfaction, reasons, comments.",
    "Les gros dossiers de sinistres, vérifiés un par un.": "Large claim files, checked one by one.",
    "Sécurité et passage en entreprise": "Security and enterprise rollout",
    "Présentation": "Introduction", "À propos": "About", "À propos du projet": "About the project",
    "Le projet et son auteur, en une minute.": "The project and its author, in one minute.",
    "Projet personnel de Samadou KODON · données 100 % fictives.": "Personal project by Samadou KODON · 100% fictitious data.", "échelle agrandie": "zoomed scale",
    "Échelle agrandie : la barre ne commence pas à 0 %, pour séparer des valeurs proches.": "Zoomed scale: the bar does not start at 0%, to separate close values.", "En 1 minute": "In 1 minute",
    "L'application et son auteur, en une minute.": "The application and its author, in one minute.",
    "Atelier de résolution": "Resolution workshop", "Dossier de campagne": "Campaign evidence file",
    "Vérification SAS": "SAS verification", "Feuille de route": "Roadmap",
    "D'où sortent les chiffres": "Where the figures come from", "Guide terre à terre": "Plain-language guide",
    "Visite de l'application": "App tour", "SAS pratique": "SAS practice", "Atelier QDD": "DQ workshop", "Révision : fiches, QCM, vrai ou faux": "Revision: sheets, quizzes, true or false",
    "Mise en place en entreprise": "Rolling out in a company", "Code SAS / SQL": "SAS / SQL code",
    # pages : descriptions
    "Tout l'état de la campagne en un écran. Cliquez sur ↗ pour le détail.":
        "The whole campaign on one screen. Click ↗ for details.",
    "La note de chaque donnée, pourquoi elle a bougé et où sont les écarts.":
        "Each data item's score, why it moved and where the gaps are.",
    "Liste de suivi : exécution, résultat, échéance et durée de chaque point de contrôle.":
        "Tracking list: run status, result, due date and duration of each control point.",
    "Le registre : qui doit corriger quoi, pour quand.": "The issue log: who must fix what, by when.",
    "Chaque ligne en erreur, contrôle par contrôle : quoi corriger, exactement.":
        "Every failing row, control by control: exactly what to fix.",
    "Le catalogue des 25 contrôles : famille, message, responsable, état dans la campagne.":
        "The catalogue of the 25 controls: family, message, owner, status in the campaign.",
    "Le trajet des données, les étapes sans contrôle, la carte d'identité de chaque donnée.":
        "How data flows, the steps without controls, and each data item's ID card.",
    "Ce qu'un projet informatique touche dans le dispositif QDD, et ce que sa recette doit prouver.":
        "What an IT project touches in the data quality framework, and what its testing must prove.",
    "Les données sont-elles bien arrivées, et chaque contrôle a-t-il pu tourner ?":
        "Did the data arrive in full, and could every control run?",
    "Correction sur copie, recontrôle réel et validation déclarative sur données fictives.":
        "Fix on a copy, real re-run of the controls and declared sign-off, on fictitious data.",
    "Preuves, résultats, règles et pièces manquantes de la campagne.":
        "Evidence, results, rules and missing items for the campaign.",
    "La même campagne calculée par la chaîne SAS, comparée valeur par valeur au moteur Python.":
        "The same campaign computed by the SAS chain, compared value by value with the Python engine.",
    "Ce qui reste à faire, ce qui attend une décision, et ce qui a été fait.":
        "What is left to do, what awaits a decision, and what has been done.",
    "Le calcul pas à pas, sur les vrais chiffres.": "The calculation step by step, on the actual figures.",
    "Le métier et les chiffres, sans jargon.": "The business and the figures, without jargon.",
    "Chaque page en une ligne : à quoi elle sert, quand l'ouvrir.": "Each page in one line: what it is for, when to use it.",
    "13 exercices progressifs, corrigés, avec le résultat attendu.": "13 progressive exercises with solutions and expected results.",
    "Résolution fictive et atelier de révision conservé.": "Fictitious resolution and the revision workshop.",
    "Fiches résumées, QCM et vrai ou faux, dont une partie sur la clôture annuelle et la remise des états.":
        "Summary sheets, multiple-choice and true-or-false questions, including year-end closing and reporting.",
    "Ce qu'il faut changer une fois, puis faire chaque trimestre, pour faire tourner la chaîne SAS sur les vraies données.":
        "What to change once, then do each quarter, to run the SAS chain on real data.",
    "La version production en SAS / PROC SQL et les 25 contrôles SQL.": "The production version in SAS / PROC SQL and the 25 SQL controls.",
    # bandeau et Synthèse
    "SOLVABILITÉ II / PILOTAGE DE LA QUALITÉ DES DONNÉES": "SOLVENCY II / DATA QUALITY STEERING",
    "Pilotage de la qualité des données": "Data quality steering",
    "Arrêté du": "Reporting date",
    "Identifier les écarts. Prioriser la revue. Documenter les contrôles.":
        "Spot the gaps. Prioritise the review. Document the controls.",
    "Environnement de démonstration · données fictives": "Demo environment · fictitious data",
    "Assurance dommages · BTP": "Non-life insurance · construction",
    "Vue d’ensemble": "At a glance", "Les indicateurs clés de la campagne": "The campaign's key indicators",
    "Conforme": "Compliant", "Vigilance prioritaire": "Priority attention", "À suivre": "To monitor",
    "Repère": "Reference", "Périmètre": "Scope", "Voir le détail ↗": "See details ↗",
    "Objectif global atteint": "Overall target met",
    "Objectif global atteint, avec réserves": "Overall target met, with reservations", "Objectif global non atteint": "Overall target not met",
    "des points de vigilance restent à traiter.": "some attention points remain.",
    "donnée(s) critique(s) hors tolérance": "critical data item(s) out of tolerance",
    "restitution(s) QRT non conforme(s)": "non-compliant QRT report(s)",
    "anomalie(s) grave(s)": "severe issue(s)", "échéance(s) dépassée(s)": "overdue item(s)",
    "La note agrégée ne remplace pas la revue des risques individuels.":
        "The overall score does not replace the review of individual risks.",
    "Aucun point de vigilance dans ces quatre catégories.": "No attention point in these four categories.",
    "Agir sur les points de vigilance": "Act on attention points",
    "Voir les données hors tolérance": "See out-of-tolerance data", "Voir les contrôles bloquants": "See blocking controls",
    "Voir les anomalies ouvertes": "See open issues",
    "Indicateurs détaillés · note, contrôles, anomalies et exploitation":
        "Detailed indicators · score, controls, issues and operations",
    "Performance de la qualité": "Quality performance", "Objectif et évolution de la note": "Target and score trend",
    "Contrôles & restitutions réglementaires": "Controls & regulatory reports",
    "Résultats, retards et couverture des risques": "Results, delays and risk coverage",
    "Suivi des anomalies": "Issue tracking", "Gravité, échéances et cycle de vie": "Severity, due dates and lifecycle",
    "Fiabilité de l’exploitation": "Operational reliability",
    "Chargement des sources et exécution technique": "Source loading and technical execution",
    "Où concentrer les corrections ?": "Where to focus fixes?", "Les 5 messages les plus fréquents": "The 5 most frequent messages",
    "Autres actions & accès rapides": "Other actions & shortcuts",
    "Exports de la campagne": "Campaign exports",
    "Des livrables pour documenter et partager la revue": "Deliverables to document and share the review",
    "Registre des anomalies · CSV": "Issue log · CSV", "Contrôles en anomalie · CSV": "Failing controls · CSV",
    "Rapport complet · Excel": "Full report · Excel",
    "Points de vigilance": "Attention points", "Priorités de la campagne": "Campaign priorities", "Gain recalculé par le moteur, action par action": "Gain recomputed by the engine, action by action", "Indicateurs de la campagne": "Campaign indicators",
    "Points critiques hors seuil": "Critical points below threshold", "Note": "Score", "Objectif": "Target",
    "Écart à l'objectif": "Gap to target", "Depuis N-1": "Since N-1",
    "au-dessus de l'objectif": "above target", "sous l'objectif": "below target",
    "contrôle(s) bloquant(s)": "blocking control(s)", "contrôle(s) en retard": "overdue control(s)",
    "Voir les contrôles en retard": "See overdue controls",
    "Évolution depuis la campagne précédente, colorée selon son sens": "Change since the previous campaign, coloured by direction",
    "Assistant IA": "AI assistant", "Assistant QDD": "DQ assistant",
    "Fiche de l'assistant": "Assistant fact sheet",
    "Ce qu'il fait et ne fait pas, ce qu'il lit, son budget et ses nouveautés.":
        "What it does and does not do, what it reads, its budget and what's new.",
    "Deux assistants, chacun sa spécialité : choisissez le vôtre, puis posez votre question.": "Two assistants, each with its own specialty: pick yours, then ask your question.",
    "Préparer les relances": "Prepare the follow-ups", "Ce qui ne va pas": "What is wrong",
    "Le plan d'action": "Action plan", "Le détail": "Details", "Tous les indicateurs": "All indicators",
    "Points hors seuil": "Points out of threshold", "Où concentrer les corrections": "Where to focus the fixes",
    "Exports et preuves": "Exports and evidence", "Note QDD": "DQ score", "objectif": "target",
    "Note de la donnée": "Data item score", "minimum": "minimum",
    "États envoyés au régulateur (QRT)": "Reports sent to the regulator (QRT)",
    "Corriger les lignes, puis refaire le contrôle": "Fix the rows, then re-run the control",
    "Refaire le contrôle": "Re-run the control", "Rectifier l'état avant son envoi": "Correct the report before sending",
    "sans échéance": "no due date", "État conforme · hors note": "Report compliant · outside the score",
    "Le calcul de la note, pas à pas, sur les vraies valeurs": "The score calculation, step by step, on the real values",
    "Chaque indicateur de la campagne, avec son évolution depuis la campagne précédente.":
        "Every campaign indicator, with its change since the previous campaign.",
    "Aucun point de contrôle hors seuil.": "No control point out of threshold.",
    "Ouvrir la page complète": "Open the full page",
    "S'ouvre par-dessus la page : refermez pour reprendre où vous en étiez.":
        "Opens over the page: close it to pick up where you were.",
    "Mode d'emploi": "How to use", "Guide sans jargon": "Plain-language guide",
    "Charte d'utilisation": "Terms of use", "Sécurité": "Security", "Politique de confidentialité": "Privacy policy",
    "Projet personnel de Samadou KODON · données 100 % fictives · non commercial.": "Personal project by Samadou KODON · 100% fictitious data · non-commercial.",
    # titres des tuiles
    "Note QDD agrégée": "Overall DQ score", "Objectif (note minimum)": "Target (minimum score)",
    "Écart à l'objectif": "Gap to target", "Données critiques hors tolérance": "Critical data out of tolerance",
    "Contrôles qui comptent dans la note": "Controls counted in the score", "Contrôles en retard": "Overdue controls",
    "Contrôles bloquants": "Blocking controls", "Contrôles à corriger": "Controls to fix",
    "États QRT non conformes": "Non-compliant QRT reports", "Étapes à risque sans contrôle": "Risk steps without controls",
    "Anomalies ouvertes": "Open issues", "Actions": "Actions", "Registre (CSV)": "Issue log (CSV)",
    "Contrôles KO (CSV)": "Failing controls (CSV)", "Rapport complet (Excel)": "Full report (Excel)",
    "Comprendre les chiffres": "Understand the figures", "dont graves": "of which severe", "dont échéance dépassée": "of which overdue",
    "dont récurrentes": "of which recurring", "Dans les délais": "On time", "Échéance dépassée": "Overdue",
    "Graves": "Severe", "Autres": "Others", "Gravité": "Severity", "Anomalies clôturées": "Closed issues",
    "Tables sources en alerte de volume": "Source tables with volume alert",
    "Contrôles en échec technique": "Controls with technical failure",
    "Contrôles non exécutés ce trimestre": "Controls not run this quarter",
    "Lignes lues dans les sources": "Rows read from sources", "Lignes en anomalie (cohérence)": "Failing rows (consistency)",
    # statuts (pastilles)
    "À corriger": "To fix", "Bloquant": "Blocking", "Non noté": "Not rated",
    "Exécuté": "Run", "Saisi hors outil": "Entered manually", "Non réalisé": "Not run", "Échec technique": "Technical failure",
    "Ouverte": "Open", "Récurrente": "Recurring", "Clôturée": "Closed", "Haute": "High", "Moyenne": "Medium",
    "Normal": "Normal", "À expliquer": "To explain", "Sans référence": "No baseline", "En retard": "Overdue",
    "Disponible": "Available", "Manquant": "Missing", "Incomplet": "Incomplete", "Non produit": "Not produced",
    "Non acquise": "Not obtained", "À revoir": "To review", "Contrôle de niveau 2": "Second-level control",
    "Filtres": "Filters", "Réalisé": "Done", "Exécution": "Execution", "Résultat": "Result",
    "Points de contrôle": "Control points", "Diagnostic explicable de la campagne": "Explainable campaign diagnosis",
    "Solvabilité 2 · données fictives": "Solvency II · fictitious data",
    # divers
    "Contenu détaillé de cette page en français ; l'anglais couvre le menu, les en-têtes, la Synthèse et les statuts.":
        "Detailed content of this page is in French; English covers the menu, headings, the Overview and statuses.",
}
_MOTIFS = [  # libellés construits (évolutions, titres variables)
    (re.compile(r"^Variation depuis (.+)$"), r"Change since \1"),
    (re.compile(r"^= stable depuis (.+)$"), r"= stable since \1"),
    (re.compile(r"^(.+) depuis (.+)$"), r"\1 since \2"),
    (re.compile(r"^(\d+) sur (\d+)$"), r"\1 of \2"),
    (re.compile(r"^Dernière exécution \(à (.+)\)$"), r"Last run (at \1)"),
]


def langue() -> str:
    try:
        import streamlit as st
        return st.session_state.get("langue") or "fr"
    except Exception:  # noqa: BLE001 — hors application (tests, scripts) : français
        return "fr"


def t(texte: str) -> str:
    """Traduit si l'interface est en anglais et qu'une traduction existe ; sinon renvoie le texte tel quel."""
    if langue() != "en" or not isinstance(texte, str):
        return texte
    if texte in EN:
        return EN[texte]
    for motif, rempl in _MOTIFS:
        if motif.match(texte):
            return motif.sub(rempl, texte)
    return texte
