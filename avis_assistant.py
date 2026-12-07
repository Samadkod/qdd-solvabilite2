"""Avis des visiteurs sur les réponses de l'assistant : pouce, raisons et commentaire facultatifs, statistiques.

Stockage : base PostgreSQL Neon (Francfort), adresse dans les secrets Streamlit (DATABASE_URL), jamais dans le dépôt.
Le rôle de l'application n'a que les droits d'ajout et de lecture (ni modification, ni suppression). Les avis sont
anonymes : ni nom, ni adresse e-mail, ni texte de la question. Sans DATABASE_URL (poste de développement, tests),
rien n'est enregistré et l'interface reste utilisable. Un avis par réponse : le premier pouce compte.
"""
from __future__ import annotations

import os

import pandas as pd

RAISONS_POSITIVES = ["Clair", "Utile", "J'ai gagné du temps", "Chiffres justes", "Autre"]
RAISONS_NEGATIVES = ["Faux", "Incomplet", "Trop long", "Pas compris", "Autre"]
COMMENTAIRE_MAX = 300
# Thème d'une question, déduit des consultations faites par l'assistant (le texte de la question n'est jamais gardé).
THEMES = {
    "Réglementation": ["notice_acpr", "constats_acpr"],
    "Comprendre le métier": ["glossaire", "dictionnaire"],
    "État de la campagne": ["indicateurs_campagne", "variation_note", "notes_par_axe", "donnees_critiques"],
    "Contrôles": ["points_de_controle", "regle_controle", "controle_niveau2"],
    "Anomalies et corrections": ["anomalies", "lignes_en_anomalie", "requete_sql"],
    "Lignage": ["lignage", "chercher_rapport", "structure_base"],
    "Orientation": ["orienter_vers_assistant"],  # question transmise à l'autre assistant (E46)
}
THEME_GENERAL = "Général (sans consultation)"


def theme_reponse(consultations: list[dict]) -> str:
    """Le thème le plus consulté pour produire la réponse ; à égalité, l'ordre de THEMES ; aucun : général."""
    outils = [c.get("outil") for c in consultations or []]
    comptes = {t: sum(o in liste for o in outils) for t, liste in THEMES.items()}
    meilleur = max(comptes, key=lambda t: (comptes[t], -list(THEMES).index(t)))
    return meilleur if comptes[meilleur] else THEME_GENERAL


def url_base() -> str | None:
    """DATABASE_URL des secrets Streamlit, à la racine ou rangée par erreur dans une section (par exemple sous
    [auth]), sinon de l'environnement."""
    import streamlit as st
    url = None
    try:
        url = st.secrets.get("DATABASE_URL")
        if not url:
            for cle in list(st.secrets.keys()):
                section = st.secrets.get(cle)
                if hasattr(section, "get") and section.get("DATABASE_URL"):
                    url = section.get("DATABASE_URL")
                    break
    except Exception:  # noqa: BLE001 — pas de fichier de secrets
        url = None
    return url or os.environ.get("DATABASE_URL") or None


def diagnostic() -> dict:
    """Pour l'espace développement : l'adresse est-elle lue, quel serveur, la connexion aboutit-elle ? Sans jamais
    renvoyer le mot de passe."""
    from urllib.parse import urlparse
    url = url_base()
    if not url:
        return {"lue": False}
    u = urlparse(url)
    res = {"lue": True, "serveur": u.hostname, "base": (u.path or "").lstrip("/"), "role": u.username}
    try:
        lignes, _ = _executer("SELECT count(*) FROM avis_assistant", lire_lignes=True)
        res.update(ok=True, avis=int(lignes[0][0]))
    except Exception as e:  # noqa: BLE001
        msg = str(e)
        if u.password:
            msg = msg.replace(u.password, "***")
        res.update(ok=False, erreur=f"{type(e).__name__} : {msg[:300]}")
    return res


def _connexion():
    """pg8000 : pilote PostgreSQL écrit en Python, sans partie compilée (psycopg[binary] empêchait le démarrage de
    l'application en ligne, faute de version compilée pour le Python du serveur)."""
    import ssl
    from urllib.parse import unquote, urlparse

    import pg8000.dbapi
    u = urlparse(url_base())
    return pg8000.dbapi.connect(user=unquote(u.username or ""), password=unquote(u.password or ""),
                                host=u.hostname, port=u.port or 5432, database=(u.path or "/neondb").lstrip("/"),
                                ssl_context=ssl.create_default_context(), timeout=5)


def _executer(sql: str, params: tuple = (), lire_lignes: bool = False):
    con = _connexion()
    try:
        cur = con.cursor()
        cur.execute(sql, params)
        resultat = (cur.fetchall(), [c[0] for c in cur.description]) if lire_lignes else (
            cur.fetchone() if cur.description else None)
        con.commit()
        return resultat
    finally:
        con.close()


