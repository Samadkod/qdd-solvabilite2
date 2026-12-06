"""Pied de page unique : l'aide, la charte et l'auteur, au même endroit sur toutes les pages.

Retour d'une bêta-testeuse (04/12/2026) : l'aide revenait à plusieurs endroits ; elle la voulait « tout en bas, avec la
charte et les mentions ». Les pages d'aide existent déjà (guide, visite, glossaire) : le pied y mène, sans les recopier.
Chaque phrase de la charte décrit ce que fait réellement le code (voir `tests/test_pied_page.py`).
Retour du propriétaire (06/12/2026) : un clic sur l'aide changeait de page et l'on perdait le fil. L'aide s'ouvre
désormais dans une fenêtre par-dessus la page (le contenu est celui de la page d'aide, sans copie) ; on la referme et
l'on retrouve la page, ses filtres et sa saisie. Un bouton ouvre la page complète pour qui veut s'y installer.
"""
from __future__ import annotations

# (clé de page, libellé, icône) : pages d'aide existantes, ouvertes par le pied
LIENS = (
    ("visite", "Mode d'emploi", ":material/map:"),
    ("guide", "Guide sans jargon", ":material/explore:"),
    ("glossaire", "Glossaire", ":material/dictionary:"),
    ("securite", "Sécurité", ":material/shield_lock:"),
    ("accueil", "À propos du projet", ":material/info:"),
)

# Charte d'utilisation : (titre, texte). Rien d'affirmé ici que le code ne fasse.
CHARTE = (
    ("Données", "Toutes les données sont fictives (assureur BTP simulé, graine fixe). Aucune donnée réelle d'assureur."),
    ("Ce que vous joignez", "Ne joignez à l'assistant ni donnée réelle ni donnée personnelle : le fichier est envoyé au "
                            "modèle pour la réponse, et n'est pas conservé par l'application."),
    ("Réponses de l'IA", "Chaque chiffre vient du moteur de l'application et ses sources sont listées sous la réponse. "
                         "Une réponse reste une aide : vérifiez-la avant de vous en servir."),
    ("Où partent vos questions", "Pour répondre, la question et les résultats consultés sont envoyés à l'API "
                                 "d'Anthropic (modèle Claude). Les conversations ne sont pas conservées après la visite."),
    ("Vos avis", "Un avis sur une réponse enregistre le pouce, les raisons cochées et le commentaire éventuel, sans nom "
                 "ni adresse. Ils servent à améliorer l'assistant."),
    ("Connexion", "La connexion Google est facultative : elle affiche votre prénom. L'application n'enregistre ni "
                  "votre nom ni votre adresse."),
)

AUTEUR = "Projet personnel de Samadou KODON · données 100 % fictives · non commercial."


def afficher(aller, tr=lambda x: x, pages_visibles=None, page_courante: str | None = None,
             rendus: dict | None = None) -> None:
    """Pied de page : aide en fenêtre (ou en changeant de page si `rendus` manque), charte, auteur."""
    import streamlit as st

    @st.dialog(tr("Charte d'utilisation"), width="large")
    def charte() -> None:
        for titre, texte in CHARTE:
            st.markdown(f"**{tr(titre)}.** {tr(texte)}")
        from assistant_qdd import CONFIDENTIALITE
        st.caption(tr("Le détail technique (secrets, accès, limites) est sur la page Sécurité.")
                   + f" · [{tr('Politique de confidentialité')}]({CONFIDENTIALITE})")

    def fenetre(page: str, libelle: str) -> None:
        @st.dialog(tr(libelle), width="large")
        def _ouvrir() -> None:
            st.button(tr("Ouvrir la page complète"), key=f"pied_plein_{page}", icon=":material/open_in_full:",
                      type="tertiary", on_click=aller, args=(page,))
            rendus[page]()
        _ouvrir()

    # La page où l'on est déjà n'a pas de lien : on y est.
    liens = [l for l in LIENS if (pages_visibles is None or l[0] in pages_visibles) and l[0] != page_courante]
    with st.container(key="pied_page"):
        st.divider()
        cols = st.columns(len(liens) + 1, gap="small")
        for col, (page, libelle, icone) in zip(cols, liens):
            if rendus is None:
                col.button(tr(libelle), key=f"pied_{page}", type="tertiary", icon=icone, on_click=aller, args=(page,))
            elif col.button(tr(libelle), key=f"pied_{page}", type="tertiary", icon=icone,
                            help=tr("S'ouvre par-dessus la page : refermez pour reprendre où vous en étiez.")):
                fenetre(page, libelle)
        if cols[-1].button(tr("Charte d'utilisation"), key="pied_charte", type="tertiary", icon=":material/gavel:"):
            charte()
        st.caption(tr(AUTEUR))
