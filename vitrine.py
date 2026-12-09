"""Page vitrine du site public : une page HTML légère, qui s'affiche tout de suite, avec un bouton vers l'application.

Pourquoi (09/12/2026) : un visiteur venu de LinkedIn attend environ 30 s au réveil de l'application. La vitrine lui
montre l'essentiel en une seconde : verdict, points de vigilance, points critiques, où concentrer les corrections,
limites. Idées reprises d'une maquette soumise par le propriétaire (carte de verdict, sections numérotées, carte des
limites) ; ses affirmations non vérifiées n'ont pas été reprises. Ici, tout chiffre vient du moteur et des tuiles de
la Synthèse, aucune interprétation n'est inventée : `tests/test_vitrine.py` le vérifie."""
from __future__ import annotations

from html import escape

import pandas as pd

from noms_clair import segment

URL_APPLI = "https://appassurancepy-c8qx6jv2si6vydsyodtnwo.streamlit.app/?page=synthese"


def _p(v: float, d: int = 2) -> str:
    return f"{v * 100:.{d}f}".replace(".", ",")


def _pt(v: float) -> str:
    return (f"{v:+.2f}").replace(".", ",").replace("-", "−")


def _s(n: int) -> str:
    return "s" if n > 1 else ""


def nb_regles() -> int:
    """Nombre de règles de contrôle : les requêtes SQL du dépôt (sql/controles)."""
    from pathlib import Path
    return len(list((Path(__file__).parent / "sql" / "controles").glob("*.sql")))


def donnees(c: dict, prev: dict | None, df_lignes: pd.DataFrame) -> dict:
    """Tout ce que la page affiche, calculé depuis la vue de campagne de l'application (mêmes tuiles)."""
    from synthese import tuiles
    from visite_guidee import lecture_note
    from assurance_synthese import reserves_verdict
    from lignes_anomalie import regroupements
    t = {x.cle: x for x in tuiles(c, prev, df_lignes)}
    ind = c["ind"]
    n = lambda k: t[k].nombre or 0
    reserves = reserves_verdict(n("hors_tol"), n("ctrl_rouges"))
    atteint = ind["note"] >= ind["note_min"]
    ctrl = c["controles"]
    ko = ctrl[ctrl["statut"].isin(["rouge", "orange"])].copy()
    ko["ecart"] = (ko["resultat"] - ko["seuil"]) * 100
    ko = ko.sort_values(["statut", "ecart"], key=lambda s: s.map({"rouge": 0, "orange": 1}) if s.name == "statut" else s)
    reg = regroupements(df_lignes)
    reg["Cumul"] = reg["Part"].cumsum()
    return {
        "campagne": c["campagne"], "date": c["date"], "note": ind["note"], "objectif": ind["note_min"],
        "n1": prev["ind"]["note"] if prev is not None else None, "atteint": atteint, "reserves": reserves,
        "etat": ("Objectif global non atteint" if not atteint else
                 "Objectif global atteint, avec réserves" if reserves else "Objectif global atteint"),
        "lecture": lecture_note(ind, n("ctrl_notes"), c.get("params")),
        "vigilance": [(n("hors_tol"), f"donnée{_s(n('hors_tol'))} critique{_s(n('hors_tol'))} hors tolérance", "rouge"),
                      (n("ctrl_rouges"), f"contrôle{_s(n('ctrl_rouges'))} bloquant{_s(n('ctrl_rouges'))}", "rouge"),
                      (n("haute"), f"anomalie{_s(n('haute'))} grave{_s(n('haute'))} sur {n('ouvertes')} ouverte{_s(n('ouvertes'))}", "orange"),
                      (n("ctrl_retard"), f"contrôle{_s(n('ctrl_retard'))} en retard", "orange")],
        "qrt": t["qrt_ko"].valeur, "clos": n("cloturees"),
        "critiques": [dict(code=r.controle, maille=segment(r.maille), libelle=str(r.libelle), resultat=r.resultat,
                           seuil=r.seuil, ecart=r.ecart, statut=r.statut) for r in ko.itertuples()],
        "pareto": reg.head(5).to_dict("records"), "lignes": int(reg["Lignes en anomalie"].sum()),
        "nb_regles": nb_regles(),
    }