def enregistrer_pouce(pouce: int, mode: str, campagne: str, connecte: bool, duree: float | None,
                      cout: float | None, version: str, theme: str | None = None) -> int | None:
    """Ajoute le pouce, renvoie l'identifiant de l'avis (None sans base ou en cas d'échec, sans gêner le visiteur)."""
    if not url_base():
        return None
    try:
        ligne = _executer(
            "INSERT INTO avis_assistant (pouce, mode, campagne, connecte, duree_s, cout_usd, version, theme) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING id",
            (int(pouce), mode, campagne, bool(connecte), duree, cout, version, theme))
        return int(ligne[0])
    except Exception:  # noqa: BLE001 — un avis perdu ne doit jamais casser la page
        return None


def enregistrer_details(avis_id: int | None, raisons: list[str], commentaire: str) -> bool:
    if not url_base() or avis_id is None or avis_id < 0:  # -1 : pouce non enregistré (pas de base, échec)
        return False
    texte = (commentaire or "").strip()[:COMMENTAIRE_MAX] or None
    try:
        _executer("INSERT INTO avis_details (avis_id, raisons, commentaire) VALUES (%s, %s, %s)",
                  (int(avis_id), list(raisons or []), texte))
        return True
    except Exception:  # noqa: BLE001
        return False


def lire() -> pd.DataFrame:
    """Un avis par ligne, avec ses détails éventuels (lecture seule)."""
    lignes, colonnes = _executer(
        "SELECT a.id, a.cree_le, a.pouce, a.theme, a.mode, a.campagne, a.connecte, a.duree_s, a.cout_usd, a.version, "
        "d.raisons, d.commentaire FROM avis_assistant a LEFT JOIN avis_details d ON d.avis_id = a.id "
        "ORDER BY a.cree_le DESC", lire_lignes=True)
    return pd.DataFrame([list(x) for x in lignes], columns=colonnes)


def statistiques(df: pd.DataFrame) -> dict:
    """Taux de satisfaction, raisons les plus citées, évolution par semaine."""
    if df.empty:
        return {"avis": 0, "satisfaction": None, "avec_details": 0, "raisons": pd.DataFrame(),
                "semaines": pd.DataFrame(), "themes": pd.DataFrame()}
    d = df.copy()
    d["cree_le"] = pd.to_datetime(d["cree_le"], utc=True)
    raisons = [(r, int(p)) for rs, p in zip(d["raisons"], d["pouce"]) if isinstance(rs, (list, tuple)) for r in rs]
    tab = (pd.DataFrame(raisons, columns=["Raison", "pouce"]).assign(
        Avis=lambda x: x["pouce"].map({1: "Pouce levé", -1: "Pouce baissé"}))
        .groupby(["Avis", "Raison"]).size().rename("Nombre").reset_index()
        .sort_values(["Avis", "Nombre"], ascending=[False, False]) if raisons else pd.DataFrame())
    semaines = (d.assign(Semaine=d["cree_le"].dt.tz_convert(None).dt.to_period("W").dt.start_time.dt.date)
                .groupby("Semaine").agg(Avis=("pouce", "size"), Leves=("pouce", lambda s: int((s == 1).sum())))
                .assign(Satisfaction=lambda x: x["Leves"] / x["Avis"]).reset_index())
    themes = pd.DataFrame()
    if "theme" in d:
        themes = (d.assign(Thème=d["theme"].fillna("Non renseigné"))
                  .groupby("Thème").agg(Avis=("pouce", "size"), Leves=("pouce", lambda s: int((s == 1).sum())))
                  .assign(Satisfaction=lambda x: x["Leves"] / x["Avis"]).sort_values("Avis", ascending=False)
                  .reset_index())
    return {"avis": len(d), "satisfaction": float((d["pouce"] == 1).mean()), "themes": themes,
            "avec_details": int(d["raisons"].apply(lambda r: isinstance(r, (list, tuple)) and len(r) > 0).sum()),
            "raisons": tab, "semaines": semaines}


