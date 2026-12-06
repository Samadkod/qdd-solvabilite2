"""Noms en clair des segments et des classes d'actifs, pour l'affichage seulement (décision du propriétaire,
06/12/2026 : « RC décennale », « Dommages-ouvrage », « Flottes auto » plutôt que RC_DECENNALE…).

Les codes restent les valeurs internes : identifiants des points de contrôle (R04|RC_DECENNALE), des données
(provisions_sinistres_RC_DECENNALE), des anomalies, des fichiers téléchargés et des exports SAS / Qlik, qui doivent
rester identiques d'un outil à l'autre. Seul ce que l'on lit à l'écran change.
"""
from __future__ import annotations

import re

SEGMENTS = {"RC_DECENNALE": "RC décennale", "DOMMAGES_OUVRAGE": "Dommages-ouvrage", "AUTO_FLOTTE": "Flottes auto",
            "ACTIONS": "Actions", "OBLIGATIONS": "Obligations"}
TRANSVERSE = "Transverse"
# Un code isolé seulement : pas celui collé à un identifiant (provisions_sinistres_RC_DECENNALE reste tel quel).
_MOTIF = re.compile(r"(?<![A-Za-z0-9_])(" + "|".join(SEGMENTS) + r")(?![A-Za-z0-9_])")


def segment(code) -> str:
    """Nom en clair d'un segment, d'une classe d'actifs ou de la maille « TOUS »."""
    c = str(code)
    return TRANSVERSE if c == "TOUS" else SEGMENTS.get(c, c)


def point(pid, sep: str = " · ") -> str:
    """Point de contrôle lisible : « R04|RC_DECENNALE » → « R04 · RC décennale ». Un identifiant sans maille
    (flux, état QRT) est rendu tel quel."""
    p = str(pid)
    if "|" not in p:
        return p
    code, maille = p.split("|", 1)
    return f"{code}{sep}{segment(maille)}"


def en_clair(texte) -> str:
    """Remplace les codes de segment isolés dans un texte (listes « ACTIONS, RC_DECENNALE », phrases)."""
    return _MOTIF.sub(lambda m: SEGMENTS[m.group(1)], str(texte))
