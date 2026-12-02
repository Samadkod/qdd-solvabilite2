"""Espace développement : les pages et détails propres au développement du projet sont cachés aux visiteurs.

Le propriétaire met CODE_DEV dans les secrets Streamlit ; il le saisit en bas du menu pour tout voir, le temps de la
visite. Sans CODE_DEV configuré (poste de développement, tests), tout est visible. Limite : le dépôt du code est
public, ceci cache aux visiteurs, pas à qui lit le code.
"""
from __future__ import annotations

import hmac
import os

# Feuille de route, Se former (SAS pratique, Atelier QDD), Technique (mise en place, sécurité, code).
PRIVEES = {"feuille", "sas", "atelier", "entreprise", "securite", "code", "stats_assistant", "ressources"}


def code_dev() -> str | None:
    import streamlit as st
    try:
        code = st.secrets.get("CODE_DEV")
    except Exception:  # noqa: BLE001 — pas de fichier de secrets
        code = None
    return str(code or os.environ.get("CODE_DEV") or "") or None


def est_dev() -> bool:
    import streamlit as st
    return code_dev() is None or bool(st.session_state.get("_espace_dev"))


def visible(page: str) -> bool:
    return page not in PRIVEES or est_dev()


def verifier(saisi: str) -> bool:
    code = code_dev()
    return bool(code) and hmac.compare_digest(str(saisi or ""), code)


def zone_dev() -> None:
    """En bas du menu : saisie discrète du code, ou sortie de l'espace développement."""
    import streamlit as st
    if code_dev() is None:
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