def construire(d: dict) -> str:
    """La page HTML complète, autonome (aucune ressource externe)."""
    marge = (d["note"] - d["objectif"]) * 100
    n1 = (f' · N-1 <b>{_p(d["n1"])} %</b> ({_pt((d["note"] - d["n1"]) * 100)} pt)' if d["n1"] is not None else "")
    ton = "ko" if not d["atteint"] else ("reserve" if d["reserves"] else "ok")
    phrase = (f"La note dépasse l'objectif de {_pt(marge)} pt, mais : {escape(d['reserves'].replace(' · ', ' et '))}. "
              "Une moyenne qui passe ne vaut pas feu vert." if d["reserves"] and d["atteint"] else
              f"Écart à l'objectif : {_pt(marge)} pt.")
    vig = "".join(f'<div class="vig {c}"><b>{v}</b><span>{escape(l)}</span></div>' for v, l, c in d["vigilance"])
    crit = d["critiques"]
    bas = min(min(min(x["resultat"], x["seuil"]) for x in crit) - 0.01, 0.90) if crit else 0.9
    x = lambda v: max(0.0, min(100.0, (v - bas) / (1 - bas) * 100))
    lignes_crit = "".join(
        f'<article class="crit"><div class="crit-haut"><span><b class="code">{escape(r["code"])}</b> · '
        f'{escape(r["maille"])}<em>{escape(r["libelle"])}</em></span><strong class="{r["statut"]}">{_pt(r["ecart"])} pt</strong></div>'
        f'<div class="barre"><i class="seuil" style="left:{x(r["seuil"]):.2f}%"></i>'
        f'<i class="point {r["statut"]}" style="left:{x(r["resultat"]):.2f}%"></i></div>'
        f'<div class="legende"><span>Résultat {_p(r["resultat"])} %</span><span>Seuil {_p(r["seuil"])} %</span></div></article>'
        for r in crit)
    maxi = max((r["Part"] for r in d["pareto"]), default=1) or 1
    lignes_par = "".join(
        f'<div class="par"><span class="code">{escape(str(r["Contrôle"]))}</span><div><div class="msg">'
        f'{escape(str(r["Message"]))}</div><div class="pbar"><i style="width:{100 * r["Part"] / maxi:.1f}%"></i></div></div>'
        f'<div class="pval">{_p(r["Part"] / 100, 1)} %<span>{int(r["Lignes en anomalie"])} lignes · cumul '
        f'{_p(r["Cumul"] / 100, 1)} %</span></div></div>' for r in d["pareto"])
    return f"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Atelier QDD</title>
