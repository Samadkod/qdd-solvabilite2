"""Sinistralité grave : les gros dossiers vérifiés un par un.

Un sinistre est « grave » quand sa provision dossier atteint le seuil choisi (500 000 € par défaut). Peu nombreux, ils
pèsent lourd dans les provisions et le SCR : une erreur sur l'un d'eux fausse directement le calcul. Pour chacun :
- les contrôles de l'application qui le concernent (C04, C05, C06, C07), repris tels quels de lignes_anomalie : un
  dossier grave signalé ici l'est aussi dans « Lignes en anomalie » ;
- des vérifications propres aux gros dossiers : présence et montant dans l'entrepôt, déclaration postérieure à
  l'arrêté, règlements négatifs.
Pas de suivi d'un arrêté à l'autre (variation de provision, dossier sans mouvement) : les données fictives tirent les
montants indépendamment à chaque arrêté, ce suivi signalerait presque tous les dossiers sans raison. Aucun calcul de
note : la page n'influence pas la note QDD.
"""
from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from lignes_anomalie import lignes
from noms_clair import SEGMENTS as SEGMENTS_CLAIRS

SEUIL_DEFAUT = 500_000.0
CONTROLES = ["C04", "C05", "C06", "C07"]  # contrôles de l'application qui portent sur un sinistre
ANOMALIE = "Anomalie"
SEGMENTS = {k: v for k, v in SEGMENTS_CLAIRS.items() if k not in ("ACTIONS", "OBLIGATIONS")}  # segments d'assurance


def _graves(con, arrete: str, seuil: float) -> pd.DataFrame:
    return con.execute("""
        SELECT g.sinistre_id, g.contrat_id, g.segment, g.date_survenance, g.date_declaration,
               g.reglements_cumules, g.provision_dossier,
               d.provision_dossier AS provision_entrepot, d.sinistre_id IS NOT NULL AS dans_entrepot
        FROM gestion_sinistres g
        LEFT JOIN dwh_sinistres d ON d.arrete = g.arrete AND d.sinistre_id = g.sinistre_id
        WHERE g.arrete = ? AND g.provision_dossier >= ?
        ORDER BY g.provision_dossier DESC""", [arrete, seuil]).df()


def analyser(base: Path | str, arrete: str, seuil: float = SEUIL_DEFAUT) -> pd.DataFrame:
    """Une ligne par sinistre grave : montants, constats, responsable."""
    con = duckdb.connect(str(base), read_only=True)
    try:
        g = _graves(con, arrete, seuil)
        total = float(con.execute("SELECT sum(provision_dossier) FROM gestion_sinistres WHERE arrete = ?",
                                  [arrete]).fetchone()[0] or 0)
    finally:
        con.close()
    lig = lignes(base, arrete)
    lig = lig[lig["controle"].isin(CONTROLES)]
    par_objet = lig.groupby("objet").apply(lambda x: list(zip(x["controle"], x["message"], x["responsable"])),
                                           include_groups=False).to_dict()
    constats, natures, responsables = [], [], []
    for r in g.itertuples():
        c: list[tuple[str, str, str, str]] = []  # (nature, code, message, responsable)
        for code, message, resp in par_objet.get(r.sinistre_id, []):
            c.append((ANOMALIE, code, message, resp))
        if not r.dans_entrepot:
            c.append((ANOMALIE, "G1", "Absent de l'entrepôt de données : invisible pour les calculs aval.", "Équipe données"))
        elif abs(r.provision_entrepot - r.provision_dossier) > 0.01:
            c.append((ANOMALIE, "G2", f"Provision différente dans l'entrepôt ({_euros(r.provision_entrepot)} au lieu "
                      f"de {_euros(r.provision_dossier)}).", "Équipe données"))
        if pd.notna(r.date_declaration) and r.date_declaration > pd.Timestamp(arrete):
            c.append((ANOMALIE, "G3", "Déclaré après la date d'arrêté.", "Direction sinistres"))
        if r.reglements_cumules < 0:
            c.append((ANOMALIE, "G4", "Règlements cumulés négatifs.", "Direction sinistres"))
        constats.append(c)
        natures.append(ANOMALIE if c else "Conforme")
        responsables.append(", ".join(dict.fromkeys(x[3] for x in c)) or "—")
    g["constats"] = constats
    g["nature"] = natures
    g["responsable"] = responsables
    g["part_provision"] = g["provision_dossier"] / total if total else 0.0
    g.attrs["total_provisions"] = total
    return g


