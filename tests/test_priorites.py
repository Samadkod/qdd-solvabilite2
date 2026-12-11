"""Synthèse : trois priorités chiffrées par le moteur ; assistant : verdict en tête, vos messages à droite, badge.
Revue des maquettes de Grok (11/12/2026) : on garde ce qui est vrai et utile, rien d'inventé."""
import re
from pathlib import Path

import pandas as pd
import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

RACINE = Path(__file__).resolve().parents[1]
APP = RACINE / "streamlit_app.py"


def _texte(at) -> str:
    brut = " ".join(m.value for m in at.markdown if "<style" not in m.value)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", brut)).replace("&#x27;", "'")


@pytest.fixture(scope="module")
def synthese():
    a = AppTest.from_file(str(APP), default_timeout=300)
    a.session_state["page"] = "synthese"
    return a.run()


def test_trois_priorites_sous_la_vigilance(synthese):
    """Mêmes chiffres que le plan de la page Relances (tests/test_plan_action.py) : R03, R04, C07, puis 99,30 %."""
    assert not synthese.exception
    t = _texte(synthese)
    attendus = ["Points de vigilance", "Priorités de la campagne",
                "1 Corriger R03 · RC décennale Provisions gestion vs entrepôt vs actuariat",
                "Actuariat · dépassée depuis le 30/05/2026 +1,06 pt",
                "2 Refaire R04 · RC décennale", "Contrôle de gestion · avant le 30/10/2026 +0,44 pt",
                "3 Refaire C07 · Transverse", "Direction sinistres · dépassée depuis le 30/07/2026 +0,31 pt",
                "Ces 3 actions faites : note 97,49 % → 99,30 % · aucune donnée critique hors tolérance"]
    positions = [t.index(x) for x in attendus]
    assert positions == sorted(positions)
    assert any(b.label == "Voir le plan complet et qui relancer" for b in synthese.button)


def test_priorites_sans_toutes_les_actions():
    """Plan plus long que 3 actions : la note affichée est la note cumulée après la 3e, sans bilan des données."""
    from plan_action import priorites
    plan = pd.DataFrame({"action": ["Refaire le contrôle"] * 4, "point": ["C01|TOUS", "C02|TOUS", "C03|TOUS", "C04|TOUS"],
                         "libelle": ["a", "b", "c", "d"], "responsable": ["x"] * 4, "gain_etape": [0.4, 0.3, 0.2, 0.1],
                         "echeance": [pd.NaT] * 4, "note_cumulee": [0.95, 0.96, 0.97, 0.98]})
    p = priorites(plan, {"note_avant": 0.94, "hors_apres": []}, "2026-09-30")
    assert len(p["lignes"]) == 3 and p["note_apres"] == 0.97 and p["hors_apres"] is None


def test_verdict_isole_en_tete():
    from assistant_qdd import _md_court, separer_verdict
    v, reste = separer_verdict("**Verdict :** non, `C07` reste **Bloquant**.\n\n**En bref** : détail.")
    assert v == "non, `C07` reste **Bloquant**." and reste.startswith("**En bref**")
    assert _md_court(v) == "non, <code>C07</code> reste <b>Bloquant</b>."
    assert separer_verdict("**En bref** : rien.") == (None, "**En bref** : rien.")
    assert _md_court("<script>") == "&lt;script&gt;"


def test_page_assistant_badge_bulle_et_verdict(monkeypatch):
    import anthropic

    from assistant_qdd import BADGE, _nouvelle

    def interdit(*a, **k):
        raise AssertionError("aucun appel à l'API")
    monkeypatch.setattr(anthropic, "Anthropic", interdit)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "factice")
    monkeypatch.delenv("ASSISTANT_MODE", raising=False)
    conv = _nouvelle("N")
    conv["titre"] = "Essai"
    conv["fil"] += [{"role": "user", "texte": "C07 est-il bloquant ?", "date": conv["cree"], "pieces": []},
                    {"role": "assistant", "texte": "**Verdict :** oui.\n\nDétail.", "sources": [], "erreur": False,
                     "date": conv["cree"], "duree": 1.0, "avis": None, "reflexion": [], "jetons": 10, "cout": 0.01,
                     "consultations": []}]
    at = AppTest.from_file(str(APP), default_timeout=300)
    at.session_state["page"] = "assistant"
    at.session_state["assistant_convs"] = [conv]
    at.run()
    assert not at.exception
    html = " ".join(m.value for m in at.markdown)
    assert BADGE == "Lecture seule · chiffres tirés du moteur" and BADGE in html
    assert "vérifiées" not in BADGE
    assert '<div class="qdd-msg-meta qdd-msg-vous">' in html
    assert '<div class="qdd-rep-verdict"><span>Verdict</span><p>oui.</p></div>' in html


def test_pastille_diagnostic_avant_la_saisie_et_invite(monkeypatch):
    """F88 : l'interrupteur est au-dessus de la saisie ; activé, l'invite de la saisie change."""
    from assistant_qdd import INVITE, INVITE_DIAGNOSTIC, AIDE_DIAGNOSTIC
    monkeypatch.setenv("ANTHROPIC_API_KEY", "factice")
    monkeypatch.delenv("ASSISTANT_MODE", raising=False)
    at = AppTest.from_file(str(APP), default_timeout=300)
    at.session_state["page"] = "assistant"
    at.run()
    assert not at.exception
    assert at.chat_input[0].placeholder == INVITE
    t = next(t for t in at.toggle if t.key == "assistant_diagnostic")
    assert "0,14 à 0,27 $" in AIDE_DIAGNOSTIC
    t.set_value(True).run()
    assert at.chat_input[0].placeholder == INVITE_DIAGNOSTIC
