"""Fiche « pourquoi certains contrôles ne comptent pas dans la note » : chiffres recalculés par le moteur."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fiche_hors_note import calcul, familles  # noqa: E402
from qdd_s2.campagne import Config, lancer_campagnes  # noqa: E402


@pytest.fixture(scope="module")
def c():
    camps, _ = lancer_campagnes(Config())
    r = camps[-1]
    ev = r.evaluation
    return {"campagne": r.campagne, "date": r.date_arrete, "params": ev.params, "controles": ev.controles,
            "donnees": ev.donnees.reset_index().rename(columns={"index": "donnee_id"})}


def test_familles_hors_note(c):
    qrt, aval = familles(c["controles"])
    assert set(qrt["controle_id"].str[:3]) == {"Q01", "Q02", "Q03", "Q04"} and len(qrt) == 11
    assert set(aval["controle_id"].str[:3]) == {"R07", "R08", "R09", "C11", "C12"} and len(aval) == 14


def test_note_si_les_flux_aval_comptaient(c):
    r = calcul(c)
    assert round(r["note"], 4) == 0.9749 and round(r["note_si"], 4) == 0.9795  # règle 1 bis (CLAUDE.md)
    assert (r["hors_tol"], r["hors_tol_si"], r["nb_critiques"]) == (2, 1, 8)
    change = {d["donnee_id"]: (d["statut"], d["statut_si"]) for d in r["statuts_qui_changent"]}
    assert change == {"date_survenance": ("À corriger", "Conforme"),
                      "provisions_sinistres_RC_DECENNALE": ("Bloquant", "À corriger")}


def test_page_regles_affiche_la_fiche():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "streamlit_app.py"), default_timeout=120)
    at.query_params["page"] = "regles"
    at.run()
    assert not at.exception
    fiche = next(e for e in at.expander if e.label.startswith("Comprendre : pourquoi certains contrôles"))
    texte = " ".join(m.value for m in fiche.markdown)
    assert "97,49 %" in texte and "97,95 %" in texte and "R08 · Dommages-ouvrage" in texte
