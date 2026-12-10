"""Génère la page vitrine (output/vitrine.html) depuis le moteur : python scripts/construire_vitrine.py"""
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from qdd_s2.campagne import Config, lancer_campagnes  # noqa: E402
from lignes_anomalie import lignes  # noqa: E402
from vitrine import construire, donnees  # noqa: E402


def vue(c) -> dict:
    ev = c.evaluation
    return {"campagne": c.campagne, "date": c.date_arrete, "ind": ev.indicateurs, "gouv": c.gouvernance,
            "donnees": ev.donnees.reset_index().rename(columns={"index": "donnee_id"}), "controles": ev.controles,
            "couverture": c.couverture, "registre": c.registre, "journal": c.journal, "params": ev.params}


def calculer(base: Path = RACINE / "data" / "btp_fictif.duckdb") -> dict:
    camps, _ = lancer_campagnes(Config(base=base))
    c, prev = vue(camps[-1]), vue(camps[-2])
    return donnees(c, prev, lignes(str(base), c["date"]))


PAGES = RACINE / "docs" / "index.html"  # servi par GitHub Pages (branche main, dossier /docs)

if __name__ == "__main__":
    html = construire(calculer())
    for sortie in (RACINE / "output" / "vitrine.html", PAGES):
        sortie.parent.mkdir(exist_ok=True)
        sortie.write_text(html, encoding="utf-8")
        print(f"Vitrine écrite : {sortie}")
