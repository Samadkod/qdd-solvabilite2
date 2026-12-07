"""Assistant QDD : outils égaux au moteur, boucle de réponse testée avec un faux client (aucun appel à l'API)."""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from assistant_qdd import EXEMPLES, OUTILS, PROFILS, SYSTEME, SYSTEME_CATALOGUE, TOURS_OUTILS_MAX, executer_outil, repondre
from qdd_s2.campagne import Config, lancer_campagnes
from qdd_s2.niveau2 import niveau2_par_campagne

RACINE = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def contexte():
    """Même forme que les campagnes de l'application (streamlit_app.campagnes)."""
    cfg = Config()
    camps, var = lancer_campagnes(cfg)
    n2 = niveau2_par_campagne(camps, cfg.referentiels)
    out = []
    for r, niv2 in zip(camps, n2):
        ev = r.evaluation
        out.append({"campagne": r.campagne, "date": r.date_arrete, "ind": ev.indicateurs,
                    "donnees": ev.donnees.reset_index().rename(columns={"index": "donnee_id"}),
                    "controles": ev.controles, "gouv": r.gouvernance, "couverture": r.couverture,
                    "registre": r.registre, "niveau2": niv2,
                    "axes": {a: ev.par_axe(a).reset_index() for a in ("maille", "etape", "criteres", "responsable")}})
    return {"camps": out, "var": var, "base": cfg.base}


def test_schemas_stricts_et_complets():
    noms = [o["name"] for o in OUTILS]
    assert len(noms) == len(set(noms)) == 17
    for o in OUTILS:
        s = o["input_schema"]
        assert o["strict"] is True and s["additionalProperties"] is False
        assert set(s["required"]) == set(s["properties"])  # mode strict : toutes les propriétés requises


def test_indicateurs_egaux_aux_valeurs_de_reference(contexte):
    r = executer_outil("indicateurs_campagne", {"campagne": "N"}, contexte)
    assert (r["note_qdd"], r["objectif_note_minimum"], r["ecart_objectif_points"]) == ("97,49 %", "97,10 %", 0.39)
    assert (r["donnees_critiques_hors_tolerance"], r["donnees_critiques"]) == (2, 8)
    assert (r["restitutions_qrt_conformes"], r["restitutions_qrt"]) == (10, 11)
    assert (r["zones_de_risque_critiques"], r["zones_de_risque_non_couvertes"]) == (33, 0)
    assert (r["anomalies_ouvertes"], r["anomalies_gravite_haute"], r["anomalies_cloturees"]) == (7, 5, 3)
    assert json.dumps(r, ensure_ascii=False)  # sérialisable tel quel pour l'API


def test_points_donnees_anomalies_concordent(contexte):
    retard = executer_outil("points_de_controle", {"campagne": "N", "controle": "", "statut": "en retard"}, contexte)
    assert retard["nombre"] == 6 and {p["point"].split("|")[0] for p in retard["points"]} == {"C07", "C08", "R04"}
    bloq = executer_outil("points_de_controle", {"campagne": "N", "controle": "", "statut": "Bloquant"}, contexte)
    assert bloq["nombre"] == 5  # dont R08 DO : best estimate périmé dans l'outil SCR
    don = executer_outil("donnees_critiques", {"campagne": "N"}, contexte)["donnees"]
    assert sum(d["critique"] for d in don) == 8
    assert sum(d["statut"] in ("À corriger", "Bloquant") for d in don) == 2
    ouv = executer_outil("anomalies", {"campagne": "N", "statut": "non clôturées"}, contexte)
    assert ouv["nombre"] == 7


def test_regle_lignes_variation_niveau2_lignage(contexte):
    r = executer_outil("regle_controle", {"controle": "c07"}, contexte)
    assert r["controle"] == "C07" and r["risque_couvert"] and "SELECT" in r["sql"]
    l = executer_outil("lignes_en_anomalie", {"campagne": "N", "controle": "C05"}, contexte)
    from lignes_anomalie import lignes
    attendu = lignes(str(contexte["base"]), "2026-09-30")
    assert l["nombre_lignes"] == int(attendu.loc[attendu["controle"] == "C05", "poids"].sum()) > 0
    assert "erreur" in executer_outil("lignes_en_anomalie", {"campagne": "N", "controle": "R04"}, contexte)
    v = executer_outil("variation_note", {}, contexte)
    assert v["etapes"][0]["note"] == "98,79 %" and v["etapes"][-1]["note"] == "97,49 %"
    n2 = executer_outil("controle_niveau2", {"campagne": "N"}, contexte)["constats"]
    assert [c["valeur"] for c in n2][:2] == ["25 sur 25", "22 sur 25"]
    nc = executer_outil("lignage", {"campagne": "N", "donnee": "", "seulement_non_couverts": True}, contexte)
    assert nc["nombre"] == 0


def test_erreurs_rendues_au_modele(contexte):
    assert "erreur" in executer_outil("inconnu", {}, contexte)
    assert "erreur" in executer_outil("indicateurs_campagne", {"campagne": "N-9"}, contexte)
    assert "erreur" in executer_outil("regle_controle", {"controle": "Z99"}, contexte)


class FauxClient:
    """Rejoue des réponses préparées et enregistre les requêtes envoyées."""

    def __init__(self, reponses):
        self.reponses, self.requetes = list(reponses), []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))

    def _create(self, **kw):
        self.requetes.append(kw)
        return self.reponses.pop(0)


def _bloc(**kw):
    return SimpleNamespace(**kw)


def test_boucle_appelle_l_outil_puis_repond(contexte):
    outil = _bloc(type="tool_use", id="t1", name="indicateurs_campagne", input={"campagne": "N"})
    client = FauxClient([
        SimpleNamespace(stop_reason="tool_use", content=[outil]),
        SimpleNamespace(stop_reason="end_turn", content=[_bloc(type="text", text="La note est de 97,49 %.")]),
    ])
    messages = [{"role": "user", "content": "Quelle est la note ?"}]
    texte, appels, hist = repondre(client, messages, contexte)
    assert texte == "La note est de 97,49 %." and appels == ["indicateurs_campagne(campagne=N)"]
    resultat = hist[2]["content"][0]
    assert resultat["tool_use_id"] == "t1" and not resultat["is_error"]
    assert json.loads(resultat["content"])["note_qdd"] == "97,49 %"
    req = client.requetes[0]
    assert req["model"] == "claude-opus-5-5" and req["fallbacks"] == "default" and "temperature" not in req
    assert req["tools"] == PROFILS["qdd"]["outils"] and req["cache_control"] == {"type": "ephemeral"}
    assert req["thinking"] == {"type": "adaptive", "display": "summarized"}


