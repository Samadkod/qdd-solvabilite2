"""Plan d'action prioritaire, en haut de la page Relances : par où commencer, qui, pour quand, pour quel effet.

Retour du propriétaire (06/12/2026) : le plan n'a pas sa place dans la Synthèse, mais sur la page où l'on décide qui
relancer. Calcul : `gain.plan_prioritaire` (action la plus légère qui rend chaque point conforme, recalcul cumulé
par le moteur sur une copie) ; échéances lues dans le registre ; QRT non conformes ajoutés (hors note).
"""
from __future__ import annotations

from html import escape

import pandas as pd

from noms_clair import point
from synthese import COULEURS

STATUT_TON = {"Conforme": "vert", "À corriger": "orange", "Bloquant": "rouge"}
RECTIFIER = "Rectifier l'état avant son envoi"


def _pct(x: float) -> str:
    return f"{x * 100:.2f}".replace(".", ",")


def _pt(v: float) -> str:
    return ("+" if v >= 0 else "−") + f"{abs(v):.2f}".replace(".", ",") + " pt"


def _pastille(statut: str) -> str:
    return (f'<span class="qdd-pastille" style="--status:{COULEURS[STATUT_TON.get(statut, "gris")]}">'
            f'{escape(statut)}</span>')


def qrt_non_conformes(c: dict) -> pd.DataFrame:
    """Restitutions QRT non conformes (contrôles à seuil fixe, règle 1 : hors note, mais envoyées au régulateur)."""
    ct = c["controles"]
    return ct[ct["seuil_fixe"].fillna(0).gt(0) & (ct["statut"] != "vert")]


def actions(c: dict, plan: pd.DataFrame) -> list[dict]:
    """Le plan du moteur, puis les QRT à rectifier, avec l'échéance de l'anomalie ouverte au registre."""
    lignes = [dict(r._asdict()) for r in plan.itertuples(index=False)]
    reg = c["registre"]
    for q in qrt_non_conformes(c).itertuples():
        a = reg[(reg["objet"] == q.controle_id) & reg["statut"].isin(["Ouverte", "Récurrente"])].sort_values("echeance")
        lignes.append({"point": q.controle_id, "libelle": q.libelle, "responsable": q.responsable,
                       "action": RECTIFIER, "gain_etape": None, "donnees_conformes": [],
                       "echeance": pd.Timestamp(a["echeance"].iloc[0]) if len(a) else pd.NaT, "qrt": True})
    return lignes


def plan_calcule(c: dict):
    """Plan du moteur (gain.plan_prioritaire), gardé en cache : partagé par la page Relances et la Synthèse."""
    import streamlit as st

    @st.cache_data(show_spinner="Recalcul du plan par le moteur…", max_entries=12)
    def _calcul(campagne: str, _c: dict, _p, cle: str):
        from gain import plan_prioritaire
        return plan_prioritaire(_c, _p)

    params = c["params"]
    return _calcul(c["campagne"], c, params, repr(params))


VERBES = {"Refaire": "Refaire", "Corriger": "Corriger"}


def priorites(plan: pd.DataFrame, bilan: dict, arrete, n: int = 3) -> dict:
    """Les n premières actions du plan, en une ligne chacune, et la note atteinte après elles (recalcul cumulé du
    moteur : colonne note_cumulee). Demande du propriétaire (11/12/2026), version courte du plan de la page Relances."""
    arrete = pd.Timestamp(arrete)
    lignes = []
    for r in plan.head(n).itertuples(index=False):
        ech = pd.Timestamp(r.echeance) if pd.notna(r.echeance) else pd.NaT
        lignes.append({
            "verbe": next((v for k, v in VERBES.items() if str(r.action).startswith(k)), str(r.action)),
            "point": point(r.point), "libelle": str(r.libelle), "responsable": str(r.responsable),
            "gain": float(r.gain_etape), "echeance": ech,
            "retard": bool(pd.notna(ech) and ech < arrete)})
    k = len(lignes)
    apres = float(plan["note_cumulee"].iloc[k - 1]) if k else bilan["note_avant"]
    return {"lignes": lignes, "note_avant": bilan["note_avant"], "note_apres": apres, "toutes": k == len(plan),
            "hors_apres": len(bilan["hors_apres"]) if k == len(plan) else None, "total": len(plan)}


