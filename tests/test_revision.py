"""Révision (fiches, QCM, vrai ou faux) : page à part de l'espace développement, avec la partie « Clôture annuelle »
(retour du propriétaire, 08/12/2026 : la fiche, rangée dans l'espace développement, avait disparu de son menu)."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

import acces

RACINE = Path(__file__).resolve().parents[1]


def test_page_revision_a_part_et_reservee_a_l_espace_developpement():
    """Page à part, pour la retrouver ; réservée à l'espace développement (décision du propriétaire, 08/12/2026)."""
    assert "revision" in acces.PRIVEES and "revision" not in acces.HORS_MENU
    source = (RACINE / "streamlit_app.py").read_text(encoding="utf-8")
    assert '"revision": ("Se former"' in source and '"revision": page_revision' in source


@pytest.mark.skipif(shutil.which("node") is None, reason="Node absent")
def test_contenu_cloture_annuelle_et_atelier_regenere():
    code = ("globalThis.window={};eval(require('fs').readFileSync(process.argv[1],'utf8'));"
            "const C=window.CONTENU;console.log(JSON.stringify(C))")
    c = json.loads(subprocess.run(["node", "-e", code, str(RACINE / "app" / "contenu.js")], capture_output=True,
                                  text=True, check=True).stdout)
    assert any(f["id"] == "cloture" for f in c["fiches"])
    q4 = [q for q in c["qcm"] if q["p"] == 4]
    assert len(q4) >= 8 and all(0 <= q["a"] < len(q["o"]) for q in c["qcm"])
    assert len([q for q in c["vf"] if q["p"] == 4]) >= 7
    html = (RACINE / "app" / "atelier_qdd_s2.html").read_text(encoding="utf-8")
    assert 'data-v="4">Clôture annuelle' in html and "La clôture annuelle et la remise des états" in html
    assert re.search(r"14 semaines", html)


def test_nombres_de_l_atelier_calcules_depuis_le_contenu():
    """L'en-tête affichait « 32 questions » après l'ajout de la partie clôture : les nombres sont calculés."""
    t = (RACINE / "app" / "template.html").read_text(encoding="utf-8")
    assert all(f'data-compte="{k}"' in t for k in ("fiches", "qcm", "vf"))
    assert "32 questions" not in t and "30 affirmations" not in t and "17 fiches" not in t
