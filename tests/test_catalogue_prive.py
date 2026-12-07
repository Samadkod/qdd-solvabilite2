"""Catalogue des rapports hors du menu des visiteurs ; la fiche du rapport trouvé s'affiche dans la conversation
(décision du propriétaire, 06/12/2026). Le rapport est exécuté par l'application, sans jeton de plus."""
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

RACINE = Path(__file__).resolve().parents[1]
APP = str(RACINE / "streamlit_app.py")


def _ouvrir(monkeypatch, page, dev=False, query=None, etat=None):
    monkeypatch.setenv("CODE_DEV", "secret-test")
    at = AppTest.from_file(APP, default_timeout=300)
    at.session_state["page"] = page
    if dev:
        at.session_state["_espace_dev"] = True
    for k, v in (query or {}).items():
        at.query_params[k] = v
    for k, v in (etat or {}).items():
        at.session_state[k] = v
    return at.run()


def test_catalogue_hors_du_menu_des_visiteurs(monkeypatch):
    visiteur = {b.key for b in _ouvrir(monkeypatch, "synthese").sidebar.button if b.key}
    assert "menu_catalogue" not in visiteur and "menu_relances" in visiteur
    dev = {b.key for b in _ouvrir(monkeypatch, "synthese", dev=True).sidebar.button if b.key}
    assert "menu_catalogue" in dev


def test_le_lien_de_l_assistant_ouvre_la_fiche_seule(monkeypatch):
    """Le visiteur qui suit le lien voit la fiche du rapport, pas la liste ni la recherche."""
    at = _ouvrir(monkeypatch, "catalogue", query={"rapport": "SIN-01", "debut": "2026-08-01", "fin": "2026-08-31"})
    assert not at.exception and at.session_state["page"] == "catalogue"
    assert any(b.key == "catalogue_export_SIN-01" for b in at.get("download_button"))
    assert not any(t.label == "Que voulez-vous exporter ?" for t in at.text_input)
    assert not any("Tout le catalogue" in e.label for e in at.expander)
    dev = _ouvrir(monkeypatch, "catalogue", dev=True)
    assert any(t.label == "Que voulez-vous exporter ?" for t in dev.text_input)


def _conversation(rapport):
    from assistant_qdd import _nouvelle
    conv = _nouvelle("N", "catalogue")
    q = "Où exporter les sinistres déclarés en août en dommages-ouvrage ?"
    conv["titre"] = q
    conv["fil"] = [{"role": "user", "texte": q, "date": conv["cree"], "pieces": [], "api_index": 1},
                   {"role": "assistant", "texte": "Rapport SIN-01.", "sources": [], "erreur": False,
                    "date": conv["cree"], "duree": 1.0, "avis": None, "consultations": [], "reflexion": [],
                    "jetons": 10, "cout": 0.01, "orientation": None, "rapport": rapport}]
    return conv


def test_fiche_du_rapport_dans_la_conversation(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "factice")
    monkeypatch.delenv("ASSISTANT_MODE", raising=False)
    rapport = {"trouve": True, "valeurs": {"debut": "2026-08-01", "fin": "2026-08-31"},
               "pistes": [("SIN-01", "Sinistres / Déclarations")]}
    at = _ouvrir(monkeypatch, "assistant", etat={"assistant_convs": [_conversation(rapport)]})
    assert not at.exception
    assert any(b.key == "assistant_fiche_0_1_export_SIN-01" for b in at.get("download_button"))
    assert any(d.value.shape[0] <= 10 for d in at.dataframe)  # aperçu court dans la conversation


def test_pistes_a_choisir_si_la_recherche_n_est_pas_sure(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "factice")
    monkeypatch.delenv("ASSISTANT_MODE", raising=False)
    rapport = {"trouve": False, "valeurs": {}, "pistes": [("SIN-01", "Sinistres / A"), ("CTR-02", "Contrats / B")]}
    at = _ouvrir(monkeypatch, "assistant", etat={"assistant_convs": [_conversation(rapport)]})
    # la piste la plus probable est ouverte d'office (aperçu visible sans clic), les autres en un clic
    assert any(b.key == "assistant_fiche_0_1_export_SIN-01" for b in at.get("download_button"))
    assert any("pistes à vérifier" in m.value for m in at.markdown)
    at.button(key="assistant_piste_0_1_1").click().run()
    assert not at.exception
    assert any(b.key == "assistant_fiche_0_1_export_CTR-02" for b in at.get("download_button"))


def test_l_outil_range_la_fiche_dans_la_trace():
    from types import SimpleNamespace

    from assistant_qdd import repondre
    from qdd_s2.campagne import Config, lancer_campagnes

    class Client:
        def __init__(self, reponses):
            self.reponses = list(reponses)
            self.beta = SimpleNamespace(messages=SimpleNamespace(create=lambda **k: self.reponses.pop(0)))

    b = lambda **k: SimpleNamespace(**k)
    camps, var = lancer_campagnes(Config())
    ctx = {"camps": [{"campagne": r.campagne, "date": r.date_arrete} for r in camps], "var": var,
           "base": RACINE / "data" / "btp_fictif.duckdb"}
    q = "les sinistres déclarés en août en dommages-ouvrage"
    client = Client([b(stop_reason="tool_use", content=[b(type="tool_use", id="r1", name="chercher_rapport",
                                                          input={"question": q})], usage=None),
                     b(stop_reason="end_turn", content=[b(type="text", text="SIN-01")], usage=None)])
    trace = {"consultations": [], "reflexion": []}
    repondre(client, [{"role": "user", "content": q}], ctx, trace=trace, profil="catalogue")
    assert trace["rapport"]["trouve"] and trace["rapport"]["pistes"][0][0] == "SIN-01"
    v = trace["rapport"]["valeurs"]
    assert (v["debut"], v["fin"], v["segment"]) == ("2026-08-01", "2026-08-31", "DOMMAGES_OUVRAGE")


def test_valeur_non_filtrable_signalee(monkeypatch):
    """« dommages-ouvrage » reconnu, mais SIN-01 n'a pas de paramètre de segment : la fiche le dit."""
    from catalogue_rapports import LIBELLES_VALEURS, valeurs_reconnues
    _, v = valeurs_reconnues("sinistres déclarés en août en dommages-ouvrage de plus de 10 000 €, code 4521a")
    assert set(v) - {"debut", "fin", "depuis"} <= set(LIBELLES_VALEURS)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "factice")
    monkeypatch.delenv("ASSISTANT_MODE", raising=False)
    rapport = {"trouve": True, "valeurs": {"debut": "2026-08-01", "fin": "2026-08-31", "segment": "DOMMAGES_OUVRAGE"},
               "pistes": [("SIN-01", "Sinistres / Déclarations")]}
    at = _ouvrir(monkeypatch, "assistant", etat={"assistant_convs": [_conversation(rapport)]})
    assert any("ne filtre pas sur : segment = Dommages-ouvrage" in w.value for w in at.warning)
