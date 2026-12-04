"""Synthèse en trois questions (retours du 04/12/2026) : est-on bon ? qu'est-ce qui ne va pas ? que faire ?

Chaque chiffre affiché est repris du moteur : note et objectif, données hors tolérance, plan prioritaire
(gain.plan_prioritaire, recalculé sur une copie), variation N-1 → N, relances.
"""
import re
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


def _texte(at) -> str:
    """Texte visible des blocs HTML (balises retirées, espaces réduits)."""
    brut = " ".join(m.value for m in at.markdown if "<style" not in m.value)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", brut)).replace("&#x27;", "'")


def test_ordre_des_blocs(at):
    texte = _texte(at)
    positions = [texte.index(x) for x in ("Objectif global atteint, avec réserves", "Ce qui ne va pas",
                                          "Le plan d'action", "Le détail")]
    assert positions == sorted(positions)
    assert not at.exception


def test_verdict_egal_au_moteur(at):
    texte = _texte(at)
    assert "97,49" in texte and "objectif 97,10 %" in texte
    assert "La note est 0,39 pt au-dessus de l'objectif, mais 2 des 8 données critiques sont hors tolérance." in texte
    # variation N-1 → N : étapes du moteur (qdd_s2.variation), les deux plus fortes
    assert ("En baisse de 1,29 pt depuis N-1 (98,79 %) : des contrôles moins bons (−0,70 pt) et des contrôles non "
            "refaits à temps (−0,59 pt).") in texte


def test_problemes_nommes_avec_leurs_points(at):
    texte = _texte(at)
    assert "Provisions sinistres RC décennale Bloquant" in texte
    assert "Date de survenance des sinistres À corriger" in texte
    assert "95,98 % pour un seuil de 99,32 %" in texte  # R03 RC décennale
    assert "93,69 % pour un seuil de 97,10 % · non refait depuis 1 période" in texte  # C07
    assert "1 sur 11 ne reprend pas exactement sa source" in texte and "concordance 96,91 % (exigé 99,90 %)" in texte


def test_plan_egal_au_moteur(at):
    from gain import plan_prioritaire
    from qdd_s2.campagne import Config, lancer_campagnes
    r = lancer_campagnes(Config())[0][-1]
    ev = r.evaluation
    c = {"campagne": r.campagne, "date": r.date_arrete, "registre": r.registre, "controles": ev.controles,
         "params": ev.params, "donnees": ev.donnees.reset_index().rename(columns={"index": "donnee_id"})}
    plan, bilan = plan_prioritaire(c, ev.params)
    texte = _texte(at)
    attendus = ["Corriger les lignes, puis refaire le contrôle R03 · RC_DECENNALE",
                "Actuariat dépassée depuis le 30/05/2026 +1,06 pt",
                "Refaire le contrôle R04 · RC_DECENNALE", "Contrôle de gestion avant le 30/10/2026 +0,44 pt",
                "Provisions sinistres RC décennale → Conforme",
                "Direction sinistres dépassée depuis le 30/07/2026 +0,31 pt",
                "Date de survenance des sinistres → Conforme",
                "Rectifier l'état avant son envoi Q02 · DOMMAGES_OUVRAGE", "Équipe QDD avant le 30/10/2026"]
    positions = [texte.index(x) for x in attendus]
    assert positions == sorted(positions)
    assert (f"note 97,49 % → {bilan['note_apres'] * 100:.2f} %".replace(".", ",")) in texte
    assert "0 donnée critique hors tolérance · QRT 11/11 conformes" in texte and len(plan) == 3


def test_hors_plan_et_relances(at):
    """13 points à relancer, 6 couverts par le plan (anomalies et retards des 4 points) : 7 restent à suivre."""
    assert any("Hors plan : 7 autre(s) point(s) à suivre chez 4 responsable(s)" in c.value for c in at.caption)
    a = AppTest.from_file(str(APP), default_timeout=300)
    a.session_state["page"] = "synthese"
    a.run()
    a.button(key="synthese_relances").click().run()
    assert not a.exception and a.session_state["page"] == "relances"


def test_detail_en_onglets(at):
    """Le détail reste accessible (indicateurs, écarts, Pareto, exports) mais n'occupe plus le haut de la page."""
    assert [t.label for t in at.tabs][:4] == ["Tous les indicateurs", "Points hors seuil",
                                             "Où concentrer les corrections", "Exports et preuves"]
    assert any(b.key and b.key.startswith("tuile_") for b in at.button)
    assert any(b.label == "Registre (CSV)" for b in at.get("download_button"))
