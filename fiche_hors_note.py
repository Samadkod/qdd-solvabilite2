"""Fiche « Pourquoi certains contrôles ne comptent pas dans la note » (page Règles de contrôle).

Explique en trois étapes la règle de méthode 1 et 1 bis (CLAUDE.md) : les contrôles des états QRT et ceux des flux
aval (R07, R08, R09, C11, C12) sont suivis comme les autres mais exclus de la moyenne. Aucun chiffre écrit à la main :
la note « si on les comptait » est recalculée par le moteur (`qdd_s2.moteur.evaluer`, mêmes paramètres, mêmes
données critiques) sur une copie où ces contrôles sont remis dans la note.
"""
from __future__ import annotations

import pandas as pd

from gain import _entrees, _recalcul
from noms_clair import point

STATUTS = {"vert": "Conforme", "orange": "À corriger", "rouge": "Bloquant"}


def _pct(x: float, n: int = 2) -> str:
    return f"{100 * x:.{n}f} %".replace(".", ",")


def familles(ctrl: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Points hors note : (états QRT, reconnus à leur seuil fixe ; flux aval, hors note sans seuil fixe)."""
    hors = ctrl[~ctrl["inclus_note"].astype(bool)]
    fixe = pd.to_numeric(hors["seuil_fixe"], errors="coerce").notna()
    return hors[fixe], hors[~fixe]


def calcul(c: dict) -> dict:
    """Note actuelle et note recalculée si les contrôles des flux aval comptaient, donnée par donnée."""
    don, base, crit = _entrees(c)
    ref = _recalcul(c, c["params"], base, don, crit)
    _, aval = familles(c["controles"])
    avec = base.copy()
    avec["inclus_note"] = avec["inclus_note"].astype(bool) | avec["controle_id"].isin(aval["controle_id"])
    ev = _recalcul(c, c["params"], avec, don, crit)
    d0, d1 = ref.donnees, ev.donnees
    bouge = [{"donnee_id": i, "donnee": don.loc[i, "libelle"] if "libelle" in don else i,
              "note_min": d0.loc[i, "note_min"], "note": d0.loc[i, "note"], "note_si": d1.loc[i, "note"],
              "statut": STATUTS.get(d0.loc[i, "statut"]), "statut_si": STATUTS.get(d1.loc[i, "statut"])}
             for i in sorted(crit) if d0.loc[i, "statut"] != d1.loc[i, "statut"]]
    return {"note": ref.indicateurs["note"], "note_si": ev.indicateurs["note"],
            "hors_tol": ref.indicateurs["nb_donnees_hors_tolerance"],
            "hors_tol_si": ev.indicateurs["nb_donnees_hors_tolerance"],
            "nb_critiques": len(crit), "statuts_qui_changent": bouge}


def afficher(c: dict) -> None:
    import streamlit as st

    qrt, aval = familles(c["controles"])
    if aval.empty and qrt.empty:
        return
    r = calcul(c)
    ids_aval = ", ".join(sorted(aval["controle_id"].str.split("|").str[0].unique()))
    with st.expander("Comprendre : pourquoi certains contrôles ne comptent pas dans la note", icon=":material/school:"):
        st.markdown(
            "**1 · Comment se calcule la note d'une donnée.** Chaque contrôle donne un résultat entre 0 et 100 %. "
            "La note d'une donnée est la **moyenne** des résultats de ses contrôles (pondérée par leur poids, et "
            "réduite quand un contrôle n'a pas été refait à temps). Elle est comparée à la **note minimum** de la "
            "donnée : plus une donnée pèse sur le SCR, plus on exige d'elle. La note QDD globale est la moyenne des "
            "notes des données critiques, pondérée par leur sensibilité : une donnée qui pèse lourd dans le SCR pèse "
            "lourd dans la note.")
        st.markdown(
            "**2 · Le piège de la moyenne.** Un élève a 4/20 en maths. Si on ajoute trois 20/20 dans d'autres "
            "matières, sa moyenne monte, mais il n'est pas meilleur en maths. Ici, c'est pareil : un contrôle "
            "presque parfait ajouté à une donnée remonte sa note, même si le défaut trouvé par un autre contrôle "
            "est toujours là.")
        lignes = [f"- Note QDD : **{_pct(r['note'])}** aujourd'hui ; **{_pct(r['note_si'])}** si les contrôles "
                  f"{ids_aval} comptaient.",
                  f"- Données critiques hors tolérance : **{r['hors_tol']} sur {r['nb_critiques']}** aujourd'hui ; "
                  f"**{r['hors_tol_si']} sur {r['nb_critiques']}** s'ils comptaient."]
        for d in r["statuts_qui_changent"]:
            lignes.append(f"- {d['donnee']} : {_pct(d['note'])} ({d['statut']}) deviendrait {_pct(d['note_si'])} "
                          f"({d['statut_si']}), pour un minimum de {_pct(d['note_min'])}, sans aucune correction.")
        st.markdown(f"Sur la campagne {c['campagne']}, recalculé à l'instant par le moteur :\n" + "\n".join(lignes))
        st.markdown(
            "**3 · La règle retenue.** Deux familles de contrôles sont **suivies à part**, hors de la moyenne :\n"
            f"- **États QRT** ({qrt['controle_id'].str.split('|').str[0].nunique()} contrôles) : ils vérifient que "
            "l'état envoyé au régulateur reprend bien sa source. Jugés en oui / non, seuil fixe de 99,9 %.\n"
            f"- **Flux aval** ({ids_aval}) : ils vérifient que la donnée arrive intacte dans l'entrepôt, l'outil "
            "de provisionnement et l'outil SCR. Même seuil que les autres contrôles de la donnée.\n\n"
            "Ils gardent tout leur rôle : un statut (Conforme, À corriger, Bloquant), une **anomalie** au registre "
            "s'ils échouent, des relances, et ce sont eux qui **couvrent les étapes à risque** du lignage.")
        ko = aval[aval["statut"].isin(["rouge", "orange"])]
        st.markdown(
            "**Est-ce qu'ils ont moins d'importance pour Solvabilité 2 ?** Non. Ils ne pèsent pas dans la note, "
            "mais ils surveillent des chiffres qui entrent directement dans le calcul du SCR. Une erreur de "
            "transfert vers l'outil SCR fausse le capital même si la donnée est parfaite à la source."
            + ("" if ko.empty else " Exemple dans cette campagne : "
               + " ; ".join(f"**{point(p.controle_id)}** à {_pct(p.resultat)} ({STATUTS[p.statut]})"
                            for p in ko.itertuples())
               + ", donc une anomalie à traiter, sans effet sur la note."))
        st.caption("Règle de méthode décidée par le propriétaire (états QRT en octobre 2026, flux aval en décembre "
                   "2026). La note mesure la qualité des données ; les contrôles hors note mesurent la qualité de leur "
                   "transport et de leur restitution.")