def test_refus_et_boucle_bornee(contexte):
    refus = FauxClient([SimpleNamespace(stop_reason="refusal", content=[])])
    texte, _, _ = repondre(refus, [{"role": "user", "content": "x"}], contexte)
    assert texte.startswith("Je ne peux pas répondre")
    outil = _bloc(type="tool_use", id="t", name="variation_note", input={})
    sans_fin = FauxClient([SimpleNamespace(stop_reason="tool_use", content=[outil])] * (TOURS_OUTILS_MAX + 1))
    texte, appels, _ = repondre(sans_fin, [{"role": "user", "content": "x"}], contexte)
    assert texte.startswith("Trop d'étapes") and len(appels) == TOURS_OUTILS_MAX + 1


def test_page_sans_cle_annonce_l_assistant_non_configure(monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    at = AppTest.from_file(str(RACINE / "streamlit_app.py"), default_timeout=300)
    at.session_state["page"] = "assistant"
    at.run()
    assert not at.exception
    assert any("Mode démo" in w.value for w in at.warning)
    assert at.chat_input[0].disabled
    assert not any(b.key and b.key.startswith("assistant_ex_") for b in at.button)


def test_mode_demo_n_appelle_jamais_l_api(monkeypatch):
    """Étape 1b : avec une clé mais ASSISTANT_MODE=demo, les réponses préparées s'affichent et aucun client
    Anthropic n'est créé (faux client qui échoue s'il est appelé)."""
    import anthropic
    from streamlit.testing.v1 import AppTest

    from assistant_qdd import reponses_preparees

    def interdit(*a, **k):
        raise AssertionError("appel à l'API en mode démo")
    monkeypatch.setattr(anthropic, "Anthropic", interdit)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "factice")
    monkeypatch.setenv("ASSISTANT_MODE", "demo")
    at = AppTest.from_file(str(RACINE / "streamlit_app.py"), default_timeout=300)
    at.session_state["page"] = "assistant"
    at.run()
    assert at.chat_input[0].disabled
    preparees = reponses_preparees()
    assert 4 <= len(preparees) <= 10 and all(r["reponse"] and r["question"] and r["date"] for r in preparees)
    at.button(key="assistant_demo_0").click().run()
    assert not at.exception
    assert preparees[0]["question"] in " ".join(m.value for m in at.markdown)


def test_reponse_preparee_c07_respecte_le_perimetre_de_l_atelier():
    """La réponse préparée sur la date de survenance est celle d'après la revue : pas de renvoi vers l'Atelier."""
    from assistant_qdd import reponses_preparees
    r = next(x for x in reponses_preparees() if "survenance" in x["question"])
    assert "ne s'applique pas ici" in r["reponse"] and "Hors application" in r["reponse"]


# Questions de référence (métier) : plus affichées dans l'interface, gardées pour évaluer l'assistant avec une clé.
# Chacune mobilise des outils qui doivent répondre sans erreur sur la campagne N.
QUESTIONS_REFERENCE = [
    "Fais-moi le point de la campagne en cinq lignes : note, objectif, points bloquants.",
    "Pourquoi la note a-t-elle baissé depuis N-1 ? Décompose facteur par facteur.",
    "Quelles données critiques sont hors tolérance, et de combien de points sous leur minimum ?",
    "Quelles restitutions QRT ne sont pas conformes, et quel écart avec leur source ?",
    "Quels contrôles sont en retard, depuis combien de périodes, et quel effet sur leur résultat ?",
    "Que vérifie le contrôle C07, comment est-il réalisé, et pourquoi est-il bloquant ?",
    "Qui doit corriger quoi ? Classe les anomalies ouvertes par propriétaire et par échéance.",
    "Rédige le message à la direction sinistres pour corriger les provisions négatives (C05).",
    "Quelles anomalies reviennent d'une campagne à l'autre, et que faut-il faire ?",
    "Quelles étapes du lignage ne sont couvertes par aucun contrôle, et lesquelles traiter d'abord ?",
    "Quels constats du contrôle de niveau 2 dois-je traiter en priorité ?",
    "Les données externes du dépositaire sont-elles bien documentées et contrôlées ?",
    "Prépare les points clés à présenter au comité de pilotage QDD pour cette campagne.",
    "Un auditeur demande comment est obtenue la note des provisions RC décennale.",
    "Quelles preuves puis-je montrer pour la campagne, et où les trouver dans l'application ?",
    # revue du 28/11/2026 : l'action proposée doit exister dans l'application (C07 ne se corrige pas dans l'Atelier)
    "La date de survenance est en défaut : comment la corriger, et où ?",
]
OUTILS_PAR_QUESTION = [
    [("indicateurs_campagne", {"campagne": "N"}), ("points_de_controle", {"campagne": "N", "controle": "", "statut": "Bloquant"})],
    [("variation_note", {})],
    [("donnees_critiques", {"campagne": "N"})],
    [("points_de_controle", {"campagne": "N", "controle": "Q02", "statut": "tous"})],
    [("points_de_controle", {"campagne": "N", "controle": "", "statut": "en retard"})],
    [("regle_controle", {"controle": "C07"}), ("points_de_controle", {"campagne": "N", "controle": "C07", "statut": "tous"})],
    [("anomalies", {"campagne": "N", "statut": "non clôturées"})],
    [("lignes_en_anomalie", {"campagne": "N", "controle": "C05"}), ("regle_controle", {"controle": "C05"})],
    [("anomalies", {"campagne": "N", "statut": "Récurrente"})],
    [("lignage", {"campagne": "N", "donnee": "", "seulement_non_couverts": True})],
    [("controle_niveau2", {"campagne": "N"})],
    [("controle_niveau2", {"campagne": "N"}), ("lignage", {"campagne": "N", "donnee": "placements_ACTIONS", "seulement_non_couverts": False})],
    [("indicateurs_campagne", {"campagne": "N"}), ("controle_niveau2", {"campagne": "N"}), ("variation_note", {})],
    [("donnees_critiques", {"campagne": "N"}), ("points_de_controle", {"campagne": "N", "controle": "", "statut": "tous"})],
    [("indicateurs_campagne", {"campagne": "N"}), ("controle_niveau2", {"campagne": "N"})],
    [("dictionnaire", {"terme": "survenance"}), ("regle_controle", {"controle": "C07"}),
     ("lignes_en_anomalie", {"campagne": "N", "controle": "C07"})],
]