def synthese(g: pd.DataFrame) -> dict:
    total = g.attrs.get("total_provisions", 0.0)
    return {"graves": len(g), "provision": float(g["provision_dossier"].sum()),
            "part": float(g["provision_dossier"].sum() / total) if total else 0.0,
            "anomalies": int((g["nature"] == ANOMALIE).sum()),
            "top10": float(g["provision_dossier"].head(10).sum() / total) if total else 0.0}


def tableau(g: pd.DataFrame) -> pd.DataFrame:
    """Version à afficher ou exporter : une ligne par dossier, constats en texte."""
    return pd.DataFrame({
        "Sinistre": g["sinistre_id"], "Segment": g["segment"].map(SEGMENTS).fillna(g["segment"]),
        "Provision (€)": g["provision_dossier"].round(2), "Règlements (€)": g["reglements_cumules"].round(2),
        "Part des provisions": g["part_provision"], "Résultat": g["nature"],
        "Constats": [" ; ".join(f"[{code}] {msg}" for _, code, msg, _ in c) or "—" for c in g["constats"]],
        "Responsable": g["responsable"]})


def _euros(x: float) -> str:
    return f"{x:,.0f} €".replace(",", " ")


# ------------------------------------------------------------------ fiche et page
ETAPES = [
    ("Choisir le seuil", "Un sinistre est « grave » au-delà d'une provision dossier : 500 000 € par défaut, réglable. "
                         "On peut filtrer par segment."),
    ("Lire les constats", "Pour chaque dossier grave : les contrôles de l'application qui le concernent et les "
                          "vérifications propres aux gros dossiers. « Conforme » : rien à signaler."),
    ("Faire agir", "Chaque constat a un responsable. Exportez la liste (CSV) ou passez par Relances pour envoyer à "
                   "chacun ce qui le concerne."),
]
FAIT = [
    "Isole les gros dossiers et dit quelle part des provisions ils représentent.",
    "Vérifie chaque dossier un par un, avec les mêmes contrôles que le reste de l'application (un dossier signalé ici "
    "l'est aussi dans « Lignes en anomalie »).",
    "Compare chaque provision à celle de l'entrepôt de données, ligne à ligne.",
    "Donne pour chaque constat le service qui doit agir.",
]
NE_FAIT_PAS = [
    "Juger si une provision est suffisante : c'est le rôle du gestionnaire et de l'actuaire.",
    "Suivre un dossier d'un trimestre à l'autre : les données fictives tirent les montants indépendamment à chaque "
    "arrêté. En entreprise, on ajouterait la variation de provision et les dossiers sans mouvement.",
    "Changer la note QDD : la page est un outil de revue, hors notation.",
    "Corriger les données : la correction se fait à la source, par le service responsable.",
]
CONSTATS = [
    ("C04", "Sinistre orphelin", "Le contrat du sinistre est introuvable dans l'outil de gestion."),
    ("C05", "Provision négative", "La provision dossier est inférieure à zéro."),
    ("C06", "Survenance après déclaration", "Le sinistre serait survenu après avoir été déclaré."),
    ("C07", "Survenance avant l'effet", "Le sinistre est survenu avant la date d'effet du contrat."),
    ("G1", "Absent de l'entrepôt", "Le dossier n'est pas dans l'entrepôt : les calculs aval l'ignorent."),
    ("G2", "Provision différente dans l'entrepôt", "Le montant chargé dans l'entrepôt n'est pas celui de la gestion."),
    ("G3", "Déclaré après l'arrêté", "La date de déclaration est postérieure à la date d'arrêté."),
    ("G4", "Règlements négatifs", "Le cumul des règlements est inférieur à zéro."),
]
SEUILS = [250_000.0, 500_000.0, 1_000_000.0, 2_000_000.0]


