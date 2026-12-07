"""Catalogue des rapports (E44) : construit depuis les requêtes, liens uniquement issus du catalogue, fiabilité mesurée."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import catalogue_rapports as cr  # noqa: E402

BASE = Path(__file__).resolve().parents[1] / "data" / "btp_fictif.duckdb"
REF = cr.RACINE / "referentiels"


@pytest.fixture(scope="module")
def cat():
    if not BASE.exists():
        pytest.skip("base fictive absente")
    return cr.catalogue(str(BASE))


def test_catalogue_construit_depuis_les_requetes(cat):
    import duckdb
    tables = {t for (t,) in duckdb.connect(str(BASE), read_only=True).execute(
        "SELECT table_name FROM information_schema.tables").fetchall()}
    assert len(cat) == 22 and cat["rapport_id"].is_unique
    assert (cat["erreur"] == "").all(), "chaque rapport doit s'exécuter sur la base"
    assert (cat["lignes_exemple"] > 0).all()
    assert all(t and set(t) <= tables for t in cat["tables"])
    fin02 = cat.set_index("rapport_id").loc["FIN-02"]
    assert fin02["tables"] == ["placements_compta", "placements_depositaire"]
    assert [(p["nom"], p["obligatoire"]) for p in cat.set_index("rapport_id").loc["CTR-02", "parametres"]] == \
        [("arrete", True), ("code_activite", False)]


def test_un_parametre_obligatoire_manquant_est_refuse(cat):
    r = cat.set_index("rapport_id").loc["SIN-01"]
    with pytest.raises(ValueError, match="Date de début"):
        cr.executer(BASE, r["requete"], {"arrete": "2026-09-30", "fin": "2026-09-30"})


def test_valeurs_reconnues_et_lien_prerempli(cat):
    r = cr.chercher("Contrats pour le code activité 4120A", BASE)
    assert r["trouve"] and r["resultats"][0]["lien"] == "?page=catalogue&rapport=CTR-02&code_activite=4120A"
    r = cr.chercher("Les sinistres déclarés au mois d'août", BASE)
    assert r["resultats"][0]["lien"] == "?page=catalogue&rapport=SIN-01&debut=2026-08-01&fin=2026-08-31"


def test_pas_de_faux_lien_quand_rien_ne_convient(cat):
    r = cr.chercher("Export des contrats résiliés d'un bailleur", BASE)
    assert not r["trouve"] and {"resilie", "bailleur"} <= set(r["mots_non_reconnus"])
    assert all(x["rapport_id"] in set(cat["rapport_id"]) for x in r["resultats"])


def test_deux_rapports_a_egalite_ne_sont_pas_tranches_au_hasard(cat):
    r = cr.chercher("Primes acquises en comptabilité", BASE)
    assert r["ambigu"] and not r["trouve"] and {"CPT-01", "CPT-03"} <= {x["rapport_id"] for x in r["resultats"]}


@pytest.mark.parametrize("fichier, justes, pistes, n", [
    ("questions_rapports", 25, 26, 26),            # réglage
    ("questions_rapports_controle", 7, 11, 12),    # contrôle (a révélé des défauts corrigés ensuite)
    ("questions_rapports_test", 11, 14, 14),       # test : passé une seule fois, sans retouche
])
def test_fiabilite_mesuree(cat, fichier, justes, pistes, n):
    f = cr.fiabilite(BASE, REF / f"{fichier}.csv")
    assert len(f) == n
    assert int(f["erreur_sure"].sum()) == 0, "aucun mauvais rapport ne doit être présenté comme sûr"
    assert (int(f["juste"].sum()), int(f["dans_pistes"].sum())) == (justes, pistes)


def test_outil_de_l_assistant(cat):
    from assistant_qdd import executer_outil
    res = executer_outil("chercher_rapport", {"question": "inventaire des titres chez le dépositaire"},
                         {"camps": [], "var": None, "base": BASE})
    assert res["page"].startswith("fiche du rapport") and res["trouve"]
    assert res["resultats"][0]["rapport_id"] == "FIN-01" and "lien" not in res["resultats"][0]  # fiche sous la réponse


def test_table_etablie_dans_la_conversation_passe_en_tete():
    """« je veux la télécharger » après « gestion_sinistres » (propriétaire, 07/12/2026) : la piste ouverte doit lire
    cette table, et non la copie de l'entrepôt ; sans table, le classement par mots est inchangé."""
    q = "je veux télécharger la table avec la date de survenance"
    chercher = cr.chercher
    sans = [x["rapport_id"] for x in chercher(q, BASE)["resultats"]]
    avec = chercher(q, BASE, table="gestion_sinistres")["resultats"]
    assert sans[0] == "DWH-01"
    assert avec[0]["tables"] == ["gestion_sinistres"] and avec[0]["rapport_id"] == "PROV-01"
    assert [x["rapport_id"] for x in chercher("je veux la telecharger", BASE, table="gestion_sinistres")["resultats"]]
