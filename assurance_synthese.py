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
                      precedentes: list[Tuile] | None = None, base=None, methode=None, var=None) -> None:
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

    ind = c["ind"]
    note, objectif = ind["note"], ind["note_min"]
    n1 = prev["ind"]["note"] if prev is not None else None
    en = langue() == "en"

    def pct(v: float, d: int = 2) -> str:
        return f"{v * 100:.{d}f}".replace(".", "." if en else ",")

    def pt(v: float, signe: bool = True) -> str:
        txt = f"{abs(v):.2f}".replace(".", "." if en else ",")
        return (("+" if v >= 0 else "−") if signe else "") + txt + " pt"

    # Retour d'une bêta-testeuse puis du propriétaire (04/12/2026) : la page répond, dans l'ordre, aux trois
    # questions d'un manager — est-on bon ? qu'est-ce qui ne va pas ? que faire, qui, pour quand ? — puis range
    # tout le reste dans un seul « détail ». Chaque chiffre vient du moteur (voir tests/test_synthese_aida.py).
    plan, bilan = _plan(c)
    hors = bilan["hors_avant"] if bilan else []
    qrt_ko = _qrt_non_conformes(c)

    # ---------- 1. Est-on bon ? Une note, un objectif, une phrase, la tendance ----------
    conforme = note >= objectif
    reserve = bool(hors) or not qrt_ko.empty
    classe = "ko" if not conforme else ("reserve" if reserve else "ok")
    etat = ("Objectif global non atteint" if not conforme else
            "Objectif global atteint, avec réserves" if reserve else "Objectif global atteint")
    noms = [str(c["donnees"].set_index("donnee_id").loc[i, "libelle"]) for i in hors]
    nb_crit = int(c["donnees"]["critique"].astype(bool).sum())
    if en:
        phrase = (f"The score is {pt((note - objectif) * 100, False)} {'above' if conforme else 'below'} the target"
                  + (f", but {len(hors)} of the {nb_crit} critical data items are outside tolerance." if hors else "."))
    else:
        phrase = (f"La note est {pt((note - objectif) * 100, False)} {'au-dessus' if conforme else 'en dessous'} de l'objectif"
                  + (f", mais {len(hors)} des {nb_crit} données critiques sont hors tolérance." if hors else "."))
    tendance = ""
    if n1 is not None:
        d = (note - n1) * 100
        causes = _causes_variation(var) if var is not None else ""
        if en:
            tendance = (f"{'Down' if d < 0 else 'Up'} {pt(d, False)} since {prev['campagne']} ({pct(n1)} %)"
                        + (f": {causes}." if causes else "."))
        else:
            tendance = (f"{'En baisse' if d < 0 else 'En hausse'} de {pt(d, False)} depuis {prev['campagne']} "
                        f"({pct(n1)} %)" + (f" : {causes}." if causes else "."))
    st.markdown(
        f'''<div class="qdd-verdict {classe}">
  <div class="qdd-verdict-gauche">
    <div class="qdd-verdict-etat">{tr(etat)}</div>
    <div class="qdd-verdict-note"><span class="qdd-compte" data-cible="{note * 100:.2f}" data-dec="2"
      data-sep="{"." if en else ","}">{pct(note)}</span><span> %</span></div>
    <div class="qdd-verdict-libelle">{tr("Note QDD")} · {tr("objectif")} {pct(objectif)} %</div>
  </div>
  <div class="qdd-verdict-droite">
    <p class="qdd-verdict-phrase">{escape(phrase)}</p>
    <p class="qdd-verdict-tendance">{escape(tendance)}</p>
  </div>
</div>''', unsafe_allow_html=True)
    for libelle, page, etat_page in ACCES_RAPIDES:
        if st.button(tr(libelle), key=f"action_{page}_{libelle}", type="tertiary", icon=":material/help_outline:",
                     help=tr("Le calcul de la note, pas à pas, sur les vraies valeurs")):
            aller(page, **etat_page)

    # ---------- 2. Qu'est-ce qui ne va pas ? Les données hors tolérance, et pourquoi ----------
    if hors or not qrt_ko.empty:
        n_pb = len(hors) + (1 if not qrt_ko.empty else 0)
        section("Ce qui ne va pas", f"{n_pb} problem(s) to fix" if en else f"{n_pb} problème(s) à régler")
        _problemes(c, hors, qrt_ko, pct)
    # ---------- 3. Que faire, qui, pour quand ? Un seul plan, du plus utile au moins utile ----------
    if plan is not None and (len(plan) or not qrt_ko.empty):
        _plan_action(c, plan, bilan, qrt_ko, aller, section, pct, pt)

    # ---------- 4. Tout le reste : un seul endroit, en onglets ----------
    section("Le détail", "Tous les indicateurs, les écarts, les exports" if not en else
            "All indicators, gaps and exports")
    onglets = st.tabs([tr("Tous les indicateurs"), tr("Points hors seuil"), tr("Où concentrer les corrections"),
                       tr("Exports et preuves")])

    titres = {
        "La note": "Performance de la qualité", "Les contrôles": "Contrôles & restitutions réglementaires",
        "Les anomalies": "Suivi des anomalies", CHARGEMENT: "Fiabilité de l’exploitation",
    }
    blocs = [b for b, _ in BLOCS]
    with onglets[0]:
        st.caption(tr("Chaque indicateur de la campagne, avec son évolution depuis la campagne précédente."))
        for i in range(0, len(blocs), 2):
            for col, bloc in zip(st.columns(2, gap="medium"), blocs[i:i + 2]):
                with col, st.container(border=True, key=f"qdd_panneau_{i}_{bloc[:6]}"):
                    st.markdown(f'<div class="qdd-panneau-titre">{escape(tr(titres[bloc]))}</div>',
                                unsafe_allow_html=True)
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

    ctrl = c["controles"]
    ko = ctrl[ctrl["statut"].isin(["rouge", "orange"])].copy()
    with onglets[1]:
        if ko.empty:
            st.success(tr("Aucun point de contrôle hors seuil."))
        else:
            ko["ecart"] = (ko["resultat"] - ko["seuil"]) * 100
            ko = ko.sort_values(["statut", "ecart"],
                                key=lambda s: s.map({"rouge": 0, "orange": 1}) if s.name == "statut" else s)
            bas_ko = min(int(min(ko["resultat"].min(), ko["seuil"].min()) * 100) - 1, 90) / 100
            x = lambda v: max(0.0, min(100.0, (v - bas_ko) / (1 - bas_ko) * 100))
            st.caption((f"{len(ko)} point(s): result retained (●) against threshold (|), scale {pct(bas_ko, 0)}–100 %")
                       if en else (f"{len(ko)} point(s) : résultat retenu (●) face au seuil (|), échelle "
                                   f"{pct(bas_ko, 0)}–100 %"))
            lignes_html = "".join(
                f'<div class="qdd-crit"><div class="qdd-crit-id"><b>{escape(r.controle)}</b> · {escape(str(r.maille))}'
                f'<span>{escape(str(r.libelle))}</span></div>'
                f'<div class="qdd-crit-barre"><span class="qdd-crit-seuil" style="left:{x(r.seuil):.2f}%"></span>'
                f'<span class="qdd-crit-point" style="left:{x(r.resultat):.2f}%;background:{COULEURS[r.statut]}"></span></div>'
                f'<div class="qdd-crit-chiffres">{pct(r.resultat)} % <em>/ {pct(r.seuil)} %</em></div>'
                f'<div class="qdd-crit-ecart" style="color:{COULEURS[r.statut]}">{pt(r.ecart)}</div></div>'
                for r in ko.itertuples())
            st.markdown(f'<div class="qdd-crit-liste">{lignes_html}</div>', unsafe_allow_html=True)
            if st.button(tr("Voir les contrôles bloquants"), key="action_controles_Voir les contrôles bloquants",
                         type="tertiary", icon=":material/arrow_forward:"):
                aller("controles", filtre_controles=["rouge"])

    with onglets[2]:
        if df_lignes is not None and not df_lignes.empty:
            from lignes_anomalie import regroupements
            reg_l = regroupements(df_lignes)
            reg_l["Cumul"] = reg_l["Part"].cumsum()
            n3 = reg_l["Part"].head(3).sum()
            st.caption((f"Top 5 messages out of {int(reg_l['Lignes en anomalie'].sum())} rows; the first 3 cover "
                        f"{n3:.1f} %") if en else
                       (f"Top 5 des messages sur {int(reg_l['Lignes en anomalie'].sum())} lignes en anomalie ; "
                        f"les 3 premiers en couvrent {n3:.1f} %").replace(".", ","))
            st.dataframe(reg_l.head(5)[["Contrôle", "Message", "Lignes en anomalie", "Part", "Cumul"]], hide_index=True,
                         width="stretch",
                         column_config={"Contrôle": st.column_config.TextColumn(width="small"),
                                        "Message": st.column_config.TextColumn(width="large"),
                                        "Lignes en anomalie": st.column_config.NumberColumn("Lignes", width="small"),
                                        "Part": st.column_config.ProgressColumn(format="%.1f %%", min_value=0,
                                                                                 max_value=100, width="small"),
                                        "Cumul": st.column_config.NumberColumn("Part cumulée", format="%.1f %%",
                                                                               width="small")})
            st.caption("Priorisation de Pareto : la part correspond aux lignes du message divisées par le total "
                       "des lignes en anomalie de cohérence. Elle ne mesure pas la gravité métier.")
            from operations_qdd.ui import afficher_diagnostic
            afficher_diagnostic(c, prev, df_lignes, aller)

    with onglets[3]:
        _exports(c, xlsx)
        if base is not None and methode is not None:
            from operations_qdd.ui import afficher_dossier
            afficher_dossier(c, prev, df_lignes, volumes, execution, xlsx, base, methode)
    st.markdown('<div class="qdd-footer">Démonstration sur un assureur dommages BTP fictif. '
                'SCR simplifié, non réglementaire ; QRT simplifiés, hors taxonomie EIOPA. '
                'Méthode C. Motard (ISFA / Grant Thornton, 2024), corrigée.</div>',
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


def _exports(c: dict, xlsx: bytes) -> None:
    """Exports de la campagne : rangés dans le détail, ils ne prennent plus la meilleure place de la page."""
    import streamlit as st
    reg = c["registre"]
    ko = c["controles"][c["controles"]["statut"].isin(["rouge", "orange"])]
    a, b, d = st.columns(3)
    a.download_button(tr("Registre (CSV)"), icon=":material/download:",
                      data=_liste_anomalies(reg).to_csv(index=False, sep=";").encode("utf-8-sig"),
                      file_name=f"registre_anomalies_{c['campagne']}.csv", mime="text/csv", width="stretch")
    b.download_button(tr("Contrôles KO (CSV)"), icon=":material/download:",
                      data=_liste_controles(ko).to_csv(index=False, sep=";").encode("utf-8-sig"),
                      file_name=f"controles_en_anomalie_{c['campagne']}.csv", mime="text/csv", width="stretch")
    d.download_button(tr("Rapport complet (Excel)"), xlsx, icon=":material/download:", file_name="rapport_qdd.xlsx",
                      mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", width="stretch")


STATUT_TON = {"Conforme": "vert", "À corriger": "orange", "Bloquant": "rouge"}


def _pastille(statut: str) -> str:
    return (f'<span class="qdd-pastille" style="--status:{COULEURS[STATUT_TON.get(statut, "gris")]}">'
            f'{escape(tr(statut))}</span>')


def _plan(c: dict):
    """Plan prioritaire recalculé par le moteur (gain.plan_prioritaire), mis en cache par campagne et paramètres."""
    import streamlit as st
    params = c.get("params")
    if params is None:
        return None, None

    @st.cache_data(show_spinner=False, max_entries=12)
    def _calcul(campagne: str, _c: dict, _p, cle: str):
        from gain import plan_prioritaire
        return plan_prioritaire(_c, _p)

    return _calcul(c["campagne"], c, params, repr(params))


def _qrt_non_conformes(c: dict) -> pd.DataFrame:
    """Restitutions QRT non conformes (contrôles à seuil fixe, règle 1 : hors note, mais envoyées au régulateur)."""
    ct = c["controles"]
    return ct[ct["seuil_fixe"].fillna(0).gt(0) & (ct["statut"] != "vert")]


def _causes_variation(var: pd.DataFrame) -> str:
    """Les deux causes de variation qui pèsent le plus (étapes du moteur), en mots simples."""
    mots = {"QDD mesurée": ("des contrôles moins bons", "lower control results"),
            "Antériorité": ("des contrôles non refaits à temps", "controls not redone on time"),
            "Sensibilités": ("des sensibilités modifiées", "changed sensitivities"),
            "Suppression": ("des contrôles supprimés", "removed controls"),
            "Ajout": ("des contrôles ajoutés", "added controls"),
            "Sortie": ("des données sorties du périmètre", "data removed from scope"),
            "Entrée": ("des données entrées dans le périmètre", "data added to scope"),
            "Pondération": ("des poids modifiés", "changed weights"),
            "Coefficient": ("un coefficient de dégradation modifié", "changed degradation factor")}
    v = var.dropna(subset=["impact"])
    v = v[v["impact"].abs() >= 0.0005].reindex(v["impact"].abs().sort_values(ascending=False).index).head(2)
    en = langue() == "en"
    morceaux = []
    for r in v.itertuples():
        mot = next((m for k, m in mots.items() if str(r.etape).startswith(k)), (str(r.etape), str(r.etape)))
        val = f"{'−' if r.impact < 0 else '+'}{abs(r.impact) * 100:.2f}".replace(".", "." if en else ",")
        morceaux.append(f"{mot[1] if en else mot[0]} ({val} pt)")
    return (" and " if en else " et ").join(morceaux)


def _problemes(c: dict, hors: list, qrt_ko: pd.DataFrame, pct) -> None:
    """Une carte par donnée critique hors tolérance (avec les points en cause), une pour les QRT non conformes."""
    import streamlit as st
    from statuts import libelle as statut_lib
    d = c["donnees"].set_index("donnee_id")
    ct = c["controles"]
    en = langue() == "en"
    cartes = []
    for i in hors:
        pts = ct[(ct["donnee_id"] == i) & ct["inclus_note"].astype(bool) & (ct["statut"] != "vert")].sort_values("controle_id")
        lignes = []
        for p in pts.itertuples():
            n = int(p.anteriorite or 0)
            retard = ((f" · not redone for {n} period{'s' if n > 1 else ''}" if en else
                       f" · non refait depuis {n} période{'s' if n > 1 else ''}") if n else "")
            lignes.append(f'<li><b>{escape(p.controle_id.split("|")[0])}</b> {escape(str(p.libelle))} : '
                          f'{pct(p.resultat)} % {"for a threshold of" if en else "pour un seuil de"} {pct(p.seuil)} %'
                          f'{escape(retard)}</li>')
        cartes.append(f'<div class="qdd-pb"><div class="qdd-pb-tete"><span>{escape(str(d.loc[i, "libelle"]))}</span>'
                      f'{_pastille(statut_lib(d.loc[i, "statut"]))}</div>'
                      f'<div class="qdd-pb-quoi">{tr("Note de la donnée")} {pct(d.loc[i, "note"])} % · '
                      f'{tr("minimum")} {pct(d.loc[i, "note_min"])} %</div><ul>{"".join(lignes)}</ul></div>')
    if not qrt_ko.empty:
        nb = int(c["controles"]["seuil_fixe"].fillna(0).gt(0).sum())
        lignes = "".join(f'<li><b>{escape(p.controle_id.replace("|", " · "))}</b> {escape(str(p.libelle))} : '
                         f'{"match" if en else "concordance"} {pct(p.resultat)} % '
                         f'({"required" if en else "exigé"} {pct(p.seuil)} %)</li>' for p in qrt_ko.itertuples())
        cartes.append(f'<div class="qdd-pb"><div class="qdd-pb-tete"><span>'
                      f'{tr("États envoyés au régulateur (QRT)")}</span>{_pastille("Bloquant")}</div>'
                      f'<div class="qdd-pb-quoi">{len(qrt_ko)} {"of" if en else "sur"} {nb} '
                      f'{("do not" if len(qrt_ko) > 1 else "does not") if en else ("ne reprennent" if len(qrt_ko) > 1 else "ne reprend")}'
                      f'{" exactly match their source" if en else " pas exactement sa source"}'
                      f' · {"outside the score" if en else "hors note"}</div><ul>{lignes}</ul></div>')
    st.markdown(f'<div class="qdd-pbs">{"".join(cartes)}</div>', unsafe_allow_html=True)


def _plan_action(c: dict, plan: pd.DataFrame, bilan: dict, qrt_ko: pd.DataFrame, aller, section, pct, pt) -> None:
    """Un seul plan : action, responsable, échéance, effet ; puis le résultat si tout est fait."""
    import streamlit as st
    from relances import relances
    en = langue() == "en"
    arrete = pd.Timestamp(c["date"])
    lignes = [dict(r._asdict()) for r in plan.itertuples(index=False)]
    reg = c["registre"]
    for q in qrt_ko.itertuples():
        a = reg[(reg["objet"] == q.controle_id) & reg["statut"].isin(["Ouverte", "Récurrente"])].sort_values("echeance")
        lignes.append({"point": q.controle_id, "libelle": q.libelle, "responsable": q.responsable,
                       "action": "Rectifier l'état avant son envoi", "gain_etape": None, "donnees_conformes": [],
                       "echeance": pd.Timestamp(a["echeance"].iloc[0]) if len(a) else pd.NaT, "qrt": True})
    section("Le plan d'action", f"{len(lignes)} action(s), most useful first" if en else
            f"{len(lignes)} action(s), de la plus utile à la moins utile")
    rangs = []
    for n, r in enumerate(lignes, 1):
        ech = r["echeance"]
        if pd.isna(ech):
            ech_txt, ton = tr("sans échéance"), "gris"
        elif ech < arrete:
            ech_txt, ton = (f"overdue since {ech:%d/%m/%Y}" if en else f"dépassée depuis le {ech:%d/%m/%Y}"), "rouge"
        else:
            ech_txt, ton = (f"before {ech:%d/%m/%Y}" if en else f"avant le {ech:%d/%m/%Y}"), "orange"
        if r.get("qrt"):
            effet = tr("État conforme · hors note")
        else:
            effet = f'<b>{pt(r["gain_etape"])}</b>' + "".join(
                f' · {escape(x)} → {_pastille("Conforme")}' for x in r["donnees_conformes"])
        rangs.append(
            f'<div class="qdd-plan-ligne"><div class="qdd-plan-n">{n}</div>'
            f'<div class="qdd-plan-quoi"><b>{escape(tr(r["action"]))}</b>'
            f'<span>{escape(r["point"].replace("|", " · "))} · {escape(str(r["libelle"]))}</span></div>'
            f'<div class="qdd-plan-qui">{escape(str(r["responsable"]))}'
            f'<span style="color:{COULEURS[ton]}">{escape(ech_txt)}</span></div>'
            f'<div class="qdd-plan-effet">{effet}</div></div>')
    reste = len(bilan["hors_apres"])
    resultat = ((f"After these actions: score {pct(bilan['note_avant'])} % → <b>{pct(bilan['note_apres'])} %</b> · "
                 f"{reste} critical data item(s) outside tolerance") if en else
                (f"Une fois ces actions faites : note {pct(bilan['note_avant'])} % → <b>{pct(bilan['note_apres'])} %</b>"
                 f" · {reste} donnée critique hors tolérance"))
    if not qrt_ko.empty:
        resultat += " · " + (f"QRT {int(c['controles']['seuil_fixe'].fillna(0).gt(0).sum())}/"
                             f"{int(c['controles']['seuil_fixe'].fillna(0).gt(0).sum())} "
                             + ("compliant" if en else "conformes"))
    st.markdown(f'<div class="qdd-plan">{"".join(rangs)}<div class="qdd-plan-bilan">{resultat}</div></div>',
                unsafe_allow_html=True)
    # Ce qui n'est pas dans le plan reste à suivre : dit en une ligne, détaillé sur la page Relances.
    rel = relances(c)
    couverts = {p.replace("|", " · ") for p in [r["point"] for r in lignes]}
    cle = rel.apply(lambda r: r["objet"] if str(r["nature"]).startswith("Anomalie") else r["reference"], axis=1)
    autres = rel[~cle.isin(couverts)] if len(rel) else rel
    g, d = st.columns([3, 2], vertical_alignment="center")
    if len(autres):
        g.caption((f"Outside the plan: {len(autres)} other item(s) for {autres['responsable'].nunique()} owner(s), "
                   "with no effect on the problems above.") if en else
                  (f"Hors plan : {len(autres)} autre(s) point(s) à suivre chez {autres['responsable'].nunique()} "
                   "responsable(s), sans effet sur les problèmes ci-dessus."))
    if d.button(tr("Préparer les relances"), key="synthese_relances", type="primary", icon=":material/campaign:",
                width="stretch"):
        aller("relances")


