"""Synthèse dans l'ordre AIDA (retour d'une bêta-testeuse, 04/12/2026) : les nouveaux blocs reprennent le moteur."""
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "streamlit_app.py"


@pytest.fixture(scope="module")
def at():
    a = AppTest.from_file(str(APP), default_timeout=300)
    a.session_state["page"] = "synthese"
    return a.run()


def _html(at) -> str:
    return " ".join(m.value for m in at.markdown)


def test_ordre_verdict_probleme_gain_action(at):
    texte = _html(at)
    positions = [texte.index(x) for x in ("Objectif global atteint", "Points de vigilance",
                                          "Ce que rapporte la correction", "Qui doit agir", "Pour aller plus loin")]
    assert positions == sorted(positions)


def test_gain_egal_au_moteur(at):
    """Valeurs de N : gain.par_donnee (tests/test_gain.py) ; +1,58 pt pour la RC décennale corrigée."""
    texte = _html(at)
    assert "Provisions sinistres RC décennale" in texte and "Date de survenance des sinistres" in texte
    for g in ("+1,58 pt", "+0,44 pt", "+0,41 pt", "+0,31 pt"):
        assert g in texte


def test_qui_agit_egal_a_la_page_relances(at):
    from relances import relances, synthese
    from qdd_s2.campagne import Config, lancer_campagnes
    r = lancer_campagnes(Config())[0][-1]
    c = {"campagne": r.campagne, "date": r.date_arrete, "registre": r.registre,
         "controles": r.evaluation.controles, "gouv": r.gouvernance}
    t = synthese(relances(c))
    texte = _html(at)
    assert f"{len(t)} responsable(s) · {int(t['total'].sum())} point(s)" in texte
    assert all(nom in texte for nom in t["responsable"])
    at.button(key="synthese_relances").click().run()
    assert not at.exception and at.session_state["page"] == "relances"


def test_detail_replie_mais_present(at):
    """Les indicateurs détaillés restent accessibles : leurs boutons de détail existent toujours."""
    a = AppTest.from_file(str(APP), default_timeout=300)
    a.session_state["page"] = "synthese"
    a.run()
    assert any(b.key and b.key.startswith("tuile_") for b in a.button)
    assert any("Tous les indicateurs de la campagne" in e.label for e in a.expander)
