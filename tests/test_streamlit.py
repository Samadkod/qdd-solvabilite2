"""Application Streamlit : chaque page démarre sans erreur, et les pages expliquées citent les valeurs de référence."""
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "streamlit_app.py"
ATELIER = ["accueil", "synthese", "donnees", "controles", "anomalies", "relances", "lignes", "graves", "regles", "lignage", "catalogue", "chargement", "projet", "resolution", "dossier", "verif_sas", "assistant", "stats_assistant", "fiche_assistant", "feuille", "ressources"]
DOCUMENTATION = ["comprendre", "guide", "glossaire", "acpr", "visite", "sas", "atelier", "entreprise", "securite", "code"]
PAGES = ATELIER + DOCUMENTATION


def ouvrir(page: str) -> AppTest:
    at = AppTest.from_file(str(APP), default_timeout=300)
    at.session_state["page"] = page
    return at.run()


@pytest.fixture(scope="module")
def guide():
    return ouvrir("guide")


@pytest.mark.parametrize("page", PAGES)
def test_chaque_page_demarre_sans_erreur(page):
    at = ouvrir(page)
    assert not at.exception, page
    # le menu propose les pages de l'espace courant (atelier ou documentation), la page ouverte est mise en avant
    menu = {b.key: b for b in at.sidebar.button}
    espace, autre = (DOCUMENTATION, ATELIER) if page in DOCUMENTATION else (ATELIER, DOCUMENTATION)
    assert all(f"menu_{p}" in menu for p in espace) and not any(f"menu_{p}" in menu for p in autre)
    assert menu[f"menu_{page}"].proto.type == "primary"
    assert ("menu_retour" in menu) == (page in DOCUMENTATION)
    assert ("menu_documentation" in menu) == (page in ATELIER)


def test_bouton_documentation_puis_retour():
    at = ouvrir("synthese")
    at.sidebar.button(key="menu_documentation").click().run()
    assert at.session_state["page"] == "guide" and not at.exception
    at.sidebar.button(key="menu_retour").click().run()
    assert at.session_state["page"] == "synthese" and not at.exception


def test_menu_change_de_page():
    at = ouvrir("synthese")
    at.sidebar.button(key="menu_anomalies").click().run()
    assert at.session_state["page"] == "anomalies" and not at.exception
    assert any("anomalie(s) affichée(s)" in c.value for c in at.caption)


def test_action_ouvre_les_controles_filtres():
    at = ouvrir("synthese")
    next(b for b in at.button if b.key and b.key.startswith("action_controles_Voir les contrôles bloquants")).click().run()
    assert at.session_state["page"] == "controles" and not at.exception
    assert any(c.value.startswith("5 point(s) de contrôle affiché(s)") for c in at.caption)


def test_sous_onglets_du_guide(guide):
    onglets = [t.label for t in guide.tabs]
    for sous in ("L'essentiel", "D'où sortent les chiffres", "Les chiffres", "Le poste", "L'assurance en clair",
                 "Se former", "Calendrier", "Glossaire"):
        assert sous in onglets


def test_guide_cite_les_valeurs_de_reference(guide):
    texte = " ".join(m.value for m in guide.markdown)
    # valeurs de référence de la campagne N (CLAUDE.md), reprises en direct du moteur
    assert "La note globale est de 97,49 % pour un objectif de 97,10 %" in texte
    assert "2 donnée(s) critique(s) sur 8" in " ".join(w.value for w in guide.warning)
    assert "10 vérification(s) conforme(s) sur 11" in texte
    assert "7 anomalie(s) ouverte(s)" in texte and "5 grave(s)" in texte
    assert "Provisions sinistres RC décennale" in texte and "Date de survenance des sinistres" in texte
    assert "Contrôles en cause : « Survenance avant date d'effet »" in texte
    assert "**100 % des étapes à risque sont contrôlées**" in texte


def test_calendrier_suit_la_date_de_prise_de_poste(guide):
    texte = " ".join(i.value for i in guide.info)
    # clôture annuelle 31/12/2026 : QRT trimestriels à 5 semaines, annuels à 14 semaines
    assert "**31/12/2026**" in texte and "**04/02/2027**" in texte and "**08/04/2027**" in texte


def test_statuts_affiches_en_clair():
    """Les statuts du moteur (vert/orange/rouge) s'affichent Conforme / À corriger / Bloquant / Non noté."""
    from statuts import libelle
    assert [libelle(s) for s in ["vert", "orange", "rouge", None, "non noté"]] == \
        ["Conforme", "À corriger", "Bloquant", "Non noté", "Non noté"]
    at = ouvrir("donnees")
    assert not at.exception
    assert any("correction obligatoire" in m.value for m in at.markdown)


def test_anglais_pour_la_navigation_la_synthese_et_les_statuts():
    from langue import EN, t
    assert t("Synthèse") == "Synthèse"  # français par défaut, hors application
    assert EN["Synthèse"] == "Overview" and EN["Bloquant"] == "Blocking"
    at = AppTest.from_file(str(APP), default_timeout=300)
    at.session_state["page"] = "synthese"
    at.session_state["langue"] = "en"
    at.run()
    assert not at.exception
    assert any(b.label == "Overview" for b in at.button)  # menu traduit
    texte = " ".join(m.value for m in at.markdown)
    assert "Attention points" in texte and "Overall target met" in texte  # indicateurs : volet replié (F64)
    assert "What fixing it brings" in texte and "Who must act" in texte
    assert any("All campaign indicators" in e.label for e in at.expander)


def test_controle_de_niveau2_et_referentiel_affiches():
    """Page Contrôles : tableau du contrôle de niveau 2 ; page Règles : risque couvert et réalisation."""
    at = ouvrir("controles")
    assert any("Contrôle de niveau 2" in m.value for m in at.markdown)
    n2 = next(d.value for d in at.dataframe if "Indicateur" in d.value.columns)
    assert len(n2) == 7 and n2["Valeur"].tolist()[:2] == ["25 sur 25", "22 sur 25"]
    at = ouvrir("regles")
    cat = next(d.value for d in at.dataframe if "Risque couvert" in d.value.columns)
    assert len(cat) == 25 and set(cat["Réalisation"]) == {"Automatique"} and "Mode opératoire" not in cat.columns


def test_colonne_actions_de_la_synthese():
    """Exports et aide regroupés en haut à droite, sans doublon avec le menu ; plus de section d'exports en bas."""
    from assurance_synthese import ACCES_RAPIDES
    at = ouvrir("synthese")
    cles = {b.key for b in at.button if b.key}
    assert all(f"action_{page}_{lib}" in cles for lib, page, _ in ACCES_RAPIDES)
    assert not any("Exports de la campagne" in m.value for m in at.markdown)
    menu = {b.key for b in at.sidebar.button}
    assert not any(f"menu_{page}" in menu for _, page, _ in ACCES_RAPIDES)  # pas de doublon avec le menu de gauche
    at.button(key="action_comprendre_Comprendre les chiffres").click().run()
    assert at.session_state["page"] == "comprendre" and not at.exception
