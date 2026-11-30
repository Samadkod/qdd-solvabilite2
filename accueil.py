"""Page d'accueil « En 1 minute » : l'application et son auteur présentés à un recruteur, sans jargon.

Forme reprise de la fiche de l'assistant (en-tête, blocs) et de la feuille de route (colonnes de cartes, détail au
clic) ; chiffres lus dans le moteur ; missions du poste reprises du guide (guide_terrain.MISSIONS) ; ligne SAS
affichée seulement si un résultat d'exécution SAS est versionné (verification_sas).
"""
from __future__ import annotations

from datetime import date
from html import escape

AUTEUR = "Samadou KODON"
LINKEDIN = "https://www.linkedin.com/in/skodon"
SITE = "https://samadkod.github.io/"
POSTE = {"fr": "Data analyst · Qualité des données et migration · Modélisation statistique et machine learning",
         "en": "Data analyst · Data quality and migration · Statistical modelling and machine learning"}
PARCOURS = {"fr": "4 ans d'expérience (France et international) · Master Big Data & Data Science (major de promotion) "
                  "· Master Analyse statistique et économique · Segmentation, scoring (régression logistique, GLM, "
                  "forêts aléatoires), économétrie",
            "en": "4 years' experience (France and abroad) · MSc Big Data & Data Science (top of class) · MSc "
                  "Statistical and Economic Analysis · Segmentation, scoring (logistic regression, GLM, random "
                  "forests), econometrics"}
OUTILS = ["SQL", "Python", "SAS", "R", "Power BI"]
BLOCS = {"Socle": "Le socle", "Qualité & gouvernance": "Qualité et gouvernance",
         "Optimisation & automatisation": "Optimisation", "Travaux actuariels": "Travaux actuariels"}
TEXTES = {
    "fr": {
        "surtitre": "Projet Solvabilité 2 · en 1 minute",
        "accroche": "Projet personnel : j'ai conçu et développé cette application de qualité des données "
                    "Solvabilité 2, sur un assureur entièrement fictif, pour montrer comment on rend fiables les "
                    "chiffres d'un assureur.",
        "probleme_t": "Le problème",
        "probleme": "Un assureur met de l'argent de côté pour payer les sinistres. Le montant se calcule à partir de ses "
                    "données : si elles sont fausses, le montant l'est aussi, et l'autorité de contrôle le vérifie.",
        "fait_t": "Ce que fait l'application",
        "fait": ["**Mesurer** : {regles} contrôles automatiques donnent une note de fiabilité, trimestre après "
                 "trimestre ({note} ce trimestre, pour un objectif de {objectif}).",
                 "**Trouver** : chaque erreur est retrouvée jusqu'à la ligne fautive, avec le service qui doit la "
                 "corriger et une date limite.",
                 "**Prouver** : chaque correction est faite sur une copie, recontrôlée, validée par une autre "
                 "personne, et archivée avec sa preuve."],
        "montre_t": "Ce que ce projet montre de mon travail",
        "montre": ["La méthode : contrôles, suivi des anomalies, traçabilité de la donnée.",
                   "La rigueur : aucun chiffre sans source, des limites écrites noir sur blanc."],
        "sas_ok": "Les outils : la même campagne calculée en SAS et en Python donne les mêmes valeurs "
                  "({ok} sur {n}).",
        "sas_sans": "Les outils : une chaîne de production en SAS et SQL, comparée valeur par valeur au "
                    "moteur Python (page Vérification SAS).",
        "parcours_t": "À voir en 60 secondes",
        "parcours": [("La situation du trimestre", "synthese", ":material/dashboard:"),
                     ("Une erreur et sa preuve", "resolution", ":material/build:"),
                     ("Poser une question", "assistant", ":material/smart_toy:")],
        "missions_t": "Ce que fait un analyste qualité des données Solvabilité 2, et où le voir",
        "missions_c": "{couvertes} missions sur {total} montrées dans l'application. Cliquez sur une carte.",
        "voir": "Voir",
        "entrer": "Entrer dans l'atelier",
        "pdf": "Fiche du projet (PDF, 1 page)",
        "linkedin": "Mon profil LinkedIn",
        "site": "Mon site",
        "faits": ["contrôles automatiques", "note de fiabilité ce trimestre", "missions du métier montrées"],
        "fictif": "Données 100 % fictives. Aucune donnée réelle d'entreprise.",
    },
    "en": {
        "surtitre": "Solvency II project · in 1 minute",
        "accroche": "Personal project: I designed and built this Solvency II data quality application, on an "
                    "entirely fictitious insurer, to show how an insurer's figures are made reliable.",
        "probleme_t": "The problem",
        "probleme": "An insurer sets money aside to pay claims. The amount is computed from its data: if the data is "
                    "wrong, so is the amount, and the supervisor checks it.",
        "fait_t": "What the application does",
        "fait": ["**Measure**: {regles} automated controls give a reliability score, quarter after quarter ({note} "
                 "this quarter, against a target of {objectif}).",
                 "**Find**: every error is traced to the faulty row, with the team that must fix it and a deadline.",
                 "**Prove**: every correction is made on a copy, re-checked, approved by another person, and archived "
                 "with its evidence."],
        "montre_t": "What this project shows about my work",
        "montre": ["Method: controls, issue tracking, data lineage.",
                   "Rigour: no figure without a source, limits written down."],
        "sas_ok": "The tools: the same campaign computed in SAS and in Python gives the same values "
                  "({ok} out of {n}).",
        "sas_sans": "The tools: a production chain in SAS and SQL, compared value by value with the "
                    "Python engine (SAS verification page).",
        "parcours_t": "See it in 60 seconds",
        "parcours": [("This quarter's situation", "synthese", ":material/dashboard:"),
                     ("An error and its evidence", "resolution", ":material/build:"),
                     ("Ask a question", "assistant", ":material/smart_toy:")],
        "missions_t": "What a Solvency II data quality analyst does, and where to see it",
        "missions_c": "{couvertes} of {total} missions shown in the application (details in French). Click a card.",
        "voir": "See",
        "entrer": "Enter the workshop",
        "pdf": "Project sheet (PDF, 1 page)",
        "linkedin": "My LinkedIn profile",
        "site": "My website",
        "faits": ["automated controls", "reliability score this quarter", "of the job's missions shown"],
        "fictif": "100% fictitious data. No real company data.",
    },
}