<meta name="description" content="Pilotage de la qualité des données Solvabilité II sur un assureur fictif : verdict de la campagne, points de vigilance, corrections prioritaires.">
<style>
:root{{--fond:#f6f4ef;--carte:#fff;--encre:#14202e;--gris:#5a6878;--ligne:#d9dee5;--accent:#0e5a69;--marine:#0f2740;
--rouge:#b3261e;--orange:#9c6400;--vert:#22744a;--piste:#e6eaef}}
@media (prefers-color-scheme:dark){{:root{{--fond:#0e1a24;--carte:#15232f;--encre:#e3eaf0;--gris:#9fb0bf;--ligne:#26384a;
--accent:#5fc4d0;--marine:#16304a;--rouge:#f2827b;--orange:#f0b45a;--vert:#6fcf97;--piste:#22323f}}}}
*{{box-sizing:border-box}} body{{margin:0;background:var(--fond);color:var(--encre);font:16px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}}
.wrap{{max-width:1040px;margin:0 auto;padding:0 16px}}
header{{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:16px 0;border-bottom:1px solid var(--ligne)}}
.marque b{{font-size:17px}} .marque span{{display:block;font-size:12px;color:var(--gris);letter-spacing:.06em;text-transform:uppercase}}
.cta{{display:inline-flex;align-items:center;min-height:44px;padding:0 18px;border-radius:999px;background:var(--accent);color:#fff;
font-weight:600;text-decoration:none;white-space:nowrap}} @media (prefers-color-scheme:dark){{.cta{{color:#0b151e}}}}
.badges{{display:flex;flex-wrap:wrap;gap:8px;margin:22px 0 14px}} .badge{{font-size:12px;font-weight:600;padding:5px 10px;border:1px solid var(--ligne);border-radius:999px;color:var(--gris)}}
h1{{font-size:clamp(28px,4.6vw,44px);line-height:1.08;margin:0 0 10px;letter-spacing:-.02em}}
.chapo{{color:var(--gris);max-width:640px;margin:0}}
.verdict{{margin:22px 0 0;background:var(--carte);border:1px solid var(--ligne);border-left:6px solid var(--orange);border-radius:6px;padding:20px;display:grid;grid-template-columns:auto 1fr;gap:8px 28px;align-items:center}}
.verdict.ok{{border-left-color:var(--vert)}} .verdict.ko{{border-left-color:var(--rouge)}}
.etat{{grid-column:1/-1;font-size:12px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:var(--orange)}}
.verdict.ok .etat{{color:var(--vert)}} .verdict.ko .etat{{color:var(--rouge)}}
.note{{font-size:clamp(44px,8vw,64px);font-weight:700;line-height:1;letter-spacing:-.03em;font-variant-numeric:tabular-nums}} .note small{{font-size:.4em;color:var(--gris)}}
.verdict p{{margin:0;color:var(--gris)}} .verdict p b{{color:var(--encre)}}
.lecture{{grid-column:1/-1;font-size:14px;color:var(--gris);border-top:1px solid var(--ligne);padding-top:10px}}
@media(max-width:640px){{.verdict{{grid-template-columns:1fr}}}}
.vigs{{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:14px 0 0}} @media(max-width:760px){{.vigs{{grid-template-columns:1fr 1fr}}}}
.vig{{background:var(--carte);border:1px solid var(--ligne);border-radius:6px;padding:14px}} .vig b{{display:block;font-size:28px;line-height:1}}
.vig span{{display:block;font-size:13px;color:var(--gris);margin-top:6px}} .vig.rouge b{{color:var(--rouge)}} .vig.orange b{{color:var(--orange)}}
section{{padding:30px 0 4px}} .tete{{border-bottom:2px solid var(--encre);padding-bottom:10px;margin-bottom:14px}}
.num{{font-size:12px;font-weight:700;letter-spacing:.1em;color:var(--accent);text-transform:uppercase}} h2{{margin:2px 0 0;font-size:24px}}
.tete p{{margin:4px 0 0;color:var(--gris);font-size:14px}}
.crit,.boite{{background:var(--carte);border:1px solid var(--ligne);border-radius:6px;padding:14px;margin-bottom:10px}}
.crit-haut{{display:flex;justify-content:space-between;gap:12px}} .crit-haut em{{display:block;font-style:normal;font-size:13px;color:var(--gris)}}
.code{{font-family:ui-monospace,Menlo,monospace;font-weight:700}} .crit-haut strong{{white-space:nowrap}} strong.rouge{{color:var(--rouge)}} strong.orange{{color:var(--orange)}}
.barre{{position:relative;height:6px;background:var(--piste);border-radius:3px;margin:14px 0 6px}}
.seuil{{position:absolute;top:-5px;width:2px;height:16px;background:var(--encre)}}
.point{{position:absolute;top:-4px;width:14px;height:14px;border-radius:50%;transform:translateX(-7px);border:2px solid var(--carte)}}
.point.rouge{{background:var(--rouge)}} .point.orange{{background:var(--orange)}}
.legende{{display:flex;justify-content:space-between;font-size:12px;color:var(--gris);font-variant-numeric:tabular-nums}}
.par{{display:grid;grid-template-columns:44px 1fr 170px;gap:12px;align-items:center;padding:10px 0;border-bottom:1px solid var(--ligne)}} .par:last-child{{border-bottom:0}}
.msg{{font-size:14px;margin-bottom:6px}} .pbar{{height:8px;background:var(--piste);border-radius:4px}} .pbar i{{display:block;height:100%;background:var(--accent);border-radius:4px}}
.pval{{text-align:right;font-weight:600;font-variant-numeric:tabular-nums}} .pval span{{display:block;font-weight:400;font-size:12px;color:var(--gris)}}
@media(max-width:560px){{.par{{grid-template-columns:40px 1fr}} .pval{{grid-column:2;text-align:left}}}}
.note-bas{{font-size:13px;color:var(--gris);margin:8px 0 0}}
.limites{{display:grid;grid-template-columns:1fr 1fr;gap:10px}} @media(max-width:700px){{.limites{{grid-template-columns:1fr}}}}
.boite h3{{margin:0 0 6px;font-size:15px}} .boite p,.boite li{{margin:0;font-size:14px;color:var(--gris)}} .boite ul{{margin:0;padding-left:18px}}
footer{{margin:30px 0 0;padding:20px 0 34px;border-top:1px solid var(--ligne);display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;font-size:13px;color:var(--gris)}}
</style></head><body><div class="wrap">
<header><div class="marque"><b>Atelier QDD</b><span>Solvabilité II · qualité des données</span></div>
<a class="cta" href="{URL_APPLI}">Ouvrir l'application</a></header>
<div class="badges"><span class="badge">Campagne {escape(str(d["campagne"]))} · arrêté du {pd.Timestamp(d["date"]):%d/%m/%Y}</span>
<span class="badge">Assurance dommages · BTP</span><span class="badge">Démonstration · données 100 % fictives</span></div>
<h1>Piloter la qualité des données qui servent au calcul de la solvabilité</h1>
<p class="chapo">Contrôles, note de qualité, anomalies suivies jusqu'à leur clôture, preuves pour l'audit. Voici l'essentiel de la
dernière campagne ; l'application complète permet de vérifier chaque chiffre.</p>
<div class="verdict {ton}"><div class="etat">{escape(d["etat"])}</div>
<div class="note">{_p(d["note"])}<small> %</small></div>
<p>Objectif <b>{_p(d["objectif"])} %</b>{n1}<br>{phrase}</p>
<div class="lecture">{escape(d["lecture"])}</div></div>
<div class="vigs">{vig}</div>
<section><div class="tete"><div class="num">01 · Points critiques</div><h2>{len(crit)} point{_s(len(crit))} de contrôle hors seuil</h2>
<p>Résultat (●) face au seuil (|), échelle {_p(bas, 0)} – 100 %. Bloquant en rouge, à corriger en orange.</p></div>{lignes_crit}</section>
<section><div class="tete"><div class="num">02 · Où concentrer les corrections ?</div><h2>Les 5 messages les plus fréquents</h2>
<p>Sur {d["lignes"]} lignes en anomalie de cohérence.</p></div><div class="boite">{lignes_par}</div>
<p class="note-bas">La part compte des lignes : elle ne mesure ni la gravité métier ni l'effet sur la note. L'application calcule le gain de note de chaque correction avant de la faire.</p></section>
<section><div class="tete"><div class="num">03 · Le dispositif</div><h2>Ce que fait l'application, et ses limites</h2></div>
<div class="limites"><div class="boite"><h3>Ce qu'elle fait</h3><ul><li>{d["nb_regles"]} contrôles SQL rejoués à chaque campagne, note de qualité et seuils par donnée.</li>
<li>Registre des anomalies : responsable, échéance, clôture seulement après un contrôle refait.</li><li>Restitutions QRT : {escape(d["qrt"])} non conforme ; {d["clos"]} anomalie{_s(d["clos"])} clôturée{_s(d["clos"])} au registre.</li>
<li>Dossier de preuves avec empreintes SHA-256, assistant qui répond avec les chiffres du moteur.</li></ul></div>
<div class="boite"><h3>Ses limites</h3><ul><li>Assureur et données fictifs ; SCR simplifié, non réglementaire ; QRT simplifiés.</li>
<li>Validation des corrections déclarative (noms saisis, non vérifiés).</li><li>Ne vaut ni attestation de conformité ni description d'un assureur réel.</li></ul></div></div></section>
<footer><span>Projet personnel, non commercial · méthode C. Motard (ISFA / Grant Thornton, 2024)</span>
<a class="cta" href="{URL_APPLI}">Ouvrir l'application complète</a></footer>
</div></body></html>"""
