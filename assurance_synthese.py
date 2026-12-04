"""Présentation assurance ; calcul des tuiles importé du module original."""
from __future__ import annotations
from html import escape
import pandas as pd
from langue import langue, t as tr
from synthese import Tuile, tuiles, croisement_anomalies, evolutions, COULEURS, BLOCS, CHARGEMENT, _liste_anomalies, _liste_controles

def reserves_verdict(hors_tol: int, bloquants: int, lang: str = "fr") -> str:
    """Les risques individuels qui nuancent un objectif atteint (vide s'il n'y en a pas)."""
    if lang == "en":
        morceaux = [f"{hors_tol} critical data item{'s' if hors_tol > 1 else ''} outside tolerance" if hors_tol else "",
                    f"{bloquants} blocking control point{'s' if bloquants > 1 else ''}" if bloquants else ""]
    else:
        s = lambda n: "s" if n > 1 else ""
        morceaux = [f"{hors_tol} donnée{s(hors_tol)} critique{s(hors_tol)} hors tolérance" if hors_tol else "",
                    f"{bloquants} point{s(bloquants)} de contrôle bloquant{s(bloquants)}" if bloquants else ""]
    return " · ".join(m for m in morceaux if m)


def afficher_synthese(c: dict, prev: dict | None, xlsx: bytes, aller, df_lignes: pd.DataFrame | None = None,
                      volumes: pd.DataFrame | None = None, execution: pd.DataFrame | None = None,
                      precedentes: list[Tuile] | None = None, base=None, methode=None) -> None:
    """aller(page, **etat) : change de page (fourni par l'application)."""
    import streamlit as st

    @st.dialog("Détail", width="large")
    def detail(t: Tuile) -> None:
        st.markdown(f"### {t.titre} : {t.valeur}")
        st.caption(t.aide)
        if t.liste is None or t.liste.empty:
            st.success("Rien à signaler : la liste est vide.")
        else:
            from statuts import tableau
            tableau(t.liste, hide_index=True, width="stretch")
            st.download_button("Exporter cette liste (CSV)", icon=":material/download:", data=t.liste.to_csv(index=False, sep=";").encode("utf-8-sig"),
                               file_name=f"{t.cle}_{c['campagne']}.csv", mime="text/csv")

    ts = tuiles(c, prev, df_lignes, volumes, execution)
    if prev is not None and precedentes:
        evolutions(ts, precedentes, prev["campagne"].replace("-", "‑"))
    par_cle = {t.cle: t for t in ts}

    def section(titre: str, contexte: str) -> None:
        st.markdown(f'<div class="qdd-section"><h2>{escape(tr(titre))}</h2><span>{escape(tr(contexte))}</span></div>',
                    unsafe_allow_html=True)

    def cartes(groupe: list[Tuile]) -> None:
        statuts = {"vert": "Conforme", "rouge": "Vigilance prioritaire", "orange": "À suivre",
                   "gris": "Repère", "bleu": "Périmètre"}
        for i in range(0, len(groupe), 3):
            cols = st.columns(3, gap="medium")
            for col, t in zip(cols, groupe[i:i + 3]):
                with col, st.container(border=True, key=f"qdd_card_{t.cle}"):
                    st.markdown(f'<div class="qdd-card-meta" data-ton="{t.ton}" style="--status:{COULEURS[t.ton]}">'
                                f'{tr(statuts[t.ton])}</div>', unsafe_allow_html=True)
                    st.markdown(f'<div class="qdd-tuile-titre">{escape(tr(t.titre))}</div>',
                                unsafe_allow_html=True, help=t.aide)
                    st.markdown(f'<div class="qdd-tuile-valeur" style="color:{COULEURS[t.ton]}">'
                                f'{escape(tr(t.valeur))}</div>', unsafe_allow_html=True)
                    delta = escape(tr(t.delta)) if t.delta else "&nbsp;"
                    st.markdown(f'<div class="qdd-tuile-delta" style="color:{COULEURS[t.delta_ton]}">'
                                f'{delta}</div>', unsafe_allow_html=True)
                    if t.liste is not None:
                        if st.button(tr("Voir le détail ↗"), key=f"tuile_{t.cle}",
                                     help=t.aide, type="tertiary", width="stretch"):
                            detail(t)

    ind = c["ind"]
    note, objectif = ind["note"], ind["note_min"]
    n1 = prev["ind"]["note"] if prev is not None else None

    def pct(v: float, d: int = 2) -> str:
        return f"{v * 100:.{d}f}".replace(".", ",")

    # ---------- 1. Verdict : note, objectif et N-1, sans barre (les valeurs sont écrites) ----------
    conforme = note >= objectif
    marge = (note - objectif) * 100
    marge_txt = ("+" if marge >= 0 else "−") + f"{abs(marge):.2f}".replace(".", ",")
    legende_n1 = f' · {tr("N-1")} <b>{pct(n1)} %</b>' if n1 is not None else ""
    delta_note = par_cle["note"].delta or ""
    # Un objectif agrégé atteint ne vaut pas feu vert : les risques individuels bloquants sont dits dans le verdict.
    reserves = reserves_verdict(par_cle["hors_tol"].nombre or 0, par_cle["ctrl_rouges"].nombre or 0, langue())
    classe = "ko" if not conforme else ("reserve" if reserves else "ok")
    etat = ("Objectif global non atteint" if not conforme else
            "Objectif global atteint, avec réserves" if reserves else "Objectif global atteint")
    # Pas de ligne de plus : les réserves remplacent la phrase générique de droite (les tuiles suivent juste dessous).
    if langue() == "en":
        phrase = (f"but {escape(reserves.replace(' · ', ' and '))}: see the attention points below." if reserves and conforme else
                  escape(tr("La note agrégée ne remplace pas la revue des risques individuels.")))
    else:
        phrase = (f"mais {escape(reserves.replace(' · ', ' et '))} : voir les points de vigilance ci-dessous." if reserves and conforme else
                  escape(tr("La note agrégée ne remplace pas la revue des risques individuels.")))
    gauche, droite = st.columns([3, 1], gap="medium")
    with droite:
        _actions(c, xlsx, aller)
    gauche.markdown(
        f'''<div class="qdd-verdict {classe}">
  <div class="qdd-verdict-gauche">
    <div class="qdd-verdict-etat">{tr(etat)}</div>
    <div class="qdd-verdict-note"><span class="qdd-compte" data-cible="{note * 100:.2f}" data-dec="2"
      data-sep="{"." if langue() == "en" else ","}">{pct(note)}</span><span> %</span></div>
    <div class="qdd-verdict-libelle">{tr("Note QDD agrégée")} ·
      <span style="color:{COULEURS[par_cle["note"].delta_ton]}">{escape(tr(delta_note))}</span></div>
  </div>
  <div class="qdd-verdict-droite">
    <div class="qdd-regle-legende">{tr("Objectif")} <b>{pct(objectif)} %</b>{legende_n1}</div>
    <p><b>{marge_txt} pt</b> {tr("au-dessus de l'objectif" if marge >= 0 else "sous l'objectif")}{"," if reserves and conforme else "."}
      {phrase}</p>
  </div>
</div>''',
        unsafe_allow_html=True)

    # ---------- 2. Points de vigilance : une liste d'actions ----------
    vigilance = [
        ("hors_tol", "donnée(s) critique(s) hors tolérance", "Voir les données hors tolérance", "donnees", {}),
        ("ctrl_rouges", "contrôle(s) bloquant(s)", "Voir les contrôles bloquants", "controles",
         {"filtre_controles": ["rouge"]}),
        ("haute", "anomalie(s) grave(s)", "Voir les anomalies ouvertes", "anomalies", {}),
        ("ctrl_retard", "contrôle(s) en retard", "Voir les contrôles en retard", "controles",
         {"filtre_controles": ["en retard"]}),
    ]
    nb_points = sum(1 for k, *_ in vigilance if (par_cle[k].nombre or 0) > 0)
    with gauche:
        section("Points de vigilance", f"{nb_points} of {len(vigilance)} to handle" if langue() == "en" else
                f"{nb_points} sur {len(vigilance)} à traiter")
        cols_vig = st.columns(4, gap="small")
    for col, (cle, libelle, action, page, etat) in zip(cols_vig, vigilance):
        n = par_cle[cle].nombre or 0
        ton = par_cle[cle].ton if n else "vert"
        with col, st.container(border=True, key=f"qdd_vig_{cle}"):
            st.markdown(f'<div class="qdd-vig" data-ton="{ton}"><b>{n}</b><span>{escape(tr(libelle))}</span></div>',
                        unsafe_allow_html=True)
            if st.button(tr(action), key=f"action_{page}_{action}", type="tertiary", icon=":material/arrow_forward:"):
                aller(page, **etat)

    # ---------- 3. Ce que rapporte la correction (AIDA : désir), puis 4. qui doit agir (action) ----------
    # Retour d'une bêta-testeuse (04/12/2026) : « beaucoup d'infos mais pas clair ». La Synthèse suit l'ordre
    # verdict → problèmes → gain si on corrige → qui agit ; le détail reste dessous, replié.
    _gain(c, aller, section)
    _qui_agit(c, aller, section)

    section("Pour aller plus loin", "Le détail, à ouvrir au besoin")
    if df_lignes is not None:
        from operations_qdd.ui import afficher_diagnostic
        afficher_diagnostic(c, prev, df_lignes, aller)

    # ---------- 5. Indicateurs : panneaux compacts (une ligne par indicateur) ----------
    titres = {
        "La note": "Performance de la qualité", "Les contrôles": "Contrôles & restitutions réglementaires",
        "Les anomalies": "Suivi des anomalies", CHARGEMENT: "Fiabilité de l’exploitation",
    }
    blocs = [b for b, _ in BLOCS]
    indicateurs = st.expander(tr("Tous les indicateurs de la campagne (évolution depuis N-1)"), icon=":material/monitoring:")
    for i in range(0, len(blocs), 2):
        for col, bloc in zip(indicateurs.columns(2, gap="medium"), blocs[i:i + 2]):
            with col, st.container(border=True, key=f"qdd_panneau_{i}_{bloc[:6]}"):
                st.markdown(f'<div class="qdd-panneau-titre">{escape(tr(titres[bloc]))}</div>', unsafe_allow_html=True)
                for t in (x for x in ts if x.bloc == bloc):
                    with st.container(key=f"qdd_ligne_{t.cle}"):
                        g, v, d, b = st.columns([5.2, 2.2, 2.6, 0.8], vertical_alignment="center", gap="small")
                        retrait = ' style="padding-left:1.1rem"' if t.titre.startswith("dont ") else ""
                        g.markdown(f'<div class="qdd-ligne-lib"{retrait}><i style="background:{COULEURS[t.ton]}"></i>'
                                   f'{escape(tr(t.titre))}</div>', unsafe_allow_html=True, help=t.aide)
                        v.markdown(f'<div class="qdd-ligne-val">{escape(tr(t.valeur))}</div>', unsafe_allow_html=True)
                        d.markdown(f'<div class="qdd-ligne-delta" style="color:{COULEURS[t.delta_ton]}">'
                                   f'{escape(tr(t.delta)) if t.delta else "&nbsp;"}</div>', unsafe_allow_html=True)
                        if t.liste is not None and b.button("", key=f"tuile_{t.cle}", icon=":material/open_in_new:",
                                                            type="tertiary", help=tr("Voir le détail ↗")):
                            detail(t)
                if bloc == "Les anomalies":
                    _croisement(c)

    # ---------- 4. Points critiques hors seuil ----------
    ctrl = c["controles"]
    ko = ctrl[ctrl["statut"].isin(["rouge", "orange"])].copy()
    if not ko.empty:
        ko["ecart"] = (ko["resultat"] - ko["seuil"]) * 100
        ko = ko.sort_values(["statut", "ecart"], key=lambda s: s.map({"rouge": 0, "orange": 1}) if s.name == "statut" else s)
        bas_ko = min(int(min(ko["resultat"].min(), ko["seuil"].min()) * 100) - 1, 90) / 100
        ecart_txt = lambda e: f"{e:+.2f}".replace(".", ",").replace("-", "−")
        x = lambda v: max(0.0, min(100.0, (v - bas_ko) / (1 - bas_ko) * 100))
        critiques = st.expander(
            (f"Critical points out of threshold · {len(ko)} point(s), result (●) against threshold (|), scale "
             f"{pct(bas_ko, 0)}–100 %") if langue() == "en" else
            (f"Points critiques hors seuil · {len(ko)} point(s), résultat retenu (●) face au seuil (|), échelle "
             f"{pct(bas_ko, 0)}–100 %"), icon=":material/rule:")
        lignes_html = "".join(
            f'<div class="qdd-crit"><div class="qdd-crit-id"><b>{escape(r.controle)}</b> · {escape(str(r.maille))}'
            f'<span>{escape(str(r.libelle))}</span></div>'
            f'<div class="qdd-crit-barre"><span class="qdd-crit-seuil" style="left:{x(r.seuil):.2f}%"></span>'
            f'<span class="qdd-crit-point" style="left:{x(r.resultat):.2f}%;background:{COULEURS[r.statut]}"></span></div>'
            f'<div class="qdd-crit-chiffres">{pct(r.resultat)} % <em>/ {pct(r.seuil)} %</em></div>'
            f'<div class="qdd-crit-ecart" style="color:{COULEURS[r.statut]}">{ecart_txt(r.ecart)} pt</div></div>'
            for r in ko.itertuples())
        critiques.markdown(f'<div class="qdd-crit-liste">{lignes_html}</div>',
                           unsafe_allow_html=True)

    # ---------- 5. Pareto des corrections, avec part cumulée ----------
    if df_lignes is not None and not df_lignes.empty:
        from lignes_anomalie import regroupements
        reg_l = regroupements(df_lignes)
        reg_l["Cumul"] = reg_l["Part"].cumsum()
        top = reg_l.head(5)
        n3 = reg_l["Part"].head(3).sum()
        pareto = st.expander(
            (f"Where to focus the fixes? · top 5 messages, {int(reg_l['Lignes en anomalie'].sum())} rows, "
             f"3 messages cover {n3:.1f} %") if langue() == "en" else
            (f"Où concentrer les corrections ? · top 5 messages, {int(reg_l['Lignes en anomalie'].sum())} lignes, "
             f"3 messages couvrent {n3:.1f} %".replace(".", ",")), icon=":material/filter_alt:")
        pareto.dataframe(top[["Contrôle", "Message", "Lignes en anomalie", "Part", "Cumul"]], hide_index=True, width="stretch",
                     column_config={"Contrôle": st.column_config.TextColumn(width="small"),
                                    "Message": st.column_config.TextColumn(width="large"),
                                    "Lignes en anomalie": st.column_config.NumberColumn("Lignes", width="small"),
                                    "Part": st.column_config.ProgressColumn(format="%.1f %%", min_value=0,
                                                                             max_value=100, width="small"),
                                    "Cumul": st.column_config.NumberColumn("Part cumulée", format="%.1f %%",
                                                                           width="small")})
        pareto.caption("Priorisation de Pareto : la part correspond aux lignes du message divisées par le total "
                   "des lignes en anomalie de cohérence. Elle ne mesure pas la gravité métier.")

    if base is not None and methode is not None:
        from operations_qdd.ui import afficher_dossier
        afficher_dossier(c, prev, df_lignes, volumes, execution, xlsx, base, methode)
    st.markdown('<div class="qdd-footer">Démonstration sur un assureur dommages BTP fictif. '
                'SCR simplifié, non réglementaire ; QRT simplifiés, hors taxonomie EIOPA. '
                'Méthode C. Motard (ISFA / Grant Thornton, 2024), corrigée.<br>'
                'Les évolutions sont comparées à la campagne précédente. Les couleurs indiquent le sens '
                'de l’évolution ; les détails restent accessibles depuis chaque indicateur.</div>',
                unsafe_allow_html=True)


