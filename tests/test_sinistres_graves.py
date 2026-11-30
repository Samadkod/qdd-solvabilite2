"""Sinistralité grave : dossiers au-delà du seuil, constats cohérents avec « Lignes en anomalie », valeurs de N."""
from collections import Counter
from pathlib import Path

import pytest

from lignes_anomalie import lignes
from sinistres_graves import ANOMALIE, CONTROLES, SEUIL_DEFAUT, analyser, synthese, tableau

BASE = Path(__file__).resolve().parents[1] / "data" / "btp_fictif.duckdb"
N = "2026-09-30"


@pytest.fixture(scope="module")
def g():
    if not BASE.exists():
        pytest.skip("base fictive absente")
    return analyser(BASE, N)


def test_valeurs_de_la_campagne_n(g):
    s = synthese(g)
    assert s["graves"] == 188 and s["anomalies"] == 13 and round(s["part"], 3) == 0.271
    assert (g["provision_dossier"] >= SEUIL_DEFAUT).all()
    assert Counter(code for c in g["constats"] for _, code, _, _ in c) == {"G2": 8, "C07": 4, "C04": 1}


def test_coherent_avec_les_lignes_en_anomalie(g):
    """Un dossier grave signalé par C04 à C07 l'est aussi dans « Lignes en anomalie », et inversement."""
    lig = lignes(BASE, N)
    attendus = {(r.controle, r.objet) for r in lig[lig["controle"].isin(CONTROLES)].itertuples()
                if r.objet in set(g["sinistre_id"])}
    obtenus = {(code, r.sinistre_id) for r in g.itertuples() for _, code, _, _ in r.constats if code in CONTROLES}
    assert obtenus == attendus


def test_seuil_et_tableau(g):
    plus_haut = analyser(BASE, N, 1_000_000.0)
    assert len(plus_haut) == 40 and len(plus_haut) < len(g)
    t = tableau(g)
    assert len(t) == len(g) and (t["Résultat"] == ANOMALIE).sum() == 13
    assert all(r == "—" or r for r in t["Responsable"])
