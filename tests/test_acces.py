"""Espace développement : pages privées cachées aux visiteurs quand CODE_DEV est configuré ; tout visible sinon."""
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

from acces import PRIVEES

APP = Path(__file__).resolve().parents[1] / "streamlit_app.py"


def _ouvrir(monkeypatch, code, page="synthese", dev=False):
    if code:
        monkeypatch.setenv("CODE_DEV", code)
    else:
        monkeypatch.delenv("CODE_DEV", raising=False)
    at = AppTest.from_file(str(APP), default_timeout=300)
    at.session_state["page"] = page
    if dev:
        at.session_state["_espace_dev"] = True
    return at.run()


def test_visiteur_ne_voit_pas_les_pages_privees(monkeypatch):
    at = _ouvrir(monkeypatch, "secret-test")
    cles = {b.key for b in at.sidebar.button if b.key}
    assert not any(f"menu_{p}" in cles for p in PRIVEES) and "menu_accueil" in cles
    assert not any("Paramètres de la méthode" in e.label for e in at.sidebar.expander)


def test_page_privee_demandee_par_un_visiteur_renvoie_a_la_synthese(monkeypatch):
    at = _ouvrir(monkeypatch, "secret-test", page="feuille")
    assert at.session_state["page"] == "synthese" and not at.exception


def test_espace_dev_et_poste_sans_code_voient_tout(monkeypatch):
    for at in (_ouvrir(monkeypatch, "secret-test", dev=True), _ouvrir(monkeypatch, None)):
        cles = {b.key for b in at.sidebar.button if b.key}
        assert "menu_feuille" in cles and any("Paramètres de la méthode" in e.label for e in at.sidebar.expander)


def test_code_verifie():
    import os
    from acces import verifier
    os.environ["CODE_DEV"] = "abc"
    try:
        assert verifier("abc") and not verifier("abd") and not verifier("")
    finally:
        del os.environ["CODE_DEV"]


def test_guide_sans_programmes_sas_pour_un_visiteur(monkeypatch):
    texte = lambda at: " ".join(m.value for m in at.markdown)
    visiteur = texte(_ouvrir(monkeypatch, "secret-test", page="guide"))
    assert "| Ce qu'on fait | En clair |" in visiteur and "| Programme |" not in visiteur
    assert "le programme SAS qui le fait" not in visiteur
    assert "| Programme |" in texte(_ouvrir(monkeypatch, "secret-test", page="guide", dev=True))


def test_guide_onglets_personnels_reserves(monkeypatch):
    from guide_terrain import ONGLETS_PRIVES
    visiteur = [t.label for t in _ouvrir(monkeypatch, "secret-test", page="guide").tabs]
    assert visiteur[:5] == ["L'essentiel", "D'où sortent les chiffres", "Les chiffres", "L'assurance en clair", "Glossaire"]
    assert not ONGLETS_PRIVES & set(visiteur)
    dev = [t.label for t in _ouvrir(monkeypatch, "secret-test", page="guide", dev=True).tabs]
    assert ONGLETS_PRIVES <= set(dev)


def test_requetes_sql_des_regles_reservees_au_developpement(monkeypatch):
    titres = lambda at: {e.label for e in at.expander}
    visiteur = titres(_ouvrir(monkeypatch, "secret-test", page="regles"))
    assert not {"Requête SQL du contrôle", "Requête SQL des lignes en anomalie"} & visiteur
    assert "Requête SQL du contrôle" in titres(_ouvrir(monkeypatch, "secret-test", page="regles", dev=True))


def test_en_ligne_sans_code_les_pages_privees_restent_cachees(monkeypatch):
    """Incident du 06/12/2026 : secrets vidés, tout s'était ouvert. En ligne, un code absent ferme au lieu d'ouvrir."""
    monkeypatch.setenv("QDD_EN_LIGNE", "1")
    at = _ouvrir(monkeypatch, None)
    cles = {b.key for b in at.sidebar.button if b.key}
    assert not any(f"menu_{p}" in cles for p in PRIVEES) and "menu_synthese" in cles
    assert not any("Paramètres de la méthode" in e.label for e in at.sidebar.expander)
    assert any("CODE_DEV" in w.value for w in at.sidebar.warning)  # le menu dit quel secret manque
    assert _ouvrir(monkeypatch, None, page="feuille").session_state["page"] == "synthese"


def test_verification_sas_reservee_au_developpement():
    assert "verif_sas" in PRIVEES
