"""Page « Ressources du projet » (espace développement) : tous les outils et consoles qui font tourner l'application,
au même endroit. Uniquement des adresses : chaque console exige sa propre connexion, aucun secret ici.
"""
from __future__ import annotations

APP = "https://appassurancepy-c8qx6jv2si6vydsyodtnwo.streamlit.app"
SITE = "https://samadkod.github.io/"
DEPOT = "https://github.com/Samadkod/qdd-solvabilite2"
DEPOT_SITE = "https://github.com/Samadkod/samadkod.github.io"

RUBRIQUES = [
    ("Application", ":material/rocket_launch:", [
        ("Le site en ligne", APP, "L'application publique."),
        ("Streamlit Cloud", "https://share.streamlit.io", "Gestion de l'application : journaux, redémarrage (Reboot), "
                                                          "secrets (clé de l'assistant, code dev, base, connexion)."),
    ]),
    ("Code et automatisation", ":material/code:", [
        ("Dépôt appli", DEPOT, "Code source, branches main et design-assurance."),
        ("GitHub Actions", DEPOT + "/actions", "Tests à chaque publication (Python 3.14) et vérification du site "
                                               "toutes les 4 heures."),
        ("Dépôt du site", DEPOT_SITE, "Site et page de confidentialité (GitHub Pages)."),
    ]),
    ("Connexion Google", ":material/login:", [
        ("Google Auth Platform", "https://console.cloud.google.com/auth/overview", "Projet atelier-qdd : Branding, "
                                                                                    "Audience, Clients (identifiant)."),
        ("Search Console", "https://search.google.com/search-console", "Propriété validée du site (balise dans "
                                                                        "index.html, à ne pas retirer)."),
    ]),
    ("Base de données", ":material/database:", [
        ("Console Neon", "https://console.neon.tech/app/projects/cold-waterfall-71014312",
         "Projet atelier-qdd (Francfort) : tables avis_assistant et avis_details, rôle app_atelier."),
    ]),
    ("Assistant IA", ":material/smart_toy:", [
        ("Console Anthropic", "https://console.anthropic.com/", "Consommation, facturation (crédit prépayé, sans "
                                                                "recharge automatique), clés d'API."),
    ]),
    ("SAS", ":material/terminal:", [
        ("SAS OnDemand", "https://welcome.oda.sas.com", "Chaîne de production : lancer_qdd.sas, résultat "
                                                        "verification_sas.csv (59 valeurs)."),
    ]),
    ("Pages publiques", ":material/public:", [
        ("Site personnel", SITE, "Présentation et projets."),
        ("Confidentialité", SITE + "confidentialite.html", "Connexion Google, avis anonymes, assistant."),
        ("LinkedIn", "https://www.linkedin.com/in/skodon", "Profil."),
    ]),
]

A_FAIRE = [
    "Google Auth Platform › Branding › Afficher les problèmes : cocher « J'ai corrigé les problèmes » (24 heures "
    "après la validation de Search Console), pour que l'écran de connexion affiche « Atelier QDD ».",
    "Relancer une fois lancer_qdd.sas sur SAS OnDemand pour confirmer la correction du format de la variation "
    "(écart attendu de l'ordre de 1e-9), puis remplacer resultats_sas/verification_sas.csv.",
]


def afficher() -> None:
    import streamlit as st

    st.markdown("Tout ce qui fait tourner l'application, au même endroit. Uniquement des adresses : chaque console "
                "demande sa propre connexion.")
    with st.container(border=True, key="ressources_a_faire"):
        st.markdown("**:material/checklist: À faire**")
        st.markdown("\n".join(f"- {x}" for x in A_FAIRE))
    for i in range(0, len(RUBRIQUES), 2):
        for col, (titre, icone, liens) in zip(st.columns(2, gap="medium"), RUBRIQUES[i:i + 2]):
            with col, st.container(border=True, key=f"ressources_{titre}"):
                st.markdown(f"**{icone} {titre}**")
                for nom, url, aide in liens:
                    g, d = st.columns([1.3, 2], vertical_alignment="center")
                    g.link_button(nom, url, width="stretch")
                    d.caption(aide)
    st.caption("Aucun mot de passe ni clé ici : ils restent dans les secrets Streamlit et dans chaque console.")
