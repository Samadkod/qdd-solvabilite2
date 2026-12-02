"""Avis sur les réponses de l'assistant : statistiques, enregistrement sans base, pouce et formulaire dans la page."""
from pathlib import Path

import pandas as pd
import pytest

import avis_assistant as av

APP = Path(__file__).resolve().parents[1] / "streamlit_app.py"


def test_statistiques_sur_des_avis_fictifs():
    df = pd.DataFrame({
        "cree_le": pd.to_datetime(["2026-12-01", "2026-12-02", "2026-12-02", "2026-12-09"], utc=True),
        "pouce": [1, 1, -1, 1], "raisons": [["Clair", "Utile"], None, ["Trop long"], ["Utile"]],
        "commentaire": [None, None, "trop de détails", None]})
    s = av.statistiques(df)
    assert s["avis"] == 4 and s["satisfaction"] == 0.75 and s["avec_details"] == 3
    r = s["raisons"].set_index(["Avis", "Raison"])["Nombre"]
    assert r[("Pouce levé", "Utile")] == 2 and r[("Pouce baissé", "Trop long")] == 1
    assert s["semaines"]["Avis"].sum() == 4
    assert av.statistiques(df.head(0))["satisfaction"] is None


def test_sans_base_rien_n_est_enregistre(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    assert av.enregistrer_pouce(1, "normal", "N", False, 3.0, 0.05, "test") is None
    assert av.enregistrer_details(12, ["Clair"], "ok") is False
    assert av.enregistrer_details(-1, ["Clair"], "ok") is False
    assert len(av.RAISONS_POSITIVES) == 5 and "Faux" in av.RAISONS_NEGATIVES and av.COMMENTAIRE_MAX == 300


def _conversation():
    from assistant_qdd import _nouvelle
    conv = _nouvelle("N")
    conv["titre"] = "Essai"
    conv["fil"] = [{"role": "user", "texte": "q", "date": conv["cree"], "pieces": []},
                   {"role": "assistant", "texte": "Réponse.", "sources": [], "erreur": False, "date": conv["cree"],
                    "duree": 2.0, "avis": None, "consultations": [], "reflexion": [], "jetons": 10, "cout": 0.01}]
    return conv


def test_pouce_enregistre_une_seule_fois_puis_formulaire(monkeypatch):
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest
    appels = []
    monkeypatch.setattr(av, "enregistrer_pouce", lambda *a, **k: appels.append(a) or 42)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "factice")
    monkeypatch.delenv("ASSISTANT_MODE", raising=False)
    at = AppTest.from_file(str(APP), default_timeout=300)
    at.session_state["page"] = "assistant"
    at.session_state["assistant_convs"] = [_conversation()]
    at.run()
    at.button(key="assistant_avis_0_1_1").click().run()
    assert not at.exception and len(appels) == 1 and appels[0][0] == 1
    m = at.session_state["assistant_convs"][0]["fil"][1]
    assert m["avis"] == 1 and m["avis_id"] == 42
    assert any("Qu'est-ce qui s'est bien passé" in x.value for x in at.markdown)
    at.button(key="assistant_avis_0_1_1").click().run()   # retire le pouce
    at.button(key="assistant_avis_0_1_-1").click().run()  # change d'avis : pas de second enregistrement
    assert len(appels) == 1


def test_theme_deduit_des_consultations():
    assert av.theme_reponse([{"outil": "notice_acpr"}, {"outil": "glossaire"}, {"outil": "constats_acpr"}]) == "Réglementation"
    assert av.theme_reponse([{"outil": "anomalies"}, {"outil": "points_de_controle"}]) == "Contrôles"  # égalité : ordre
    assert av.theme_reponse([]) == av.THEME_GENERAL
    import assistant_qdd as a
    tous = {o for liste in av.THEMES.values() for o in liste}
    assert tous == set(a.NOMS_OUTILS)  # chaque consultation de l'assistant a un thème


def test_statistiques_par_theme():
    df = pd.DataFrame({"cree_le": pd.to_datetime(["2026-12-01"] * 3, utc=True), "pouce": [1, -1, 1],
                       "theme": ["Contrôles", "Contrôles", "Réglementation"], "raisons": [None] * 3,
                       "commentaire": [None] * 3})
    t = av.statistiques(df)["themes"].set_index("Thème")
    assert t.loc["Contrôles", "Avis"] == 2 and t.loc["Contrôles", "Satisfaction"] == 0.5


def test_diagnostic_sans_adresse_et_sans_mot_de_passe(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    assert av.diagnostic() == {"lue": False}
    monkeypatch.setenv("DATABASE_URL", "postgresql://role_t:motdepasse-secret@127.0.0.1:1/base_t")
    d = av.diagnostic()
    assert d["lue"] and d["serveur"] == "127.0.0.1" and d["role"] == "role_t" and d["ok"] is False
    assert "motdepasse-secret" not in d["erreur"]


def test_pilote_postgresql_compatible_avec_scramp():
    """Erreur en ligne du 02/12/2026 : pg8000 1.31.2 appelait scramp.make_channel_binding, absente de scramp 1.5.
    Le pilote épinglé ne doit appeler que des fonctions présentes dans la version de scramp installée."""
    import inspect
    import re

    import pg8000.core
    import scramp
    req = (APP.parent / "requirements.txt").read_text()
    assert re.search(r"^pg8000==1\.31\.7\b", req, re.M)
    for fonction in set(re.findall(r"scramp\.(\w+)", inspect.getsource(pg8000.core))):
        assert hasattr(scramp, fonction), fonction


def test_toutes_les_dependances_sont_figees():
    """Une bibliothèque non figée peut casser le site au redémarrage (incident du 02/12/2026)."""
    lignes = [l.split("#")[0].strip() for l in (APP.parent / "requirements.txt").read_text().splitlines()]
    deps = [l for l in lignes if l]
    assert deps and all("==" in d and not any(c in d for c in "<>~") for d in deps), deps