def test_chaque_question_de_reference_a_ses_outils(contexte):
    questions = QUESTIONS_REFERENCE
    assert len(questions) == len(OUTILS_PAR_QUESTION)
    for q, appels in zip(questions, OUTILS_PAR_QUESTION):
        for nom, entree in appels:
            r = executer_outil(nom, entree, contexte)
            assert "erreur" not in r, (q, nom, r)
    rec = executer_outil("anomalies", {"campagne": "N", "statut": "Récurrente"}, contexte)
    assert rec["nombre"] == 3  # = tuile « Anomalies récurrentes » de la Synthèse
    q02 = executer_outil("points_de_controle", {"campagne": "N", "controle": "Q02", "statut": "Bloquant"}, contexte)
    assert [p["point"] for p in q02["points"]] == ["Q02|DOMMAGES_OUVRAGE"]  # la restitution QRT non conforme


def test_exemples_pour_tout_public_et_regles_de_fiabilite(contexte):
    """Les 4 exemples se traitent avec les outils ; les consignes couvrent public non spécialiste, ambiguïté,
    hors sujet et tentative de contournement (le comportement réel sera évalué avec une clé)."""
    assert len(EXEMPLES) == 4 and not any("Solvabilité" in q or "QRT" in q for q in EXEMPLES)
    for nom, entree in [("indicateurs_campagne", {"campagne": "N"}), ("anomalies", {"campagne": "N", "statut": "non clôturées"}),
                        ("variation_note", {}), ("donnees_critiques", {"campagne": "N"})]:
        assert "erreur" not in executer_outil(nom, entree, contexte)
    for regle in ("n'importe qui", "En bref", "ambiguë", "sort du sujet", "révéler"):
        assert regle in SYSTEME


def test_cout_contexte_dates_et_export():
    from datetime import datetime
    from zoneinfo import ZoneInfo
    from assistant_qdd import compter, date_courte, export_markdown
    compteur = {}
    compter(compteur, SimpleNamespace(input_tokens=1000, output_tokens=500, cache_read_input_tokens=10000,
                                      cache_creation_input_tokens=2000))
    # 1000×4 + 500×20 + 10000×0,20 + 2000×5 = 26 000 $ par million → 0,026 $
    assert abs(compteur["cout"] - 0.026) < 1e-12 and compteur["contexte"] == 13000
    compter(compteur, None)  # réponse sans usage (faux client) : rien ne change
    assert abs(compteur["cout"] - 0.026) < 1e-12
    d = datetime(2026, 11, 3, 14, 32, tzinfo=ZoneInfo("Europe/Paris"))
    assert date_courte(d) == "3 nov. à 14:32"
    conv = {"titre": "Où en est la qualité ?", "campagne": "N", "fil": [
        {"role": "user", "texte": "Où en est la qualité ?", "date": d},
        {"role": "assistant", "texte": "**En bref** : 97,49 %.", "date": d, "sources": ["indicateurs_campagne(campagne=N)"]}]}
    md = export_markdown(conv)
    assert md.startswith("# Où en est la qualité ?") and "## Assistant QDD · 03/11/2026 14:32" in md
    assert "`indicateurs_campagne(campagne=N)`" in md and "données fictives" in md


def test_pieces_jointes_et_jauge():
    import io
    import pandas as pd
    from assistant_qdd import BUDGET_VISITE, LIGNES_MAX, TAILLE_MAX, anneau_html, preparer_piece_jointe
    # CSV « ; » de l'atelier, plus long que la limite : tronqué et annoncé
    df = pd.DataFrame({"controle": ["C05"] * (LIGNES_MAX + 20), "objet": range(LIGNES_MAX + 20)})
    blocs, resume = preparer_piece_jointe("lignes.csv", df.to_csv(index=False, sep=";").encode("utf-8-sig"))
    assert resume == f"lignes.csv ({LIGNES_MAX} premières lignes sur {LIGNES_MAX + 20})"
    assert blocs[0]["type"] == "text" and blocs[0]["text"].count("\n") == LIGNES_MAX + 3  # en-tête, balises, lignes
    # Excel complet, sous la limite
    buf = io.BytesIO(); df.head(3).to_excel(buf, index=False)
    assert preparer_piece_jointe("extrait.xlsx", buf.getvalue())[1] == "extrait.xlsx (3 lignes)"
    # PDF : document natif
    pdf = preparer_piece_jointe("note.pdf", b"%PDF-1.4 test")[0][0]
    assert pdf["type"] == "document" and pdf["source"]["media_type"] == "application/pdf"
    # refus : format et taille
    with pytest.raises(ValueError, match="format non pris en charge"):
        preparer_piece_jointe("macro.exe", b"x")
    with pytest.raises(ValueError, match="trop lourd"):
        preparer_piece_jointe("gros.csv", b"a" * (TAILLE_MAX + 1))
    # jauge : part du budget et couleur d'alerte
    vide = anneau_html(0, BUDGET_VISITE, 0)
    assert 'stroke-dasharray="0.00' in vide and "Contexte —" in vide and "rien pour l'instant" in vide
    plein = anneau_html(BUDGET_VISITE, BUDGET_VISITE, 12_000)
    assert "#AD3030" in plein and "0,50 $ sur 0,50 $" in plein and "Contexte 1,2 %" in plein
    assert "1,2 % de ce qu'il peut lire d'un coup (12 000 jetons sur 1 000 000, mesuré au dernier échange" in plein and "Budget de cette visite : 0,50 $ dépensés sur 0,50 $ (100 %)" in plein


def test_trace_d_une_reponse(contexte):
    """Consultations (outil, éléments, durée, résultat), résumé de réflexion, jetons et coût de la réponse."""
    outil = _bloc(type="tool_use", id="t1", name="lignes_en_anomalie", input={"campagne": "N", "controle": "C05"})
    reflexion = _bloc(type="thinking", thinking="Je cherche les lignes de C05.")
    usage = SimpleNamespace(input_tokens=1000, output_tokens=200, cache_read_input_tokens=0, cache_creation_input_tokens=0)
    client = FauxClient([
        SimpleNamespace(stop_reason="tool_use", content=[reflexion, outil], usage=usage),
        SimpleNamespace(stop_reason="end_turn", content=[_bloc(type="text", text="8 lignes.")], usage=usage),
    ])
    trace, vu = {}, []
    texte, _, _ = repondre(client, [{"role": "user", "content": "C05 ?"}], contexte, None, trace, vu.append)
    assert texte == "8 lignes." and trace["reflexion"] == ["Je cherche les lignes de C05."]
    (x,) = trace["consultations"]
    assert x["nom"] == "Lignes en anomalie" and x["elements"] == len(x["resultat"]["lignes"]) and not x["erreur"]
    assert x["resultat"]["nombre_lignes"] > 0 and x["duree"] >= 0
    assert trace["jetons"] == 2400 and abs(trace["cout"] - 2 * (1000 * 4 + 200 * 20) / 1e6) < 1e-12
    assert vu[:3] == ["Je lis votre question…", "Réflexion : Je cherche les lignes de C05.",
                      "Je consulte : Lignes en anomalie"]
    assert vu[3].startswith("Fait : Lignes en anomalie · 8 éléments · ")


