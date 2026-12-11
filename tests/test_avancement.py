"""Avancement de la campagne par donnée (page Contrôles) : chiffres égaux au moteur et à la Synthèse."""
from pathlib import Path

import pytest

import avancement as av
from qdd_s2.campagne import Config, lancer_campagnes
from suivi_controles import detail_campagne, liste_suivi

RACINE = Path(__file__).resolve().parents[1]
BASE = RACINE / "data" / "btp_fictif.duckdb"


@pytest.fixture(scope="module")
def vues():
    if not BASE.exists():
        pytest.skip("base fictive absente")
    camps, _ = lancer_campagnes(Config(base=BASE))
    return [{"campagne": c.campagne, "date": c.date_arrete, "controles": c.evaluation.controles,
             "donnees": c.evaluation.donnees.reset_index().rename(columns={"index": "donnee_id"}),
             "registre": c.registre} for c in camps]


def test_valeurs_de_reference_campagne_n(vues):
    """64 points, 6 en retard (= page Contrôles), 7 anomalies non clôturées dont 5 hautes, 2 données sur 8 hors
    tolérance (valeurs de référence de CLAUDE.md)."""
    v = vues[-1]
    r = av.resume(v)
    d = detail_campagne(liste_suivi(v))
    assert r == {"points": d["nb_points"], "a_jour": d["nb_points"] - d["nb_en_retard"], "en_retard": d["nb_en_retard"],
                 "anomalies": 7, "anomalies_hautes": 5, "hors_tolerance": 2, "notees": 8}
    assert r["en_retard"] == 6
    cs = av.cartes(v)
    assert len(cs) == v["controles"]["donnee_id"].nunique()
    assert sum(x["anomalies"] for x in cs) == r["anomalies"]  # chaque anomalie non clôturée est sur une carte
    rc = next(x for x in cs if x["donnee_id"] == "provisions_sinistres_RC_DECENNALE")
    assert (rc["statut_libelle"], rc["a_jour"], rc["points"], rc["anomalies"]) == ("Bloquant", 6, 7, 2)


def test_tri_plus_grave_d_abord_puis_moins_avancee(vues):
    for v in vues:
        cs = av.cartes(v)
        cles = [(av.ORDRE_STATUT.get(x["statut"], 3), x["avancement"]) for x in cs]
        assert cles == sorted(cles), v["campagne"]
    cs = av.cartes(vues[-1])
    assert [x["statut_libelle"] for x in cs[:2]] == ["Bloquant", "À corriger"]


def test_filtre_responsable_partage_les_points(vues):
    """Chaque point appartient à un seul responsable : la somme des filtres redonne le total."""
    v = vues[-1]
    tout = av.resume(v)
    parts = [av.resume(v, q) for q in av.responsables(v)]
    assert sum(p["points"] for p in parts) == tout["points"]
    assert sum(p["en_retard"] for p in parts) == tout["en_retard"]
    assert sum(p["anomalies"] for p in parts) == tout["anomalies"]
    assert av.resume(v, av.TOUS) == tout


def test_rendu_jauge_et_carte():
    h = av.jauge(6, 7)
    assert 'stroke-dasharray="85.7 100"' in h and "85,7 %" in h and ">7</text>" in h
    assert "100 %" in av.jauge(3, 3) and "0 %" in av.jauge(0, 4)
    x = {"libelle": "A <b>", "a_jour": 6, "points": 7, "statut": "rouge", "statut_libelle": "Bloquant",
         "anomalies": 2, "anomalies_hautes": 1}
    c = av.carte_html(x)
    assert "A &lt;b&gt;" in c and "6 sur 7 à jour · 1 en retard" in c and "2 anomalies non clôturées, dont 1 haute" in c
    assert 'class="qdd-av-carte rouge"' in c
    assert "Aucune anomalie ouverte" in av.carte_html(x | {"anomalies": 0, "anomalies_hautes": 0, "statut": None,
                                                             "statut_libelle": "Non noté"})


def test_page_controles_affiche_la_grille():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(RACINE / "streamlit_app.py"), default_timeout=300)
    at.session_state["page"] = "controles"
    at.run()
    assert not at.exception
    html = " ".join(m.value for m in at.markdown)
    assert '<div class="qdd-av-grille">' in html and "58 / 64" in html and "2 / 8" in html
    assert html.count('<div class="qdd-av-carte ') == 11
    at.selectbox(key="avancement_responsable").select("Actuariat").run()
    html = " ".join(m.value for m in at.markdown)
    assert not at.exception and "12 / 12" in html


def test_deux_mesures_nommees_differemment():
    """Revue du propriétaire (11/12/2026) : « à jour dans leur rythme » (grille) et « exécutés pour cet arrêté »
    (panneau de droite) ne doivent pas se confondre ; l'exemple donné (contrôle annuel à jour, non exécuté pour
    l'arrêté) existe dans les données : R05."""
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(RACINE / "streamlit_app.py"), default_timeout=300)
    at.session_state["page"] = "controles"
    at.run()
    assert at.expander[0].label.startswith("Contrôles à jour dans leur rythme, par donnée")
    textes = " ".join(m.value for m in at.markdown) + " ".join(x.value for x in at.caption)
    assert "Points à jour dans leur rythme" in textes and "contrôles exécutés pour cet arrêté" in textes
    assert "À jour n'est pas exécuté pour cet arrêté" in textes and "21 contrôles sur 25" in textes


def test_exemple_du_controle_annuel(vues):
    from suivi_controles import liste_suivi
    df = liste_suivi(vues[-1])
    r05 = df[df["Contrôle"] == "R05"]
    assert (r05["Fréquence"] == "Annuelle").all() and (r05["Exécution"] == "Non réalisé").all()
    assert (r05["Retard (périodes)"] == 0).all()
