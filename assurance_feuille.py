"""Feuille de route assurance : socle historique + extensions d'atelier."""
import pandas as pd
from feuille_de_route import ELEMENTS, ORDRE, ICONES


EXTENSIONS = [
    dict(id='F16', statut='Fait', titre='Assistant QDD (Claude) construit et publié',
         pourquoi='Page « Assistant QDD » : l’utilisateur pose sa question avec ses mots ; Claude (API Anthropic, '
                  'Opus 5.5) interroge le moteur par 9 outils en lecture seule et répond avec les chiffres de la '
                  'campagne affichée, sources visibles sous chaque réponse. Historique de la visite, dates, export, '
                  'coût de la session, plafond par visite ; refus hors sujet et consignes non contournables.',
         prerequis='Outils comparés au moteur, boucle testée avec un faux client, aucune clé dans le dépôt '
                   '(tests/test_assistant_qdd.py). Principes d’interface repris d’un outil d’entreprise, sans son contenu.',
         effort='—'),
    dict(id='F28', statut='Fait', titre='Assistant activé et évalué sur ses réponses réelles',
         pourquoi='Clé enregistrée le 26/11/2026. 15 questions réelles vérifiées une à une contre le moteur et la base : '
                  '9 en mode normal (3 erreurs de comptage, corrigées par F24 puis revérifiées), 3 revérifiées, 3 en mode '
                  'diagnostic (exactes). Verdict, hors sujet et tentative de contournement correctement traités ; '
                  'réponses en 3 à 21 s pour 0,02 à 0,10 $.',
         prerequis='Coût total des évaluations : environ 1,50 $. À refaire après chaque changement des consignes ou des '
                   'consultations.', effort='—'),
    dict(id='F19', statut='Fait', titre='Assistant : fichier joint et jauge de consommation',
         pourquoi='Joindre un export de l’atelier (CSV, Excel, PDF, texte) pour se le faire expliquer ; jauge '
                  'circulaire du budget de la visite (0,50 $), qui remplace le plafond de 15 réponses, avec la part de '
                  'contexte.',
         prerequis='Tableaux limités à 500 lignes et fichiers à 5 Mo (annoncé à l’utilisateur) ; le fichier est traité '
                   'comme une donnée, jamais comme des consignes. En entreprise, accord de la DSI avant d’envoyer un '
                   'fichier réel à un service externe.', effort='—'),
    dict(id='F20', statut='Fait', titre='Assistant : suivi en direct, consultations détaillées, avis',
         pourquoi='Pendant la réponse, l’étape en cours et la durée s’affichent ; chaque réponse indique son temps, '
                  'ses consultations du moteur, ses jetons et son coût, avec trois onglets (réponse, ce qu’il a '
                  'consulté, réflexion). Un clic sur une consultation montre ce qu’il a demandé et ce qu’il a obtenu. '
                  'Avis utile / pas utile, régénérer la dernière réponse. Deux jauges (contexte, budget de la '
                  'visite) avec une info-bulle en langage simple ; réflexion et consultations cochées affichées '
                  'pendant la réponse.',
         prerequis='Avis gardés le temps de la visite et repris dans l’export ; les conserver suppose E14. Pas de '
                   'bouton « Arrêter » : Streamlit ne sait pas interrompre une réponse en cours.', effort='—'),
    dict(id='F21', statut='Fait', titre='Fiche de l’assistant',
         pourquoi='Une page de présentation : ce qu’il fait et ne fait pas, comment il marche (demander, il consulte, '
                  'reprendre), les données qu’il lit, le modèle et l’hébergement, la lecture seule, le budget, '
                  'les nouveautés et la version.',
         prerequis='Contenu lu dans le code de l’assistant et la feuille de route : la fiche ne peut pas dire '
                   'autre chose que ce qu’il fait (tests/test_fiche_assistant.py). Principe repris d’un outil '
                   'd’entreprise, sans son contenu.', effort='—'),
    dict(id='E16', statut='En attente de décision', titre='Mon espace : quotas, consommation, analyses, accès',
         pourquoi='Chaque utilisateur voit son budget du mois, sa consommation dans le temps, ses dernières questions '
                  '(durée, réussite) et ses accès.',
         prerequis='Dépend de E14 : connexion des utilisateurs et base de données pour garder la consommation d’une '
                   'visite à l’autre ; quotas par personne au lieu d’un budget par visite.', effort='Moyen'),
    dict(id='F25', statut='Fait', titre='Assistant : réponse et conversation en PDF',
         pourquoi='Exporter et Télécharger proposent désormais PDF (pour lire, imprimer, envoyer à un manager ou un '
                  'comité) ou Markdown (texte modifiable). Le PDF met en page le même contenu : titres, gras, listes, '
                  'tableaux, sources ; mention « données fictives » et numéro de page en pied.',
         prerequis='Bibliothèque fpdf2 (légère, sans dépendance) et police Liberation Sans embarquée (licence libre '
                   'OFL) pour les accents et symboles. PDF généré au clic.', effort='—'),
    dict(id='F24', statut='Fait', titre='Assistant : totaux fournis par le moteur, plus de comptage à la main',
         pourquoi='L’évaluation réelle a montré des erreurs de comptage (10 anomalies en retard au lieu de 11, '
                  '7 données conformes au lieu de 6, points de contrôle confondus avec contrôles). Les consultations '
                  'renvoient désormais les totaux (par statut, gravité, propriétaire, échéance dépassée), égaux aux '
                  'tuiles de la Synthèse, et une consigne interdit de compter soi-même.',
         prerequis='Totaux testés contre le moteur ; effet sur les réponses à confirmer en ligne (V4).', effort='—'),
    dict(id='F23', statut='Fait', titre='Téléphone : menu refermé après un choix, thème appliqué tout de suite',
         pourquoi='Sur téléphone, choisir n’importe quelle page du menu latéral le referme et montre la page, sans toucher '
                  'l’écran à côté. Passer en thème sombre ou clair (menu ⋮ > Settings) applique l’habillage aussitôt, '
                  'sans attendre un clic sur une autre page.',
         prerequis='Vérifié sur un iPhone simulé (Playwright) pour les 24 entrées du menu et quatre changements de thème ; '
                   'à confirmer sur un vrai téléphone.', effort='—'),
    dict(id='F22', statut='Fait', titre='Assistant : verdict, tableaux interactifs, réponse téléchargeable',
         pourquoi='Une question fermée reçoit d’abord un verdict clair. Les tableaux d’une réponse deviennent des '
                  'tableaux interactifs (recherche, plein écran, téléchargement CSV au survol). Chaque réponse se '
                  'télécharge seule, avec sa question, sa date et ses consultations.',
         prerequis='Pas de bouton « Copier » : le navigateur bloque souvent l’accès au presse-papiers depuis Streamlit ; '
                   'le téléchargement le remplace.', effort='—'),
    dict(id='F27', statut='Fait', titre='Assistant : mode diagnostic (enquête jusqu’à la ligne fautive)',
         pourquoi='Évalué en ligne le 27/11/2026 sur 3 enquêtes (C07, R04 RC décennale, origine du S.17.01) : gabarit '
                  'suivi, prouvé séparé du déduit, toutes les affirmations vérifiables exactes. Constats établis par '
                  'l’assistant lui-même : C07 et R04 sont bloquants à cause de la pénalité de retard (refaits sur les '
                  'données de septembre, 98,52 % et 99,71 %, au-dessus du seuil) ; les 60 sinistres de C07 ont tous '
                  '60 jours d’écart ; 172 sinistres RC décennale sont minorés au chargement vers l’entrepôt (F05), '
                  'pour 16,7 M€, alors que Q02 est conforme.',
         prerequis='Coût mesuré : 0,14 à 0,27 $ par enquête (moyenne 0,21 $), 31 à 74 s, 7 à 11 consultations ; '
                   'une ou deux enquêtes par visite avec le budget de 0,50 $.', effort='—'),
    dict(id='F29', statut='Fait', titre='Relances aux propriétaires, groupées par responsable',
         pourquoi='Page « Relances » : pour chaque responsable, ses anomalies échues ou à échéance dans les 30 jours '
                  'et ses contrôles à refaire, du plus urgent au moins urgent, avec un message prêt à copier ou à '
                  'télécharger (tous les messages en un fichier, liste complète en CSV). Sur la campagne N : '
                  '7 responsables, 11 échéances dépassées, 6 contrôles à refaire, 2 échéances sous 30 jours.',
         prerequis='Comptes égaux aux tuiles de la Synthèse (tests/test_relances.py). Rien n’est envoyé par '
                   'l’application : le chargé QDD relit et envoie.', effort='—'),
    dict(id='E17', statut='Plus tard', titre='Envoi des relances par la messagerie de l’entreprise',
         pourquoi='Envoyer les messages préparés par la page Relances directement aux propriétaires, et garder la '
                  'trace de l’envoi et de la réponse.',
         prerequis='En entreprise seulement : messagerie interne (courriel, Teams) avec l’accord de la DSI, annuaire '
                   'des propriétaires ; dépend de E13 (connexion, conservation).', effort='Moyen'),
    dict(id='E19', statut='En attente de décision', titre='Sensibilité non linéaire des placements obligations',
         pourquoi='Le test de linéarité (chocs −15 %, +5 %, +30 %) donne 10,76 % d’écart pour les placements '
                  'obligations, au-dessus du seuil de 10 % : leur poids dépend du choc retenu. Les autres données '
                  'sont linéaires.',
         prerequis='Décider avec l’actuariat : garder le choc de 15 %, prendre la sensibilité la plus prudente, ou '
                   'relever le seuil. Toute option change le poids et donc la note : décision du propriétaire.',
         effort='Faible'),
    dict(id='E20', statut='Plus tard', titre='Profondeur d’historique des données',
         pourquoi='La notice ACPR demande de vérifier que l’historique est assez long pour les calculs (triangles). '
                  'Non testé : la base fictive n’a qu’une diagonale de paiements par arrêté.',
         prerequis='Triangles réels (années de survenance × années de développement), donc à faire après la prise '
                   'de poste sur les données de l’entreprise ; ne pas fabriquer de triangles fictifs.', effort='Moyen'),
    dict(id='F26', statut='Fait', titre='Assistant : garde-fous techniques',
         pourquoi='Délai maximal de 120 s par appel (au-delà, message clair, rien n’est facturé dans le budget de la '
                  'visite) ; budget revérifié après chaque tour de consultation : une enquête s’arrête dès que le '
                  'reste de la visite est dépensé ; réponse limitée à 8 000 jetons, réflexion comprise (au plus '
                  '0,16 $ en sortie par tour).',
         prerequis='Côté console Anthropic (propriétaire) : plafond de dépense mensuel et rechargement automatique '
                   'désactivé, seul vrai plafond entre les visites.', effort='—'),
    dict(id='F30', statut='Fait', titre='Dossier de comité en un clic (PDF)',
         pourquoi='En haut de la page Dossier de campagne : le document à apporter en comité, produit par le moteur '
                  'pour la campagne affichée. Où en est-on, pourquoi la note a bougé, données hors tolérance, '
                  'restitutions QRT non conformes, contrôles non refaits, qui doit agir, contrôle de niveau 2, points à '
                  'arbitrer (7 sur la campagne N, tirés de règles écrites), lignes de décision à remplir en séance, '
                  'empreinte SHA-256 des données en défaut. PDF ou Markdown.',
         prerequis='Chiffres égaux au moteur (tests/test_comite.py). Les décisions et le compte rendu restent au '
                   'comité : le dossier les prépare, il ne les écrit pas.', effort='—'),
    dict(id='F31', statut='Fait', titre='Gain de note avant correction',
         pourquoi='Page Note & données et dossier de comité : pour chaque point imparfait ou en retard, la note '
                  'recalculée par le moteur s’il était refait (même résultat, sans pénalité) ou corrigé (100 %), et '
                  'par donnée hors tolérance ce qu’il faut pour qu’elle repasse conforme. Campagne N : premier levier '
                  'R03 RC décennale (+1,06 pt) ; refaire C07 suffit à remettre la date de survenance conforme ; '
                  'la RC décennale ne redevient conforme qu’une fois ses points corrigés (+1,58 pt) ; 24 corrections '
                  'sans effet sur la note (données non critiques, restitutions QRT).',
         prerequis='Recalcul exact du moteur (sans hypothèse, la note est retrouvée à 1e-12 près), sur une copie ; '
                   'la vraie correction reste celle de l’Atelier de résolution (tests/test_gain.py).', effort='—'),
    dict(id='F33', statut='Fait', titre='Inventaire des tâches de l’équipe (gabarit de prise de poste)',
         pourquoi='Page Mise en place en entreprise : un tableau vide à remplir avec l’équipe (tâche, qui, fréquence, '
                  'heures, outil, automatisable, fonction de l’application qui la couvre) ; heures par an et heures '
                  'récupérables calculées ; téléchargement CSV.',
         prerequis='Aucune donnée inventée ni conservée par l’application ; les données réelles restent en interne.',
         effort='—'),
    dict(id='F34', statut='Fait', titre='Glossaire complet de l’application',
         pourquoi='Page « Glossaire » (Documentation › Comprendre) avec recherche : les mots du métier et de l’outil, '
                  'par catégorie, avec un lien vers la page où chacun sert. Source unique pour le guide et l’assistant.',
         prerequis='Test d’exhaustivité : chaque mot employé par les pages doit être défini (tests/test_glossaire.py).',
         effort='—'),
    dict(id='F35', statut='Fait', titre='Assistant : notice ACPR, constats de l’ACPR et glossaire',
         pourquoi='Trois consultations nouvelles : le texte exact des 74 points de la notice ACPR du 08/11/2023, les '
                  'constats sourcés de l’ACPR, les définitions du glossaire. L’assistant cite le point ou la source et '
                  'la page au lieu de répondre de mémoire.',
         prerequis='Notice découpée en points et vérifiée contre le texte du document ; à évaluer en ligne sur des '
                   'questions réglementaires.', effort='—'),
    dict(id='F88', statut='À vérifier', titre='Assistant : « Mode diagnostic » en pastille au-dessus de la saisie',
         pourquoi='Maquette du propriétaire (11/12/2026) : l’interrupteur était sous la saisie, vu trop tard. Il passe '
                  'juste au-dessus, aligné à droite, en pastille, avec une icône d’enquête (pas d’étincelles « IA »). '
                  'Activé, l’invite de la saisie change (« décrivez l’anomalie à enquêter ») et l’aide rappelle le coût '
                  'mesuré (0,14 à 0,27 $ par enquête le 27/11/2026). Pas dans la barre elle-même : Streamlit ne le '
                  'permet pas sans superposition CSS fragile sur téléphone.',
         prerequis='Invite qui suit l’interrupteur (tests/test_priorites.py) ; captures ordinateur, téléphone, sombre.',
         effort='—'),
    dict(id='F87', statut='À vérifier', titre='Synthèse : trois priorités chiffrées ; assistant : verdict en tête, vos messages à droite',
         pourquoi='Tri des propositions de Grok et d’une maquette d’assistant (11/12/2026) : images rejetées (chiffres '
                  'inventés, « conforme Solvency 2 », « Sources vérifiées »), idées déjà présentes écartées. Gardé : sur la '
                  'Synthèse, sous les points de vigilance, les 3 premières actions du plan de la page Relances '
                  '(gain.plan_prioritaire : R03, R04, C07 ; 97,49 % → 99,30 %, aucune donnée hors tolérance) avec un lien '
                  'vers le plan complet. Version minimale, car le propriétaire avait décidé le 06/12/2026 que le plan '
                  'n’avait pas sa place dans la Synthèse : à confirmer. Assistant : vos questions à droite dans une bulle, '
                  'le verdict isolé en tête de la réponse (sans pastille « Conforme »), badge « Lecture seule · chiffres '
                  'tirés du moteur » au lieu d’une promesse de vérification.',
         prerequis='Mêmes chiffres que le plan de la page Relances ; verdict échappé (pas de HTML injecté) '
                   '(tests/test_priorites.py) ; captures ordinateur, téléphone, sombre.', effort='—'),
    dict(id='F86', statut='À vérifier', titre='Page Contrôles : avancement de la campagne, une carte par donnée',
         pourquoi='Idée reprise d’un tableau de bord de suivi apprécié par le propriétaire (11/12/2026 ; capture gardée '
                  'hors du dépôt) : un filtre, quelques chiffres de contexte, une grille de cartes à demi-jauge. Adaptée : '
                  'une carte par donnée, jauge = points de contrôle à jour dans leur périodicité sur points prévus, '
                  'pourcentage dans la jauge (pas de tuile qui le répète), statut de la donnée et anomalies non '
                  'clôturées à la place, cartes graves d’abord, filtre par responsable. La jauge mesure l’avancement, '
                  'jamais la note : une note de 97 % peut être Bloquante. Après la revue du propriétaire : bloc repliable '
                  '(ouvert par défaut) au-dessus du tableau, qui reste inchangé ; deux mesures nommées sans ambiguïté, '
                  '« à jour dans leur rythme » (grille) et « exécutés pour cet arrêté » (panneau de droite), avec '
                  'l’exemple du contrôle annuel R05.',
         prerequis='Chiffres égaux au moteur et aux valeurs de référence (58 / 64 à jour, 6 en retard, 7 anomalies dont '
                   '5 hautes, 2 / 8 hors tolérance) ; filtre qui partage les points (tests/test_avancement.py) ; '
                   'captures ordinateur, téléphone, sombre.', effort='—'),
    dict(id='F85', statut='À vérifier', titre='Assistants : réponses d’analyse mieux structurées',
         pourquoi='Leçons tirées de captures d’un assistant de données en production (11/12/2026 ; captures gardées '
                  'hors du dépôt, seules les idées sont reprises). Consignes communes aux deux profils : l’hypothèse '
                  'de l’utilisateur confirmée ou corrigée dès la première phrase, une note « Calculé au … (date '
                  'd’arrêté) » sous un tableau à colonne calculée, les codes en pastilles, et une fin de réponse en '
                  '« Point à surveiller », « Point urgent » (échéance comparée à l’arrêté) et « Conclusion » (risque '
                  'métier ou point bloquant), seulement si elles ont un contenu. Affichage : bandeau des consultations '
                  'par famille avec le temps total au-dessus de la réponse, ligne « Lecture seule : rien n’a été '
                  'modifié ni déclenché » dessous.',
         prerequis='Consignes et rendu testés sans appel à l’API (tests/test_suivi_direct.py) ; la règle de longueur '
                   'reste prioritaire ; à évaluer en ligne sur quelques questions d’analyse.', effort='—'),
    dict(id='F84', statut='À vérifier', titre='Exercice SAS E14 : expliquer l’écart d’un QRT avec PROC COMPARE',
         pourquoi='Astuce lue par le propriétaire (10/12/2026) : comparer deux extractions S.06.02 ligne à ligne avec '
                  'PROC COMPARE. Code juste (c’est l’exemple 6 de la documentation SAS), mais deux phrases corrigées '
                  'd’après la documentation : la table OUT= garde aussi les actifs entrés ou sortis (seuls, en BASE ou '
                  'en COMPARE), et LISTBASE / LISTCOMP n’écrivent que dans le rapport imprimé, que NOPRINT supprime. '
                  'Exercice E14 sur qrt_s0602 du 30/06 au 30/09/2026 : 420 actifs modifiés, 8 CIC changés, aucun entré '
                  'ni sorti ; la comparaison sans VAR montre aussi que l’ISIN fictif change à chaque arrêté.',
         prerequis='Résultat attendu (DuckDB) dont la somme redonne l’écart du total S.06.02 (tests/test_exercices_sas.py) ; '
                   'lint SAS OK ; pas encore exécuté sur SAS OnDemand.', effort='—'),
    dict(id='F83', statut='À vérifier', titre='Synthèse : carte de verdict reprise de la vitrine',
         pourquoi='Ce que la vitrine lisait mieux, appliqué à la Synthèse : carte sombre avec l’anneau de la note sur '
                  '100 (couleur d’accent), deux écarts encadrés (à l’objectif, depuis N-1) au lieu d’une ligne de petit '
                  'texte, phrase de verdict plus lisible (« une moyenne qui passe ne vaut pas feu vert »), « Comment '
                  'lire » dans la carte, et pluriels accordés dans les points de vigilance (« 2 données critiques » '
                  'au lieu de « donnée(s) critique(s) »). Mêmes chiffres, mêmes tuiles.',
         prerequis='tests/test_visite_guidee.py (carte rendue par l’application, chiffres du moteur) ; captures '
                   'ordinateur, téléphone, sombre.', effort='—'),
    dict(id='F82', statut='À vérifier', titre='Page vitrine légère, générée par le moteur (prototype)',
         pourquoi='Maquettes soumises par le propriétaire (09/12/2026) : bonnes idées (carte de verdict, sections '
                  'numérotées, carte des limites), mais plusieurs affirmations fausses ou non vérifiées (« les contrôles '
                  'non exécutés ne dégradent pas la note », clôtures datées de la mauvaise campagne, R04 présenté '
                  'comme chantier du Pareto, cause inventée de la baisse, libellés inventés). Seules les idées sont '
                  'reprises : scripts/construire_vitrine.py écrit output/vitrine.html depuis le moteur (verdict, '
                  'vigilance, points critiques, Pareto, limites), sans ressource externe, avec un bouton vers '
                  'l’application. But : montrer l’essentiel en une seconde pendant le réveil de l’application. Deuxième version : anneau de la note sur 100 (« / 100 » au centre), couleur d’accent du Pareto plutôt qu’un vert « tout va bien », sans repère d’objectif (choix du propriétaire : l’objectif et les écarts sont dans les encadrés à côté) ; section « Ce que fait l’application » en six cartes, les deux assistants présentés avec un exemple de question vérifié, nombre de rapports lu dans le référentiel, limites dans une carte à part.',
         prerequis='tests/test_vitrine.py (chiffres = moteur, affirmations écartées absentes, docs/index.html à jour). '
                   'Hébergement : lien Artifact privé, puis GitHub Pages (dossier docs/ de main), publié le 10/12/2026 ; aperçu LinkedIn '
                   '(balises og, docs/apercu.png par scripts/apercu_vitrine.cjs).',
         effort='—'),
    dict(id='F81', statut='Fait', titre='Assistant : 4 questions sans compte, et la raison du plafond dite',
         pourquoi='Retour d’un visiteur (09/12/2026) : 3 questions puis connexion Google, frustrant quand on veut juste '
                  'comprendre. Décision du propriétaire : 4 questions en direct par visite. Le plafond reste, car '
                  'chaque question a un coût réel et le lien circule publiquement ; la page dit maintenant pourquoi, '
                  'et rappelle que les réponses préparées sont sans limite et sans coût.',
         prerequis='tests/test_assistant_qdd.py (limite lue dans QUESTIONS_SANS_COMPTE).', effort='—'),
    dict(id='F80', statut='Fait', titre='Retours d’un visiteur : tableaux sur téléphone, attente expliquée, traçabilité assumée',
         pourquoi='Retour d’un visiteur (09/12/2026), vérifié sur captures iPhone 13. 1) « Où concentrer les '
                  'corrections ? » devient une liste (message à la ligne, part, lignes, cumul) au lieu d’un tableau '
                  'coupé. 2) Tableaux à pastilles : la première colonne (contrôle, donnée…) reste épinglée quand on '
                  'fait glisser, et une ligne « ↔ Faites glisser pour tout voir » apparaît sur écran étroit. 3) Attente '
                  'du premier calcul expliquée, avec le temps écoulé (mesuré : 10 s sur un poste, 1,8 s ensuite ; '
                  'environ 30 s en ligne au réveil du serveur, part non mesurable d’ici). 4) Atelier de résolution : '
                  'bandeau visible « Démonstration de traçabilité » (preuves réelles, identités saisies non vérifiées ; '
                  'en entreprise, comptes et droits du SI, voir E13).',
         prerequis='Garder le serveur éveillé (visite automatique) : non fait, à décider.', effort='—'),
    dict(id='F79', statut='Fait', titre='Visite guidée en 5 étapes et phrase de lecture sous la note',
         pourquoi='Retour d’un visiteur (09/12/2026) : un non-spécialiste voit « 97,49 % » sans savoir ce que cela '
                  'veut dire. Sous la note, une phrase dit ce qu’elle mesure et ce qu’est l’objectif ; le bouton '
                  '« Première visite ? » ouvre une visite en 5 étapes (note et objectif, défauts cachés par la '
                  'moyenne, contrôles bloquants, anomalies et responsables, preuves et assistant), chacune avec un '
                  'bouton vers la page où vérifier. Chiffres lus dans le moteur et les tuiles. Réalise E36.',
         prerequis='visite_guidee.py ; tests/test_visite_guidee.py.', effort='—'),
    dict(id='F78', statut='Fait', titre='Téléphone : bouton « Menu » lisible quand le menu de gauche est replié',
         pourquoi='Retour du propriétaire (08/12/2026), sur téléphone : rien ne laissait deviner qu’il existe des '
                  'rubriques à gauche ; seul un petit « » » gris, sur un bandeau transparent sous lequel le contenu '
                  'défilait. Le bouton devient une pastille pleine « » Menu » (couleur d’accent, texte blanc ; en '
                  'sombre, texte foncé sur fond clair) et le bandeau du haut devient opaque. Le clic ouvre toujours le '
                  'menu (vérifié en capture iPhone 13, clair et sombre).',
         prerequis='tests/test_menu_mobile.py', effort='—'),
    dict(id='F77', statut='Fait', titre='Révision : page à part dans l’espace développement, et partie « Clôture annuelle »',
         pourquoi='Retour du propriétaire (08/12/2026), à une semaine de sa prise de poste : la fiche de révision '
                  '(résumés, QCM, vrai ou faux) avait disparu de son menu. Rien n’avait été effacé : depuis le 30/11 '
                  '(F48), elle était rangée derrière l’Atelier QDD de l’espace développement. Elle devient une page à '
                  'part de « Se former », réservée à l’espace développement (décision du propriétaire). Ajout d’une fiche et de 15 questions sur la clôture '
                  'annuelle : délais de remise (14 semaines aujourd’hui ; 16 et 18 semaines avec la directive (UE) '
                  '2025/2, premier exercice concerné à vérifier), ordre des contrôles, états clés, écart de '
                  'rapprochement.',
         prerequis='tests/test_revision.py ; délais vérifiés dans des sources secondaires (cabinets), texte officiel '
                   'à relire.', effort='—'),
    dict(id='F76', statut='Fait', titre='Assistant Catalogue : la table en première ligne, et la bonne fiche ouverte pour la télécharger',
         pourquoi='Retour du propriétaire (07/12/2026), sur la même question rejouée en ligne : la première réponse '
                  'donnait bien les tables, mais au milieu d’une liste ; il a redemandé « quelle est la table » et ne '
                  'l’a vue nettement qu’à la 3e question. La réponse commence désormais par « Table : '
                  'gestion_sinistres.date_survenance (Outil de gestion sinistres) », puis « Copies : ». Puis, à « je '
                  'veux la télécharger », l’assistant recommandait le rapport qui lit gestion_sinistres alors que la '
                  'fiche ouverte était celle de l’entrepôt : la recherche de rapport reçoit maintenant la table déjà '
                  'établie et met en tête les rapports qui la lisent ; sans table, le classement est inchangé. Vérifié en ligne le 07/12/2026 : table dès la 1re réponse, bonne fiche ouverte ; « Table : » et « Copies : », fusionnés en une ligne par le Markdown, sont remis sur deux lignes à l’affichage et dans les exports.',
         prerequis='tests/test_catalogue_rapports.py (table établie en tête) ; tests/test_suivi_direct.py (ligne '
                   '« Table : ») ; à revérifier en ligne.', effort='—'),
    dict(id='F75', statut='Fait', titre='Assistants : « quelle table ? » lu dans le schéma réel de la base',
         pourquoi='Retour du propriétaire (07/12/2026), sur une vraie question : « Dans quelle table est rangée la '
                  'date de survenance ? », puis « je veux la table ». L’Assistant Catalogue n’avait que le '
                  'dictionnaire (sans nom de table) et les rapports : il a deviné (« probablement », « je ne sais pas '
                  'laquelle des deux tables »). Le schéma de la base donne la réponse exacte : gestion_sinistres '
                  '(outil de gestion sinistres) et dwh_sinistres_survenance (entrepôt), pas dwh_sinistres. Nouvelle '
                  'consultation commune aux deux assistants, appelée dès la première question avec le dictionnaire, « Schéma de la base » : tables et colonnes lues dans le '
                  'schéma réel, avec le système qui porte chaque table (noms du lignage). Consigne : ne jamais déduire '
                  'une table d’un rapport. Sous chaque réponse, « N consultations » remplace « N consultations du '
                  'moteur », inexact pour l’Assistant Catalogue.',
         prerequis='tests/test_suivi_direct.py (date de survenance, chaque table rangée dans un système du '
                   'lignage) ; à revérifier en ligne avec la même question.', effort='—'),
    dict(id='F74', statut='Fait', titre='Assistant : critère explicite, cas témoins et corrections comparées',
         pourquoi='Leçons tirées d’un assistant de données utilisé en production (retour du propriétaire, '
                  '07/12/2026) : il avait pris un indicateur indirect pour la source de vérité, présenté une liste '
                  'comme sûre sans la confronter aux cas cités par l’utilisateur, puis, sur un seul contre-exemple, '
                  'changé le critère de toute la liste et aggravé l’erreur. Nos deux assistants ont désormais une '
                  'consigne commune : écrire l’objet et le critère avant de chercher, prendre la colonne qui porte '
                  'l’information, vérifier les cas témoins (liste « provisoire » tant qu’un cas échoue), instruire un '
                  'contre-exemple avant de tout changer, montrer ajoutés / retirés lors d’une correction, séparer '
                  'prouvé et déduit.',
         prerequis='tests/test_suivi_direct.py (consigne présente dans les deux profils) ; à évaluer en ligne sur '
                   'une question de liste avec cas témoins.', effort='—'),
    dict(id='F73', statut='Fait', titre='Assistant : suivi en direct de son travail, bouton Arrêter',
         pourquoi='Retour du propriétaire (07/12/2026), d’après l’outil qu’il utilise en entreprise : pendant que '
                  'l’assistant travaille, on ne voyait qu’une ligne. Le panneau dit maintenant ce qu’il fait '
                  '(« Je consulte : registre des anomalies. »), compte ses consultations par famille (requêtes SQL, '
                  'référentiels, moteur), liste chaque étape avec ce qui a été demandé, le nombre d’éléments reçus et '
                  'la durée, montre l’étape en cours et rappelle que tout est en lecture seule. « Arrêter » coupe la '
                  'réponse : la question est marquée arrêtée, l’historique envoyé au modèle revient à l’état '
                  'd’avant, ce qui a déjà été consulté reste visible et le coût engagé reste compté. Dessin propre à '
                  'l’application. Le nombre d’éléments reçus lit la liste principale de chaque outil (il affichait « 0 élément » pour les indicateurs et la recherche de rapport, et comptait les colonnes d’une requête SQL).',
         prerequis='tests/test_suivi_direct.py (phrase du moment, compteurs, échappement, question arrêtée, nombre d’éléments).',
         effort='—'),
    dict(id='F72', statut='Fait', titre='Assistant Catalogue : aperçu dès la réponse, même quand il hésite ; plus de liens recopiés',
         pourquoi='Retour du propriétaire (07/12/2026), sur une vraie question : trois pistes proposées mais aucun '
                  'aperçu (il fallait cliquer sur une piste, rien ne le disait), et des « Lien : ?page=catalogue… » '
                  'non cliquables, vers une page désormais réservée. La piste la plus probable s’ouvre d’office, '
                  'présentée « à vérifier », surlignée ; un clic ouvre une autre piste. L’outil ne donne plus de lien '
                  'à l’assistant, et ses consignes lui interdisent d’en écrire.',
         prerequis='tests/test_catalogue_prive.py (aperçu sans clic, changement de piste) ; '
                   'tests/test_catalogue_rapports.py (pas de lien dans la réponse de l’outil).', effort='—'),
    dict(id='F71', statut='Fait', titre='Une seule adresse publique ; la seconde application est supprimée',
         pourquoi='Décision du propriétaire (07/12/2026) : les deux applications Streamlit affichaient le même code, '
                  'mais demandaient deux jeux de secrets, deux adresses de retour Google et deux redémarrages ; la '
                  'plupart des incidents des 06 et 07/12 (secrets, clé refusée, redirect_uri_mismatch) venaient de ce '
                  'doublon. On garde l’adresse connue des visiteurs (appassurancepy-…, point d’entrée '
                  'streamlit_assurance.py) ; la vérification horaire ne surveille plus que celle-ci. Connexion Google '
                  'vérifiée sur cette adresse : page de connexion Google sans erreur.',
         prerequis='À faire par le propriétaire : supprimer l’application qdd-solvabilite2-… sur Streamlit, retirer '
                   'son adresse de retour dans la console Google.', effort='—'),
    dict(id='F70', statut='Fait', titre='Clé d’API refusée : message simple au visiteur et bascule en mode démo',
         pourquoi='Retour du propriétaire (07/12/2026) : le visiteur lisait « Clé d’API refusée : vérifiez le secret '
                  'ANTHROPIC_API_KEY », message technique qui ne l’aide pas. Il lit désormais « L’assistant en direct '
                  'est momentanément indisponible… » ; le détail va au journal du serveur (Manage app) et à l’espace '
                  'développement. Après un refus, la page passe en mode démo (réponses préparées) pour tous les '
                  'visiteurs, sans rappeler le service ; une nouvelle clé dans les secrets rouvre le direct (seule une '
                  'empreinte de la clé est gardée, en mémoire). Erreur 5xx : « service surchargé ou en panne ».',
         prerequis='tests/test_assistant_qdd.py ; vérifié sur un serveur avec une clé invalide : message simple, '
                   'mode démo, aucune mention de clé.', effort='—'),
    dict(id='F69', statut='Fait', titre='Noms en clair des segments à l’écran ; codes gardés dans les identifiants',
         pourquoi='Décision du propriétaire (06/12/2026) : « RC décennale », « Dommages-ouvrage », « Flottes auto » '
                  'au lieu de RC_DECENNALE… Une seule source (noms_clair.py) pour la Synthèse, les Relances et leurs '
                  'messages, le diagnostic, les Lignes en anomalie, les Règles, les Contrôles, les Anomalies, le '
                  'Guide, le dossier de comité (Markdown et PDF) et la fiche des rapports. Restent en code : '
                  'identifiants de données (provisions_sinistres_RC_DECENNALE, à côté de leur libellé), fichiers '
                  'téléchargés, exports Excel, SAS et Qlik, pour rester identiques d’un outil à l’autre. L’assistant '
                  'écrit aussi les segments en clair et ne renvoie plus vers la page Catalogue, réservée.',
         prerequis='tests/test_noms_clair.py : aucun code de segment à l’écran sur 7 pages (textes, listes, '
                   'tableaux hors identifiants).', effort='—'),
    dict(id='F68', statut='Fait', titre='Après une mise à jour en ligne, tout le code est relu ensemble',
         pourquoi='Incident du 06/12/2026, juste après la publication de F66-F67 : le serveur en ligne a relu la page '
                  'principale mais gardé l’ancien module d’accès en mémoire ; ImportError pour tous les visiteurs '
                  'jusqu’au « Reboot app ». Désormais, en tête de chaque exécution, si un fichier du projet a changé '
                  'depuis son chargement (ou depuis le démarrage du serveur), tous les modules du projet sont relus et '
                  'les caches vidés. Le code publié n’était pas en cause (au_menu était bien dans acces.py).',
         prerequis='tests/test_rechargement.py ; épreuve sur un vrai serveur Streamlit : incident reproduit sans la '
                   'protection, page affichée avec ; premier déploiement rejoué (serveur lancé sur l’ancien code '
                   'publié, puis mise à jour) : nouveau code affiché sans « Reboot app ». Repère : l’heure de '
                   'démarrage du serveur, pas celle du premier import (qui laissait passer ce cas).', effort='—'),
    dict(id='F67', statut='Fait', titre='Aide du pied de page dans une fenêtre, sans quitter la page en cours',
         pourquoi='Retour du propriétaire (06/12/2026) : un clic sur Mode d’emploi, Guide ou Glossaire en pied de '
                  'page envoyait sur une autre page, et l’on perdait ce que l’on faisait (filtres, défilement). '
                  'L’aide s’ouvre maintenant par-dessus la page ; un bouton « Ouvrir la page complète » reste '
                  'disponible ; le lien vers la page où l’on se trouve n’est plus proposé.',
         prerequis='tests/test_pied_page.py (fenêtre ouverte, page en cours inchangée, sur trois pages).',
         effort='—'),
    dict(id='F66', statut='Fait', titre='Catalogue des rapports retiré du menu des visiteurs ; la fiche du rapport '
                                        's’affiche dans la conversation',
         pourquoi='Décision du propriétaire (06/12/2026) : dans une entreprise, on cherche un rapport en le '
                  'demandant à l’Assistant Catalogue, pas en parcourant une liste. Sous la réponse, la fiche du '
                  'rapport trouvé : paramètres reconnus préremplis et modifiables, aperçu des 10 premières lignes, '
                  'fichier complet à télécharger. Le rapport est exécuté par l’application sur la base, sans jeton : '
                  'l’IA ne recopie pas les lignes, ce qui tient même pour un gros volume. Si la recherche hésite, '
                  'les pistes sont proposées en boutons. Une valeur de la question que le rapport ne sait pas filtrer '
                  '(ex. segment pour SIN-01) est signalée au lieu de laisser croire le fichier filtré. Le lien venu '
                  'de l’assistant ouvre la fiche seule ; la page complète reste dans l’espace développement.',
         prerequis='tests/test_catalogue_prive.py (menu, lien, fiche dans la conversation, pistes, trace de l’outil, '
                   'valeur non filtrable).', effort='—'),
    dict(id='F65', statut='Fait', titre='En ligne, un code d’accès absent ferme les pages privées ; Vérification SAS devient privée',
         pourquoi='Incident du 06/12/2026 : les secrets Streamlit ont été vidés (cause non établie : rien dans le '
                  'code ni le dépôt). Sans CODE_DEV, l’application ouvrait toutes les pages privées aux visiteurs '
                  '(Feuille de route, Ressources, Statistiques, paramètres de la méthode). Désormais, en ligne '
                  '(Streamlit Community Cloud), un code absent les garde cachées et le menu « Espace développement » '
                  'dit quel secret manque ; sur un poste de développement et dans les tests, rien ne change. '
                  'Vérification SAS rejoint les pages privées (décision du propriétaire : preuve technique, sans '
                  'intérêt pour l’utilisateur). Sauvegarde des secrets : dans un gestionnaire de mots de passe du '
                  'propriétaire, jamais dans l’application ni dans le dépôt.',
         prerequis='tests/test_acces.py (en ligne sans code : pages privées cachées, message dans le menu).',
         effort='—'),
    dict(id='F64', statut='Fait', titre='Plan d’action prioritaire en haut de la page Relances ; Synthèse inchangée',
         pourquoi='Retour d’une bêta-testeuse (« beaucoup d’infos mais pas clair ») puis du propriétaire '
                  '(04-06/12/2026). Deux refontes de la Synthèse ont été essayées puis écartées (ordre AIDA, puis '
                  '« trois questions » avec un plan d’action) : l’application n’est pas un produit à vendre, une '
                  'synthèse de pilotage n’a pas à porter autant de texte, et le plan d’action a sa place là où l’on '
                  'décide qui relancer. La Synthèse reste la version publiée (points critiques hors seuil visibles). '
                  'La page Relances commence par « Par où commencer » : pour chaque donnée critique hors tolérance, '
                  'l’action la plus légère qui rend ses contrôles conformes (gain.plan_prioritaire : refaire s’il '
                  'suffit, sinon corriger ; recalcul cumulé par le moteur sur une copie), son responsable, '
                  'l’échéance du registre et son effet (97,49 % → 99,30 %, 0 donnée hors tolérance), puis les QRT '
                  'à rectifier ; les autres points restent listés par responsable.',
         prerequis='tests/test_plan_action.py et tests/test_gain.py (plan prioritaire : 3 actions, gains par étape '
                   'qui s’additionnent).', effort='—'),
    dict(id='F63', statut='Fait', titre='Palette B : bleu nuit, fond blanc cassé, accent sarcelle',
         pourquoi='Retour « trop bleu » d’une bêta-testeuse (04/12/2026) : quatre palettes comparées en images, B '
                  'choisie par le propriétaire le 05/12/2026. Bleu nuit gardé pour le menu (confiance, sérieux), '
                  'fond blanc cassé chaud #f6f4ef au lieu du gris bleuté, accent sarcelle #0e5a69 pour les '
                  'boutons, la page active, les liens et le trait d’en-tête ; en sombre, sarcelle claire #4fb8c4. '
                  'Rouge, orange et vert inchangés : ils restent réservés aux statuts. Contrastes mesurés : '
                  'sarcelle sur fond 7,1:1, blanc sur sarcelle 7,8:1, sarcelle claire sur fond sombre 7,5:1 '
                  '(seuil WCAG AA 4,5:1). Même jour, à la demande du propriétaire : aucune phrase de promesse dans '
                  'l’en-tête, et plus de mention de l’offre ni du poste dans les textes visibles (Visite, Guide).',
         prerequis='Captures clair et sombre, bureau et téléphone, montrées avant publication.', effort='—'),
    dict(id='F62', statut='Fait', titre='Retours bêta-testeuse, lot 1 : choix des assistants visible, pied de page unique avec charte',
         pourquoi='Retours d’une bêta-testeuse (04/12/2026) : le choix de l’assistant passait inaperçu (menu '
                  'déroulant) ; l’aide revenait à plusieurs endroits et devait aller « tout en bas, avec la charte '
                  'et les mentions ». Fait : deux cartes côte à côte en haut de la page des assistants (l’ouverte '
                  'encadrée, l’autre avec « Ouvrir »), titre d’accueil reformulé en question pour ne plus répéter '
                  'le nom trois fois, colonne vide des conversations retirée sur téléphone (un grand blanc '
                  'restait au-dessus des cartes) ; pied de page identique sur toutes les pages : mode d’emploi, '
                  'guide, glossaire, sécurité, à propos et charte d’utilisation (données fictives, fichiers '
                  'joints, réponses de l’IA, envoi à l’API, avis, connexion), chaque phrase décrivant ce que fait '
                  'le code. Les mentions légales au sens strict (hébergeur, adresse) restent à décider par le '
                  'propriétaire.',
         prerequis='tests/test_pied_page.py : liens vers des pages existantes, charte fidèle au code (avis sans nom '
                   'ni adresse), traductions, pied présent et cliquable ; tests/test_assistant_qdd.py : cartes de '
                   'sélection.', effort='—'),
    dict(id='E51', statut='En attente de décision', titre='Données fictives : ISIN redessiné à chaque arrêté',
         pourquoi='Défaut trouvé en préparant l’exercice E14 (10/12/2026) : comparer qrt_s0602 du 30/06 au 30/09/2026 '
                  'sans liste de variables montre que l’ISIN fictif de chaque actif change à chaque arrêté, alors qu’un '
                  'ISIN est stable dans la réalité. Sans effet sur la note ni sur les 59 valeurs SAS (aucun contrôle ne '
                  'compare l’ISIN d’un arrêté à l’autre), mais irréaliste pour un exercice de comparaison. Le corriger '
                  'change les données générées et peut-être le contrôle C08 : décision du propriétaire attendue.',
         prerequis='Si oui : ISIN tiré une fois par actif, autres tables identiques au bit près, valeurs de référence '
                   'revérifiées, CSV SAS régénérés.', effort='Moyen'),
    dict(id='E50', statut='En attente de décision', titre='Garder le site public éveillé : changer de déclencheur',
         pourquoi='Constat du 09/12/2026 : la vérification horaire (verification_site.yml) réussit, mais GitHub ne lance '
                  'ses tâches programmées qu’environ deux fois par jour (écarts relevés de 9 h 18 à 14 h 36, dont '
                  '12 h 19 le 08/12), au-delà des 12 heures de veille de Streamlit. Le script n’est pas en cause, le '
                  'déclencheur si. Essai en cours (propriétaire) : l’assistant Muse de Meta, chargé de visiter le site de '
                  'temps en temps ; on juge sur pièces. Sinon, solution proposée : un service de tâches planifiées '
                  '(cron-job.org) lance la vérification « à la demande » toutes les 4 heures, avec une clé GitHub '
                  'limitée à ce dépôt, au seul droit Actions, avec date d’expiration, jamais dans le dépôt ni le chat '
                  '(environ 540 minutes d’Actions par mois). Option incertaine : simple appel de l’adresse sans '
                  'navigateur (UptimeRobot), dont on ignore s’il compte comme une visite. Dans tous les cas, chaque '
                  'publication redémarre l’application : lancer la vérification juste après une mise en ligne.',
         prerequis='Bilan de l’essai du propriétaire (le site s’est-il endormi ?), puis décision.', effort='Faible'),
    dict(id='E49', statut='En cours', titre='Prise de poste : partir du métier, pas de l’outil (rappel, à alimenter)',
         pourquoi='Note du propriétaire (08/12/2026), à relire en cas d’égarement. '
                  'A. Questions à poser au responsable dès l’arrivée : '
                  '1) Quelles anomalies remontent aujourd’hui, que fait-on mal ou que peut-on améliorer dans le '
                  'service ? 2) Quels contrôles et retours de l’ACPR, sur quels points l’organisme est-il le plus '
                  'souvent pénalisé ? 3) Une autre question, oubliée : à compléter. Pistes : quelles échéances '
                  'comptent (clôture, remise des QRT), qui sont les interlocuteurs métier, quels outils et accès, '
                  'qu’attend-il de moi dans les premiers mois ? '
                  'B. Principes : 1) S’assurer d’abord que le métier est partant ; un outil construit seul dans son '
                  'coin, sans adhésion, ne sert pas. 2) S’asseoir avec le métier, demander ce qu’il cherche '
                  'concrètement et comment l’aider, puis construire à partir de là. 3) Lui montrer souvent ce qui '
                  'avance et recueillir ses retours : il garde un regard permanent sur le travail. 4) La '
                  'communication est primordiale. 5) L’humain compte autant que la technique, y compris pour '
                  'évoluer plus tard. '
                  'C. Ajouts proposés : commencer par un irritant concret et le régler vite, plutôt qu’un grand '
                  'projet ; comprendre pourquoi l’existant est fait ainsi avant de proposer un changement ; '
                  'présenter l’Atelier QDD comme un support de discussion, pas comme la solution ; un compte rendu '
                  'court après chaque échange (décisions, prochaines étapes) ; aucun chiffre avancé sans vérification ; '
                  'les données réelles restent dans le système de l’entreprise, jamais dans ce dépôt ni cette '
                  'application publique.',
         prerequis='À alimenter au fil des premières semaines (réponses obtenues, besoins exprimés par le métier). '
                   'Ne jamais y nommer l’employeur ni y recopier une donnée interne.', effort='—'),
    dict(id='E48', statut='En attente de décision', titre='Retours bêta-testeuse, suite : mesure d’usage, profil de l’assistant',
         pourquoi='Mêmes retours (04/12/2026), public cible fixé par le propriétaire : équipe actuariat et manager. '
                  '1) Synthèse : gardée ; plan d’action déplacé sur Relances (F64). '
                  '2) « Trop '
                  'bleu » : fait, palette B (F63). 3) '
                  'Mesure d’usage sans cookie ni donnée personnelle : pages vues (nom de page, heure, langue) dans '
                  'la base Neon déjà utilisée pour les avis, un clic « Cette page vous a aidé ? » par page, et un '
                  'test en 5 tâches chronométré avec les bêta-testeurs. 4) Profil de l’assistant (actuaire, manager, '
                  'data) qui adapte le ton, sans rien conserver ; la personnalisation avec les données de '
                  'l’entreprise reste à étudier (confidentialité). Hors périmètre : une application de '
                  'recouvrement client (idée notée, projet distinct).',
         prerequis='Choix de la palette sur images, puis Synthèse sur la palette choisie ; retour détaillé de la '
                   'bêta-testeuse attendu le week-end du 05/12/2026.', effort='Moyen'),
    dict(id='F61', statut='Fait', titre='Réflexion des assistants réservée à l’espace développement, et en français',
         pourquoi='Retour d’un bêta-testeur (04/12/2026), jugé pertinent : l’onglet « Réflexion » (résumé du '
                  'raisonnement fourni par le modèle) et son aperçu pendant la réponse déroutaient un visiteur et '
                  'arrivaient en anglais. Ils ne s’affichent plus que dans l’espace développement, où ils servent à '
                  'comprendre une erreur. Les deux assistants sont invités à réfléchir en français : c’est une '
                  'consigne, non une traduction, donc un résumé peut encore arriver en anglais (à vérifier en ligne). '
                  'Une traduction par un second appel au modèle doublerait le coût de la réflexion, pour un écran '
                  'que seul le développeur voit.',
         prerequis='tests/test_assistant_qdd.py : onglet absent pour un visiteur, présent dans l’espace '
                   'développement ; consigne présente dans les deux assistants.', effort='—'),
    dict(id='F60', statut='Fait', titre='Catalogue des rapports (démonstration de E44) : la page trouve le rapport et son lien d’export',
         pourquoi='Suite de E44 (03/12/2026). Page « Catalogue des rapports » (Pilotage QDD) et outil de l’assistant '
                  '« chercher_rapport ». 22 rapports fictifs rangés par dossier ; le catalogue est construit en exécutant '
                  'leurs requêtes : colonnes, tables lues et paramètres viennent de la source, pas d’une saisie à la main. '
                  'On décrit ce qu’on cherche ; la page propose au plus 3 rapports, reconnaît les valeurs (segment, mois, '
                  'code activité, montant) et pré-remplit les paramètres ; le lien ne sort que du catalogue. Si un mot de '
                  'la question n’existe dans aucun rapport (« contrats résiliés d’un bailleur »), elle le dit au lieu '
                  'd’inventer un lien. Fiabilité mesurée, protocole en trois jeux de questions : réglage 25 sur 26 sûres '
                  'et justes ; contrôle 7 sur 12 ; test mis de côté, passé une seule fois sans retouche, 11 sur 14 sûres '
                  'et justes, 14 sur 14 avec le bon rapport parmi les 3 pistes, 0 erreur sûre. Un premier jeu de test '
                  'avait donné 6 sur 12 avec 2 erreurs sûres : corrigé par des règles générales (ex-æquo, synonymes '
                  'trop larges retirés), puis remesuré sur un jeu neuf.',
         prerequis='tests/test_catalogue_rapports.py : catalogue construit depuis les requêtes, paramètre obligatoire '
                   'refusé, liens pré-remplis, aucun faux lien, mesures des trois jeux et 0 erreur sûre.', effort='—'),
    dict(id='F59', statut='Fait', titre='Synthèse aérée : colonne « Actions » en haut à droite, barre de la note retirée',
         pourquoi='Demande du propriétaire (03/12/2026), sur le modèle d’un tableau de bord qu’il utilise : les accès '
                  'rapides et les exports, auparavant en bas de page, sont regroupés en haut à droite. Sans doublon '
                  'avec le menu de gauche : les 3 exports, puis « Comprendre les chiffres » (rangé dans la '
                  'Documentation, absent du menu de l’atelier). La barre de la note est retirée : elle répétait la note, '
                  'l’objectif et N-1 déjà écrits, sur une échelle agrandie qui demandait une explication. La phrase '
                  '« +0,39 pt au-dessus de l’objectif, mais… » est conservée : un objectif atteint ne vaut pas feu vert. '
                  'Badge « démonstration » : neutre avec une pastille bleu canard (proposition B choisie), le jaune '
                  'faisant penser à une alerte.',
         prerequis='tests/test_streamlit.py : liens de la colonne, plus de section d’exports en bas.', effort='—'),
    dict(id='F58', statut='Fait', titre='Synthèse : « dont graves », « dont échéance dépassée » et tableau croisé',
         pourquoi='Retour du propriétaire (03/12/2026) : 5 graves + 3 en retard = 8, pour 7 anomalies ouvertes. Les '
                  'tuiles sont deux filtres sur les mêmes anomalies : 2 sont graves et en retard. Les tuiles '
                  's’intitulent désormais « dont… », en retrait sous les anomalies ouvertes, et un tableau croisé '
                  '(gravité × échéance à la date d’arrêté), replié sous « Voir la répartition », montre le recouvrement : '
                  'ses cases font 7.',
         prerequis='tests/test_synthese.py : marges du tableau = tuiles, cases = 7.', effort='—'),
    dict(id='F57', statut='Fait', titre='Réponses préparées reprises dans la conversation',
         pourquoi='Retour d’usage du propriétaire (02/12/2026) : après une réponse préparée qui propose plus de détails, '
                  'un « oui » arrivait au modèle sans cette réponse, et il demandait « oui à quoi ? ». La réponse '
                  'préparée entre maintenant dans la conversation, comme un échange : elle est affichée dans le fil et '
                  'envoyée au modèle avec la question suivante. Elle reste sans coût, ne compte pas parmi les questions '
                  'gratuites, n’a ni pouce ni bouton « Régénérer ». En mode démo, rien ne change.',
         prerequis='tests/test_assistant_qdd.py : faux client, « Oui » envoyé avec la question et la réponse préparées.',
         effort='—'),
    dict(id='F56', statut='Fait', titre='Requêtes SQL des règles réservées à l’espace développement',
         pourquoi='Demande du propriétaire (02/12/2026) : sur la page Règles de contrôle, le visiteur lit le mode '
                  'opératoire en clair ; les requêtes SQL du contrôle et des lignes en anomalie ne s’affichent que dans '
                  'l’espace développement. Le code reste public sur GitHub.',
         prerequis='tests/test_acces.py.', effort='—'),
    dict(id='F55', statut='Fait', titre='Fiche « pourquoi certains contrôles ne comptent pas dans la note »',
         pourquoi='Demande du propriétaire (02/12/2026) : documenter la règle comme la fiche de l’assistant. En haut '
                  'de la page Règles de contrôle, en trois étapes : comment se calcule la note d’une donnée, le piège '
                  'de la moyenne (l’élève à 4/20 en maths), la règle retenue (états QRT et flux aval suivis à part), '
                  'et pourquoi ces contrôles restent importants pour Solvabilité 2. La note « si on les comptait » est '
                  'recalculée par le moteur, pas écrite à la main. Terme ajouté au glossaire.',
         prerequis='tests/test_fiche_hors_note.py : 97,49 % contre 97,95 %, 2 contre 1 donnée hors tolérance.',
         effort='—'),
    dict(id='F54', statut='Fait', titre='Contrôles des flux aval : toutes les zones de risque couvertes (E18)',
         pourquoi='Cinq contrôles sur les étapes qui n’en avaient aucun : R07 primes entrepôt → outil SCR (F04), R08 '
                  'best estimate provisionnement → outil SCR (F09, saisie manuelle), R09 relevé dépositaire → outil SCR '
                  '(F13, donnée externe), C11 date de survenance gestion → entrepôt (F05), C12 triangle entrepôt → '
                  'provisionnement (F06). Couverture 25 → 33 sur 33, les 8 anomalies « Couverture » se ferment. R08 trouve '
                  'aussitôt un défaut : en N, l’outil SCR garde le best estimate DO du trimestre précédent (−6,6 %). '
                  'Décision du propriétaire : ces contrôles sont hors note (comme les états QRT), sinon leurs bons '
                  'résultats faisaient monter la note sans qu’aucun défaut soit corrigé.',
         prerequis='Données existantes identiques au bit près ; note, objectif et 2 données hors tolérance inchangés ; '
                   '14 valeurs attendues SAS changées. À faire : relancer lancer_qdd.sas sur SAS OnDemand.', effort='—'),
    dict(id='F53', statut='Fait', titre='Ressources du projet et merci visible sous la réponse',
         pourquoi='Page « Ressources du projet » (espace développement) : toutes les consoles et outils qui font tourner '
                  'l’application (Streamlit, GitHub, Google, Neon, Anthropic, SAS, pages publiques) et la liste des '
                  'actions à faire ; aucun secret. Assistant : le « Merci ! » s’affiche en vert à l’endroit du pouce, '
                  'au lieu d’une notification en haut de l’écran, peu visible.',
         prerequis='—', effort='—'),
    dict(id='F52', statut='Fait', titre='Fiabilité du site : bibliothèques figées, vérification toutes les 4 heures',
         pourquoi='Incident du 02/12/2026 : le site ne démarrait plus après une publication (psycopg[binary] sans '
                  'version compilée pour Python 3.14, celui du serveur), puis la connexion à la base échouait '
                  '(pg8000 1.31.2 incompatible avec scramp 1.5). Corrigés (pg8000 1.31.7) ; toutes les bibliothèques '
                  'sont désormais figées (vérifié sous Python 3.12, 3.13 et 3.14) ; tests GitHub sous Python 3.14 ; '
                  'vérification du site toutes les 4 heures par GitHub Actions (le garde éveillé : veille après 12 h sans '
                  'visite selon Streamlit ; e-mail seulement en cas d’erreur) ; '
                  'diagnostic de la base dans la page des statistiques.',
         prerequis='Changer une version volontairement : la modifier, lancer les tests, publier.', effort='—'),
    dict(id='F51', statut='Fait', titre='Assistant : avis des visiteurs et statistiques de satisfaction',
         pourquoi='Mesurer la qualité réelle de l’assistant. Sous chaque réponse : pouce levé ou baissé, message '
                  '« Merci ! », raisons et commentaire facultatifs (inspiré des assistants grand public). Avis '
                  'anonymes conservés dans une base Neon en Europe ; le rôle de l’application ne peut qu’ajouter et '
                  'lire. Page « Statistiques de l’assistant » réservée à l’espace développement : satisfaction, '
                  'raisons, thème de la question (déduit des consultations, sans garder le texte), évolution par semaine, '
                  'commentaires, export. Confidentialité et page Sécurité à jour.',
         prerequis='DATABASE_URL dans les secrets Streamlit (rôle app_atelier).', effort='—'),
    dict(id='F50', statut='Fait', titre='Exécution SAS versionnée : 59 valeurs sur 59',
         pourquoi='Chaîne SAS relancée sur SAS OnDemand le 01/12/2026 (SAS 9.4M9) : 59 valeurs sur 59, 0 écart. Le '
                  'fichier est dans resultats_sas/ ; la page Vérification SAS recalcule les écarts côté Python et la '
                  'page « À propos » l’annonce. Origine de l’écart résiduel de 3,6e-7 sur la variation trouvée : '
                  'l’INTO de PROC SQL écrivait la note au format BEST8. (6 décimales) ; corrigé (format=best32.).',
         prerequis='La correction du format sera visible à la prochaine exécution SAS (écart attendu de l’ordre de '
                   '1e-9) ; le résultat actuel reste valable.', effort='—'),
    dict(id='F49', statut='Fait', titre='Sinistralité grave : les gros dossiers vérifiés un par un',
         pourquoi='Mission « sinistralité grave » : au-delà d’un seuil de provision (500 000 € par défaut, '
                  'réglable), chaque dossier est vérifié avec les contrôles de l’application (C04 à C07, repris de '
                  '« Lignes en anomalie ») et des vérifications propres aux gros dossiers (entrepôt ligne à ligne, '
                  'déclaration après l’arrêté, règlements négatifs) ; part des provisions, concentration, responsable '
                  'de chaque constat, export. Fiche en tête de page. Campagne N : 188 dossiers graves, 27 % des '
                  'provisions, 13 en anomalie.',
         prerequis='Suivi d’un arrêté à l’autre écarté : les données fictives tirent les montants '
                   'indépendamment à chaque arrêté. Hors note QDD.', effort='—'),
    dict(id='F48', statut='Fait', titre='Application plus légère : ouverture sur la Synthèse, espace développement',
         pourquoi='Retour d’un visiteur (« ça fait portfolio », « c’est chargé »). L’application s’ouvre sur la '
                  'Synthèse ; la présentation devient « À propos du projet », en bas du menu et en pied de chaque '
                  'page. Espace développement (code dans les secrets Streamlit) : feuille de route, Se former, '
                  'Technique (dont Sécurité), paramètres de la méthode, coûts et jauge de l’assistant, modèle, '
                  'budget, fournisseur et nouveautés de sa fiche cachés aux visiteurs.',
         prerequis='CODE_DEV dans les secrets Streamlit, posé par le propriétaire ; sans lui, tout reste visible. '
                   'Le dépôt du code reste public.', effort='—'),
    dict(id='F47', statut='Fait', titre='Assistant : connexion Google facultative, 3 questions sans compte',
         pourquoi='Décision du 29/11/2026 : tout le site et les réponses préparées restent ouverts sans compte ; '
                  'l’assistant en direct se limite à 3 questions par visite, puis propose la connexion Google '
                  '(connexion intégrée de Streamlit) ; connecté, le budget de la visite s’applique. Aucune donnée de '
                  'compte conservée par l’application.',
         prerequis='Identifiant Google et section [auth] dans les secrets Streamlit, posés par le propriétaire ; sans '
                   'eux, pas de bouton de connexion et la limite de 3 questions s’applique.', effort='—'),
    dict(id='F46', statut='Fait', titre='Synthèse : barre de la note à échelle agrandie signalée',
         pourquoi='Remarque du propriétaire : 95 à 100 % sur toute la largeur grossissait des écarts de quelques '
                  'dixièmes. Barre raccourcie, mention « échelle agrandie », coupure au début et explication au '
                  'survol ; aucun chiffre changé.', prerequis='—', effort='—'),
    dict(id='F45', statut='Fait', titre='Page d’accueil « En 1 minute » : le projet et son auteur',
         pourquoi='Première page du site : l’auteur et le poste visé, le problème en une phrase, ce que fait '
                  'l’application (chiffres lus dans le moteur), parcours de 60 secondes, missions du poste en cartes '
                  '(reprises du guide), fiche du projet en PDF, lien LinkedIn ; en français et en anglais. Forme de la '
                  'fiche de l’assistant et de la feuille de route.',
         prerequis='Ligne SAS chiffrée affichée seulement quand un résultat d’exécution est versionné (E35).',
         effort='—'),
    dict(id='F44', statut='Fait', titre='Sécurité, assistant plus court et pour débutants',
         pourquoi='Page « Sécurité et passage en entreprise » (ce qui protège le site public, ses limites, tableau '
                  'de la version entreprise ; limites de l’assistant lues dans son code). Assistant : réponses de 150 mots au plus par défaut, détail sur demande ; exemples '
                  'pensés pour un visiteur qui ne connaît ni l’assurance ni la qualité des données.',
         prerequis='Tests sur la page.', effort='—'),
    dict(id='F43', statut='Fait', titre='Assistant : réponses préparées et mode démo ; feuille de route en colonnes',
         pourquoi='Étape 1 de la refonte (audit du 28/11/2026). Cinq réponses réelles de l’assistant, enregistrées et '
                  'revérifiées, se lisent sans aucun appel ni coût. Mode démo sans clé, ou si le propriétaire met '
                  'ASSISTANT_MODE = "demo" dans les secrets Streamlit : il coupe le direct sans toucher au code ; le '
                  'direct reste ouvert tant que la connexion des utilisateurs (E14) n’existe pas. Feuille de route : '
                  'colonnes par statut, détail replié, livraisons dans un tableau.',
         prerequis='Test : faux client qui échoue s’il est appelé en mode démo.', effort='—'),
    dict(id='E47', statut='En attente de décision', titre='Audit design et produit : identité, ergonomie, positionnement, mesure',
         pourquoi='Article partagé par une bêta-testeuse (04/12/2026), six piliers pour une application crédible. Retenu '
                  'pour un outil professionnel sérieux : 1) identité visuelle : bleu marine (confiance) déjà dominant, '
                  'règle 60-30-10 à vérifier écran par écran ; contraste mesuré le 04/12/2026, toutes les paires '
                  'principales au-dessus du seuil WCAG AA de 4,5:1 (texte 15,1:1, gris secondaire 5,2:1, bouton bleu '
                  '6,4:1), à figer dans un test ; 2) ergonomie : une action principale par page, choix limités '
                  '(menu), cohérence des codes visuels ; 3) positionnement : cible, promesse et preuve en une phrase '
                  'sur l’Accueil ; 4) charte éditoriale écrite (ton, mots, chiffres toujours sourcés) ; 5) au lieu de '
                  'chiffre d’affaires, des indicateurs d’usage : coût par réponse, satisfaction (avis déjà en base), '
                  'questions orientées, pages vues ; 6) leviers comportementaux limités à ce qui aide l’utilisateur '
                  '(progression dans Se former), sans fausse urgence. Écarté : tarification, publicité, CAC/LTV/MRR, '
                  'AIDA commercial : l’application n’est pas vendue.',
         prerequis='Décisions du propriétaire : cible prioritaire, promesse en une phrase, mesure d’audience ou non '
                   '(consentement et page de confidentialité si oui). Puis : test de contraste automatique, '
                   'audit page par page avec captures, charte dans la Documentation.', effort='Moyen'),
    dict(id='E46', statut='En cours', titre='Deux assistants spécialisés : Assistant QDD et Assistant Catalogue',
         pourquoi='Idée du propriétaire (04/12/2026) : un assistant par spécialité, choisi en haut de la page. '
                  'L’Assistant QDD traite la campagne (note, contrôles, anomalies, relances, ACPR, diagnostic) ; '
                  'l’Assistant Catalogue trouve où est une donnée (rapport et lien d’export, table, système, flux). '
                  'Chacun connaît la mission de l’autre : une question qui relève de l’autre lui est transmise par un '
                  'bouton, la question déjà posée, sans la retaper. Un seul moteur (garde-fous, budget, historique, '
                  'export communs), deux profils : moins d’outils et des consignes plus courtes, donc moins de '
                  'confusions (l’évaluation du 03/12/2026 avait donné un comptage à la place d’un rapport), un coût '
                  'plus bas et une mesure de fiabilité par assistant.',
         prerequis='Étape 1 faite (04/12/2026) : deux profils (consignes, outils : 16 pour l’Assistant QDD, 5 pour '
                   'l’Assistant Catalogue), outil « orienter_vers_assistant » limité à l’autre assistant, outil hors '
                   'profil refusé, orientation transmise à la page ; testé avec un faux client. Étape 2 faite '
                   '(04/12/2026) : sélecteur « Mes assistants » en haut de la page, accueil et exemples propres à '
                   'chaque assistant, une conversation par assistant, bouton « Poser à l’Assistant … » qui ouvre '
                   'l’autre assistant et lui pose la question (testé de bout en bout avec un faux client). Évaluation '
                   'en ligne du 04/12/2026, 4 questions sur 4 réussies : export posé à l’Assistant QDD et note posée '
                   'à l’Assistant Catalogue orientés vers l’autre, sans réponse à sa place ; contrats résiliés d’un '
                   'bailleur : « aucun rapport », sans lien, et aucune entrée au dictionnaire (vérifié) ; anomalies '
                   'ouvertes : 7 dont 5 graves, justes, mais doute sur l’inclusion des récurrentes, levé en écrivant '
                   'la relation et la répartition dans l’outil. Étape 3 : questions de référence par assistant et questions posées au '
                   'mauvais assistant, puis évaluation en ligne.', effort='Moyen'),
    dict(id='E45', statut='Plus tard', titre='Revue de la note : points à arbitrer avec le propriétaire',
         pourquoi='Relevés pendant la revue de la note (03/12/2026, étapes 1 à 3), chiffres repris du moteur ; aucune '
                  'règle changée sans accord. 1) Plancher de tolérance : la formule donne des minimums très bas pour '
                  'les données peu sensibles (flottes auto 50,67 %, obligations 79,19 %) ; une donnée à moitié fausse '
                  'serait « Conforme ». Piste : minimum = le plus haut de la formule et d’un plancher (ex. 90 %). '
                  '2) Date de survenance : critique à dire d’expert, elle reçoit par convention la sensibilité moyenne '
                  '(17,27 %), d’où son minimum de 97,10 % ; convention à justifier ou à faire valider. 3) Une donnée '
                  'pèse 52,8 % de la note globale (provisions RC décennale) : voulu (pondération par la sensibilité), '
                  'mais à rendre visible sur la Synthèse. 4) Pénalité de retard : R04 non refait passe de 99,56 % à '
                  '94,59 % (‑5 % par période), plus que son propre défaut ; coefficient à confirmer. 5) Synthèse : '
                  '« Variation depuis N-1 » répète l’évolution déjà affichée sur la ligne de la note.',
         prerequis='Pour chaque point : effet chiffré par le moteur (note, statuts, valeurs attendues SAS) avant '
                   'décision ; règle de méthode écrite dans CLAUDE.md si elle change.', effort='Faible'),
    dict(id='E44', statut='En cours', titre='Catalogue des rapports et des tables : l’assistant donne le bon lien d’export',
         pourquoi='Idée du 03/12/2026, née d’un cas réel : retrouver, parmi des centaines de rapports Reporting '
                  'Services rangés par dossier, celui qui exporte une liste précise, ou la table qui porte une donnée. '
                  'Le problème est la recherche, pas la réponse : un modèle qui « devine » un lien se trompera. '
                  'Recommandé : un catalogue construit automatiquement depuis la source (catalogue du serveur de '
                  'rapports : chemin, description, paramètres, requêtes des jeux de données, donc les tables lues), '
                  'interrogé par un outil de l’assistant qui ne renvoie que des liens présents au catalogue, avec les '
                  'paramètres à saisir, ou « aucun rapport trouvé » plutôt qu’un faux lien. C’est le prolongement du '
                  'dictionnaire et du lignage déjà présents : le dictionnaire dit où est la donnée, le lignage par où '
                  'elle passe, le catalogue quel rapport la restitue (dernier maillon du lignage) ; ensemble, ils '
                  'répondent aussi aux questions de tables et de jointures (accueil des nouveaux collaborateurs). Fiabilité mesurée sur une liste de questions de référence, comme les '
                  'tests de l’assistant. Dans l’application : catalogue fictif uniquement.',
         prerequis='Démonstration faite (F60). Évaluation en ligne du 03/12/2026, question 1 (sinistres '
                   'déclarés en août en DO) : échec, l’assistant a répondu « pas d’export » avec un comptage au lieu '
                   'du rapport SIN-01 ; consigne durcie (catalogue consulté avant tout autre outil), reposée après '
                   'publication : réussite (SIN-01, lien et dates repris de l’outil au caractère près, absence de '
                   'filtre par segment signalée, PROV-01 en autre piste avec son lien exact). Reste : '
                   'refaire l’évaluation en ligne sur les questions de '
                   'test (lien repris de l’outil, « aucun rapport » respecté) ; pour atteindre 90 % sûres et justes, '
                   'enrichir les descriptions plutôt que les règles. En entreprise : '
                   'accord de la DSI, accès en lecture au catalogue, et décision sur l’envoi des métadonnées à un '
                   'modèle externe ou non.', effort='Moyen'),
    dict(id='E43', statut='Plus tard', titre='Limiter le direct d’une visite à l’autre (délai minimum, plafond du jour)',
         pourquoi='Idée du 02/12/2026 : aujourd’hui les 4 questions gratuites (3 jusqu’au 09/12/2026) se comptent par session du navigateur ; '
                  'recharger la page, ouvrir un onglet privé ou effacer les cookies redonne 4 questions. Un délai '
                  'minimum entre deux visites suppose de reconnaître le visiteur : un cookie s’efface, et l’adresse IP '
                  'est une donnée personnelle (à conserver hachée, à déclarer dans la page de confidentialité). '
                  'Recommandé : un plafond de dépense du direct par jour, commun à tous les visiteurs et tenu dans la '
                  'base Neon (somme des coûts du jour) ; une fois atteint, l’assistant passe en réponses préparées '
                  'jusqu’au lendemain. Aucune donnée personnelle, et impossible à contourner en rechargeant la page. '
                  'Le crédit prépayé sans recharge automatique reste le plafond ultime.',
         prerequis='Table des coûts dans Neon (ajout et lecture seulement, comme les avis) ; montant du plafond '
                   'choisi par le propriétaire ; test avec une base factice.', effort='Faible'),
    dict(id='E42', statut='Plus tard', titre='Revue complète de l’application avec le propriétaire',
         pourquoi='Demande du 02/12/2026 : reprendre toute l’application page par page pendant l’attente de '
                  'l’autorisation de travail, pour la comprendre à fond et être autonome avant la prise de poste. '
                  'Commencer par le calcul de la note QDD (sensibilité, tolérance, poids, antériorité, moyenne, '
                  'contrôles hors note), puis noter pour chaque page ce qui plaît, ce qui ne plaît pas et ce qui '
                  's’améliore ; les idées retenues deviennent des lignes de cette feuille de route.',
         prerequis='Une séance courte par jour ; s’appuyer sur « D’où sortent les chiffres » et la Visite de '
                   'l’application. Avancement : note QDD vue jusqu’à l’étape 3 (note globale, note d’une donnée, '
                   'tolérance) le 03/12/2026 ; reste le seuil de 0,5 %, puis les autres pages. Points relevés : E45.', effort='Moyen'),
    dict(id='E41', statut='Plus tard', titre='Boîte à idées et bêta-testeurs volontaires',
         pourquoi='Idée du 02/12/2026 : remercier les visiteurs actifs (par exemple après 2 réponses de l’assistant) et '
                  'leur proposer de partager une idée d’amélioration, anonymement ; recrutement de bêta-testeurs '
                  'seulement sur la base du volontariat (contact laissé par la personne, consentement explicite, page '
                  'de confidentialité à compléter). Pas l’objectif de l’application pour l’instant.',
         prerequis='Décision du propriétaire ; base Neon déjà en place.', effort='Faible'),
    dict(id='E40', statut='Plus tard', titre='Bouton « Espace développement » visible seulement par une adresse',
         pourquoi='Idée du 01/12/2026 : n’afficher le bouton qu’avec l’adresse ?dev=1, pour qu’aucun visiteur ne voie '
                  'l’espace développement. Écartée pour l’instant par le propriétaire : le bouton visible montre le '
                  'sérieux du projet et qu’un travail se poursuit en coulisses ; le code reste exigé dans tous les cas.',
         prerequis='Décision du propriétaire.', effort='Faible'),
    dict(id='E36', statut='Fait', titre='Visite guidée en 2 minutes sur la Synthèse (réalisée : F79)',
         pourquoi='Étape 1c de la refonte : cinq étapes (verdict, vigilance, contrôle bloquant, anomalie et '
                  'responsable, réponse préparée de l’assistant) avec « Passer » et « Suivant ».',
         prerequis='Réutiliser visite.py ; aucun calcul nouveau.', effort='Faible'),
    dict(id='F42', statut='Fait', titre='Revue externe : verdict lisible, preuve SAS recalculée, assistant borné',
         pourquoi='Retour d’une revue externe du site public (28/11/2026), vérifié dans le code. Synthèse : '
                  '« Objectif global atteint, avec réserves » en orange quand des données critiques sont hors '
                  'tolérance ou des points bloquants (aucun chiffre changé). Vérification SAS : écart et verdict '
                  'recalculés côté Python, désaccord avec le verdict écrit par SAS signalé. Assistant : périmètre '
                  'réel de l’Atelier de résolution (C02 et C05) lu dans son code, chaque action rangée en « Dans '
                  'l’application », « Hors application », « À vérifier par le valideur » (il renvoyait vers l’Atelier '
                  'une correction de date de survenance impossible).',
         prerequis='Tests : valeur SAS fausse marquée « OK » détectée ; consigne de l’assistant.', effort='—'),
    dict(id='F41', statut='Fait', titre='Avis QDD sur un projet informatique',
         pourquoi='Mission « intégrer les exigences QDD dans les projets de transformation » et notice ACPR point 18 '
                  '(le responsable QDD évalue le risque porté par les projets ; 41 % le font selon l’enquête 2024, '
                  'n°167 p. 8). On déclare les systèmes ou flux touchés ; la grille se déduit du lignage et de la '
                  'campagne : données critiques, contrôles à rejouer, étapes sans contrôle, états QRT, données '
                  'externes ; niveau de risque par règles écrites, exigences de recette, fiche d’avis en PDF. '
                  'L’avis reste humain.',
         prerequis='Lignage, répertoire et référentiel des contrôles existants ; aucun calcul nouveau.', effort='—'),
    dict(id='F40', statut='Fait', titre='Évaluation réglementaire de l’assistant et corrections des constats ACPR',
         pourquoi='Sept questions posées en ligne le 27/11/2026 (notice, constats, glossaire, question piège, '
                  'conformité ; 0,46 $) : citations de la notice exactes, chiffres de la campagne justes, pas '
                  'd’amende inventée. Corrigé : chaque chiffre des constats porte sa source et sa page (des chiffres '
                  '2022 et 2024 étaient rangés sous le communiqué de 2021, signalé par l’assistant), A07 rectifié '
                  '(48 à 70 % au lieu de 48 à 54 %, graphique 14 de l’enquête 2024) ; texte de la notice lisible dans '
                  'la page Constats ; l’outil de la notice renvoie les constats liés à chaque point.',
         prerequis='Chiffres revérifiés dans les PDF de l’ACPR ; tests sur les sources et les constats liés.',
         effort='—'),
    dict(id='F39', statut='Fait', titre='Fiche de l’assistant enrichie (version 1.5)',
         pourquoi='Sur le modèle des fiches d’agents d’entreprise : temps de réponse et coût mesurés en ligne affichés '
                  'dans « Comment ça marche », capacité réglementaire (notice et constats ACPR), ce qui est envoyé au '
                  'modèle, pastille « Nouveau » sur la dernière livraison ; sigles conservés dans la liste des '
                  'consultations.',
         prerequis='Mesures reprises des évaluations F27 et F28 et vérifiées par les tests.', effort='—'),
    dict(id='F38', statut='Fait', titre='Atelier de résolution : pièce justificative par ligne et import de fichier',
         pourquoi='Chaque ligne corrigée cite sa pièce justificative (obligatoire), reprise dans le scénario et dans '
                  'la fiche d’ajustement (notice ACPR, points 36-37). Pour beaucoup de lignes : un modèle CSV à '
                  'télécharger (identifiant, valeur actuelle, nouvelle valeur, pièce), puis l’import remplit le '
                  'tableau ; identifiants inconnus, valeurs illisibles et doublons sont signalés.',
         prerequis='La pièce est une référence écrite (nature, numéro, date), pas un fichier déposé : l’application '
                   'ne lit pas le contenu des documents. Parcours vérifié dans l’écran et dans les tests.',
         effort='—'),
    dict(id='F37', statut='Fait', titre='Atelier de résolution : une valeur par ligne dans une même déclaration',
         pourquoi='Remarque du propriétaire : avec « tous les objets », une seule valeur s’appliquait à toutes les '
                  'lignes ; ligne par ligne, chaque scénario repartait de la base d’origine et l’autre ligne restait '
                  'fautive, donc la validation était impossible. Désormais un tableau donne à chaque identifiant sa '
                  'propre valeur dans une seule déclaration (exemple : 500 € et 0 €), qui va jusqu’à la validation.',
         prerequis='Parcours vérifié dans l’écran et dans les tests (tests/test_fiche_atelier.py) ; la fiche de '
                   'l’atelier est mise à jour.', effort='—'),
    dict(id='F36', statut='Fait', titre='Fiche de l’Atelier de résolution',
         pourquoi='En haut de l’Atelier de résolution : à quoi il sert, les 4 étapes (proposer, recontrôler, valider, '
                  'exporter), un exemple pas à pas sur les vraies lignes de la campagne (C05 · Flottes auto : 2 '
                  'sinistres à provision négative), ce qu’il fait et ne fait pas, et les 4 raisons pour lesquelles un '
                  'scénario est bloqué.',
         prerequis='Exemple rejoué de bout en bout dans les tests (correction, recontrôle sans blocage, validation '
                   'refusée au même nom puis acceptée) ; motifs de blocage alignés sur le code '
                   '(tests/test_fiche_atelier.py).', effort='—'),
    dict(id='F32', statut='Fait', titre='Constats de l’ACPR et couverture par l’application',
         pourquoi='Page « Constats de l’ACPR » (Documentation › Comprendre) : 15 faiblesses que l’ACPR relève le plus '
                  'souvent (communiqué du 11/01/2021, enquêtes 2022 et 2024), chacune avec ses chiffres, sa source, sa '
                  'page et une citation exacte, le point de la notice du 08/11/2023 concerné, ce que l’application '
                  'couvre (9 couverts, 5 partiels, 1 hors application) et ce qui reste à faire en entreprise ; chiffres '
                  'de la campagne lus dans le moteur ; grille téléchargeable.',
         prerequis='Documents de l’ACPR lus en entier ; les 15 citations vérifiées mot pour mot dans les textes. Les '
                   'enquêtes sont déclaratives (rappel de l’ACPR) ; les constats propres à un organisme restent '
                   'confidentiels et internes.', effort='—'),
    dict(id='E30', statut='Plus tard', titre='Données de l’ORSA et de la tarification',
         pourquoi='Missions « études prospectives (ORSA) » et « analyses tarifaires » : identifier les données qui les '
                  'alimentent et leurs contrôles.',
         prerequis='À cadrer à la prise de poste : les projections ORSA et les modèles de tarif n’existent pas dans '
                   'la base fictive, et les inventer n’aurait pas de sens.', effort='Moyen'),
    dict(id='E31', statut='Plus tard', titre='Tables de correspondance maîtres (MDM)',
         pourquoi='Profil « catalogue, MDM » et notice ACPR point 62 (tables de correspondance entre branche, '
                  'segmentation propre et ligne d’activité Solvabilité 2) : une table maître segment ↔ ligne '
                  'd’activité S2, contrôlée et versionnée.',
         prerequis='Petit référentiel et un contrôle de cohérence ; les codes activité ont déjà leur référentiel.',
         effort='Faible'),
    dict(id='E32', statut='Plus tard', titre='Lecture d’une base distante par ODBC',
         pourquoi='Profil « environnements hétérogènes (bases distantes, ODBC) » : faire tourner la chaîne sur une '
                  'base distante plutôt que sur des fichiers locaux.',
         prerequis='Une base hébergée (par exemple la base Neon prévue pour E14) et un poste avec SAS et un pilote '
                   'ODBC ; SAS OnDemand ne le permet pas forcément.', effort='Moyen'),
    dict(id='E33', statut='Plus tard', titre='Atelier de résolution : enchaîner les corrections',
         pourquoi='Partir d’un scénario validé pour en déclarer un autre sur la même copie (par exemple C05 puis C02), '
                  'quand plusieurs défauts touchent la même campagne.',
         prerequis='Chaque scénario repart aujourd’hui de la base d’origine ; il faudrait chaîner les copies et leurs '
                   'preuves.', effort='Moyen'),
    dict(id='E34', statut='Plus tard', titre='Fiche de passation : trois cas à reprendre sans aide',
         pourquoi='Idée de la revue externe du 28/11/2026 : vérifier qu’une personne qui découvre l’application sait '
                  'dire seule ce qui bloque, où est la preuve et qui doit agir. Trois cas fictifs (C07, C05 · Flottes '
                  'auto, R04 RC décennale), corrigé calculé par le moteur ; utile pour former l’équipe à la prise de '
                  'poste.', prerequis='Aucun calcul nouveau ; pages existantes.', effort='Faible'),
    dict(id='E14', statut='Plus tard', titre='Historique durable des conversations pour les visiteurs connectés',
         pourquoi='Suite de F47 : retrouver ses conversations d’une visite à l’autre une fois connecté (base Neon), '
                  'durée de conservation, information RGPD ; puis les rôles (lecteur, responsable de contrôle, '
                  'administrateur QDD).', prerequis='Base Neon créée par le propriétaire, adresse dans les secrets.',
         effort='Moyen'),
    dict(id='E38', statut='Plus tard', titre='Rendre l’assureur fictif générique : assurance IARD',
         pourquoi='Demande du propriétaire (29/11/2026) : retirer BTP et « dommages », qui situent le type '
                  'd’entreprise. Proposé : Assurance IARD ; RC décennale → RC générale ; dommages-ouvrage → '
                  'multirisque biens ; code activité BTP → code activité. Données régénérées, parités revérifiées, '
                  'mêmes chiffres attendus.',
         prerequis='Noms des segments et sort des archives à valider ; exécution SAS (E35) à faire après.',
         effort='Moyen'),
    dict(id='F17', statut='Fait', titre='Rapprochement avec la notice ACPR QDD',
         pourquoi='Référentiel des contrôles complété (risque, réalisation, mode opératoire), contrôle de niveau 2, '
                  'données en défaut archivées avec empreinte, fiche d’ajustement, origine des données externes, '
                  'document cadre généré. Valeurs de référence inchangées.',
         prerequis='Profondeur d’historique (point 34) non traitée : pas d’années de développement dans les données '
                   'fictives. Aucune conformité attestée.', effort='—'),
    dict(id='F18', statut='Fait', titre='Habillage entreprise et Synthèse refondue',
         pourquoi='Menu marine, en-tête compact, verdict sur une règle, points de vigilance en actions, panneaux '
                  'compacts, points critiques hors seuil, Pareto avec part cumulée ; thème sombre et anglais revus.',
         prerequis='Ancienne version conservée dans la branche sauvegarde-avant-refonte.', effort='—'),
    dict(id='E13', statut='Plus tard', titre='Workflow d’entreprise persistant et authentifié',
         pourquoi='Adapter les rôles, habilitations, échéances et validations à l’organisation après la prise de poste.',
         prerequis='Hébergement approuvé, stockage durable, authentification, séparation réelle des rôles, journal '
                   'd’audit et sauvegardes. La session Streamlit et les noms déclaratifs du bac à sable ne suffisent pas. '
                   'Étendre les corrections au-delà de C02/C05 avec clés techniques et preuves métier.', effort='Élevé'),
    dict(id='F12', statut='Fait', titre='Diagnostic explicable de campagne',
         pourquoi='Constats issus du moteur, résultat brut/retenu, antériorité, comparaison et accès aux preuves. '
                  'Hypothèses métier non affirmées.', prerequis='Tests locaux et navigation vérifiés ; données fictives uniquement.', effort='—'),
    dict(id='F13', statut='Fait', titre='Correction → recontrôle → validation en bac à sable',
         pourquoi='Corrections manuelles C02/C05 sur copie fictive, 20 règles SQL réellement rejouées, comparaison '
                  'avant/après et validation bloquée si les preuves ne passent pas. Registre historique inchangé.',
         prerequis='Parcours déclaration/recontrôle/validation vérifié dans le navigateur ; blocages et séparation déclarative testés. Usage réel couvert par E13.', effort='—'),
    dict(id='F14', statut='Fait', titre='Dossier de preuves avec manifeste SHA-256',
         pourquoi='ZIP de résultats, règles, référentiels, lignage, scénarios et événements, avec tableau des pièces '
                  'manquantes. Pas de certification ni d’audit immuable.', prerequis='ZIP téléchargé dans le navigateur ; intégrité et empreintes vérifiées.', effort='—'),
    dict(id='F15', statut='Fait', titre='Analyse d’impact sur lignage déclaré',
         pourquoi='Départ donnée, contrôle ou flux ; usages/restitutions documentés et étapes non couvertes. '
                  'Ni propagation aval prouvée ni chiffrage financier inventé.', prerequis='Jointures, lacunes et page vérifiées localement.', effort='—'),
]


