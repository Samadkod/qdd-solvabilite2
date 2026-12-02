"""Page « Sécurité et passage en entreprise » : ce qui protège le site public aujourd'hui, ce qu'il ne protège pas,
et ce que la version entreprise devra apporter. Les limites de l'assistant sont lues dans son code (pas recopiées).
"""
from __future__ import annotations

import pandas as pd


def mesures() -> list[tuple[str, str]]:
    """Ce qui est en place sur le site public, chaque ligne vérifiable dans le code ou les tests."""
    from assistant_qdd import BUDGET_VISITE, LIGNES_MAX, SQL_DELAI, SQL_LIGNES_MAX, TAILLE_MAX
    euros = f"{BUDGET_VISITE:.2f} $".replace(".", ",")
    return [
        ("Données", "100 % fictives, générées par un programme à graine fixe (assureur BTP simulé). Aucune donnée "
                    "d'entreprise, aucun nom d'employeur."),
        ("Secrets", "La clé de l'assistant n'est que dans les secrets de l'hébergeur, jamais dans le code, les "
                    "journaux ou le dépôt. Connexion ODBC prévue par DSN système ou authdomain, sans mot de passe."),
        ("Base de référence", "Jamais modifiée : l'Atelier de résolution corrige une copie ; les données en défaut "
                              "archivées ne sont jamais réécrites."),
        ("Preuves", "Chaque fichier du dossier de campagne porte son empreinte SHA-256 : une modification se voit."),
        ("Assistant : droits", "Lecture seule. Ses 15 consultations ne peuvent rien modifier ; sa requête SQL tourne "
                               f"sur une base ouverte en lecture seule, accès aux fichiers coupé, réglages verrouillés, "
                               f"une seule instruction, {SQL_LIGNES_MAX} lignes et {SQL_DELAI} s au plus."),
        ("Assistant : coût", f"Budget de {euros} par visite, revérifié entre chaque étape ; crédit prépayé sans "
                             "recharge automatique, donc plafond ferme. Réglage « démo » pour couper le direct sans "
                             "toucher au code ; réponses préparées consultables sans aucun appel ; sans compte, quelques questions en direct "
                             "par visite, davantage après une connexion Google facultative (aucune donnée de compte "
                             "conservée)."),
        ("Fichiers joints", f"Traités comme des données, jamais comme des consignes ; {TAILLE_MAX // (1024 * 1024)} Mo "
                            f"et {LIGNES_MAX} lignes au plus. Ne jamais y joindre de données réelles."),
        ("Conservation", "Corrections, validations et conversations disparaissent à la fin de la visite. Seuls les "
                         "avis anonymes sur les réponses de l'assistant sont conservés (base en Europe ; l'application "
                         "ne peut qu'en ajouter et en lire, ni les modifier ni les supprimer)."),
        ("Code", "Dépôt public pour la transparence : on peut le lire, pas le modifier sans les accès du "
                 "propriétaire."),
        ("Qualité du code", "Tests automatiques à chaque modification (calculs, parité Python / SQL / JavaScript / "
                            "Excel, pages, assistant sans appel réel)."),
    ]


LIMITES = [
    "Connexion facultative, pour l'assistant seulement : tout visiteur voit tout le site ; sans compte, l'assistant "
    "en direct se limite à quelques questions par visite.",
    "Validation d'une correction par une autre personne déclarative : deux noms saisis ne sont pas deux identités.",
    "Pas de journal d'audit durable : les traces se téléchargent, elles ne sont pas conservées.",
    "Ni test de charge, ni audit de sécurité indépendant.",
]

ENTREPRISE = pd.DataFrame([
    ("Identité", "Connexion Google facultative (assistant)", "Connexion par le système de l'entreprise "
                                                             "(authentification unique), obligatoire"),
    ("Rôles", "Aucun", "Lecteur, responsable de contrôle, administrateur QDD ; droits par rôle"),
    ("Séparation des rôles", "Déclarative (noms saisis)", "Réelle : le valideur est une autre identité connectée"),
    ("Données", "Fictives, site public", "Réelles, uniquement sur le réseau interne, jamais sur un service public"),
    ("Secrets", "Secrets de l'hébergeur", "Coffre-fort de l'entreprise ; ODBC par DSN système ou authdomain"),
    ("Historique", "Aucun", "Base de l'entreprise, durée de conservation définie, information RGPD"),
    ("Journal d'audit", "Téléchargeable", "Durable et horodaté : qui a fait quoi, quand, sur quelle campagne"),
    ("IA", "API publique, données fictives", "Selon la politique IA de l'organisme ; aucune donnée réelle vers un "
                                             "service non validé"),
    ("Code", "Dépôt public", "Dépôt interne, revue avant mise en production"),
    ("Validation", "Tests automatiques", "Tests, recette métier et homologation par la sécurité informatique"),
], columns=["Sujet", "Site public (aujourd'hui)", "Version entreprise"])

DEPOT = [
    "Double authentification sur le compte qui héberge le code.",
    "Branche principale protégée contre la suppression et la réécriture de l'historique.",
    "Détection des secrets à l'envoi : un envoi contenant une clé est bloqué.",
    "Accès revus : collaborateurs et applications autorisées.",
]


def afficher() -> None:
    import streamlit as st

    st.markdown("Le site public est une **vitrine sur données fictives**. Cette page dit ce qui le protège, ce qu'il "
                "ne protège pas, et ce que la version entreprise devra apporter avec les outils de l'organisme.")
    st.markdown("#### :material/verified_user: En place sur le site public")
    for sujet, texte in mesures():
        st.markdown(f"- **{sujet}** · {texte}")
    st.markdown("#### :material/report: Ce que le site public ne fait pas")
    st.markdown("\n".join(f"- {x}" for x in LIMITES))
    st.caption("D'où la règle : aucune donnée réelle sur ce site, ni dans l'assistant ni dans un fichier joint.")
    st.markdown("#### :material/business_center: Passage en entreprise")
    st.dataframe(ENTREPRISE, hide_index=True, width="stretch")
    st.caption("Connexion Google facultative : [règles de confidentialité](https://samadkod.github.io/"
               "confidentialite.html) (données reçues, usage, cookie, contact).")
    with st.expander("Bonnes pratiques pour le dépôt du code", icon=":material/lock:"):
        st.markdown("\n".join(f"- {x}" for x in DEPOT))
