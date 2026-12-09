"""Page vitrine : chaque chiffre affiché vient du moteur et des tuiles ; aucune affirmation de la maquette écartée."""
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))
BASE = RACINE / "data" / "btp_fictif.duckdb"


@pytest.fixture(scope="module")
def page():
    if not BASE.exists():
        pytest.skip("base fictive absente")
    from scripts.construire_vitrine import calculer
    from vitrine import construire
    d = calculer(BASE)
    return d, construire(d)


def test_valeurs_de_reference(page):
    import re
    d, html = page
    texte = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))  # texte visible, balises retirées
    for attendu in ("97,49", "97,10 %", "98,79 %", "(−1,29 pt)", "+0,39 pt", "Objectif global atteint, avec réserves",
                    "2 données critiques hors tolérance", "5 contrôles bloquants", "5 anomalies graves sur 7 ouvertes",
                    "6 contrôles en retard", "1 sur 11 non conforme", "3 anomalies clôturées au registre",
                    "Sur 307 lignes", "25 contrôles SQL"):
        assert attendu in texte, attendu


def test_points_critiques_et_pareto_suivent_le_moteur(page):
    d, html = page
    assert [(c["code"], round(c["ecart"], 2)) for c in d["critiques"]][:2] == [("R04", -4.73), ("C07", -3.42)]
    assert len(d["critiques"]) == 7  # 5 bloquants + 2 à corriger, comme la Synthèse
    assert [r["Contrôle"] for r in d["pareto"]] == ["C10", "C07", "C01", "C11", "C06"]
    assert "Provisions gestion vs entrepôt vs actuariat" in html  # vrai libellé de R03


def test_affirmations_ecartees_de_la_maquette(page):
    _, html = page
    for faux in ("ne dégradent pas la note", "clôturées dans la campagne", "chemin le plus court",
                 "vient de cinq contrôles", "plage habituelle", "Contrôle RC décennale"):
        assert faux not in html, faux
    assert "ne mesure ni la gravité métier ni l'effet sur la note" in html
    assert "http" not in html.replace("https://appassurancepy-", "")  # aucune ressource externe
