"""Plan d'action en haut de la page Relances (décision du propriétaire, 06/12/2026) : chiffres égaux au moteur."""
import re
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "streamlit_app.py"


@pytest.fixture(scope="module")
def at():
    a = AppTest.from_file(str(APP), default_timeout=300)
    a.session_state["page"] = "relances"
    return a.run()


def _texte(at) -> str:
    brut = " ".join(m.value for m in at.markdown if "<style" not in m.value)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", brut)).replace("&#x27;", "'")


def test_plan_en_tete_de_relances(at):
    assert not at.exception
    texte = _texte(at)
    assert texte.index("Par où commencer · 4 action(s)") < texte.index("Tous les points à relancer, par responsable")
    attendus = ["Corriger les lignes, puis refaire le contrôle R03 · RC_DECENNALE",
                "Actuariat dépassée depuis le 30/05/2026 +1,06 pt",
                "Refaire le contrôle R04 · RC_DECENNALE", "Contrôle de gestion avant le 30/10/2026 +0,44 pt",
                "Provisions sinistres RC décennale → Conforme",
                "Direction sinistres dépassée depuis le 30/07/2026 +0,31 pt",
                "Date de survenance des sinistres → Conforme",
                "Rectifier l'état avant son envoi Q02 · DOMMAGES_OUVRAGE", "Équipe QDD avant le 30/10/2026"]
    positions = [texte.index(x) for x in attendus]
    assert positions == sorted(positions)
    assert "note 97,49 % → 99,30 % · 0 donnée critique hors tolérance · QRT 11/11 conformes" in texte


def test_points_hors_plan(at):
    """13 points à relancer, 6 couverts par le plan (anomalies et retards des 4 points) : 7 restent listés."""
    assert any(c.value.startswith("Hors plan : 7 autre(s) point(s) chez 4 responsable(s)") for c in at.caption)


def test_synthese_sans_plan():
    """La Synthèse redevient la version publiée : points critiques hors seuil visibles, pas de plan d'action."""
    a = AppTest.from_file(str(APP), default_timeout=300)
    a.session_state["page"] = "synthese"
    a.run()
    texte = _texte(a)
    assert "Points critiques hors seuil" in texte and "Par où commencer" not in texte
    assert not any("Points critiques hors seuil" in e.label for e in a.expander)
