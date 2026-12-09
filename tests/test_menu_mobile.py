"""Bouton d'ouverture du menu replié, lisible sur téléphone (F78)."""
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent


def _css(nom):
    return (RACINE / "assets" / nom).read_text(encoding="utf-8")


def test_bouton_menu_libelle_et_bandeau_opaque():
    css = _css("design_entreprise.css")
    assert '[data-testid="stExpandSidebarButton"]::after {content: "Menu"' in css
    assert 'header[data-testid="stHeader"] {background: #F6F4EF' in css
    assert "background: var(--qdd-accent) !important" in css


def test_bouton_menu_en_sombre():
    css = _css("design_sombre.css")
    assert 'header[data-testid="stHeader"] {background: #0E1A24;}' in css
    assert '[data-testid="stExpandSidebarButton"]::after' in css


def test_tableaux_sur_telephone():
    css = _css("design_entreprise.css")
    assert "content: var(--qdd-glisser)" in css and ".qdd-pareto-msg" in css
    statuts = (RACINE / "statuts.py").read_text(encoding="utf-8")
    assert "pinned=True" in statuts
