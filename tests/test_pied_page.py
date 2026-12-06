"""Pied de page unique (retour d'une bêta-testeuse, 04/12/2026) : liens valides, charte fidèle au code, traductions."""
import inspect
import re
from pathlib import Path

import pytest

import avis_assistant
import pied_page
from langue import EN

RACINE = Path(__file__).resolve().parents[1]


def _pages():
    """Clés de PAGES lues dans streamlit_app.py sans l'exécuter."""
    texte = (RACINE / "streamlit_app.py").read_text(encoding="utf-8")
    bloc = texte[texte.index("PAGES = {"):texte.index("MARQUE_SVG")]
    return set(re.findall(r'^\s+"(\w+)": \(', bloc, flags=re.M))


def test_liens_vers_des_pages_existantes():
    pages = _pages()
    assert {"visite", "guide", "glossaire", "securite", "accueil"} <= pages
    assert all(page in pages for page, _, _ in pied_page.LIENS)


def test_charte_fidele_au_code():
    """« sans nom ni adresse » : les requêtes d'enregistrement des avis n'ont ni nom ni adresse électronique."""
    source = inspect.getsource(avis_assistant)
    requetes = re.findall(r'"INSERT INTO[^"]*"(?:\s*"[^"]*")*', source)
    assert len(requetes) >= 2
    for r in requetes:
        assert not re.search(r"email|mail|nom\b|prenom|adresse", r, flags=re.I)
    texte = " ".join(t for _, t in pied_page.CHARTE)
    assert "fictives" in texte and "Anthropic" in texte and "facultative" in texte
    from assistant_qdd import CONFIDENTIALITE
    assert CONFIDENTIALITE.startswith("https://")


def test_libelles_traduits():
    for _, libelle, _ in pied_page.LIENS:
        assert libelle in EN, libelle
    assert "Charte d'utilisation" in EN and pied_page.AUTEUR in EN


@pytest.mark.parametrize("page", ["synthese", "assistant", "controles"])
def test_aide_en_fenetre_sans_quitter_la_page(page):
    """Retour du 06/12/2026 : l'aide s'ouvre par-dessus la page ; la page complète reste à un clic."""
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(RACINE / "streamlit_app.py"), default_timeout=300)
    at.session_state["page"] = page
    at.run()
    cles = {b.key for b in at.button}
    assert {"pied_visite", "pied_glossaire", "pied_charte"} <= cles
    at.button(key="pied_glossaire").click().run()
    assert not at.exception and at.session_state["page"] == page  # on n'a pas quitté la page
    assert any(t.label == "Chercher un mot" for t in at.text_input)  # le glossaire est ouvert dans la fenêtre
    at.button(key="pied_plein_glossaire").click().run()
    assert not at.exception and at.session_state["page"] == "glossaire"


def test_pas_de_lien_vers_la_page_ou_l_on_est():
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(RACINE / "streamlit_app.py"), default_timeout=300)
    at.session_state["page"] = "glossaire"
    at.run()
    cles = {b.key for b in at.button}
    assert "pied_glossaire" not in cles and "pied_visite" in cles and not at.exception


def test_cartes_de_selection_des_assistants():
    """Les deux assistants sont visibles en même temps ; l'ouvert n'a pas de bouton, l'autre en a un."""
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(RACINE / "streamlit_app.py"), default_timeout=300)
    at.session_state["page"] = "assistant"
    at.run()
    cles = {b.key for b in at.button}
    assert "assistant_profil_catalogue" in cles and "assistant_profil_qdd" not in cles
    texte = " ".join(m.value for m in at.markdown)
    assert "Assistant QDD" in texte and "Assistant Catalogue" in texte