def _croisement(c: dict) -> None:
    """Petit tableau sous les anomalies : « dont graves » et « dont échéance dépassée » se recouvrent."""
    import streamlit as st
    x = croisement_anomalies(c)
    bord = "border-top:1px solid var(--qdd-ligne)"
    cell = lambda v, gras=False: f'<td style="text-align:right;padding:2px 8px;{"font-weight:700" if gras else ""}">{v}</td>'
    corps = "".join(
        f'<tr style="{bord if r[0] == "Total" else ""}"><td style="padding:2px 8px">{escape(tr(r[0]))}</td>'
        + cell(r[1]) + cell(r[2]) + cell(r[3], True) + "</tr>" for r in x.itertuples(index=False, name=None))
    tete = "".join(f'<th style="text-align:right;padding:2px 8px;font-weight:600">{escape(tr(h))}</th>'
                   for h in ["Dans les délais", "Échéance dépassée", "Total"])
    ouv = int(x["Total"].iloc[-1])
    titre = (f"Split of the {ouv} open issues" if langue() == "en" else f"Voir la répartition des {ouv} anomalies ouvertes")
    with st.expander(titre, icon=":material/table_view:"):
        st.markdown(
            '<div style="font-size:.82rem;color:var(--qdd-gris)">'
            + ("An issue can be both severe and overdue: the lines above overlap." if langue() == "en" else
               "Une anomalie peut être à la fois grave et en retard : les lignes « dont » se recouvrent.")
            + '<table style="width:100%;border-collapse:collapse;margin-top:.2rem;font-variant-numeric:tabular-nums">'
            f'<tr><th style="text-align:left;padding:2px 8px;font-weight:600">{escape(tr("Gravité"))}</th>{tete}</tr>'
            f'{corps}</table></div>', unsafe_allow_html=True)