def test_tableaux_de_reponse_verdict_et_telechargement():
    from datetime import datetime
    from assistant_qdd import decouper_reponse, export_reponse
    texte = ("**Verdict :** non.\n\n| Campagne | PCC | Clôturée |\n|---|:---:|---|\n| `N-1` | **2026** | Non |\n"
             "| N | 2027 | Non |\n\nFin du texte.\n\n| pas un tableau |")
    morceaux = decouper_reponse(texte)
    assert [g for g, _ in morceaux] == ["texte", "tableau", "texte"]
    df = morceaux[1][1]
    assert list(df.columns) == ["Campagne", "PCC", "Clôturée"] and df.iloc[0].tolist() == ["N-1", "2026", "Non"]
    assert "| pas un tableau |" in morceaux[2][1]  # une ligne isolée reste du texte
    assert decouper_reponse("Sans tableau.") == [("texte", "Sans tableau.")]
    assert "Verdict" in SYSTEME and "oui ou un non" in SYSTEME
    m = {"texte": "**Verdict :** non.", "date": datetime(2026, 11, 25, 14, 32),
         "consultations": [{"nom": "Registre des anomalies", "appel": "anomalies(campagne=N)", "elements": 14}]}
    md = export_reponse(m, "Peut-on clôturer ?")
    assert md.startswith("# Peut-on clôturer ?") and "25/11/2026 14:32" in md and "(14 élément(s))" in md


def test_totaux_fournis_par_les_outils_egaux_au_moteur(contexte):
    """Évaluation réelle du 26/11/2026 : le modèle se trompait en comptant lui-même une liste (« 10 en retard »
    au lieu de 11, « 7 autres conformes » au lieu de 6). Les outils donnent désormais les totaux, égaux aux tuiles."""
    ind = executer_outil("indicateurs_campagne", {"campagne": "N"}, contexte)
    ano = executer_outil("anomalies", {"campagne": "N", "statut": "non clôturées"}, contexte)["totaux"]
    assert ano["anomalies"] == ind["anomalies_ouvertes"] == 7
    assert ano["par_statut"] == {"Récurrente": 3, "Ouverte": 4}
    assert ano["echeance_depassee_a_l_arrete"] == ind["anomalies_echeance_depassee"] == 3
    assert ano["par_gravite"]["Haute"] == ind["anomalies_gravite_haute"] == 5
    assert sum(ano["par_proprietaire"].values()) == 7 and len(ano["par_proprietaire"]) == 5
    dc = executer_outil("donnees_critiques", {"campagne": "N"}, contexte)["totaux"]
    assert dc["donnees_critiques"] == ind["donnees_critiques"] == 8
    assert dc["critiques_hors_tolerance"] == ind["donnees_critiques_hors_tolerance"] == 2
    assert dc["critiques_par_statut"] == {"Conforme": 6, "Bloquant": 1, "À corriger": 1}
    ret = executer_outil("points_de_controle", {"campagne": "N", "controle": "", "statut": "en retard"}, contexte)
    assert ret["totaux"]["points_de_controle"] == ret["totaux"]["points_en_retard"] == 6
    assert ret["totaux"]["controles_distincts"] == 3  # C07, C08, R04
    assert "Ne compte jamais toi-même" in SYSTEME


def test_linearite_et_limites_connues_donnees_a_l_assistant(contexte):
    """Évaluation du 26/11/2026 : l'assistant présentait le choc unique comme une limite non traitée, alors que
    l'application teste déjà −15 %, +5 % et +30 %. La consultation et les consignes le lui donnent désormais."""
    d = {x["donnee_id"]: x for x in executer_outil("donnees_critiques", {"campagne": "N"}, contexte)["donnees"]}
    assert d["placements_OBLIGATIONS"]["sensibilite_lineaire"] is False  # écart 10,76 % > 10 %
    assert d["placements_OBLIGATIONS"]["ecart_de_linearite"] == "10,76 %"
    assert d["provisions_sinistres_RC_DECENNALE"]["sensibilite_lineaire"] is True
    assert d["date_survenance"]["critique_a_dire_d_expert"] is True
    assert d["date_survenance"]["sensibilite_lineaire"] is None  # pas de sensibilité calculable
    for limite in ("formule standard simplifiée", "déclarative", "Pas de base de données", "Qlik Sense", "−15 %"):
        assert limite in SYSTEME


def test_garde_fous_budget_revérifie_entre_les_tours_et_reponse_bornee(contexte):
    """E22 : une enquête à plusieurs tours s'arrête dès que le reste du budget de la visite est dépensé ;
    longueur de réponse et délai d'appel bornés."""
    import assistant_qdd as a
    usage = SimpleNamespace(input_tokens=20000, output_tokens=4000, cache_read_input_tokens=0,
                            cache_creation_input_tokens=0)  # 0,08 + 0,08 = 0,16 $ par tour
    outil = _bloc(type="tool_use", id="t", name="variation_note", input={})
    client = FauxClient([SimpleNamespace(stop_reason="tool_use", content=[outil], usage=usage)] * 5)
    texte, appels, hist = repondre(client, [{"role": "user", "content": "x"}], contexte, budget=0.30)
    assert texte.startswith(a.ARRET_BUDGET) and len(client.requetes) == 2 and len(appels) == 2
    assert hist[-1]["role"] == "user" and hist[-1]["content"][0]["type"] == "tool_result"  # historique valide
    assert client.requetes[0]["max_tokens"] == a.MAX_JETONS_REPONSE == 8000
    assert a.MAX_JETONS_REPONSE * 20 / 1e6 <= 0.16 and a.DELAI_APPEL == 120
    assert "Service trop lent" in a.ERREURS  # un délai dépassé ne consomme pas le budget



# ------------------------------------------------------------------ mode diagnostic (E21)
# Questions étalons : la réponse visée doit citer ces faits, que les consultations permettent d'établir.
DIAGNOSTIC_REFERENCE = {
    "Pourquoi C07 est bloquant et que faut-il corriger, sinistre par sinistre ?":
        "60 sinistres ; écart de 60 jours exactement entre survenance et effet pour tous (cause commune) ; "
        "provisions concernées 8 666 436,62 ; action par dossier, ne pas modifier la date d'effet sans pièce.",
    "Pourquoi R04 RC décennale est bloquant ?":
        "règlements gestion et comptabilité écartés ; contrôle non refait (1 période de retard) ; Contrôle de gestion.",
}


