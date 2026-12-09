"""Visite guidée de la Synthèse (E36, retour d'un visiteur du 09/12/2026) : un non-spécialiste voit « 97,49 % »
sans savoir ce que cela veut dire. Une phrase de lecture sous la note, et cinq étapes qui mènent chacune à la page
où vérifier. Tous les chiffres viennent des indicateurs du moteur et des tuiles de la Synthèse : rien n'est écrit en
dur, `tests/test_visite_guidee.py` le vérifie sur la campagne N."""
from __future__ import annotations


def _p(v: float, lang: str) -> str:
    return f"{v * 100:.2f} %".replace(".", "," if lang == "fr" else ".")


def _s(n: int) -> str:
    return "s" if n > 1 else ""


def _poids(params, lang: str) -> str:
    sensib = getattr(params, "ponderation_donnees", "sensibilite") == "sensibilite"
    if lang == "en":
        return "each weighted by its effect on the SCR" if sensib else "all with the same weight"
    return "chacune pesant selon son effet sur le SCR" if sensib else "toutes avec le même poids"


def lecture_note(ind: dict, nb_controles: int, params=None, lang: str = "fr") -> str:
    """Une phrase sous la note : ce qu'elle mesure et ce qu'est l'objectif."""
    n = ind["nb_donnees_critiques"]
    if lang == "en":
        return (f"How to read it: {_p(ind['note'], lang)} is the average quality of the {n} critical data items used "
                f"to compute the solvency capital requirement (SCR), {_poids(params, lang)}; 100 % would mean that "
                f"none of the {nb_controles} controls found an error. The target, {_p(ind['note_min'], lang)}, is "
                f"the minimum required.")
    return (f"Comment lire : {_p(ind['note'], lang)} est la qualité moyenne des {n} données critiques qui servent au "
            f"calcul du capital de solvabilité (SCR), {_poids(params, lang)} ; 100 % voudrait dire qu'aucun des "
            f"{nb_controles} contrôles n'a trouvé d'erreur. L'objectif, {_p(ind['note_min'], lang)}, est le minimum "
            f"exigé.")


