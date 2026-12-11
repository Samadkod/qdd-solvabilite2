"""Avancement de la campagne, une carte par donnée (en haut de la page Contrôles).

Idée reprise d'un tableau de bord de suivi vu par le propriétaire (11/12/2026 ; capture gardée hors du dépôt) :
un filtre en haut, quelques chiffres de contexte, puis une grille de cartes identiques avec une demi-jauge
« fait / total ». Adaptée à la qualité des données :
  - une carte par donnée du dictionnaire contrôlée ; jauge = points de contrôle à jour (antériorité 0 : refaits
    dans leur périodicité) sur points prévus ; le pourcentage est dans la jauge (pas de tuile qui le répète) ;
  - à la place libérée : le statut de la donnée (Conforme, À corriger, Bloquant, Non noté) et ses anomalies non
    clôturées ; la jauge mesure l'avancement, jamais la note (une note de 97 % peut être Bloquante) ;
  - cartes triées par gravité (Bloquant, À corriger, Conforme, Non noté), puis de la moins avancée à la plus
    avancée : ce qui demande une action d'abord (dans l'original, les lots à 0 % passaient inaperçus en bas) ;
  - filtre par responsable (points dont il a la charge, anomalies dont il est propriétaire).
Aucun calcul de note : on relit les sorties du moteur (c["controles"], c["donnees"], c["registre"]).
"""
from __future__ import annotations

from html import escape

import pandas as pd

from statuts import LIBELLES, NON_NOTE

ORDRE_STATUT = {"rouge": 0, "orange": 1, "vert": 2}
TOUS = "Tous les responsables"


def _non_cloturees(c: dict) -> pd.DataFrame:
    reg = c["registre"]
    return reg[reg["statut"] != "Clôturée"]


def responsables(c: dict) -> list[str]:
    return sorted(set(c["controles"]["responsable"]) | set(_non_cloturees(c)["proprietaire"]))


def cartes(c: dict, responsable: str | None = None) -> list[dict]:
    """Une carte par donnée ayant au moins un point de contrôle (pour ce responsable s'il est donné)."""
    ctrl = c["controles"]
    ano = _non_cloturees(c)
    if responsable and responsable != TOUS:
        ctrl = ctrl[ctrl["responsable"] == responsable]
        ano = ano[ano["proprietaire"] == responsable]
    donnees = c["donnees"].set_index("donnee_id")
    out = []
    for d, pts in ctrl.groupby("donnee_id", sort=False):
        statut = donnees.at[d, "statut"] if d in donnees.index else None
        statut = statut if isinstance(statut, str) else None
        a = ano[ano["donnee_id"] == d]
        out.append({
            "donnee_id": d, "libelle": donnees.at[d, "libelle"] if d in donnees.index else d,
            "points": len(pts), "a_jour": int((pts["anteriorite"] == 0).sum()),
            "statut": statut, "statut_libelle": LIBELLES.get(statut, NON_NOTE),
            "anomalies": len(a), "anomalies_hautes": int((a["gravite"] == "Haute").sum()),
        })
    for x in out:
        x["avancement"] = x["a_jour"] / x["points"]
    return sorted(out, key=lambda x: (ORDRE_STATUT.get(x["statut"], 3), x["avancement"], -x["anomalies"], x["libelle"]))


def resume(c: dict, responsable: str | None = None) -> dict:
    """Chiffres de contexte au-dessus de la grille, sur le même périmètre que les cartes."""
    cs = cartes(c, responsable)
    notees = [x for x in cs if x["statut"]]
    ano = _non_cloturees(c)
    if responsable and responsable != TOUS:
        ano = ano[ano["proprietaire"] == responsable]
    return {"points": sum(x["points"] for x in cs), "a_jour": sum(x["a_jour"] for x in cs),
            "en_retard": sum(x["points"] - x["a_jour"] for x in cs),
            "anomalies": len(ano), "anomalies_hautes": int((ano["gravite"] == "Haute").sum()),
            "hors_tolerance": sum(x["statut"] in ("rouge", "orange") for x in notees), "notees": len(notees)}


def _pct(v: float) -> str:
    return f"{v * 100:.0f} %" if v in (0, 1) else f"{v * 100:.1f} %".replace(".", ",")


