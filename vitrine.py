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
URL_PAGES = "https://samadkod.github.io/qdd-solvabilite2/"  # adresse publique de la vitrine (GitHub Pages)
# Aperçu des liens (LinkedIn, messageries) : image générée par scripts/apercu_vitrine.cjs dans docs/apercu.png.
TITRE_APERCU = "Piloter la qualité des données qui servent au calcul de la solvabilité"
DESCRIPTION_APERCU = ("Projet personnel : pilotage de la qualité des données Solvabilité II sur un assureur dommages "
                      "fictif. Contrôles SQL, note par donnée critique, registre des anomalies, dossier de comité, "
                      "version SAS et deux assistants IA. Données 100 % fictives.")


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


def nb_rapports() -> int:
    """Rapports fictifs que l'Assistant Catalogue sait retrouver (referentiels/rapports_fictifs.csv)."""
    from pathlib import Path
    return len(pd.read_csv(Path(__file__).parent / "referentiels" / "rapports_fictifs.csv", sep=";"))


def questions_gratuites() -> int:
    """Questions en direct sans compte : la constante de l'assistant, pas un chiffre recopié."""
    from assistant_qdd import QUESTIONS_SANS_COMPTE
    return QUESTIONS_SANS_COMPTE


def anneau(note: float) -> str:
    """Anneau de la note sur 100, couleur d'accent (celle du Pareto).

    Choix du propriétaire (09/12/2026) : échelle 0-100, « / 100 » au centre, sans repère d'objectif. L'anneau
    reste neutre (pas de vert « tout va bien ») : le verdict et les écarts à côté portent l'information."""
    r, ep = 54, 10
    tour = 2 * 3.141592653589793 * r
    f = max(0.0, min(1.0, note))
    return (f'<svg class="anneau" viewBox="0 0 140 140" role="img" aria-label="Note {_p(note)} sur 100">'
            f'<circle cx="70" cy="70" r="{r}" fill="none" stroke="rgba(255,255,255,.14)" stroke-width="{ep}"/>'
            f'<circle class="arc" cx="70" cy="70" r="{r}" fill="none" stroke-width="{ep}" '
            f'stroke-dasharray="{f * tour:.1f} {tour:.1f}" transform="rotate(-90 70 70)"/>'
            f'<text x="70" y="72" text-anchor="middle" class="v">{_p(note)}</text>'
            f'<text x="70" y="92" text-anchor="middle" class="u">/ 100</text></svg>')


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
        "nb_regles": nb_regles(), "nb_rapports": nb_rapports(), "questions": questions_gratuites(),
    }


