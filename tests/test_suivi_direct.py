"""Suivi en direct de l'assistant : phrase du moment, compteurs, étapes, et question arrêtée en plein travail."""
from __future__ import annotations

import suivi_direct as sd


def _etapes():
    return [
        {"etat": "fait", "outil": "requete_sql", "nom": "Requête SQL", "detail": "SELECT 1", "n": 1, "duree": 0.42},
        {"etat": "fait", "outil": "dictionnaire", "nom": "Dictionnaire", "detail": "provisions", "n": 3, "duree": 0.1},
        {"etat": "erreur", "outil": "glossaire", "nom": "Glossaire", "detail": "", "n": 0, "duree": 0.0},
        {"etat": "en_cours", "outil": "registre_anomalies", "nom": "Registre des anomalies", "detail": "N"},
    ]


def test_titre_suit_l_etape_en_cours():
    assert sd.titre([]) == "Je lis votre question."
    assert sd.titre(_etapes()) == "Je consulte : registre des anomalies."
    assert sd.titre(_etapes()[:2]) == "Je rédige la réponse."
    # un sigle garde ses majuscules
    assert sd.titre([{"etat": "en_cours", "nom": "QRT non conformes"}]) == "Je consulte : QRT non conformes."


def test_rendu_compteurs_etapes_et_lecture_seule():
    html = sd.rendu(_etapes(), 12.7)
    assert "En cours · 12 s" in html
    assert "1 requête SQL" in html and "2 référentiels" in html and "1 consultation du moteur" in html
    assert "1 élément · 0,4 s" in html and "3 éléments · 0,1 s" in html
    assert "échec" in html and "qdd-suivi-tourne" in html and "en cours" in html
    assert "lecture seule" in html
    assert html.count("qdd-suivi-etape ") == 4


def test_rendu_echappe_le_html_et_detail_abrege():
    html = sd.rendu([{"etat": "fait", "outil": "requete_sql", "nom": "<b>x</b>", "detail": "<script>", "n": 0,
                      "duree": 0}], 0)
    assert "<script>" not in html and "&lt;script&gt;" in html
    d = sd.detail({"sql": "SELECT  a,\n b " + "x" * 200, "vide": ""}, largeur=30)
    assert len(d) == 30 and d.endswith("…") and "\n" not in d and "  " not in d
    assert sd.detail({}) == ""


def test_question_arretee_marquee_et_historique_api_retabli(monkeypatch):
    import streamlit as st
    import assistant_qdd as aq
    etat: dict = {}
    monkeypatch.setattr(st, "session_state", etat)
    conv = {"api": [{"role": "user", "content": "a"}, {"role": "assistant", "content": "b"},
                    {"role": "user", "content": "q"}, {"role": "assistant", "content": "tour entamé"}],
            "fil": [{"role": "user", "texte": "q", "api_index": 2}]}
    aq.marquer_arrets([conv])  # rien en cours : rien ne change
    assert len(conv["fil"]) == 1 and len(conv["api"]) == 4
    etat["assistant_en_cours"] = {"consultations": [{"nom": "Dictionnaire"}], "cout": 0.01, "jetons": 900}
    aq.marquer_arrets([conv])
    assert "assistant_en_cours" not in etat
    assert conv["api"] == [{"role": "user", "content": "a"}, {"role": "assistant", "content": "b"}]
    m = conv["fil"][-1]
    assert m["role"] == "assistant" and m["erreur"] and m["texte"] == aq.ARRET and m["texte"].startswith(aq.ERREURS)
    assert m["consultations"] == [{"nom": "Dictionnaire"}]


def test_consignes_listes_criteres_et_corrections_dans_les_deux_profils():
    """Leçons d'un assistant de données en production : critère explicite, source de vérité, cas témoins,
    contre-exemple instruit sans tout changer, correction minimale avec écart, prouvé / déduit."""
    import assistant_qdd as aq
    for s in (aq.SYSTEME, aq.SYSTEME_CATALOGUE):
        bloc = s[s.index("Listes, critères et corrections"):]
        for attendu in ("critère exact", "source de vérité", "indicateur", "cas témoins", "provisoire",
                        "contre-exemple", "revérifier les cas déjà validés", "ajoutés, retirés", "prouvé"):
            assert attendu in bloc, attendu