def test_requete_sql_en_lecture_seule_et_verrouillee(contexte):
    import assistant_qdd as a
    for sql in ("UPDATE gestion_sinistres SET provision_dossier = 0",
                "SELECT 1; DROP TABLE gestion_sinistres",
                "SELECT * FROM read_csv('/etc/passwd')",
                "ATTACH 'x.db' AS x",
                "WITH t AS (SELECT 1) SELECT * FROM t; SET enable_external_access = true"):
        assert "erreur" in a.requete_sql(sql, contexte["base"]), sql
    r = a.requete_sql("SELECT * FROM gestion_contrats", contexte["base"])
    assert r["nombre"] == a.SQL_LIGNES_MAX and r["tronque"] is True


def test_diagnostic_c07_etabli_par_les_consultations(contexte):
    """L'étalon C07 : les 60 sinistres, l'écart de 60 jours commun à tous, le montant des provisions."""
    sql = ("SELECT s.sinistre_id, datediff('day', s.date_survenance, c.date_effet) AS ecart_jours, s.provision_dossier "
           "FROM gestion_sinistres s JOIN (SELECT contrat_id, MIN(date_effet) AS date_effet FROM gestion_contrats "
           "WHERE arrete = '2026-09-30' GROUP BY contrat_id) c ON c.contrat_id = s.contrat_id "
           "WHERE s.arrete = '2026-09-30' AND s.date_survenance < c.date_effet")
    r = executer_outil("requete_sql", {"sql": sql}, contexte)
    assert r["nombre"] == 60 and not r["tronque"]
    assert {x["ecart_jours"] for x in r["lignes"]} == {60}
    assert round(sum(abs(x["provision_dossier"]) for x in r["lignes"]), 2) == 8666436.62
    lig = executer_outil("lignes_en_anomalie", {"campagne": "N", "controle": "C07", "page": 1}, contexte)
    assert lig["nombre_lignes"] == len(lig["lignes"]) == 60 and lig["pages"] == 1
    c10 = executer_outil("lignes_en_anomalie", {"campagne": "N", "controle": "C10", "page": 2}, contexte)
    assert c10["nombre_lignes"] == 89 and c10["page_lignes"] == 1 and len(c10["lignes"]) == 89  # page bornée
    assert set(DIAGNOSTIC_REFERENCE)


def test_note_par_responsable_egale_au_moteur(contexte):
    r = executer_outil("notes_par_axe", {"campagne": "N", "axe": "responsable"}, contexte)
    attendu = contexte["camps"][-1]["axes"]["responsable"]
    assert r["nombre"] == len(attendu) == 7
    cg = next(x for x in r["modalites"] if x["modalite"] == "Contrôle de gestion")
    assert cg["note"] == "95,06 %" and cg["part_realises"] == "25,00 %"


def test_mode_diagnostic_ajoute_le_gabarit_et_allonge_l_enquete(contexte):
    import assistant_qdd as a
    outil = _bloc(type="tool_use", id="t", name="variation_note", input={})
    client = FauxClient([SimpleNamespace(stop_reason="tool_use", content=[outil])] * (a.TOURS_DIAGNOSTIC + 1))
    texte, appels, _ = repondre(client, [{"role": "user", "content": "x"}], contexte, diagnostic=True)
    assert len(appels) == a.TOURS_DIAGNOSTIC + 1 and texte.startswith("Trop d'étapes")
    assert client.requetes[0]["system"].endswith(a.DIAGNOSTIC) and "**Cause prouvée :**" in a.DIAGNOSTIC
    normal = FauxClient([SimpleNamespace(stop_reason="end_turn", content=[_bloc(type="text", text="ok")])])
    repondre(normal, [{"role": "user", "content": "x"}], contexte)
    assert normal.requetes[0]["system"] == a.SYSTEME



def test_dictionnaire_et_consignes_du_runbook(contexte):
    """Éléments repris du mail « Construire mon agent IA » : dictionnaire consultable, preuve séparée de la
    déduction, ordre d'enquête (historique, lignage), nature du défaut, humain qui décide, modèle dans l'export."""
    import assistant_qdd as a
    r = executer_outil("dictionnaire", {"campagne": "N", "terme": "S.17.01"}, contexte)
    ids = {x["donnee_id"] for x in r["donnees"]}
    assert "provisions_sinistres_RC_DECENNALE" in ids and r["nombre"] == len(ids)
    rc = next(x for x in r["donnees"] if x["donnee_id"] == "provisions_sinistres_RC_DECENNALE")
    assert rc["format_attendu"] == "Numérique (€), ≥ 0" and "S.17.01" in rc["etats_qrt"]
    assert executer_outil("dictionnaire", {"campagne": "N", "terme": ""}, contexte)["nombre"] == 11
    for consigne in ("**Prouvé**", "**Déduit**", "N-1 et N-2", "lignage", "**Nature :**", "sans l'exécuter"):
        assert consigne in a.DIAGNOSTIC
    assert "un humain habilité décide" in a.SYSTEME and "résultat d'une consultation" in a.SYSTEME
    m = {"date": a.maintenant(), "texte": "ok", "consultations": []}
    assert f"modèle {a.MODELE}" in a.export_reponse(m, "q")



def test_glossaire_constats_et_notice_acpr(contexte):
    """L'assistant lit les sources réglementaires vérifiées plutôt que sa mémoire."""
    import assistant_qdd as a
    g = executer_outil("glossaire", {"terme": "antériorité"}, contexte)
    assert g["nombre"] >= 1 and any(t["terme"] == "Antériorité" for t in g["termes"])
    c = executer_outil("constats_acpr", {"filtre": "criticité"}, contexte)
    assert c["nombre"] >= 1 and c["constats"][0]["page"] and "déclaratives" in c["avertissement"]
    n = executer_outil("notice_acpr", {"recherche": "50-51"}, contexte)
    assert [p["point"] for p in n["points"]] == [50, 51] and "08/11/2023" in n["source"]
    assert executer_outil("notice_acpr", {"recherche": "48"}, contexte)["points"][0]["texte"].startswith(
        "Le répertoire comprend au moins les attributs suivants")
    assert "Ne cite jamais l'ACPR de mémoire" in a.SYSTEME