def tableau():
    rows = [dict(e) for e in ELEMENTS]
    for e in rows:
        if e['id'] == 'E9':
            e['titre'] = 'Statut de correction déclarée dans le registre d’entreprise'
            e['prerequis'] += ' Le bac à sable assurance possède ce parcours séparément, sans modifier le registre historique ; voir F13 et E13.'
    return pd.DataFrame(rows + EXTENSIONS)


def _carte(st, e):
    """Une carte compacte : titre visible, détail replié."""
    effort = f' · effort : {e["effort"]}' if e['effort'] != '—' else ''
    with st.expander(f'{e["id"]} · {e["titre"]}{effort}'):
        st.write('Pourquoi :', e['pourquoi'])
        if e['prerequis'] != '—':
            st.write('Prérequis / décision :', e['prerequis'])


def afficher_feuille_de_route():
    import streamlit as st
    df = tableau()
    st.caption('Extensions assurance sur données fictives. « Fait » désigne une fonctionnalité d’atelier vérifiée, '
               'pas une mise en production ni une validation de l’organisation.')
    for col, statut in zip(st.columns(len(ORDRE)), ORDRE):
        col.metric(f'{ICONES[statut]} {statut}', int((df.statut == statut).sum()))
    # Vue en colonnes : ce qui reste à faire, titres seuls ; le détail s'ouvre au clic.
    actifs = [s for s in ORDRE if s != 'Fait']
    for col, statut in zip(st.columns(len(actifs)), actifs):
        with col:
            st.markdown(f'**{ICONES[statut]} {statut}**')
            rows = df[df.statut == statut]
            if rows.empty:
                st.caption('Aucun élément.')
            for e in rows.to_dict('records'):
                _carte(st, e)
    faits = df[df.statut == 'Fait']
    with st.expander(f'{ICONES["Fait"]} Fait · {len(faits)} fonctionnalités vérifiées'):
        # Pas d'expander imbriqué (interdit par Streamlit) : un tableau consultable.
        st.dataframe(faits[['id', 'titre', 'pourquoi']].rename(columns={'id': 'N°', 'titre': 'Fonctionnalité',
                     'pourquoi': 'Détail'}), hide_index=True, width='stretch')
    st.download_button('Exporter la feuille de route (CSV)', df.to_csv(index=False, sep=';').encode('utf-8-sig'),
                       file_name='feuille_de_route.csv', mime='text/csv')
