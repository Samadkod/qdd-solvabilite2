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
    for attendu in ("97,49", "97,10 %", "Depuis N-1 (98,79 %) −1,29 pt", "Écart à l'objectif (97,10 %) +0,39 pt", "Objectif global atteint, avec réserves",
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
    from vitrine import URL_PAGES
    assert "http" not in html.replace("https://appassurancepy-", "").replace(URL_PAGES, "")  # aucune ressource externe


def test_anneau_sur_100_couleur_neutre(page):
    from vitrine import anneau
    _, html = page
    assert "/ 100" in html and 'class="arc"' in html and 'class="obj"' not in html and "Échelle 90" not in html
    assert 'stroke-dasharray="169.6 ' in anneau(0.5)  # moitié de l'anneau (2πr = 339,3)


def test_assistants_presentes_avec_chiffres_lus(page):
    d, html = page
    assert "Assistant QDD" in html and "Assistant Catalogue" in html
    from assistant_qdd import QUESTIONS_SANS_COMPTE
    assert f"Assistants : {QUESTIONS_SANS_COMPTE} questions en direct par visite" in html  # dans les limites
    assert "Version SAS à relancer" not in html  # retiré à la demande du propriétaire
    assert "Motard" not in html and "ISFA" not in html and "mémoire" not in html.lower()  # mémoire et mot « mémoire » retirés (propriétaire, 09-10/12/2026)
    assert d["nb_rapports"] == 22 and "parmi 22 rapports fictifs" in html
    assert "Ses limites" in html and "déclarative" in html


def test_page_github_pages_a_jour(page):
    """docs/index.html (GitHub Pages) doit être la vitrine régénérée : python scripts/construire_vitrine.py."""
    from scripts.construire_vitrine import PAGES
    _, html = page
    assert PAGES.read_text(encoding="utf-8") == html


def test_apercu_des_liens(page):
    """Balises d'aperçu (LinkedIn) et image docs/apercu.png au format recommandé 1200 × 627."""
    from PIL import Image
    from vitrine import URL_PAGES
    _, html = page
    assert f'<meta property="og:image" content="{URL_PAGES}apercu.png">' in html
    assert 'property="og:title"' in html and 'property="og:description"' in html
    with Image.open(RACINE / "docs" / "apercu.png") as im:
        assert im.size == (1200, 627)
