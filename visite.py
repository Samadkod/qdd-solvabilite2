"""Page « Visite de l'application » : chaque page en une ligne, à quoi elle sert et quand l'ouvrir."""
from __future__ import annotations

# clé de page -> (à quoi elle sert, quand l'ouvrir)
USAGES = {
    "synthese": ("La note de la campagne, les contrôles, les anomalies, le chargement : tout en tuiles, avec "
                 "l'évolution depuis la campagne précédente.", "En premier, à chaque campagne ; c'est l'écran à montrer."),
    "donnees": ("Chaque donnée critique : sa note, son minimum exigé, son statut ; pourquoi la note globale a "
                "bougé (cascade) ; la note par segment, étape, critère, responsable ; le gain de note de chaque correction avant de la faire.", "Pour expliquer un rouge ou "
                "une baisse de note."),
    "controles": ("La liste de suivi des points de contrôle : exécuté ou non, résultat, échéance, tendance, "
                  "durée ; clic sur une ligne pour voir ses lignes en anomalie.", "Pendant la campagne, pour "
                  "savoir ce qui reste à faire."),
    "anomalies": ("Le registre : chaque anomalie, sa gravité, son propriétaire, son échéance, son statut ; le "
                  "cycle de vie sur les campagnes.", "Pour relancer les propriétaires et suivre les corrections."),
    "relances": ("Pour chaque responsable : ses anomalies échues ou proches de l'échéance et ses contrôles à "
                 "refaire, avec le message prêt à copier ou télécharger.", "Chaque semaine de campagne, pour faire "
                 "agir les propriétaires."),
    "glossaire": ("Tous les mots du métier et de l'application, avec une recherche et un lien vers la page "
                  "où chaque mot sert.", "Dès qu'un mot n'est pas clair."),
    "acpr": ("Les faiblesses que l'ACPR relève le plus souvent (enquêtes 2022 et 2024, communiqué 2021), chaque "
             "constat sourcé et cité, face à ce que l'application couvre et à ce qui reste à faire.", "Avant un "
             "comité ou un audit, pour situer le dispositif."),
    "lignes": ("Les lignes fautives elles-mêmes (contrat, sinistre, titre), avec un message en clair, et leurs "
               "regroupements.", "Pour transmettre à un propriétaire exactement quoi corriger."),
    "stats_assistant": ("Les avis laissés sous les réponses de l'assistant : taux de satisfaction, raisons les plus "
                        "citées, évolution par semaine, derniers commentaires, export.",
                        "Pour mesurer la qualité de l'assistant et décider quoi améliorer (espace développement)."),
    "ressources": ("Toutes les consoles et outils du projet (Streamlit, GitHub, Google, Neon, Anthropic, SAS) et la "
                   "liste des actions à faire.", "Pour gérer l'application au quotidien (espace développement)."),
    "graves": ("Les gros sinistres (au-delà d'un seuil de provision) vérifiés un par un : contrôles de l'application, "
               "comparaison à l'entrepôt, part des provisions, responsable de chaque constat.",
               "Pour une revue des dossiers les plus lourds, avant un arrêté ou un comité."),
    "regles": ("Le catalogue des 25 contrôles : ce que chacun vérifie, sa famille, son responsable.",
               "Pour présenter le dispositif ou ajouter un contrôle."),
    "lignage": ("Le trajet de chaque donnée (gestion, entrepôt, actuariat, SCR), les passages sans contrôle, le "
                "dictionnaire des données, le journal d'exécution.", "Pour un audit (ACPR, commissaires aux "
                "comptes) ou pour trouver un trou de contrôle."),
    "catalogue": ("Les rapports du serveur de rapports fictif, construits depuis leurs requêtes : on décrit ce qu'on "
                  "cherche, la page propose le rapport, ses paramètres, et l'export.", "Pour retrouver vite la liste "
                  "ou la table dont on a besoin, sans demander à un collègue."),
    "chargement": ("Les tables sont-elles arrivées, avec un volume normal ; chaque requête de contrôle a-t-elle "
                   "tourné.", "Avant de lire les résultats : une table vide fausse tout le reste."),
    "projet": ("Déclarer ce qu'un projet informatique touche (systèmes, flux) : données critiques, contrôles à "
               "rejouer, étapes sans contrôle, états QRT, niveau de risque par règles écrites, exigences de recette "
               "et fiche d'avis QDD en PDF.", "Quand un projet change un outil ou un flux (notice ACPR, point 18)."),
    "accueil": ("L'application et son auteur en une minute : le problème, ce qu'elle fait, le parcours de 60 "
                "secondes, les missions du métier et la fiche du projet en PDF.", "En arrivant, ou pour la présenter."),
    "securite": ("Ce qui protège le site public (données fictives, secrets, assistant en lecture seule, budget, "
                 "preuves), ce qu'il ne fait pas, et le tableau du passage en entreprise.",
                 "Pour répondre à « et la sécurité ? » en entretien, ou préparer la version entreprise."),
    "resolution": ("Proposer une correction sur une copie des données, relancer les 25 contrôles, faire valider "
                   "par une autre personne, exporter la preuve. La campagne de référence n'est jamais modifiée.",
                   "Pour montrer comment une anomalie se corrige et se prouve."),
    "dossier": ("Le dossier de comité en un clic (PDF : où en est-on, qui doit agir, points à arbitrer), puis le dossier de preuves de la campagne : résultats, règles, journal, pièces manquantes, à télécharger "
                "en un seul fichier.", "Pour préparer un audit ou une revue de clôture."),
    "verif_sas": ("Le résultat de la chaîne SAS comparé valeur par valeur au moteur Python.", "Pour prouver que "
                  "la version SAS calcule juste."),
    "assistant": ("Une question en langage courant sur la campagne ; l'assistant interroge le moteur en direct, "
                  "répond avec les vrais chiffres et cite la page où les vérifier.", "Pour aller vite, ou préparer "
                  "un message à un propriétaire de données."),
    "fiche_assistant": ("La présentation de l'assistant : ce qu'il fait et ne fait pas, ce qu'il lit, son modèle, son "
                        "budget, ses nouveautés.", "Avant de s'en servir, ou pour le présenter."),
    "feuille": ("Ce qui est prévu, ce qui reste à vérifier, ce qui a été fait.", "Pour suivre le projet."),
    "comprendre": ("Le calcul pas à pas sur une donnée au choix, avec les vrais chiffres.", "Quand un chiffre "
                   "n'est pas clair."),
    "guide": ("Le métier et les chiffres expliqués sans jargon.",
              "Pour découvrir le dispositif."),
    "visite": ("Cette page.", "Pour s'y retrouver."),
    "sas": ("13 exercices SAS progressifs, avec indice, corrigé et résultat attendu.", "Pour s'entraîner sur "
            "SAS OnDemand."),
    "revision": ("18 fiches résumées, 40 QCM et 37 vrai ou faux, dont une partie sur la clôture annuelle et la "
                 "remise des états.", "Pour réviser avant un entretien, une prise de poste ou une clôture."),
    "atelier": ("La résolution guidée et l'atelier de révision : fiches, QCM, vrai ou faux, simulateur, plan à "
                "90 jours.", "Pour s'entraîner et réviser la méthode."),
    "entreprise": ("Ce qu'il faut changer une fois, puis faire chaque trimestre, pour faire tourner la chaîne "
                   "SAS sur les vraies données.", "Au moment d'installer le dispositif en entreprise."),
    "code": ("Les programmes SAS de la version production et les 25 contrôles SQL.", "Pour lire ou réutiliser "
             "le code."),
}


def afficher(pages: dict, aller) -> None:
    """pages : le dictionnaire PAGES de l'application (rubrique, titre, icône, description)."""
    import streamlit as st

    st.markdown("Deux espaces : l'**atelier QDD** (piloter une campagne) et la **documentation** (comprendre, se "
                "former, installer). Les chiffres viennent tous du même moteur, sur des données 100 % fictives.")
    rubrique = None
    for cle, (rub, titre, icone, _) in pages.items():
        if rub != rubrique:
            st.markdown(f"#### {rub}")
            rubrique = rub
        sert, quand = USAGES.get(cle, ("", ""))
        with st.container(border=True):
            g, d = st.columns([5, 1])
            g.markdown(f"**{icone} {titre}** — {sert}  \n*Quand l'ouvrir* : {quand}")
            if cle != "visite" and d.button("Ouvrir", key=f"visite_{cle}", icon=":material/arrow_forward:"):
                aller(cle)
