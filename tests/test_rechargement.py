"""Après une mise à jour, tous les modules du projet sont relus ensemble (incident du 06/12/2026)."""
import importlib
import os
import sys
import time

from rechargement import purger


def _ecrire(f, texte, decalage=0.0):
    f.write_text(texte, encoding="utf-8")
    t = time.time() + decalage
    os.utime(f, (t, t))


def _nettoyer():
    for n in ("mod_acces_t", "mod_app_t"):
        sys.modules.pop(n, None)


def test_mise_a_jour_entre_deux_executions(tmp_path, monkeypatch):
    """Cas de l'incident : module chargé à la 1re exécution, fichier mis à jour avant la 2e."""
    monkeypatch.syspath_prepend(str(tmp_path))
    racine, f = tmp_path.resolve(), tmp_path / "mod_acces_t.py"
    _ecrire(f, "def visible(): return 1\n", -60)
    _ecrire(tmp_path / "mod_app_t.py", "from mod_acces_t import visible\n", -60)
    depart, vus = time.time() - 30, {}
    importlib.import_module("mod_app_t")  # 1re exécution : rien n'a été noté avant les imports
    _ecrire(f, "def visible(): return 1\ndef au_menu(): return 2\n", +5)  # la mise à jour arrive
    retires = purger(racine, vus, depart)  # 2e exécution
    assert set(retires) == {"mod_acces_t", "mod_app_t"} and "mod_acces_t" not in sys.modules
    assert importlib.import_module("mod_acces_t").au_menu() == 2
    assert purger(racine, vus, depart) == []  # relu une fois, pas à chaque exécution
    _ecrire(f, "def visible(): return 1\ndef au_menu(): return 3\n", +10)  # mise à jour suivante
    assert "mod_acces_t" in purger(racine, vus, depart)
    _nettoyer()


def test_rien_ne_change_rien_n_est_relu(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(tmp_path))
    _ecrire(tmp_path / "mod_acces_t.py", "x = 1\n", -60)
    importlib.import_module("mod_acces_t")
    vus, depart = {}, time.time() - 30
    assert purger(tmp_path.resolve(), vus, depart) == [] and purger(tmp_path.resolve(), vus, depart) == []
    _nettoyer()


def test_les_bibliotheques_ne_sont_jamais_retirees(tmp_path):
    import pandas  # noqa: F401
    vus = {}
    purger(tmp_path.resolve(), vus, 0.0)
    assert "pandas" not in vus and "pandas" in sys.modules


def test_repere_au_demarrage_du_serveur():
    """Le repère est l'heure de démarrage du processus, pas celle du premier import : un serveur lancé avant
    l'arrivée de ce module doit quand même voir les fichiers mis à jour après son démarrage."""
    import rechargement
    assert rechargement.DEPART - rechargement.MARGE <= time.time()
    if os.path.exists("/proc/stat"):
        assert rechargement._depuis_proc() + rechargement.MARGE == rechargement.DEPART


def test_sans_effet_pendant_les_tests():
    from rechargement import recharger_si_mis_a_jour
    assert recharger_si_mis_a_jour() is False