def _pct(v: float, lang: str) -> str:
    s = f"{v * 100:.2f} %"
    return s.replace(".", ",") if lang == "fr" else s.replace(" %", "%")


def chiffres(c: dict) -> dict:
    """Chiffres de la campagne affichée, lus dans le moteur."""
    regles = c["controles"]["controle_id"].str.split("|").str[0].nunique()
    return {"note": c["ind"]["note"], "objectif": c["ind"]["note_min"], "regles": int(regles)}


def ligne_sas(lang: str) -> str:
    """La ligne SAS : le résultat recalculé s'il existe un fichier d'exécution versionné, sinon le dispositif."""
    import verification_sas as v
    tx = TEXTES[lang]
    if v.FICHIER.exists():
        r = v.resume(v.charger(v.FICHIER))
        if r["a_jour"] and not r["desaccords"]:
            return tx["sas_ok"].format(ok=r["ok"], n=r["n"])
    return tx["sas_sans"]


def missions() -> list[dict]:
    from guide_terrain import MISSIONS
    return [{"bloc": b, "mission": m, "clair": cl, "pages": p, "couverture": cv} for b, m, cl, p, cv, _ in MISSIONS]


def markdown(c: dict, lang: str = "fr") -> str:
    """La fiche du projet, une page, pour le PDF."""
    tx, ch = TEXTES[lang], chiffres(c)
    fait = [f.format(regles=ch["regles"], note=_pct(ch["note"], lang), objectif=_pct(ch["objectif"], lang))
            for f in tx["fait"]]
    l = [f"# {AUTEUR}", "", f"**{POSTE[lang]}** · {LINKEDIN.replace('https://www.', '')} · {SITE.replace('https://', '')}", "", PARCOURS[lang], "",
         tx["accroche"], "",
         f"## {tx['probleme_t']}", "", tx["probleme"], "", f"## {tx['fait_t']}", ""]
    l += [f"- {x}" for x in fait] + ["", f"## {tx['montre_t']}", ""]
    l += [f"- {x}" for x in tx["montre"] + [ligne_sas(lang)]] + ["", f"## {tx['missions_t']}", ""]
    ms = missions()
    l += [f"- {m['mission']} ({m['couverture'].lower()})" for m in ms]
    l += ["", f"*{tx['fictif']} {date.today().strftime('%d/%m/%Y')}.*"]
    return "\n".join(l)


