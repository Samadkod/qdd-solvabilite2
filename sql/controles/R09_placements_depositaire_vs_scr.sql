-- R09 | Rapprochement | Valeur de marché des placements : relevé dépositaire vs outil SCR, par classe (flux F13)
-- Critères : exhaustivité, exactitude | Fréquence : trimestrielle | Donnée externe
SELECT d.classe AS maille, d.v1, s.valeur_marche AS v2
FROM (SELECT classe, SUM(valeur_marche) AS v1 FROM placements_depositaire WHERE arrete = $arrete GROUP BY classe) d
JOIN scr_placements s ON s.classe = d.classe AND s.arrete = $arrete