def test_consigne_dit_ce_que_l_atelier_corrige():
    """Revue du 28/11/2026 : bon diagnostic, action impossible (corriger C07 dans l'Atelier). La consigne donne le
    périmètre réel de l'Atelier, lu dans son code, et impose les trois rubriques d'action."""
    from assistant_qdd import DIAGNOSTIC, SYSTEME
    from operations_qdd.correction import ESSAIS_VALIDABLES, REGLES
    assert "{ATELIER}" not in SYSTEME
    for regle in REGLES:
        assert regle in SYSTEME
    for r, m in ESSAIS_VALIDABLES["N"]:
        assert f"{r} · {m}" in SYSTEME
    assert "date de survenance C07" in SYSTEME and "ne renvoie jamais vers l'Atelier" in SYSTEME
    for rubrique in ("« Dans l'application »", "« Hors application »", "« À vérifier par le valideur »"):
        assert rubrique in SYSTEME
    assert "Pour corriger une donnée, renvoie vers l'Atelier" not in SYSTEME
    assert "Toute correction passe par" not in DIAGNOSTIC


def test_trois_questions_sans_compte_puis_limite(monkeypatch):
    """E14 : sans connexion, 3 réponses en direct par visite ; ensuite la saisie se ferme et aucun appel n'est fait.
    Une réponse en erreur (coût nul) ne compte pas."""
    import anthropic
    from streamlit.testing.v1 import AppTest

    from assistant_qdd import QUESTIONS_SANS_COMPTE, _nouvelle, limite_atteinte, questions_posees

    conv = _nouvelle("N")
    conv["titre"] = "Essai"
    for i in range(QUESTIONS_SANS_COMPTE):
        conv["fil"] += [{"role": "user", "texte": f"q{i}", "date": conv["cree"], "pieces": []},
                        {"role": "assistant", "texte": "r", "sources": [], "erreur": False, "date": conv["cree"],
                         "duree": 1.0, "avis": None, "consultations": [], "reflexion": [], "jetons": 10, "cout": 0.01}]
    conv["fil"].append({"role": "assistant", "texte": "erreur", "sources": [], "erreur": True, "date": conv["cree"],
                        "duree": 0.1, "avis": None, "consultations": [], "reflexion": [], "jetons": 0, "cout": 0.0})
    assert questions_posees([conv]) == QUESTIONS_SANS_COMPTE
    assert limite_atteinte([conv], connecte=False) and not limite_atteinte([conv], connecte=True)

    def interdit(*a, **k):
        raise AssertionError("appel à l'API au-delà de la limite")
    monkeypatch.setattr(anthropic, "Anthropic", interdit)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "factice")
    monkeypatch.delenv("ASSISTANT_MODE", raising=False)
    at = AppTest.from_file(str(RACINE / "streamlit_app.py"), default_timeout=300)
    at.session_state["page"] = "assistant"
    at.session_state["assistant_convs"] = [conv]
    at.run()
    assert not at.exception and at.chat_input[0].disabled
    assert any("questions gratuites" in i.value for i in at.info)


def test_dependances_de_la_connexion_google():
    """Erreur 500 en ligne le 30/11/2026 : Authlib (st.login) importe httpx, que le SDK Anthropic n'apporte plus."""
    req = (RACINE / "requirements.txt").read_text()
    assert "Authlib==" in req and "httpx==" in req
    from authlib.integrations import starlette_client  # noqa: F401


def test_retour_sur_l_assistant_apres_la_connexion_google():
    """Bogue du 30/11/2026 : après la connexion, Google renvoie à l'adresse de base et l'accueil s'ouvrait."""
    from assistant_qdd import COOKIE_RETOUR, page_initiale
    assert page_initiale(None, {COOKIE_RETOUR: "assistant"}) == "assistant"
    assert page_initiale(None, {}) == "synthese" and page_initiale(None, None) == "synthese"
    assert page_initiale("controles", {COOKIE_RETOUR: "assistant"}) == "controles"  # l'adresse prime
    import assurance_style
    js = assurance_style._SCRIPT_INTERFACE
    assert "qdd_retour=assistant" in js and "st-key-assistant_login" in js and "st-key-assistant_logout" in js
    assert "searchParams.set(\"page\", \"assistant\")" in js and "qdd_retour=; max-age=0" in js  # lu côté navigateur


def test_questions_restantes_estimees_sans_montant():
    from assistant_qdd import BUDGET_VISITE, COUT_TYPE, questions_restantes
    assert questions_restantes(0.0, 0) == int(BUDGET_VISITE // COUT_TYPE)  # avant la première réponse
    assert questions_restantes(0.20, 2) == 3  # 0,30 $ restants, 0,10 $ en moyenne
    assert questions_restantes(BUDGET_VISITE, 5) == 0 and questions_restantes(0.6, 4) == 0


def test_reponse_preparee_reprise_dans_la_conversation(monkeypatch):
    """Retour d'usage du 02/12/2026 : après une réponse préparée qui propose « plus de détails », un « oui » arrivait
    au modèle sans la réponse préparée, qui demandait alors « oui à quoi ? ». La réponse préparée entre maintenant
    dans la conversation : affichée comme un échange, et envoyée au modèle avec la question suivante."""
    import anthropic
    from streamlit.testing.v1 import AppTest

    from assistant_qdd import questions_posees, reponses_preparees

    client = FauxClient([SimpleNamespace(stop_reason="end_turn", content=[_bloc(type="text", text="Voici le détail.")])])
    monkeypatch.setattr(anthropic, "Anthropic", lambda *a, **k: client)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "factice")
    monkeypatch.delenv("ASSISTANT_MODE", raising=False)
    at = AppTest.from_file(str(RACINE / "streamlit_app.py"), default_timeout=300)
    at.session_state["page"] = "assistant"
    at.run()
    r = reponses_preparees()[0]
    at.button(key="assistant_demo_0").click().run()
    assert not at.exception
    conv = at.session_state["assistant_convs"][at.session_state["assistant_actif"]]
    assert [m["role"] for m in conv["fil"]] == ["user", "assistant"] and conv["fil"][1].get("preparee")
    assert questions_posees(at.session_state["assistant_convs"]) == 0  # sans coût, ne compte pas comme question
    at.chat_input[0].set_value("Oui").run()
    assert not at.exception
    envoyes = client.requetes[0]["messages"][:3]  # la liste est ensuite complétée par la réponse (même objet)
    assert [m["role"] for m in envoyes] == ["user", "assistant", "user"]
    assert r["question"] in envoyes[0]["content"] and envoyes[1]["content"] == r["reponse"]
    assert envoyes[2]["content"].startswith("Oui")
    assert at.session_state["assistant_convs"][at.session_state["assistant_actif"]]["fil"][-1]["texte"] == "Voici le détail."


