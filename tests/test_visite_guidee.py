"""Visite guidée et phrase de lecture de la note (E36) : chiffres tirés du moteur et des tuiles, pages existantes."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from synthese import tuiles  # noqa: E402
from qdd_s2.campagne import Config, lancer_campagnes  # noqa: E402
from visite_guidee import etapes, lecture_note  # noqa: E402

BASE = Path(__file__).resolve().parents[1] / "data" / "btp_fictif.duckdb"
CLES = ("ctrl_notes", "hors_tol", "ctrl_rouges", "ouvertes", "haute")


@pytest.fixture(scope="module")
def vue():
    if not BASE.exists():
        pytest.skip("base fictive absente")
    camps, _ = lancer_campagnes(Config(base=BASE))
    c = camps[-1]
    ev = c.evaluation
    v = {"campagne": c.campagne, "date": c.date_arrete, "ind": ev.indicateurs, "gouv": c.gouvernance,
         "donnees": ev.donnees.reset_index().rename(columns={"index": "donnee_id"}), "controles": ev.controles,
         "couverture": c.couverture, "registre": c.registre, "journal": c.journal, "params": ev.params}
    t = {x.cle: x for x in tuiles(v, None)}
    return v, {k: t[k].nombre for k in CLES}


def test_lecture_de_la_note_reprend_le_moteur(vue):
    v, n = vue
    fr = lecture_note(v["ind"], n["ctrl_notes"], v["params"], "fr")
    assert "97,49 %" in fr and "97,10 %" in fr and "8 données critiques" in fr and "28 contrôles" in fr
    assert "effet sur le SCR" in fr  # pondération par la sensibilité, réglage par défaut
    en = lecture_note(v["ind"], n["ctrl_notes"], v["params"], "en")
    assert "97.49 %" in en and "97.10 %" in en and "8 critical data items" in en


def test_cinq_etapes_avec_les_chiffres_de_la_synthese(vue):
    v, n = vue
    assert n == {"ctrl_notes": 28, "hors_tol": 2, "ctrl_rouges": 5, "ouvertes": 7, "haute": 5}
    for lang in ("fr", "en"):
        e = etapes(v["ind"], n, v["params"], lang)
        assert len(e) == 5
        texte = " ".join(x["titre"] + " " + x["texte"] for x in e)
        assert ("0,39 point" if lang == "fr" else "0.39 pt") in texte
        assert ("2 données critiques sur 8" if lang == "fr" else "2 critical data items out of 8") in texte
        assert "5" in e[2]["titre"] and "7" in e[3]["titre"] and "5" in e[3]["titre"]


def test_les_pages_des_etapes_existent_et_sont_publiques(vue):
    import ast
    from acces import PRIVEES
    arbre = ast.parse((BASE.parents[1] / "streamlit_app.py").read_text(encoding="utf-8"))
    menu = next(ast.literal_eval(x.value) for x in arbre.body
                if isinstance(x, ast.Assign) and getattr(x.targets[0], "id", None) == "PAGES")
    v, n = vue
    pages = {x["page"] for x in etapes(v["ind"], n, v["params"])}
    assert pages <= set(menu) and not pages & PRIVEES
