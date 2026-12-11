"""Présentation assurance ; calcul des tuiles importé du module original."""
from __future__ import annotations
from html import escape
import pandas as pd
from langue import langue, t as tr
from noms_clair import segment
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


def accorder(libelle: str, n: int) -> str:
    """« donnée(s) critique(s) » → « données critiques » si n > 1, « donnée critique » sinon (leçon de la vitrine)."""
    import re
    return re.sub(r"\(s\)", "s" if n > 1 else "", libelle)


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
    # Un objectif agrégé atteint ne vaut pas feu vert : les risques individuels bloquants sont dits dans le verdict.
    reserves = reserves_verdict(par_cle["hors_tol"].nombre or 0, par_cle["ctrl_rouges"].nombre or 0, langue())
    classe = "ko" if not conforme else ("reserve" if reserves else "ok")
    etat = ("Objectif global non atteint" if not conforme else
            "Objectif global atteint, avec réserves" if reserves else "Objectif global atteint")
    # Verdict en carte sombre avec anneau et deux écarts encadrés : leçons de la page vitrine (F82, F83).
    if langue() == "en":
        phrase = (f"The score passes the target, but {escape(reserves.replace(' · ', ' and '))}. "
                  "An average that passes is not a green light." if reserves and conforme else
                  "The score is below the target: corrections come first." if not conforme else
                  "The score passes the target and no critical data item is out of tolerance.")
    else:
        phrase = (f"La note passe l'objectif, mais {escape(reserves.replace(' · ', ' et '))}. "
                  "Une moyenne qui passe ne vaut pas feu vert." if reserves and conforme else
                  "La note est sous l'objectif : les corrections passent en premier." if not conforme else
                  "La note passe l'objectif et aucune donnée critique n'est hors tolérance.")

    def pt(v: float) -> str:
        return (f"{v:+.2f}").replace("-", "−") if langue() == "en" else (f"{v:+.2f}").replace(".", ",").replace("-", "−")

    deltas = (f'<div class="qdd-delta {"pos" if marge >= 0 else "neg"}"><span>{tr("Écart à l\'objectif")} '
              f'<em>({pct(objectif)} %)</em></span><b>{pt(marge)} pt</b></div>')
    if n1 is not None:
        var = (note - n1) * 100
        deltas += (f'<div class="qdd-delta {"pos" if var >= 0 else "neg"}"><span>{tr("Depuis N-1")} <em>({pct(n1)} %)</em></span>'
                   f'<b>{pt(var)} pt</b></div>')
    tour = 2 * 3.141592653589793 * 54
    anneau = (f'<div class="qdd-anneau" role="img" aria-label="{tr("Note QDD agrégée")} {pct(note)} / 100">'
              f'<svg viewBox="0 0 140 140" aria-hidden="true"><circle cx="70" cy="70" r="54" fill="none" '
              f'stroke-width="10" class="fond"/><circle cx="70" cy="70" r="54" fill="none" stroke-width="10" class="arc" '
              f'stroke-dasharray="{max(0.0, min(1.0, note)) * tour:.1f} {tour:.1f}" transform="rotate(-90 70 70)"/></svg>'
              f'<div class="qdd-anneau-centre"><b class="qdd-anneau-v"><span class="qdd-compte" data-cible="{note * 100:.2f}" '
              f'data-dec="2" data-sep="{"." if langue() == "en" else ","}">{pct(note)}</span></b><small>/ 100</small></div></div>')
    gauche, droite = st.columns([3, 1], gap="medium")
    with droite:
        _actions(c, xlsx, aller)
    from visite_guidee import afficher_visite, lecture_note
    nombres = {k: par_cle[k].nombre or 0 for k in ("ctrl_notes", "hors_tol", "ctrl_rouges", "ouvertes", "haute")}
    lecture = escape(lecture_note(ind, nombres["ctrl_notes"], c.get("params"), langue()))
    gauche.markdown(
        f'''<div class="qdd-verdict {classe}">
  <div class="qdd-verdict-gauche">{anneau}</div>
  <div class="qdd-verdict-droite">
    <div class="qdd-verdict-etat">{tr(etat)}</div>
    <p class="qdd-verdict-phrase">{phrase}</p>
    <div class="qdd-deltas">{deltas}</div>
  </div>
  <div class="qdd-lecture-note">{lecture}</div>
</div>''',
        unsafe_allow_html=True)
    # Visite guidée, pour un visiteur non spécialiste (E36, retour du 09/12/2026).
    with gauche:
        afficher_visite(ind, nombres, c.get("params"), aller, langue())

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
        texte = tr(libelle) if langue() == "en" else accorder(libelle, n)
        with col, st.container(border=True, key=f"qdd_vig_{cle}"):
            st.markdown(f'<div class="qdd-vig" data-ton="{ton}"><b>{n}</b><span>{escape(texte)}</span></div>',
                        unsafe_allow_html=True)
            if st.button(tr(action), key=f"action_{page}_{action}", type="tertiary", icon=":material/arrow_forward:"):
                aller(page, **etat)

    # Trois priorités chiffrées par le moteur, version courte du plan de la page Relances (11/12/2026).
    with gauche:
        from plan_action import afficher_priorites
        section("Priorités de la campagne", "Gain recalculé par le moteur, action par action")
        afficher_priorites(c, aller)

    if df_lignes is not None:
        from operations_qdd.ui import afficher_diagnostic
        with gauche:
            afficher_diagnostic(c, prev, df_lignes, aller)

    # ---------- 3. Indicateurs : panneaux compacts (une ligne par indicateur) ----------
    titres = {
        "La note": "Performance de la qualité", "Les contrôles": "Contrôles & restitutions réglementaires",
        "Les anomalies": "Suivi des anomalies", CHARGEMENT: "Fiabilité de l’exploitation",
    }
    section("Indicateurs de la campagne", "Évolution depuis la campagne précédente, colorée selon son sens")
    blocs = [b for b, _ in BLOCS]
    for i in range(0, len(blocs), 2):
        for col, bloc in zip(st.columns(2, gap="medium"), blocs[i:i + 2]):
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
        section("Points critiques hors seuil",
                f"{len(ko)} point(s) · result (●) against threshold (|), scale {pct(bas_ko, 0)}–100 %" if langue() == "en"
                else f"{len(ko)} point(s) · résultat retenu (●) face au seuil (|), échelle {pct(bas_ko, 0)}–100 %")
        lignes_html = "".join(
            f'<div class="qdd-crit"><div class="qdd-crit-id"><b>{escape(r.controle)}</b> · {escape(segment(r.maille))}'
            f'<span>{escape(str(r.libelle))}</span></div>'
            f'<div class="qdd-crit-barre"><span class="qdd-crit-seuil" style="left:{x(r.seuil):.2f}%"></span>'
            f'<span class="qdd-crit-point" style="left:{x(r.resultat):.2f}%;background:{COULEURS[r.statut]}"></span></div>'
            f'<div class="qdd-crit-chiffres">{pct(r.resultat)} % <em>/ {pct(r.seuil)} %</em></div>'
            f'<div class="qdd-crit-ecart" style="color:{COULEURS[r.statut]}">{ecart_txt(r.ecart)} pt</div></div>'
            for r in ko.itertuples())
        st.markdown(f'<div class="qdd-crit-liste">{lignes_html}</div>',
                    unsafe_allow_html=True)

    # ---------- 5. Pareto des corrections, avec part cumulée ----------
    if df_lignes is not None and not df_lignes.empty:
        from lignes_anomalie import regroupements
        reg_l = regroupements(df_lignes)
        reg_l["Cumul"] = reg_l["Part"].cumsum()
        top = reg_l.head(5)
        n3 = reg_l["Part"].head(3).sum()
        section("Où concentrer les corrections ?",
                (f"Top 5 messages · {int(reg_l['Lignes en anomalie'].sum())} rows · 3 messages cover {n3:.1f} %"
                 if langue() == "en" else f"Top 5 messages · {int(reg_l['Lignes en anomalie'].sum())} lignes · "
                 f"3 messages couvrent {n3:.1f} %".replace(".", ",")))
        # Liste plutôt que tableau : sur téléphone, le tableau coupait les messages et cachait les parts
        # (retour d'un visiteur, 09/12/2026). Même contenu, le message passe à la ligne.
        virg = (lambda v: f"{v:.1f}") if langue() == "en" else (lambda v: f"{v:.1f}".replace(".", ","))
        lib_l, lib_c = ("rows", "cumulative") if langue() == "en" else ("lignes", "cumul")
        st.markdown('<div class="qdd-crit-liste">' + "".join(
            f'<div class="qdd-pareto"><div class="qdd-pareto-tete"><b>{escape(str(r["Contrôle"]))}</b>'
            f'<span>{virg(r["Part"])} %</span></div>'
            f'<div class="qdd-pareto-msg">{escape(str(r["Message"]))}</div>'
            f'<div class="qdd-crit-barre"><span class="qdd-pareto-part" style="width:{min(max(r["Part"], 0), 100):.2f}%"></span></div>'
            f'<div class="qdd-pareto-pied">{int(r["Lignes en anomalie"])} {lib_l} · {lib_c} {virg(r["Cumul"])} %</div></div>'
            for _, r in top.iterrows()) + '</div>', unsafe_allow_html=True)
        st.caption("Priorisation de Pareto : la part correspond aux lignes du message divisées par le total "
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