def test_consigne_catalogue_avant_tout_autre_outil():
    """Évaluation en ligne du 03/12/2026 : à « où exporter les sinistres déclarés en août en DO ? », l'assistant a
    répondu « l'application n'a pas d'export » et donné un comptage. Depuis E46, la question va à l'Assistant
    Catalogue, dont la consigne impose chercher_rapport d'abord."""
    assert "appelle d'abord chercher_rapport,\n   avant toute autre consultation" in SYSTEME_CATALOGUE
    assert "Ne donne jamais un nombre de lignes à la place d'un rapport" in SYSTEME_CATALOGUE


# ------------------------------------------------------------------ deux assistants spécialisés (E46)
def test_deux_profils_aux_outils_separes():
    qdd = {o["name"] for o in PROFILS["qdd"]["outils"]}
    cat = {o["name"] for o in PROFILS["catalogue"]["outils"]}
    assert "chercher_rapport" in cat and "chercher_rapport" not in qdd
    assert cat == {"chercher_rapport", "dictionnaire", "structure_base", "lignage", "glossaire", "orienter_vers_assistant"}
    assert qdd == {o["name"] for o in OUTILS} - {"chercher_rapport"} | {"orienter_vers_assistant"}
    for profil, autre in (("qdd", "catalogue"), ("catalogue", "qdd")):
        o = next(o for o in PROFILS[profil]["outils"] if o["name"] == "orienter_vers_assistant")
        s = o["input_schema"]
        assert s["properties"]["assistant"]["enum"] == [autre]  # on ne s'oriente que vers l'autre
        assert o["strict"] and s["additionalProperties"] is False and set(s["required"]) == set(s["properties"])


def test_chacun_connait_la_mission_de_l_autre():
    for profil, autre in (("qdd", "catalogue"), ("catalogue", "qdd")):
        systeme = PROFILS[profil]["systeme"]
        assert f"Tu es l'{PROFILS[profil]['nom']}" in systeme
        assert PROFILS[autre]["nom"] in systeme and PROFILS[autre]["mission"] in systeme
        assert "orienter_vers_assistant" in systeme and "ne l'oriente jamais" in systeme
        assert "{" not in systeme.replace("{ATELIER}", "")  # gabarits remplis
    assert "chercher_rapport" not in SYSTEME  # l'Assistant QDD n'a plus cet outil


def test_orientation_rangee_pour_le_bouton(contexte):
    """L'Assistant QDD reçoit une question d'export : il oriente, la page reçoit la question à transmettre."""
    q = "Où exporter les sinistres déclarés en août en dommages-ouvrage ?"
    outil = _bloc(type="tool_use", id="o1", name="orienter_vers_assistant",
                  input={"assistant": "catalogue", "question": q, "raison": "Question d'export."})
    client = FauxClient([SimpleNamespace(stop_reason="tool_use", content=[outil]),
                         SimpleNamespace(stop_reason="end_turn", content=[_bloc(type="text", text="L'Assistant "
                                                                                 "Catalogue s'en charge.")])])
    trace = {}
    texte, appels, _ = repondre(client, [{"role": "user", "content": q}], contexte, None, trace)
    assert trace["orientation"] == {"assistant": "catalogue", "nom": "Assistant Catalogue", "question": q,
                                    "raison": "Question d'export."}
    assert appels[0].startswith("orienter_vers_assistant(")
    assert "erreur" in executer_outil("orienter_vers_assistant", {"assistant": "autre", "question": q, "raison": ""},
                                      contexte)


def test_profil_catalogue_envoie_ses_consignes_et_refuse_les_autres_outils(contexte):
    hors = _bloc(type="tool_use", id="h1", name="points_de_controle",
                 input={"campagne": "N", "controle": "", "statut": "tous"})
    rap = _bloc(type="tool_use", id="r1", name="chercher_rapport", input={"question": "sinistres déclarés en août"})
    client = FauxClient([SimpleNamespace(stop_reason="tool_use", content=[hors, rap]),
                         SimpleNamespace(stop_reason="end_turn", content=[_bloc(type="text", text="SIN-01.")])])
    _, _, hist = repondre(client, [{"role": "user", "content": "x"}], contexte, profil="catalogue", diagnostic=True)
    req = client.requetes[0]
    assert req["system"] == SYSTEME_CATALOGUE  # le mode diagnostic ne concerne que l'Assistant QDD
    assert req["tools"] == PROFILS["catalogue"]["outils"]
    refus, trouve = hist[2]["content"]
    assert refus["is_error"] and "non disponible" in refus["content"]
    assert json.loads(trouve["content"])["resultats"][0]["rapport_id"] == "SIN-01"


def test_selecteur_change_d_assistant(monkeypatch):
    """Étape 2 de E46 : le sélecteur en haut de la page ouvre l'Assistant Catalogue, avec son accueil."""
    from streamlit.testing.v1 import AppTest

    from assistant_qdd import _nouvelle, changer_assistant
    convs = [_nouvelle("N")]
    assert changer_assistant(convs, 0, "catalogue", "N") == 0 and convs[0]["profil"] == "catalogue"  # vide : bascule
    convs[0]["fil"].append({"role": "user", "texte": "q"})
    assert changer_assistant(convs, 0, "qdd", "N") == 1 and convs[1]["profil"] == "qdd"  # sinon : nouvelle

    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    at = AppTest.from_file(str(RACINE / "streamlit_app.py"), default_timeout=300)
    at.session_state["page"] = "assistant"
    at.run()
    assert any(b.key == "assistant_demo_0" for b in at.button)
    at.button(key="assistant_profil_catalogue").click().run()
    assert not at.exception
    assert at.session_state["assistant_convs"][0]["profil"] == "catalogue"
    assert "Assistant Catalogue" in " ".join(m.value for m in at.markdown)
    assert not any(b.key and b.key.startswith("assistant_demo_") for b in at.button)  # préparées : Assistant QDD
    assert not any(t.key == "assistant_diagnostic" for t in at.toggle)  # diagnostic : Assistant QDD seulement