def construire(d: dict) -> str:
    """La page HTML complète, autonome (aucune ressource externe)."""
    marge = (d["note"] - d["objectif"]) * 100
    var = (d["note"] - d["n1"]) * 100 if d["n1"] is not None else None
    deltas = (f'<div class="delta {"pos" if marge >= 0 else "neg"}"><span>Écart à l\'objectif ({_p(d["objectif"])} %)</span>'
              f'<b>{_pt(marge)} pt</b></div>')
    if var is not None:
        deltas += (f'<div class="delta {"pos" if var >= 0 else "neg"}"><span>Depuis N-1 ({_p(d["n1"])} %)</span>'
                   f'<b>{_pt(var)} pt</b></div>')
    ton = "ko" if not d["atteint"] else ("reserve" if d["reserves"] else "ok")
    phrase = (f"La note passe l'objectif, mais : {escape(d['reserves'].replace(' · ', ' et '))}. "
              "Une moyenne qui passe ne vaut pas feu vert." if d["reserves"] and d["atteint"] else
              "La note est sous l'objectif : les corrections sont prioritaires." if not d["atteint"] else
              "La note passe l'objectif et aucune donnée critique n'est hors tolérance.")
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
<meta name="claude:search" content="Page de présentation d'un outil de pilotage de la qualité des données Solvabilité II, sur un assureur fictif. On y lit le verdict de la campagne avec la note dans un anneau, les points de contrôle hors seuil, les corrections prioritaires, ce que fait l'application et ses deux assistants. Carte sombre, barres bleu-vert, sections numérotées ; une sorte de page d'accueil ou de vitrine produit.">
<meta name="description" content="Pilotage de la qualité des données Solvabilité II sur un assureur fictif : verdict de la campagne, points de vigilance, corrections prioritaires.">
<meta property="og:type" content="website"><meta property="og:locale" content="fr_FR">
<meta property="og:url" content="{URL_PAGES}"><meta property="og:title" content="{escape(TITRE_APERCU)}">
<meta property="og:description" content="{escape(DESCRIPTION_APERCU)}">
<meta property="og:image" content="{URL_PAGES}apercu.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="627">
<meta property="og:image:alt" content="Carte du verdict de la campagne : note de qualité {_p(d['note'])} sur 100, {escape(d['etat'][0].lower() + d['etat'][1:])}.">
<meta name="twitter:card" content="summary_large_image">
<style>
:root{{--fond:#f6f4ef;--carte:#fff;--encre:#14202e;--gris:#5a6878;--ligne:#d9dee5;--accent:#0e5a69;--marine:#0f2740;
--rouge:#b3261e;--orange:#9c6400;--vert:#22744a;--piste:#e6eaef;--cta-encre:#fff;--verdict:#0f2740;--verdict-bord:transparent}}
@media (prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--fond:#0e1a24;--carte:#15232f;--encre:#e3eaf0;--gris:#9fb0bf;--ligne:#26384a;
--accent:#5fc4d0;--marine:#16304a;--rouge:#f2827b;--orange:#f0b45a;--vert:#6fcf97;--piste:#22323f;--cta-encre:#0b151e;--verdict:#15283a;--verdict-bord:#26384a}}}}
:root[data-theme="dark"]{{--fond:#0e1a24;--carte:#15232f;--encre:#e3eaf0;--gris:#9fb0bf;--ligne:#26384a;
--accent:#5fc4d0;--marine:#16304a;--rouge:#f2827b;--orange:#f0b45a;--vert:#6fcf97;--piste:#22323f;--cta-encre:#0b151e;--verdict:#15283a;--verdict-bord:#26384a}}
*{{box-sizing:border-box}} body{{margin:0;background:var(--fond);color:var(--encre);font:16px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}}
.wrap{{max-width:1040px;margin:0 auto;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}}
header{{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:16px 0;border-bottom:1px solid var(--ligne)}}
.marque b{{font-size:17px}} .marque span{{display:block;font-size:12px;color:var(--gris);letter-spacing:.06em;text-transform:uppercase}}
.cta{{display:inline-flex;align-items:center;min-height:44px;padding:0 18px;border-radius:999px;background:var(--accent);
font-weight:600;text-decoration:none;white-space:nowrap;color:var(--cta-encre)}}
.badges{{display:flex;flex-wrap:wrap;gap:8px;margin:22px 0 14px}} .badge{{font-size:12px;font-weight:600;padding:5px 10px;border:1px solid var(--ligne);border-radius:999px;color:var(--gris)}}
h1{{font-size:clamp(28px,4.6vw,44px);line-height:1.08;margin:0 0 10px;letter-spacing:-.02em}}
.chapo{{color:var(--gris);max-width:640px;margin:0}}
.verdict{{margin:22px 0 0;background:var(--verdict);border:1px solid var(--verdict-bord);color:#e9eef3;border-radius:10px;padding:22px;display:grid;grid-template-columns:auto 1fr;gap:6px 28px;align-items:center}}
.etat{{display:inline-block;font-size:12px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:#f0b45a;margin-bottom:6px}}
.verdict.ok .etat{{color:#6fcf97}} .verdict.ko .etat{{color:#f2827b}}
.anneau{{width:150px;height:150px;display:block}} .anneau .v{{font:700 27px system-ui,sans-serif;fill:#fff;font-variant-numeric:tabular-nums}}
.anneau .u{{font:600 13px system-ui,sans-serif;fill:#9fb0bf}} .arc{{stroke:#5fc4d0}}
.verdict .phrase{{margin:0 0 12px;color:#c9d4de;max-width:560px}}
.deltas{{display:flex;flex-wrap:wrap;gap:10px}} .delta{{background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.12);border-radius:8px;padding:9px 13px;min-width:190px}}
.delta span{{display:block;font-size:12px;color:#9fb0bf}} .delta b{{font-size:20px;font-variant-numeric:tabular-nums}} .delta.pos b{{color:#6fcf97}} .delta.neg b{{color:#f2827b}}
.lecture{{grid-column:1/-1;font-size:14px;color:#b7c4d0;border-top:1px solid rgba(255,255,255,.14);padding-top:12px;margin-top:8px}}
@media(max-width:640px){{.verdict{{grid-template-columns:1fr;justify-items:start}} .gauche{{justify-self:center}} .delta{{min-width:0;flex:1}}}}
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
.cartes{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}} @media(max-width:820px){{.cartes{{grid-template-columns:1fr 1fr}}}} @media(max-width:560px){{.cartes{{grid-template-columns:1fr}}}}
.carte{{background:var(--carte);border:1px solid var(--ligne);border-top:3px solid var(--accent);border-radius:6px;padding:14px}}
.carte h3{{margin:0 0 6px;font-size:15px}} .carte p{{margin:0;font-size:14px;color:var(--gris)}}
.assist{{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:10px}} @media(max-width:700px){{.assist{{grid-template-columns:1fr}}}}
.ia{{background:var(--carte);border:1px solid var(--ligne);border-radius:8px;padding:16px}} .ia .tag{{font-size:11px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--accent)}}
.ia h3{{margin:2px 0 6px;font-size:18px}} .ia p{{margin:0 0 8px;font-size:14px;color:var(--gris)}} .ia ul{{margin:0;padding-left:18px;font-size:14px}} .ia li{{margin:3px 0}}
.ia .ex{{font-style:italic;color:var(--encre);border-left:3px solid var(--ligne);padding-left:10px;margin:10px 0 0}}
.limites{{border-left:4px solid var(--orange)}}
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
<div class="verdict {ton}"><div class="gauche">{anneau(d["note"])}</div>
<div><div class="etat">{escape(d["etat"])}</div><p class="phrase">{phrase}</p><div class="deltas">{deltas}</div></div>
<div class="lecture">{escape(d["lecture"])}</div></div>
<div class="vigs">{vig}</div>
<section><div class="tete"><div class="num">01 · Points critiques</div><h2>{len(crit)} point{_s(len(crit))} de contrôle hors seuil</h2>
<p>Résultat (●) face au seuil (|), échelle {_p(bas, 0)} – 100 %. Bloquant en rouge, à corriger en orange.</p></div>{lignes_crit}</section>
<section><div class="tete"><div class="num">02 · Où concentrer les corrections ?</div><h2>Les 5 messages les plus fréquents</h2>
<p>Sur {d["lignes"]} lignes en anomalie de cohérence.</p></div><div class="boite">{lignes_par}</div>
<p class="note-bas">La part compte des lignes : elle ne mesure ni la gravité métier ni l'effet sur la note. L'application calcule le gain de note de chaque correction avant de la faire.</p></section>
<section><div class="tete"><div class="num">03 · Le dispositif</div><h2>Ce que fait l'application</h2>
<p>De l'arrêté au comité : chaque étape laisse une trace vérifiable.</p></div>
<div class="cartes">
<div class="carte"><h3>Contrôler</h3><p>{d["nb_regles"]} contrôles SQL rejoués à chaque arrêté, sur trois campagnes. Chaque contrôle a son responsable, sa périodicité et son mode opératoire.</p></div>
<div class="carte"><h3>Noter</h3><p>Une note de qualité par donnée critique et une tolérance tirée de son effet sur le SCR. L'application calcule ce qu'une correction ferait gagner avant de la faire.</p></div>
<div class="carte"><h3>Suivre les anomalies</h3><p>Registre avec gravité, responsable et échéance. Une anomalie n'est close que si le contrôle a été refait et ne la détecte plus. Relances prêtes par responsable.</p></div>
<div class="carte"><h3>Corriger sans risque</h3><p>Correction sur une copie de la base, recontrôle réel des {d["nb_regles"]} règles, validation par une autre personne. La base de référence n'est jamais modifiée.</p></div>
<div class="carte"><h3>Prouver</h3><p>Dossier de comité en PDF, lignes en défaut conservées par campagne, empreintes SHA-256 : on peut montrer d'où vient chaque chiffre.</p></div>
<div class="carte"><h3>S'intégrer</h3><p>Version SAS des calculs, comparée valeur par valeur au moteur Python ; rapport Excel et export pour Qlik Sense.</p></div>
</div>
<div class="assist">
<div class="ia"><div class="tag">Assistant IA</div><h3>Assistant QDD</h3><p>Posez votre question en français : il répond avec les chiffres de la campagne affichée, sans rien inventer.</p>
<ul><li>Consulte le moteur, la notice ACPR, le glossaire et la base, en lecture seule.</li><li>Montre ce qu'il a consulté sous chaque réponse.</li>
<li>Mode diagnostic : remonte d'une anomalie jusqu'à la règle, au lignage et aux lignes fautives, en séparant ce qui est prouvé de ce qui est déduit.</li></ul>
<p class="ex">« Pourquoi les provisions sinistres RC décennale sont-elles hors tolérance ? »</p></div>
<div class="ia"><div class="tag">Assistant IA</div><h3>Assistant Catalogue</h3><p>Trouve le bon rapport ou la bonne table sans connaître leur nom.</p>
<ul><li>Cherche parmi {d["nb_rapports"]} rapports fictifs, le dictionnaire et la structure de la base.</li><li>Ouvre la fiche du rapport, paramètres déjà remplis : aperçu et téléchargement complet.</li>
<li>Passe la main à l'Assistant QDD quand la question porte sur la qualité, et inversement.</li></ul>
<p class="ex">« Où trouver les sinistres déclarés en septembre 2026 ? »</p></div>
</div>
<div class="boite limites" style="margin-top:14px"><h3>Ses limites, dites franchement</h3><ul>
<li>Assureur et données fictifs ; SCR simplifié, non réglementaire ; QRT simplifiés.</li>
<li>Assistants : {d["questions"]} questions en direct par visite sans compte, car chaque question a un coût réel ; réponses préparées sans limite.</li>
<li>Validation des corrections déclarative : les noms sont saisis, pas vérifiés (pas de connexion d'entreprise).</li>
<li>Ne vaut ni attestation de conformité ni description d'un assureur réel ; les décisions restent au comité.</li></ul></div>
<p class="note-bas">Restitutions QRT : {escape(d["qrt"])} non conforme ; {d["clos"]} anomalie{_s(d["clos"])} clôturée{_s(d["clos"])} au registre.</p></section>
<footer><span>Projet personnel, non commercial</span>
<a class="cta" href="{URL_APPLI}">Ouvrir l'application complète</a></footer>
</div></body></html>"""
