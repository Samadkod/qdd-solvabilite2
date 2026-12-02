"""Exporte les tables de la base fictive en CSV pour la version SAS (sas/donnees_demo/).

Format lu par sas/01_import_demo.sas : séparateur « ; », en-tête, dates AAAA-MM-JJ. Les tables déjà présentes
sont reproduites à l'octet près (tests/test_campagne.py le vérifie) ; à relancer après
python scripts/generer_donnees_btp.py si une table change ou s'ajoute.

Usage : python scripts/exporter_donnees_sas.py
"""
from __future__ import annotations

from pathlib import Path

import duckdb

RACINE = Path(__file__).resolve().parents[1]
BASE = RACINE / "data" / "btp_fictif.duckdb"
CIBLE = RACINE / "sas" / "donnees_demo"


def requete(con, table: str) -> str:
    """SELECT de la table, horodatages ramenés à la date (SAS les lit en yymmdd10.)."""
    cols = con.execute(f"DESCRIBE {table}").fetchall()
    return "SELECT " + ", ".join(f"CAST({c} AS DATE) AS {c}" if t.startswith("TIMESTAMP") else c
                                 for c, t, *_ in cols) + f" FROM {table}"


def exporter(base: Path = BASE, cible: Path = CIBLE) -> list[Path]:
    con = duckdb.connect(str(base), read_only=True)
    try:
        tables = [r[0] for r in con.execute("SHOW TABLES").fetchall()]
        sorties = []
        for t in tables:
            p = cible / f"{t}.csv"
            con.execute(f"COPY ({requete(con, t)}) TO '{p}' (HEADER, DELIMITER ';')")
            sorties.append(p)
        return sorties
    finally:
        con.close()


if __name__ == "__main__":
    for p in exporter():
        print(p.relative_to(RACINE))