def jauge(a_jour: int, points: int) -> str:
    """Demi-jauge SVG : arc plein = part des points à jour ; pourcentage au centre, bornes 0 et total dessous."""
    part = a_jour / points if points else 0
    return (f'<svg class="qdd-jauge" viewBox="0 0 120 74" role="img" aria-label="{a_jour} points à jour sur {points}">'
            '<path class="fond" d="M10 62 A50 50 0 0 1 110 62" pathLength="100"/>'
            f'<path class="arc" d="M10 62 A50 50 0 0 1 110 62" pathLength="100" stroke-dasharray="{part * 100:.1f} 100"/>'
            f'<text class="v" x="60" y="56" text-anchor="middle">{_pct(part)}</text>'
            f'<text class="b" x="10" y="73" text-anchor="middle">0</text>'
            f'<text class="b" x="110" y="73" text-anchor="middle">{points}</text></svg>')


def _accord(n: int, mot: str) -> str:
    return f"{n} {mot}{'s' if n > 1 else ''}"


def carte_html(x: dict) -> str:
    classe = x["statut"] or "non-note"
    if x["anomalies"]:
        hautes = f", dont {x['anomalies_hautes']} haute{'s' if x['anomalies_hautes'] > 1 else ''}" if x["anomalies_hautes"] else ""
        ano = f'<div class="qdd-av-ano">{_accord(x["anomalies"], "anomalie")} non clôturée{"s" if x["anomalies"] > 1 else ""}{hautes}</div>'
    else:
        ano = '<div class="qdd-av-ano ok">Aucune anomalie ouverte</div>'
    retard = x["points"] - x["a_jour"]
    pied = f"{x['a_jour']} sur {x['points']} à jour" + (f" · {retard} en retard" if retard else "")
    return (f'<div class="qdd-av-carte {classe}"><div class="qdd-av-nom">{escape(str(x["libelle"]))}</div>'
            f'{jauge(x["a_jour"], x["points"])}<div class="qdd-av-pied">{pied}</div>'
            f'<span class="qdd-av-statut {classe}">{escape(x["statut_libelle"])}</span>{ano}</div>')


def grille_html(cs: list[dict]) -> str:
    return f'<div class="qdd-av-grille">{"".join(carte_html(x) for x in cs)}</div>'


def tuiles_html(r: dict) -> str:
    tuiles = [("Points à jour dans leur rythme", f"{r['a_jour']} / {r['points']}", "refaits dans leur périodicité"),
              ("Points en retard", str(r["en_retard"]), "à refaire, résultat pénalisé"),
              ("Anomalies non clôturées", str(r["anomalies"]),
               f"dont {r['anomalies_hautes']} de gravité haute" if r["anomalies"] else "registre à jour"),
              ("Données hors tolérance", f"{r['hors_tolerance']} / {r['notees']}", "données notées (critiques)")]
    return '<div class="qdd-av-tuiles">' + "".join(
        f'<div class="qdd-av-tuile"><span>{t}</span><b>{v}</b><small>{s}</small></div>' for t, v, s in tuiles) + "</div>"


def afficher(c: dict) -> None:
    import streamlit as st
    with st.expander(f"Contrôles à jour dans leur rythme, par donnée · campagne {c['campagne']}", expanded=True,
                     icon=":material/speed:"), st.container(key="qdd_avancement"):
        g, d = st.columns([3, 1.3], vertical_alignment="center")
        g.caption("Repliez ce bloc pour aller directement au tableau détaillé des points de contrôle.")
        qui = d.selectbox("Responsable", [TOUS] + responsables(c), key="avancement_responsable",
                          label_visibility="collapsed")
        st.markdown(tuiles_html(resume(c, qui)), unsafe_allow_html=True)
        cs = cartes(c, qui)
        if not cs:
            st.info("Ce responsable n'a aucun point de contrôle : seules ses anomalies sont comptées ci-dessus.")
        else:
            st.markdown(grille_html(cs), unsafe_allow_html=True)
        st.caption("**Jauge** : points de contrôle à jour dans leur rythme (refaits dans leur périodicité) sur points "
                   "prévus, pour la donnée. Elle mesure l'avancement, pas la qualité : la qualité est le statut sous "
                   "la jauge. Cartes classées par gravité, puis de la moins avancée à la plus avancée. **À jour n'est "
                   "pas exécuté pour cet arrêté** (panneau de droite plus bas) : un contrôle annuel fait en décembre "
                   "dernier est à jour en septembre sans avoir tourné pour l'arrêté.")