def afficher(c: dict, aller, pages: dict) -> None:
    import streamlit as st

    from export_pdf import pdf_depuis_markdown
    from langue import langue

    lang = "en" if langue() == "en" else "fr"
    tx, ch = TEXTES[lang], chiffres(c)
    st.markdown(f'''<div class="qdd-fiche-hero">
  <div class="qdd-acc-surtitre">{tx["surtitre"]}</div>
  <div class="qdd-acc-titre">{AUTEUR}</div>
  <div class="qdd-acc-texte"><b>{escape(POSTE[lang])}</b><br><span style="opacity:.8">{escape(PARCOURS[lang])}</span>
  <br><br>{escape(tx["accroche"])}</div>
  <div class="qdd-fiche-tags">{"".join(f"<span>{o}</span>" for o in OUTILS)}<span>{escape(tx["fictif"])}</span></div>
</div>''', unsafe_allow_html=True)
    g, d, e, _ = st.columns([1.2, 1.2, 1, 1.6])
    if g.button(tx["entrer"], icon=":material/arrow_forward:", type="primary", key="accueil_entrer", width="stretch"):
        aller("synthese")
    d.link_button(tx["linkedin"], LINKEDIN, icon=":material/person:", width="stretch")
    e.link_button(tx["site"], SITE, icon=":material/language:", width="stretch")
    ms = missions()
    couvertes = sum(m["couverture"] == "Couvert" for m in ms)
    sep = "." if lang == "en" else ","
    faits = [(f'<span class="qdd-compte" data-cible="{ch["regles"]}">{ch["regles"]}</span>', tx["faits"][0]),
             (f'<span class="qdd-compte" data-cible="{ch["note"] * 100:.2f}" data-dec="2" data-sep="{sep}">'
              f'{_pct(ch["note"], lang).replace(" %", "").replace("%", "")}</span> %', tx["faits"][1]),
             (f'<span class="qdd-compte" data-cible="{couvertes}">{couvertes}</span> / {len(ms)}', tx["faits"][2])]
    st.markdown('<div class="qdd-faits">' + "".join(f'<div class="qdd-fait"><b>{v}</b><span>{escape(l)}</span></div>'
                                                    for v, l in faits) + "</div>", unsafe_allow_html=True)

    gauche, droite = st.columns([2.1, 1], gap="large")
    with gauche:
        with st.container(border=True, key="accueil_probleme"):
            st.markdown(f"**{tx['probleme_t']}**")
            st.markdown(tx["probleme"])
        with st.container(border=True, key="accueil_fait"):
            st.markdown(f"**{tx['fait_t']}**")
            for f in tx["fait"]:
                st.markdown(f.format(regles=ch["regles"], note=_pct(ch["note"], lang),
                                     objectif=_pct(ch["objectif"], lang)))
    with droite:
        with st.container(border=True, key="accueil_parcours"):
            st.markdown(f"**{tx['parcours_t']}**")
            for i, (libelle, page, icone) in enumerate(tx["parcours"], 1):
                if st.button(f"{i} · {libelle}", icon=icone, key=f"accueil_parcours_{page}", width="stretch"):
                    aller(page)
        with st.container(border=True, key="accueil_montre"):
            st.markdown(f"**{tx['montre_t']}**")
            for x in tx["montre"] + [ligne_sas(lang)]:
                st.markdown(f'<div class="qdd-fiche-point ok">{escape(x)}</div>', unsafe_allow_html=True)

    st.markdown(f"#### {tx['missions_t']}")
    st.caption(tx["missions_c"].format(couvertes=couvertes, total=len(ms)))
    blocs = list(dict.fromkeys(m["bloc"] for m in ms))
    for col, bloc in zip(st.container(key="accueil_missions").columns(len(blocs)), blocs):
        with col:
            st.markdown(f"**{BLOCS.get(bloc, bloc)}**")
            for j, m in enumerate(x for x in ms if x["bloc"] == bloc):
                pastille = {"Couvert": "🟢", "Partiel": "🟠"}.get(m["couverture"], "⚪")
                with st.expander(f"{pastille} {m['mission']}"):
                    st.markdown(m["clair"])
                    st.caption(m["couverture"])
                    cible = next((p for p in m["pages"] if p in pages), None)
                    if cible and st.button(f"{tx['voir']} : {pages[cible][1]}", key=f"accueil_m_{bloc}_{j}",
                                           type="tertiary", icon=":material/arrow_forward:"):
                        aller(cible)
    st.download_button(tx["pdf"], pdf_depuis_markdown(markdown(c, lang), AUTEUR, "ATELIER QDD · PRÉSENTATION",
                                                      tx["fictif"]),
                       file_name="atelier_qdd_presentation.pdf", mime="application/pdf",
                       icon=":material/picture_as_pdf:", key="accueil_pdf")