# Seul lien gardé : la page est dans l'espace Documentation, absente du menu de l'atelier. Les autres pages sont
# déjà dans le menu de gauche ; les répéter ici faisait doublon (retour du propriétaire, 03/12/2026).
ACCES_RAPIDES = [("Comprendre les chiffres", "comprendre", {})]


def _actions(c: dict, xlsx: bytes, aller) -> None:
    """Colonne « Actions » en haut à droite : exports de la campagne, puis l'aide sur les chiffres (hors menu)."""
    import streamlit as st
    with st.container(border=True, key="qdd_actions"):
        st.markdown(f'<div class="qdd-actions-titre">{escape(tr("Actions"))}</div>', unsafe_allow_html=True)
        reg = c["registre"]
        ko = c["controles"][c["controles"]["statut"].isin(["rouge", "orange"])]
        st.download_button(tr("Registre (CSV)"), icon=":material/download:", type="tertiary",
                           data=_liste_anomalies(reg).to_csv(index=False, sep=";").encode("utf-8-sig"),
                           file_name=f"registre_anomalies_{c['campagne']}.csv", mime="text/csv")
        st.download_button(tr("Contrôles KO (CSV)"), icon=":material/download:", type="tertiary",
                           data=_liste_controles(ko).to_csv(index=False, sep=";").encode("utf-8-sig"),
                           file_name=f"controles_en_anomalie_{c['campagne']}.csv", mime="text/csv")
        st.download_button(tr("Rapport complet (Excel)"), xlsx, icon=":material/download:", type="tertiary",
                           file_name="rapport_qdd.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        st.markdown('<div class="qdd-actions-trait"></div>', unsafe_allow_html=True)
        for libelle, page, etat in ACCES_RAPIDES:
            if st.button(tr(libelle), key=f"action_{page}_{libelle}", type="tertiary", icon=":material/help_outline:"):
                aller(page, **etat)


STATUT_TON = {"Conforme": "vert", "À corriger": "orange", "Bloquant": "rouge"}


def _pastille(statut: str) -> str:
    return (f'<span class="qdd-pastille" style="--status:{COULEURS[STATUT_TON.get(statut, "gris")]}">'
            f'{escape(tr(statut))}</span>')


def _gain(c: dict, aller, section) -> None:
    """Pour chaque donnée critique hors tolérance : son statut aujourd'hui, et ce que rapporte la correction.
    Chiffres recalculés par le moteur (gain.par_donnee), sur une copie ; rien n'est modifié."""
    import streamlit as st
    from gain import par_donnee
    params = c.get("params")
    if params is None:
        return

    @st.cache_data(show_spinner=False, max_entries=12)
    def _calcul(campagne: str, _c: dict, _p, cle: str) -> pd.DataFrame:
        return par_donnee(_c, _p)

    pdn = _calcul(c["campagne"], c, params, repr(params))
    lignes = pdn[pdn["donnee_id"] != "toutes"]
    if lignes.empty:
        return
    f = lambda g: f"{g:+.2f} pt".replace(".", ",")
    section("Ce que rapporte la correction",
            "Note recalculée par le moteur, sur une copie" if langue() != "en" else
            "Score recalculated by the engine, on a copy")
    html = []
    for d_id, g in lignes.groupby("donnee_id", sort=False):
        refait = g[g["hypothese"].str.startswith("Tous ses contrôles en retard")].iloc[0]
        corrige = g[g["hypothese"].str.startswith("Tous ses contrôles corrigés")].iloc[0]
        html.append(
            f'<div class="qdd-gain"><div class="qdd-gain-nom">{escape(str(corrige["donnee"]))}'
            f'<span>{_pastille(corrige["statut_avant"])}</span></div>'
            f'<div class="qdd-gain-ligne"><b>{tr("Si on corrige ses points")}</b> → {_pastille(corrige["statut_apres"])}'
            f'<em>{f(corrige["gain_points"])}</em></div>'
            f'<div class="qdd-gain-ligne">{tr("En refaisant seulement les contrôles en retard")} → '
            f'{_pastille(refait["statut_apres"])}<em>{f(refait["gain_points"])}</em></div></div>')
    st.markdown(f'<div class="qdd-gains">{"".join(html)}</div>', unsafe_allow_html=True)
    if st.button(tr("Voir le gain point par point"), key="synthese_gain", type="tertiary",
                 icon=":material/arrow_forward:"):
        aller("donnees")


def _qui_agit(c: dict, aller, section) -> None:
    """Les responsables à relancer, du plus urgent au moins urgent (mêmes comptes que la page Relances)."""
    import streamlit as st
    from relances import A_VENIR, BIENTOT, DEPASSEE, RETARD, relances, synthese
    try:
        t = synthese(relances(c))
    except KeyError:  # campagne sans gouvernance (ancien format) : pas de relances possibles
        return
    if t.empty:
        return
    section("Qui doit agir", f"{len(t)} responsable(s) · {int(t['total'].sum())} point(s)" if langue() != "en" else
            f"{len(t)} owner(s) · {int(t['total'].sum())} item(s)")
    libelles = [(DEPASSEE, "échéance dépassée", "rouge"), (RETARD, "contrôle(s) à refaire", "orange"),
                (BIENTOT, "sous 30 jours", "orange"), (A_VENIR, "à venir", "gris")]
    rangs = []
    for r in t.itertuples(index=False):
        d = dict(zip(t.columns, r))
        morceaux = [f'<span style="color:{COULEURS[ton]}"><b>{int(d[k])}</b> {escape(tr(lib))}</span>'
                    for k, lib, ton in libelles if int(d[k])]
        rangs.append(f'<div class="qdd-agit"><div class="qdd-agit-nom">{escape(str(d["responsable"]))}</div>'
                     f'<div class="qdd-agit-detail">{" · ".join(morceaux)}</div></div>')
    st.markdown(f'<div class="qdd-agits">{"".join(rangs)}</div>', unsafe_allow_html=True)
    if st.button(tr("Préparer les relances"), key="synthese_relances", type="primary",
                 icon=":material/campaign:"):
        aller("relances")