def etapes(ind: dict, nombres: dict, params=None, lang: str = "fr") -> list[dict]:
    """Cinq étapes : titre, texte, page où vérifier, libellé du bouton, filtres à préparer.

    nombres : clé de tuile -> nombre (ctrl_notes, hors_tol, ctrl_rouges, ouvertes, haute)."""
    note, obj = ind["note"], ind["note_min"]
    marge = abs(note - obj) * 100
    atteint = note >= obj
    ht, nc = nombres["hors_tol"], ind["nb_donnees_critiques"]
    rouges, ouv, hautes = nombres["ctrl_rouges"], nombres["ouvertes"], nombres["haute"]
    if lang == "en":
        pt = f"{marge:.2f}".replace(",", ".")
        return [
            dict(titre=f"1. The score: {_p(note, lang)}",
                 texte=(f"The quality of the {nc} critical data items behind the SCR, measured by "
                        f"{nombres['ctrl_notes']} controls; 100 % means no error found. The target is "
                        f"{_p(obj, lang)}: the score is {pt} pt {'above' if atteint else 'below'} it. The target is "
                        f"set item by item: the more an item weighs on the SCR, the more accurate it must be."),
                 page="comprendre", bouton="See the calculation step by step", etat={}),
            dict(titre="2. An average can hide defects",
                 texte=(f"{ht} critical data item{_s(ht)} out of {nc} {'are' if ht > 1 else 'is'} below its own "
                        f"minimum, even though the overall target is {'met' if atteint else 'missed'}."
                        if ht else f"All {nc} critical data items reach their own minimum."),
                 page="donnees", bouton="See the data items", etat={}),
            dict(titre=f"3. Blocking controls: {rouges}",
                 texte=("A blocking control is one whose result is too far below its threshold: it must be "
                        "corrected. The Controls page lists them, with the faulty rows behind each one."
                        if rouges else "No control is blocking in this campaign."),
                 page="controles", bouton="See the blocking controls", etat={"filtre_controles": ["rouge"]}),
            dict(titre=f"4. Issues and owners: {ouv} open, {hautes} severe",
                 texte=("Each issue has an owner and a due date. The Follow-ups page groups them by owner and "
                        "prepares the message to send; the application sends nothing itself."),
                 page="relances", bouton="See the follow-ups", etat={}),
            dict(titre="5. Evidence and questions",
                 texte=("The campaign file gathers the evidence for an audit (results, rules, log, SHA-256 "
                        "fingerprints). For a question in plain words, the assistant answers with the engine's "
                        "figures and shows where to check them."),
                 page="assistant", bouton="Ask the assistant", etat={}),
        ]
    pt = f"{marge:.2f}".replace(".", ",")
    return [
        dict(titre=f"1. La note : {_p(note, lang)}",
             texte=(f"La qualité des {nc} données critiques qui servent au calcul du SCR, mesurée par "
                    f"{nombres['ctrl_notes']} contrôles ; 100 % veut dire aucune erreur trouvée. L'objectif est "
                    f"{_p(obj, lang)} : la note est {pt} point {'au-dessus' if atteint else 'en dessous'}. "
                    f"L'objectif est fixé donnée par donnée : plus une donnée pèse sur le SCR, plus elle doit être "
                    f"juste."),
             page="comprendre", bouton="Voir le calcul pas à pas", etat={}),
        dict(titre="2. Une moyenne peut cacher des défauts",
             texte=(f"{ht} donnée{_s(ht)} critique{_s(ht)} sur {nc} {'sont' if ht > 1 else 'est'} sous "
                    f"{'leur' if ht > 1 else 'son'} propre minimum, alors que l'objectif global est "
                    f"{'atteint' if atteint else 'manqué'}." if ht else
                    f"Les {nc} données critiques atteignent toutes leur propre minimum."),
             page="donnees", bouton="Voir les données", etat={}),
        dict(titre=f"3. Contrôles bloquants : {rouges}",
             texte=("Un contrôle bloquant a un résultat trop loin sous son seuil : il faut corriger. La page "
                    "Contrôles les liste, avec les lignes fautives derrière chacun." if rouges else
                    "Aucun contrôle n'est bloquant dans cette campagne."),
             page="controles", bouton="Voir les contrôles bloquants", etat={"filtre_controles": ["rouge"]}),
        dict(titre=f"4. Anomalies et responsables : {ouv} ouverte{_s(ouv)}, dont {hautes} grave{_s(hautes)}",
             texte=("Chaque anomalie a un responsable et une échéance. La page Relances les regroupe par "
                    "responsable et prépare le message à envoyer ; l'application n'envoie rien elle-même."),
             page="relances", bouton="Voir les relances", etat={}),
        dict(titre="5. Les preuves et les questions",
             texte=("Le dossier de campagne rassemble les preuves pour un audit (résultats, règles, journal, "
                    "empreintes SHA-256). Pour une question avec vos mots, l'assistant répond avec les chiffres du "
                    "moteur et indique où les vérifier."),
             page="assistant", bouton="Poser une question à l'assistant", etat={}),
    ]


def afficher_visite(ind: dict, nombres: dict, params, aller, lang: str = "fr") -> None:
    """Bouton « Visite guidée » et fenêtre en cinq étapes (Précédent, Suivant, Ouvrir la page)."""
    import streamlit as st
    pas = etapes(ind, nombres, params, lang)
    en = lang == "en"

    @st.dialog("Guided tour · 2 minutes" if en else "Visite guidée · 2 minutes", width="medium")
    def fenetre() -> None:
        i = st.session_state.get("visite_etape", 0)
        e = pas[i]
        st.progress((i + 1) / len(pas), text=f"{'Step' if en else 'Étape'} {i + 1} / {len(pas)}")
        st.markdown(f"#### {e['titre']}")
        st.write(e["texte"])
        g, m, d = st.columns(3)
        if g.button("Previous" if en else "Précédent", disabled=i == 0, width="stretch", key="visite_prec"):
            st.session_state["visite_etape"] = i - 1
            st.rerun(scope="fragment")
        if m.button(e["bouton"], width="stretch", key="visite_page", icon=":material/arrow_forward:"):
            st.session_state["visite_etape"] = 0
            aller(e["page"], **e["etat"])
        if i < len(pas) - 1:
            if d.button("Next" if en else "Suivant", type="primary", width="stretch", key="visite_suiv"):
                st.session_state["visite_etape"] = i + 1
                st.rerun(scope="fragment")
        elif d.button("Close" if en else "Terminer", type="primary", width="stretch", key="visite_fin"):
            st.session_state["visite_etape"] = 0
            st.rerun()

    if st.button("New here? Guided tour in 5 steps" if en else "Première visite ? Visite guidée en 5 étapes",
                 icon=":material/tour:", key="visite_ouvrir"):
        st.session_state["visite_etape"] = 0
        fenetre()