def test_bouton_transmet_la_question_a_l_autre_assistant(monkeypatch):
    """Réponse de l'Assistant QDD avec orientation : le bouton ouvre l'Assistant Catalogue, qui reçoit la question
    sans qu'on la retape, avec ses propres consignes et outils."""
    import anthropic
    from streamlit.testing.v1 import AppTest

    from assistant_qdd import _nouvelle
    q = "Où exporter les sinistres déclarés en août en dommages-ouvrage ?"
    conv = _nouvelle("N")
    conv["titre"] = q
    conv["fil"] = [{"role": "user", "texte": q, "date": conv["cree"], "pieces": [], "api_index": 1},
                   {"role": "assistant", "texte": "L'Assistant Catalogue s'en charge.", "sources": [], "erreur": False,
                    "date": conv["cree"], "duree": 1.0, "avis": None, "consultations": [], "reflexion": [],
                    "jetons": 10, "cout": 0.01,
                    "orientation": {"assistant": "catalogue", "nom": "Assistant Catalogue", "question": q,
                                    "raison": "Export."}}]
    rap = _bloc(type="tool_use", id="r1", name="chercher_rapport", input={"question": q})
    client = FauxClient([SimpleNamespace(stop_reason="tool_use", content=[rap], usage=None),
                         SimpleNamespace(stop_reason="end_turn", content=[_bloc(type="text", text="Rapport SIN-01.")],
                                         usage=None)])
    monkeypatch.setattr(anthropic, "Anthropic", lambda *a, **k: client)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "factice")
    monkeypatch.delenv("ASSISTANT_MODE", raising=False)
    at = AppTest.from_file(str(RACINE / "streamlit_app.py"), default_timeout=300)
    at.session_state["page"] = "assistant"
    at.session_state["assistant_convs"] = [conv]
    at.run()
    at.button(key="assistant_orient_0_1").click().run()
    assert not at.exception
    convs = at.session_state["assistant_convs"]
    assert len(convs) == 2 and convs[1]["profil"] == "catalogue" and at.session_state["assistant_actif"] == 1
    assert [m["texte"] for m in convs[1]["fil"]] == [q, "Rapport SIN-01."]
    assert client.requetes[0]["system"] == SYSTEME_CATALOGUE
    assert client.requetes[0]["tools"] == PROFILS["catalogue"]["outils"]
    assert convs[1]["fil"][1]["orientation"] is None  # l'Assistant Catalogue a répondu lui-même


def test_exemples_de_l_assistant_catalogue(contexte):
    """Les 4 exemples de l'accueil : un rapport sûr, une table, un rapport avec montant et segment, aucun rapport."""
    from assistant_qdd import EXEMPLES_CATALOGUE
    r = [executer_outil("chercher_rapport", {"question": q}, contexte) for q in EXEMPLES_CATALOGUE]
    assert r[0]["trouve"] and r[0]["resultats"][0]["rapport_id"] == "SIN-01"
    assert "erreur" not in executer_outil("dictionnaire", {"campagne": "N", "terme": "survenance"}, contexte)
    assert r[2]["valeurs"].get("segment") == "RC_DECENNALE"
    assert not r[3]["trouve"] and r[3]["mots_non_reconnus"]


def test_indicateurs_disent_que_les_sous_totaux_sont_dans_les_ouvertes(contexte):
    """Évaluation en ligne du 04/12/2026 : « l'outil ne précise pas si les 3 récurrentes sont incluses dans les 7
    ouvertes ». L'outil le dit, et donne la répartition de la Synthèse."""
    r = executer_outil("indicateurs_campagne", {"campagne": "N"}, contexte)
    assert "comprises dans anomalies_ouvertes" in r["lecture_anomalies"]
    total = next(x for x in r["repartition_ouvertes"] if x["Gravité"] == "Total")
    graves = next(x for x in r["repartition_ouvertes"] if x["Gravité"] == "Graves")
    assert (total["Total"], graves["Total"], total["Échéance dépassée"]) == (7, 5, 3)
    assert r["anomalies_recurrentes"] <= r["anomalies_ouvertes"]


@pytest.mark.parametrize("code_dev, visible", [("secret-de-test", False), (None, True)])
def test_reflexion_reservee_a_l_espace_developpement(monkeypatch, code_dev, visible):
    """Retour d'un bêta-testeur (04/12/2026) : l'onglet Réflexion n'est montré que dans l'espace développement ;
    les deux assistants sont invités à réfléchir en français."""
    from streamlit.testing.v1 import AppTest

    from assistant_qdd import LANGUE_REFLEXION, _nouvelle
    assert all(p["systeme"].endswith(LANGUE_REFLEXION) for p in PROFILS.values())
    conv = _nouvelle("N")
    conv["titre"] = "q"
    conv["fil"] = [{"role": "user", "texte": "q", "date": conv["cree"], "pieces": [], "api_index": 1},
                   {"role": "assistant", "texte": "r", "sources": [], "erreur": False, "date": conv["cree"],
                    "duree": 1.0, "avis": None, "jetons": 10, "cout": 0.01, "reflexion": ["Je réfléchis."],
                    "consultations": [{"nom": "Indicateurs", "outil": "indicateurs_campagne", "appel": "x",
                                       "entree": {}, "resultat": {}, "elements": 1, "duree": 0.1, "erreur": False}]}]
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    if code_dev:
        monkeypatch.setenv("CODE_DEV", code_dev)
    else:
        monkeypatch.delenv("CODE_DEV", raising=False)
    at = AppTest.from_file(str(RACINE / "streamlit_app.py"), default_timeout=300)
    at.session_state["page"] = "assistant"
    at.session_state["assistant_convs"] = [conv]
    at.run()
    assert not at.exception
    libelles = [t.label for t in at.tabs]
    assert ("Réflexion" in libelles) is visible and "Ce qu'il a consulté (1)" in libelles


def test_cle_refusee_message_simple_et_mode_demo(monkeypatch):
    """Retour du propriétaire (07/12/2026) : le visiteur ne voit pas « Clé d'API refusée » ; la page passe en mode
    démo pour tous, sans rappeler le service ; une autre clé rouvre le direct."""
    import assistant_qdd as a
    monkeypatch.setattr(a, "_CLES_REFUSEES", set())
    monkeypatch.delenv("ASSISTANT_MODE", raising=False)
    monkeypatch.setattr("acces.est_dev", lambda: False)
    visiteur = a._indisponible("clé d'API refusée (401)")
    assert visiteur == a.INDISPONIBLE and "clé" not in visiteur.lower() and visiteur.startswith(a.ERREURS)
    monkeypatch.setattr("acces.est_dev", lambda: True)
    assert "clé d'API refusée (401)" in a._indisponible("clé d'API refusée (401)")
    assert not a.mode_demo("sk-ancienne")
    a._CLES_REFUSEES.add(a._empreinte("sk-ancienne"))
    assert a.mode_demo("sk-ancienne") and not a.mode_demo("sk-nouvelle")
    assert "sk-ancienne" not in str(a._CLES_REFUSEES)  # seule une empreinte est gardée