def priorites_html(p: dict) -> str:
    rangs = []
    for n, x in enumerate(p["lignes"], 1):
        if pd.isna(x["echeance"]):
            ech = "sans échéance"
        else:
            ech = (f"dépassée depuis le {x['echeance']:%d/%m/%Y}" if x["retard"]
                   else f"avant le {x['echeance']:%d/%m/%Y}")
        rangs.append(f'<div class="qdd-prio"><span class="qdd-prio-n">{n}</span>'
                     f'<span class="qdd-prio-quoi"><b>{escape(x["verbe"])} {escape(x["point"])}</b> '
                     f'<em>{escape(x["libelle"])}</em></span>'
                     f'<span class="qdd-prio-qui">{escape(x["responsable"])} · '
                     f'<span class="{"retard" if x["retard"] else ""}">{escape(ech)}</span></span>'
                     f'<span class="qdd-prio-gain">{_pt(x["gain"])}</span></div>')
    bilan = f"Ces {len(p['lignes'])} actions faites : note {_pct(p['note_avant'])} % → <b>{_pct(p['note_apres'])} %</b>"
    if p["hors_apres"] is not None:
        bilan += (" · aucune donnée critique hors tolérance" if p["hors_apres"] == 0
                  else f" · {p['hors_apres']} donnée(s) critique(s) hors tolérance")
    return f'<div class="qdd-prios">{"".join(rangs)}<div class="qdd-prio-bilan">{bilan}</div></div>'


def afficher_priorites(c: dict, aller) -> None:
    """Synthèse : trois lignes, puis le lien vers le plan complet (page Relances)."""
    import streamlit as st
    if c.get("params") is None or "donnees" not in c:
        return
    plan, bilan = plan_calcule(c)
    if plan.empty:
        return
    p = priorites(plan, bilan, c["date"])
    st.markdown(priorites_html(p), unsafe_allow_html=True)
    if st.button("Voir le plan complet et qui relancer", key="synthese_priorites", type="tertiary",
                 icon=":material/arrow_forward:"):
        aller("relances")


def afficher(c: dict, df_relances: pd.DataFrame) -> None:
    import streamlit as st
    params = c.get("params")
    if params is None or "donnees" not in c:
        return

    plan, bilan = plan_calcule(c)
    lignes = actions(c, plan)
    if not lignes:
        return
    arrete = pd.Timestamp(c["date"])
    st.markdown(f"#### Par où commencer · {len(lignes)} action(s)")
    st.caption("Pour chaque donnée critique hors tolérance, l'action la plus légère qui rend ses contrôles conformes "
               "(refaire s'il suffit, sinon corriger), de la plus utile à la moins utile ; effet recalculé par le "
               "moteur, sur une copie. Puis les états QRT à rectifier avant envoi.")
    rangs = []
    for n, r in enumerate(lignes, 1):
        ech = r["echeance"]
        if pd.isna(ech):
            ech_txt, ton = "sans échéance", "gris"
        elif ech < arrete:
            ech_txt, ton = f"dépassée depuis le {ech:%d/%m/%Y}", "rouge"
        else:
            ech_txt, ton = f"avant le {ech:%d/%m/%Y}", "orange"
        effet = ("État conforme · hors note" if r.get("qrt") else
                 f'<b>{_pt(r["gain_etape"])}</b>' + "".join(f' · {escape(x)} → {_pastille("Conforme")}'
                                                            for x in r["donnees_conformes"]))
        rangs.append(
            f'<div class="qdd-plan-ligne"><div class="qdd-plan-n">{n}</div>'
            f'<div class="qdd-plan-quoi"><b>{escape(r["action"])}</b>'
            f'<span>{escape(point(r["point"]))} · {escape(str(r["libelle"]))}</span></div>'
            f'<div class="qdd-plan-qui">{escape(str(r["responsable"]))}'
            f'<span style="color:{COULEURS[ton]}">{escape(ech_txt)}</span></div>'
            f'<div class="qdd-plan-effet">{effet}</div></div>')
    nb_qrt = int(c["controles"]["seuil_fixe"].fillna(0).gt(0).sum())
    resultat = (f"Une fois ces actions faites : note {_pct(bilan['note_avant'])} % → <b>{_pct(bilan['note_apres'])} %"
                f"</b> · {len(bilan['hors_apres'])} donnée critique hors tolérance")
    if any(r.get("qrt") for r in lignes):
        resultat += f" · QRT {nb_qrt}/{nb_qrt} conformes"
    st.markdown(f'<div class="qdd-plan">{"".join(rangs)}<div class="qdd-plan-bilan">{resultat}</div></div>',
                unsafe_allow_html=True)
    # Les points hors plan restent à relancer : ils sont listés juste dessous, par responsable.
    couverts = {point(r["point"]) for r in lignes}
    if len(df_relances):
        cle = df_relances.apply(lambda r: r["objet"] if str(r["nature"]).startswith("Anomalie") else r["reference"],
                                axis=1)
        autres = df_relances[~cle.isin(couverts)]
        if len(autres):
            st.caption(f"Hors plan : {len(autres)} autre(s) point(s) chez {autres['responsable'].nunique()} "
                       "responsable(s), sans effet sur les données hors tolérance ni sur les QRT. Ils restent à "
                       "relancer : voir la liste par responsable ci-dessous.")