def afficher(c: dict, base, aller) -> None:
    import streamlit as st

    arrete = pd.Timestamp(c["date"]).strftime("%Y-%m-%d")
    with st.container(border=True, key="fiche_graves"):
        st.markdown("**Fiche de la page** · les **gros sinistres** sont peu nombreux mais pèsent lourd dans les "
                    "provisions et le capital réglementaire : une erreur sur l'un d'eux fausse directement le calcul. "
                    "On ne se contente donc pas de statistiques : on les vérifie **un par un**.")
        for col, (i, (titre, texte)) in zip(st.columns(3, gap="small"), enumerate(ETAPES, 1)):
            col.markdown(f'<div class="qdd-fiche-etape"><b>{i} · {titre}</b><span>{texte}</span></div>',
                         unsafe_allow_html=True)
        g_, d_ = st.columns(2)
        with g_.expander("Ce qu'elle fait / ne fait pas", icon=":material/checklist:"):
            st.markdown("**Elle fait**\n" + "\n".join(f"- {x}" for x in FAIT))
            st.markdown("**Elle ne fait pas**\n" + "\n".join(f"- {x}" for x in NE_FAIT_PAS))
        with d_.expander("Comment lire un constat", icon=":material/help:"):
            for code, titre, texte in CONSTATS:
                st.markdown(f"**{code} · {titre}** — {texte}")
            st.caption("C04 à C07 : contrôles de l'application (règles SQL). G1 à G4 : vérifications propres aux "
                       "gros dossiers.")

    g1, g2 = st.columns([1, 2])
    seuil = g1.select_slider("Seuil de gravité (provision dossier)", SEUILS, value=SEUIL_DEFAUT, key="graves_seuil",
                             format_func=lambda v: _euros(v))
    segs = g2.pills("Segments", list(SEGMENTS), format_func=SEGMENTS.get, selection_mode="multi",
                    default=list(SEGMENTS), key="graves_segments")
    g = analyser(base, arrete, seuil)
    if segs:
        attrs = g.attrs
        g = g[g["segment"].isin(segs)].reset_index(drop=True)
        g.attrs.update(attrs)
    s = synthese(g)
    a, b, cc, d = st.columns(4)
    a.metric("Dossiers graves", s["graves"], border=True)
    b.metric("Part des provisions", f"{s['part']:.1%}".replace(".", ",").replace("%", " %"), border=True,
             help=f"{_euros(s['provision'])} sur {_euros(g.attrs.get('total_provisions', 0))} de provisions dossier.")
    cc.metric("En anomalie", s["anomalies"], border=True)
    d.metric("Poids des 10 plus gros", f"{s['top10']:.1%}".replace(".", ",").replace("%", " %"), border=True,
             help="Part des provisions totales portée par les 10 dossiers les plus lourds : la concentration du risque.")
    t = tableau(g)
    seulement = st.toggle("Afficher seulement les dossiers en anomalie", value=True, key="graves_anomalies")
    vue = t[t["Résultat"] == ANOMALIE] if seulement else t
    if vue.empty:
        st.success("Aucun dossier grave en anomalie au-dessus de ce seuil.", icon=":material/check_circle:")
    else:
        st.dataframe(vue, hide_index=True, width="stretch", column_config={
            "Provision (€)": st.column_config.NumberColumn(format="%.0f"),
            "Règlements (€)": st.column_config.NumberColumn(format="%.0f"),
            "Part des provisions": st.column_config.NumberColumn(format="percent"),
            "Constats": st.column_config.TextColumn(width="large")})
    e, f, _ = st.columns([1.2, 1.2, 2])
    e.download_button("Liste des dossiers graves (CSV)", t.to_csv(index=False, sep=";").encode("utf-8-sig"),
                      file_name=f"sinistres_graves_{c['campagne']}.csv", mime="text/csv", icon=":material/download:",
                      key="graves_csv", width="stretch")
    if f.button("Relancer les responsables", icon=":material/campaign:", key="graves_relances", width="stretch"):
        aller("relances")
    st.caption(f"Campagne {c['campagne']} · données 100 % fictives · hors note QDD.")
