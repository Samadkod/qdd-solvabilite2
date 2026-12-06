"""Noms en clair à l'écran, codes inchangés dans les identifiants et les exports (décision du propriétaire,
06/12/2026)."""
import re
from pathlib import Path

import pytest

from noms_clair import en_clair, point, segment

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "streamlit_app.py")
CODES = re.compile(r"(?<![A-Za-z0-9_])(RC_DECENNALE|DOMMAGES_OUVRAGE|AUTO_FLOTTE)(?![A-Za-z0-9_])")


def test_regles_de_nommage():
    assert point("R04|RC_DECENNALE") == "R04 · RC décennale"
    assert point("C07|TOUS") == "C07 · Transverse" and point("F05") == "F05"
    assert segment("AUTO_FLOTTE") == "Flottes auto" and segment("DOMMAGES_OUVRAGE") == "Dommages-ouvrage"
    # un identifiant de donnée garde son code ; un code isolé dans une liste est traduit
    assert en_clair("provisions_sinistres_RC_DECENNALE") == "provisions_sinistres_RC_DECENNALE"
    assert en_clair("ACTIONS, RC_DECENNALE") == "Actions, RC décennale"


@pytest.mark.parametrize("page", ["synthese", "relances", "lignes", "regles", "controles", "anomalies", "guide"])
def test_aucun_code_de_segment_a_l_ecran(page):
    """Ni dans les textes, ni dans les listes de choix, ni dans les tableaux (hors identifiants de données)."""
    at = AppTest.from_file(APP, default_timeout=300)
    at.session_state["page"] = page
    at.run()
    assert not at.exception
    textes = [str(e.value) for k in ("markdown", "caption", "info", "warning", "success") for e in getattr(at, k)
              if "<style" not in str(e.value)]
    textes += [str(o) for k in ("selectbox", "multiselect") for w in getattr(at, k) for o in w.options]
    for d in at.dataframe:
        df = d.value
        textes += [str(v) for col in df.columns if col not in ("donnee_id",) for v in df[col].astype(str)]
    trouves = sorted({m.group(1) for t in textes for m in CODES.finditer(t)})
    assert trouves == [], f"{page} : {trouves}"
