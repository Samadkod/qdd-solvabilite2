"""Espace développement : les pages et détails propres au développement du projet sont cachés aux visiteurs.

Le propriétaire met CODE_DEV dans les secrets Streamlit ; il le saisit en bas du menu pour tout voir, le temps de la
visite. Sans CODE_DEV configuré sur un poste de développement ou dans les tests, tout est visible. En ligne, c'est
l'inverse (incident du 06/12/2026 : les secrets Streamlit ont été vidés et toutes les pages privées se sont
ouvertes aux visiteurs) : sans CODE_DEV, les pages privées restent cachées et le menu dit quel secret manque.
Limite : le dépôt du code est public, ceci cache aux visiteurs, pas à qui lit le code.
"""
from __future__ import annotations

import hmac
import os
from pathlib import Path

# Feuille de route, Se former (SAS pratique, Révision, Atelier QDD ; Révision en page à part mais réservée, décision du
# propriétaire, 08/12/2026), Technique (mise en place, sécurité, code), Vérification SAS
# (preuve technique Python = SAS, sans intérêt pour l'utilisateur : décision du propriétaire, 06/12/2026).
PRIVEES = {"feuille", "sas", "revision", "atelier", "entreprise", "securite", "code", "stats_assistant", "ressources", "verif_sas"}

# Hors du menu des visiteurs, mais ouvrable par lien : le catalogue des rapports. Le visiteur cherche avec l'assistant
# (dans une vraie entreprise, on ne parcourt pas des centaines de rapports) ; le lien de l'assistant ouvre la fiche
# du rapport trouvé (décision du propriétaire, 06/12/2026).
HORS_MENU = {"catalogue"}


def au_menu(page: str) -> bool:
    return visible(page) and (page not in HORS_MENU or est_dev())


def en_ligne() -> bool:
    """Vrai sur Streamlit Community Cloud (dépôt cloné sous /mount/src) ou si QDD_EN_LIGNE=1 est posé."""
    return os.environ.get("QDD_EN_LIGNE") == "1" or Path(__file__).resolve().as_posix().startswith("/mount/src/")


def code_dev() -> str | None:
    import streamlit as st
    try:
        code = st.secrets.get("CODE_DEV")
    except Exception:  # noqa: BLE001 — pas de fichier de secrets
        code = None
    return str(code or os.environ.get("CODE_DEV") or "") or None


def est_dev() -> bool:
    import streamlit as st
    if code_dev() is None:
        return not en_ligne()  # en ligne, un code absent ferme les pages privées au lieu de les ouvrir
    return bool(st.session_state.get("_espace_dev"))


def visible(page: str) -> bool:
    return page not in PRIVEES or est_dev()


def verifier(saisi: str) -> bool:
    code = code_dev()
    return bool(code) and hmac.compare_digest(str(saisi or ""), code)


def zone_dev() -> None:
    """En bas du menu : saisie discrète du code, ou sortie de l'espace développement."""
    import streamlit as st
    if code_dev() is None:
        if en_ligne():
            with st.popover("Espace développement", icon=":material/lock:", type="tertiary"):
                st.warning("Code d'accès non configuré sur ce site : les pages privées restent cachées. "
                           "Ajoutez CODE_DEV dans les secrets Streamlit (Settings → Secrets).",
                           icon=":material/key_off:")
        return
    if st.session_state.get("_espace_dev"):
        if st.button("Quitter l'espace développement", icon=":material/lock:", type="tertiary", key="dev_quitter"):
            st.session_state["_espace_dev"] = False
            st.rerun()
        return
    with st.popover("Espace développement", icon=":material/lock:", type="tertiary"):
        saisi = st.text_input("Code", type="password", key="dev_code", label_visibility="collapsed",
                              placeholder="Code d'accès")
        if saisi:
            if verifier(saisi):
                st.session_state["_espace_dev"] = True
                st.session_state.pop("dev_code", None)
                st.rerun()
            st.caption("Code incorrect.")
