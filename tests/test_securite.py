"""Page « Sécurité et passage en entreprise » : les limites de l'assistant viennent de son code ; licence présente."""
from pathlib import Path

import assistant_qdd as a
from securite import ENTREPRISE, LIMITES, mesures

RACINE = Path(__file__).resolve().parents[1]


def test_mesures_lues_dans_le_code():
    texte = " ".join(t for _, t in mesures())
    assert f"{a.SQL_LIGNES_MAX} lignes" in texte and f"{a.SQL_DELAI} s" in texte and f"{a.LIGNES_MAX} lignes" in texte
    assert f"{a.BUDGET_VISITE:.2f} $".replace(".", ",") in texte
    assert len(LIMITES) >= 4 and {"Identité", "Rôles", "Données", "IA"} <= set(ENTREPRISE["Sujet"])


def test_licence_tous_droits_reserves():
    assert "Tous droits réservés" in (RACINE / "LICENSE").read_text(encoding="utf-8")