def test_nombre_d_elements_lit_la_liste_principale():
    """« 0 élément » affiché pour les indicateurs (retour du propriétaire, 07/12/2026)."""
    from assistant_qdd import _nb_lignes
    assert _nb_lignes({"note_qdd": "97,49 %", "flux_non_couverts": []}) == 1
    assert _nb_lignes({"mots_non_reconnus": [], "resultats": [1, 2, 3]}) == 3
    assert _nb_lignes({"colonnes": ["a", "b", "c"], "lignes": [[1, 2, 3]] * 10}) == 10
    assert _nb_lignes({"points": [1] * 4, "constats_lies": [1]}) == 4
    assert _nb_lignes({"anomalies": []}) == 0


def test_structure_base_lit_le_schema_reel():
    """« je veux la table » (retour du propriétaire, 07/12/2026) : la date de survenance est dans gestion_sinistres
    et dwh_sinistres_survenance, pas dans dwh_sinistres ; le système vient du lignage."""
    from pathlib import Path

    import duckdb
    import pandas as pd

    import assistant_qdd as aq
    base = Path(__file__).resolve().parents[1] / "data" / "btp_fictif.duckdb"
    res = aq.structure_base("survenance", base)
    paires = {(e["table"], e["colonne"]): e["systeme"] for e in res["emplacements"]}
    assert paires[("gestion_sinistres", "date_survenance")] == "Outil de gestion sinistres"
    assert paires[("dwh_sinistres_survenance", "date_survenance")] == "Entrepôt de données"
    assert ("dwh_sinistres", "date_survenance") not in paires
    assert res["nombre"] == len(res["emplacements"]) and aq._nb_lignes(res) == res["nombre"]
    assert "structure_base" in aq.OUTILS_CATALOGUE
    assert any(o["name"] == "structure_base" for o in aq.PROFILS["qdd"]["outils"])
    # chaque table de la base a son système, et chaque système existe dans le lignage
    con = duckdb.connect(str(base), read_only=True)
    tables = {t for (t,) in con.execute("SELECT table_name FROM information_schema.tables").fetchall()}
    con.close()
    assert tables == set(aq.SYSTEME_TABLE)
    flux = pd.read_csv(Path(__file__).resolve().parents[1] / "referentiels" / "lignage_flux.csv")
    systemes = set(flux["systeme_source"]) | set(flux["systeme_cible"])
    assert {s for s in aq.SYSTEME_TABLE.values() if s} <= systemes


def test_table_donnee_des_la_premiere_question():
    """« il devrait me fournir la table d'un coup » (propriétaire, 07/12/2026) : où est rangée une donnée → schéma
    et dictionnaire dans la même réponse, sans attendre qu'on redemande la table."""
    import assistant_qdd as aq
    assert "structure_base (schéma réel) ET dictionnaire dans la même réponse" in aq.SYSTEME_CATALOGUE
    assert "sans attendre qu'on te\n   redemande la table" in aq.SYSTEME_CATALOGUE
    assert "« **Table :** table.colonne (système) »" in aq.SYSTEME_CATALOGUE  # la table d'abord, en une ligne
    dico = next(o for o in aq.OUTILS if o["name"] == "dictionnaire")
    assert "structure_base dans la même réponse" in dico["description"]


def test_table_et_copies_sur_deux_lignes():
    from assistant_qdd import lignes_de_tete
    t = "**Table :** gestion_sinistres.date_survenance (Outil)\n**Copies :** dwh_sinistres_survenance.date_survenance"
    assert lignes_de_tete(t) == t.replace("\n", "\n\n")
    assert lignes_de_tete("a\n\n**Copies :** b") == "a\n\n**Copies :** b"  # déjà séparé : inchangé
    assert lignes_de_tete("x\n**Gras** y") == "x\n**Gras** y"  # seules les lignes de tête connues
