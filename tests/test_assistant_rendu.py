"""Assistant : verdict en tête, vos messages à droite, badge, pastille du mode diagnostic (F87, F88).
Le plan d'action reste sur la page Relances, pas sur la Synthèse (décision du propriétaire)."""
import re
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

RACINE = Path(__file__).resolve().parents[1]
APP = RACINE / "streamlit_app.py"


def _texte(at) -> str:
    brut = " ".join(m.value for m in at.markdown if "<style" not in m.value)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", brut)).replace("&#x27;", "'")


def test_plan_reste_dans_relances_pas_dans_la_synthese():
    """Décision du propriétaire (06/12/2026, confirmée le 11/12/2026) : le plan d'action est sur la page Relances,
    pas sur la Synthèse, qui renvoie déjà vers les listes par ses points de vigilance."""
    at = AppTest.from_file(str(APP), default_timeout=300)
    at.session_state["page"] = "synthese"
    at.run()
    assert not at.exception
    t = _texte(at)
    assert "Points de vigilance" in t
    assert "Priorités de la campagne" not in t and "Par où commencer" not in t
    assert not (RACINE / "assurance_synthese.py").read_text(encoding="utf-8").count("plan_action")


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
