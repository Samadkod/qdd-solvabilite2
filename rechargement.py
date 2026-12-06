"""Rechargement complet des modules du projet quand un fichier a changé (après une mise à jour sur Streamlit Cloud).

Incident du 06/12/2026 : après la publication, le serveur en ligne a relu `streamlit_app.py` mais gardé en mémoire
l'ancien module `acces` (sans `au_menu`) : ImportError pour tous les visiteurs jusqu'au « Reboot app ». Streamlit ne
recharge pas toujours les modules importés. Ici, à chaque exécution, on compare la date de modification de chaque
fichier du projet déjà chargé à celle notée au premier passage ; si l'un a changé, tous les modules du projet sont
retirés de la mémoire (ils sont relus par les imports qui suivent) et les caches sont vidés, pour ne pas mêler
l'ancien et le nouveau code. Les bibliothèques installées ne sont jamais touchées.
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parent
_vus: dict[str, float] = {}


def _demarrage_du_processus() -> float:
    """Heure de démarrage du serveur : un fichier du projet modifié après elle a pu être chargé avant sa modification.
    L'heure du premier import de ce module ne suffit pas : sur un serveur lancé avant l'arrivée de ce module, les
    modules déjà chargés passaient inaperçus (vérifié le 06/12/2026). Linux (Streamlit Cloud) : /proc ; ailleurs,
    repli sur l'heure d'import."""
    try:
        return _depuis_proc()
    except (OSError, ValueError, IndexError):
        return time.time()


def _depuis_proc() -> float:
    with open("/proc/stat", encoding="ascii") as f:
        boot = next(float(l.split()[1]) for l in f if l.startswith("btime "))
    with open(f"/proc/{os.getpid()}/stat", encoding="ascii") as f:
        champs = f.read().rsplit(")", 1)[1].split()
    return boot + int(champs[19]) / os.sysconf("SC_CLK_TCK")


# Marge : l'heure de démarrage du système est donnée à la seconde près (arrondie vers le bas) ; sans marge, un fichier
# écrit juste avant le lancement passait pour modifié après (vu le 06/12/2026 : relecture en plein test).
MARGE = 2.0
DEPART = _demarrage_du_processus() + MARGE


def _fichier_du_projet(module, racine: Path) -> Path | None:
    f = getattr(module, "__file__", None)
    if not f:
        return None
    p = Path(f).resolve()
    if racine not in p.parents or any(x in p.parts for x in ("site-packages", "dist-packages", ".venv", "venv")):
        return None
    return p


def _date(p: Path) -> float:
    try:
        return p.stat().st_mtime
    except OSError:
        return -1.0


def modules_perimes(racine: Path = RACINE, vus: dict[str, float] | None = None,
                    depart: float | None = None) -> list[str]:
    """Modules du projet dont le fichier a changé depuis qu'on l'a vu, ou, vu pour la 1re fois, modifié après le
    démarrage du serveur. Note la date de chaque module."""
    vus = _vus if vus is None else vus
    depart = DEPART if depart is None else depart
    perimes = []
    for nom, m in list(sys.modules.items()):
        if nom in (__name__, "__main__"):
            continue
        p = _fichier_du_projet(m, racine)
        if p is None:
            continue
        t = _date(p)
        if (vus[nom] != t) if nom in vus else (t > depart):
            perimes.append(nom)
        vus[nom] = t
    return perimes


def purger(racine: Path = RACINE, vus: dict[str, float] | None = None, depart: float | None = None) -> list[str]:
    """Si un module du projet est périmé, retire de la mémoire tous les modules du projet ; rend leurs noms.
    Les dates notées sont gardées : le module relu n'est pas compté périmé une seconde fois."""
    if not modules_perimes(racine, vus, depart):
        return []
    retires = [n for n, m in list(sys.modules.items())
               if n not in (__name__, "__main__") and _fichier_du_projet(m, racine) is not None]
    for n in retires:
        sys.modules.pop(n, None)
    return retires


def recharger_si_mis_a_jour() -> bool:
    """À appeler en tête de l'application, avant les imports du projet. Sans effet pendant les tests automatiques :
    une relecture y effacerait les fonctions remplacées par les tests (monkeypatch)."""
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return False
    retires = purger()
    if retires:
        import streamlit as st
        st.cache_data.clear()
        st.cache_resource.clear()
    return bool(retires)
