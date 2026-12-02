"""Contrôles de chargement : règle de volumétrie (seuil 10 %, petites tables, tables vides) et exécution des requêtes."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import chargement as ch  # noqa: E402
from lignes_anomalie import referentiel  # noqa: E402

BASE = Path(__file__).resolve().parents[1] / "data" / "btp_fictif.duckdb"


@pytest.mark.parametrize("prec,cour,attendu", [
    (6106, 6178, "Normal"),          # +1,2 % : variation normale du SI fictif
    (6000, 6600, "Normal"),          # +10,0 % : pile au seuil, pas d'alerte
    (6000, 6601, "À expliquer"),     # au-delà de 10 %
    (6000, 5399, "À expliquer"),     # baisse de plus de 10 % (chargement partiel)
    (3, 3, "Normal"),                # petite table inchangée
    (3, 2, "À expliquer"),           # petite table : un segment a disparu
    (6000, 0, "Bloquant"),           # table vide
    (6000, None, "Bloquant"),        # table absente
    (None, 500, "Sans référence"),   # premier trimestre
    (0, 500, "Sans référence"),      # vide au trimestre précédent (comme en SAS)
])
def test_regle_de_volumetrie(prec, cour, attendu):
    assert ch.statut_volume(prec, cour)[0] == attendu


def test_explication_en_francais():
    assert ch.statut_volume(6106, 6178)[1] == "Variation de +1,2 %, sous le seuil de 10 %."
    assert ch.statut_volume(6000, 5000)[1] == "Variation de -16,7 % : au-delà du seuil de 10 %."


def test_aucune_fausse_alerte_sur_le_si_fictif():
    if not BASE.exists():
        pytest.skip("base fictive absente")
    from qdd_s2.campagne import Config, lancer_campagnes
    camps, _ = lancer_campagnes(Config(base=BASE))
    v = ch.volumetrie({"journal": camps[-1].journal}, {"journal": camps[-2].journal})  # N-1 -> N
    # N-1 -> N : une seule alerte, justifiée. En N, l'extraction du triangle de provisionnement passe à une
    # fenêtre glissante de 10 années d'origine (anomalie voulue, détectée par C12) : une ligne de moins par segment.
    alertes = v[v["Statut"] != "Normal"]
    assert len(v) == 21 and alertes["Table"].tolist() == ["provisionnement_triangles"]
    # N-2 -> N-1 : une seule alerte, justifiée. Le triangle S.19.01 de mars compte 12 années de survenance
    # par segment au lieu de 11 : l'année 2015 n'y existe que par 3 sinistres survenus avant l'effet du
    # contrat (anomalies C07). La règle signale bien une petite table modifiée, à expliquer.
    v = ch.volumetrie({"journal": camps[-2].journal}, {"journal": camps[-3].journal})
    alertes = v[v["Statut"] != "Normal"]
    # (même raison pour le triangle de l'outil de provisionnement, qui suit les années de l'entrepôt)
    assert alertes["Table"].tolist() == ["provisionnement_triangles", "qrt_s1901_diagonale"]
    assert (alertes["Statut"] == "À expliquer").all()
    exe = ch.execution(BASE, "2026-09-30", referentiel())
    assert len(exe) == 25 and (exe["Statut"] == "Exécuté").all()


def test_echec_technique_consigne_sans_arreter(tmp_path):
    import duckdb
    vide = tmp_path / "vide.duckdb"
    duckdb.connect(str(vide)).close()  # base sans aucune table
    exe = ch.execution(vide, "2026-09-30", referentiel())
    assert len(exe) == 25 and (exe["Statut"] == "Échec technique").all()
    assert exe["Message"].str.contains("CatalogException").all()