def afficher_formulaire(m: dict, cle: str) -> None:
    """Sous une réponse notée : raisons et commentaire facultatifs (inspiré des assistants grand public)."""
    import streamlit as st
    if not m.get("avis") or m.get("details_envoyes") or m.get("details_fermes"):
        return
    positif = m["avis"] == 1
    with st.container(border=True, key=f"avis_details_{cle}"):
        t, x = st.columns([12, 1], vertical_alignment="center")
        t.markdown("**" + ("Qu'est-ce qui s'est bien passé ?" if positif else "Qu'est-ce qui n'allait pas ?")
                   + "** :gray[(facultatif)]")
        if x.button("", icon=":material/close:", key=f"avis_fermer_{cle}", type="tertiary", help="Fermer"):
            m["details_fermes"] = True
            st.rerun()
        raisons = st.pills("Raisons", RAISONS_POSITIVES if positif else RAISONS_NEGATIVES, selection_mode="multi",
                           key=f"avis_raisons_{cle}", label_visibility="collapsed")
        commentaire = st.text_area("Partagez des détails…", max_chars=COMMENTAIRE_MAX, key=f"avis_texte_{cle}",
                                   label_visibility="collapsed", height=70,
                                   placeholder="Partagez des détails… (sans données personnelles)")
        st.caption("Avis anonyme : ni votre nom, ni votre adresse, ni votre question ne sont enregistrés.")
        if st.button("Envoyer", key=f"avis_envoyer_{cle}", type="primary",
                     disabled=not (raisons or (commentaire or "").strip())):
            enregistrer_details(m.get("avis_id"), list(raisons or []), commentaire)
            m["details_envoyes"] = True
            st.toast("Merci !", icon=":material/favorite:")
            st.rerun()


def afficher_statistiques() -> None:
    """Page réservée à l'espace développement."""
    import streamlit as st
    st.markdown("Les avis laissés par les visiteurs sous les réponses de l'assistant : pouce, raisons et "
                "commentaires facultatifs. Anonymes, conservés dans une base en Europe.")
    with st.expander("Diagnostic de la base des avis", icon=":material/stethoscope:"):
        if st.button("Tester la connexion", key="avis_diag", icon=":material/network_check:"):
            d = diagnostic()
            if not d["lue"]:
                st.error("Adresse DATABASE_URL introuvable dans les secrets.")
            else:
                st.markdown(f"Adresse lue : **oui** · serveur `{d['serveur']}` · base `{d['base']}` · rôle `{d['role']}`")
                if d.get("ok"):
                    st.success(f"Connexion réussie : {d['avis']} avis dans la base.")
                else:
                    st.error(d["erreur"])
    if not url_base():
        st.info("Base des avis non configurée sur cet environnement (DATABASE_URL absent des secrets).",
                icon=":material/info:")
        return
    try:
        df = lire()
    except Exception as e:  # noqa: BLE001
        st.error(f"Lecture impossible : {type(e).__name__}. Ouvrez le diagnostic ci-dessus.", icon=":material/error:")
        return
    s = statistiques(df)
    a, b, c, d = st.columns(4)
    a.metric("Avis reçus", s["avis"], border=True)
    b.metric("Satisfaction", "—" if s["satisfaction"] is None else f"{s['satisfaction']:.0%}".replace("%", " %"),
             border=True, help="Part des pouces levés parmi les avis.")
    c.metric("Avec raisons", s["avec_details"], border=True)
    recents = int((pd.to_datetime(df["cree_le"], utc=True) >= pd.Timestamp.now(tz="UTC") - pd.Timedelta(days=7)).sum()) \
        if len(df) else 0
    d.metric("7 derniers jours", recents, border=True)
    if df.empty:
        st.caption("Aucun avis pour l'instant.")
        return
    st.markdown("**Par thème** · déduit des données consultées par l'assistant, sans garder la question")
    st.dataframe(s["themes"], hide_index=True, width="stretch",
                 column_config={"Satisfaction": st.column_config.NumberColumn(format="percent"),
                                "Leves": "Pouces levés"})
    g, dr = st.columns(2)
    with g:
        st.markdown("**Raisons les plus citées**")
        if len(s["raisons"]):
            st.dataframe(s["raisons"], hide_index=True, width="stretch")
        else:
            st.caption("Aucune raison renseignée.")
    with dr:
        st.markdown("**Par semaine**")
        st.dataframe(s["semaines"], hide_index=True, width="stretch",
                     column_config={"Satisfaction": st.column_config.NumberColumn(format="percent"),
                                    "Leves": "Pouces levés"})
    st.markdown("**Derniers commentaires**")
    com = df[df["commentaire"].notna()][["cree_le", "pouce", "theme", "raisons", "commentaire", "mode"]].head(30)
    if len(com):
        st.dataframe(com.assign(pouce=com["pouce"].map({1: "👍", -1: "👎"})), hide_index=True, width="stretch",
                     column_config={"cree_le": st.column_config.DatetimeColumn("Date", format="DD/MM/YYYY HH:mm"),
                                    "pouce": "Avis", "theme": "Thème", "raisons": "Raisons",
                                    "commentaire": st.column_config.TextColumn("Commentaire", width="large"),
                                    "mode": "Mode"})
    else:
        st.caption("Aucun commentaire.")
    st.download_button("Tous les avis (CSV)", df.to_csv(index=False, sep=";").encode("utf-8-sig"),
                       file_name="avis_assistant.csv", mime="text/csv", icon=":material/download:",
                       key="avis_csv")
