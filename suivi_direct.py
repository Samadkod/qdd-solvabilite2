"""Suivi en direct de l'assistant pendant qu'il travaille (retour du propriétaire, 07/12/2026).

Ce que voit l'utilisateur avant la réponse : une phrase qui dit ce que l'assistant fait maintenant, les compteurs de
ses consultations par famille, la liste des étapes (ce qui a été demandé, combien d'éléments reçus, en combien de
temps), l'étape en cours, et le rappel que tout est en lecture seule. Rendu pur (HTML), testé sans Streamlit.
"""
from __future__ import annotations

from html import escape

# Famille de chaque outil, pour les compteurs (le libellé est accordé au pluriel par _compte).
FAMILLES = {"requete_sql": ("requête SQL", "requêtes SQL"),
            "chercher_rapport": ("recherche de rapport", "recherches de rapport"),
            "dictionnaire": ("référentiel", "référentiels"), "glossaire": ("référentiel", "référentiels"),
            "notice_acpr": ("référentiel", "référentiels"), "constats_acpr": ("référentiel", "référentiels"),
            "lignage": ("référentiel", "référentiels"),
            "structure_base": ("lecture du schéma", "lectures du schéma"),
            "orienter_vers_assistant": ("orientation", "orientations")}
MOTEUR = ("consultation du moteur", "consultations du moteur")


def detail(entree: dict, largeur: int = 70) -> str:
    """Ce qui a été demandé, en une ligne courte : les valeurs saisies par l'assistant (requête SQL abrégée)."""
    morceaux = [" ".join(str(v).split()) for v in (entree or {}).values() if v not in ("", None, [], {})]
    texte = " · ".join(morceaux)
    return texte if len(texte) <= largeur else texte[: largeur - 1].rstrip() + "…"


def _compte(n: int, formes: tuple[str, str]) -> str:
    return f"{n} {formes[1] if n > 1 else formes[0]}"


def titre(etapes: list[dict]) -> str:
    """La phrase du moment, en clair."""
    en_cours = next((e for e in reversed(etapes) if e["etat"] == "en_cours"), None)
    if en_cours:
        nom = en_cours["nom"]
        nom = nom[:1].lower() + nom[1:] if nom[1:2].islower() else nom  # « Registre… » → « registre… », sigles gardés
        return f"Je consulte : {nom}."
    if etapes:
        return "Je rédige la réponse."
    return "Je lis votre question."


def rendu(etapes: list[dict], duree: float, reflexion: str = "") -> str:
    """HTML du panneau : en-tête (durée, phrase), compteurs, étapes, rappel de lecture seule."""
    familles: dict[tuple[str, str], int] = {}
    for e in etapes:
        f = FAMILLES.get(e["outil"], MOTEUR)
        familles[f] = familles.get(f, 0) + 1
    puces = "".join(f'<span class="qdd-suivi-puce">{escape(_compte(n, f))}</span>' for f, n in familles.items())
    lignes = []
    for e in etapes:
        if e["etat"] == "en_cours":
            marque, droite = '<span class="qdd-suivi-tourne"></span>', "en cours"
        elif e["etat"] == "erreur":
            marque, droite = '<span class="qdd-suivi-ko">!</span>', "échec"
        else:
            n = e.get("n", 0)
            marque = '<span class="qdd-suivi-ok">✓</span>'
            droite = f"{n} élément{'s' if n > 1 else ''} · {e.get('duree', 0):.1f} s".replace(".", ",")
        lignes.append(f'<div class="qdd-suivi-etape qdd-suivi-{e["etat"]}">{marque}<b>{escape(e["nom"])}</b>'
                      f'<span class="qdd-suivi-detail">{escape(e.get("detail", ""))}</span>'
                      f'<span class="qdd-suivi-n">{droite}</span></div>')
    sec = f"{int(duree)} s"
    html = (f'<div class="qdd-suivi"><div class="qdd-suivi-tete"><div class="qdd-suivi-sur">En cours · {sec}</div>'
            f'<div class="qdd-suivi-titre">{escape(titre(etapes))}</div>')
    if reflexion:
        html += f'<div class="qdd-suivi-reflexion">{escape(reflexion[:300])}</div>'
    html += (f'<div class="qdd-suivi-puces">{puces}</div>' if puces else "")
    html += ('<div class="qdd-suivi-lecture">Tout ce qu\'il consulte est en lecture seule : rien n\'est modifié.'
             '</div></div>')
    html += f'<div class="qdd-suivi-etapes">{"".join(lignes)}</div>' if lignes else ""
    return html + "</div>"


LECTURE_SEULE = "Lecture seule : rien n'a été modifié ni déclenché."


def resume(consultations: list[dict]) -> str:
    """Bandeau au-dessus d'une réponse terminée : consultations par famille et temps total (captures d'un assistant
    de données en production, 11/12/2026). Vide s'il n'y a eu aucune consultation."""
    if not consultations:
        return ""
    familles: dict[tuple[str, str], int] = {}
    for x in consultations:
        f = FAMILLES.get(x.get("outil", ""), MOTEUR)
        familles[f] = familles.get(f, 0) + 1
    total = sum(x.get("duree") or 0 for x in consultations)
    puces = "".join(f'<span class="qdd-suivi-puce">{escape(_compte(n, f))}</span>' for f, n in familles.items())
    temps = f"{total:.1f} s".replace(".", ",")
    return (f'<div class="qdd-resume-cons">{puces}<span class="qdd-resume-temps">{temps} de consultation</span>'
            '</div>')
