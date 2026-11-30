"""Page « En 1 minute » : chiffres lus dans le moteur, missions reprises du guide, ligne SAS honnête, PDF."""
import pytest

from accueil import LINKEDIN, TEXTES, chiffres, ligne_sas, markdown, missions
from qdd_s2.campagne import Config, lancer_campagnes


@pytest.fixture(scope="module")
def n():
    r = lancer_campagnes(Config())[0][-1]
    return {"campagne": r.campagne, "ind": r.evaluation.indicateurs, "controles": r.evaluation.controles}


def test_chiffres_du_moteur(n):
    ch = chiffres(n)
    assert ch["regles"] == 20 and ch["note"] == n["ind"]["note"] and ch["objectif"] == n["ind"]["note_min"]
    md = markdown(n, "fr")
    assert "97,49 %" in md and "97,10 %" in md and "linkedin.com/in/skodon" in md


def test_missions_du_guide_et_ligne_sas():
    from guide_terrain import MISSIONS
    assert len(missions()) == len(MISSIONS)
    # sans fichier d'exécution versionné, aucune affirmation chiffrée sur la parité SAS
    import verification_sas as v
    if not v.FICHIER.exists():
        assert ligne_sas("fr") == TEXTES["fr"]["sas_sans"]


def test_anglais_complet():
    assert set(TEXTES["fr"]) == set(TEXTES["en"]) and LINKEDIN.endswith("/skodon")


def test_pdf(n):
    from export_pdf import pdf_depuis_markdown
    assert pdf_depuis_markdown(markdown(n, "en"), "Samadou Kodon")[:4] == b"%PDF"
