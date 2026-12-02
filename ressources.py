"""Page « Ressources du projet » (espace développement) : tous les outils et consoles qui font tourner l'application,
au même endroit. Uniquement des adresses : chaque console exige sa propre connexion, aucun secret ici.
"""
from __future__ import annotations

APP = "https://appassurancepy-c8qx6jv2si6vydsyodtnwo.streamlit.app"
SITE = "https://samadkod.github.io/"
DEPOT = "https://github.com/Samadkod/qdd-solvabilite2"
DEPOT_SITE = "https://github.com/Samadkod/samadkod.github.io"
GCP = "https://console.cloud.google.com/auth/{page}?project=atelier-qdd-516311"  # identifiant réel du projet Google

RUBRIQUES = [
    ("Application", ":material/rocket_launch:", [
        ("Le site en ligne", APP, "L'application publique."),
        ("Streamlit Cloud", "https://share.streamlit.io", "Gestion de l'application : journaux, redémarrage (Reboot), "
                                                          "secrets (clé de l'assistant, code dev, base, connexion)."),
        ("État de Streamlit", "https://www.streamlitstatus.com", "En cas de panne : savoir si le problème vient de "
                                                                 "l'hébergeur."),
    ]),
    ("Code et automatisation", ":material/code:", [
        ("Dépôt appli", DEPOT, "Code source, branches main et design-assurance."),
        ("GitHub Actions", DEPOT + "/actions", "Tests à chaque publication (Python 3.14) et vérification du site "
                                               "toutes les 4 heures."),
        ("Dépôt du site", DEPOT_SITE, "Site et page de confidentialité (GitHub Pages)."),
    ]),
    ("Connexion Google", ":material/login:", [
        ("Branding", GCP.format(page="branding"), "Nom de l'application, page d'accueil, confidentialité, domaines "
                                                  "autorisés ; état de validation."),
        ("Audience", GCP.format(page="audience"), "État de publication (En production) et type d'utilisateurs."),
        ("Clients", GCP.format(page="clients"), "Identifiant de connexion et adresse de redirection."),
        ("Search Console", "https://search.google.com/search-console?resource_id=https%3A%2F%2Fsamadkod.github.io%2F",
         "Propriété du site (balise dans index.html, à ne pas retirer) ; doit être validée avec le même compte Google "
         "que le projet."),
    ]),
    ("Base de données", ":material/database:", [
        ("Console Neon", "https://console.neon.tech/app/projects/cold-waterfall-71014312",
         "Projet atelier-qdd (Francfort) : tables avis_assistant et avis_details, rôle app_atelier (ajout et lecture "
         "seulement) ; adresse de connexion : bouton Connect."),
    ]),
    ("Assistant IA", ":material/smart_toy:", [
        ("Console Anthropic", "https://console.anthropic.com/", "Consommation, facturation (crédit prépayé, sans "
                                                                "recharge automatique), clés d'API."),
        ("Avis des visiteurs", APP + "/?page=stats_assistant", "Statistiques de l'assistant (dans l'application, "
                                                               "espace développement)."),
    ]),
    ("SAS", ":material/terminal:", [
        ("SAS OnDemand", "https://welcome.oda.sas.com", "Chaîne de production : lancer_qdd.sas, résultat "
                                                        "verification_sas.csv (59 valeurs)."),
        ("Vérification SAS", APP + "/?page=verif_sas", "Le résultat versionné, recalculé côté Python (dans "
                                                       "l'application)."),
    ]),
    ("Pages publiques", ":material/public:", [
        ("Site personnel", SITE, "Présentation et projets."),
        ("Présentation", APP + "/?page=accueil", "La page « À propos du projet », à donner en lien direct."),
        ("Confidentialité", SITE + "confidentialite.html", "Connexion Google, avis anonymes, assistant."),
        ("LinkedIn", "https://www.linkedin.com/in/skodon", "Profil."),
    ]),
]

A_FAIRE = [
    "Branding Google : faire valider le site par le même compte Google que le projet atelier-qdd-516311 (Search "
    "Console), puis Branding › Afficher les problèmes › « J'ai corrigé les problèmes » › Continuer.",
    "Relancer lancer_qdd.sas sur SAS OnDemand (recopier tout le dossier sas/, dont les 4 nouveaux CSV) : premier "
    "passage des contrôles R07 à C12 (E18), 14 valeurs attendues nouvelles, et confirmation du format de la variation "
    "(écart attendu de l'ordre de 1e-9). Puis remplacer resultats_sas/verification_sas.csv.",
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
