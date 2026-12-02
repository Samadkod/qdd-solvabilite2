-- R08 | Rapprochement | Best estimate de sinistres : outil de provisionnement vs volume de réserves de l'outil SCR (flux F09)
-- Critères : exactitude | Fréquence : trimestrielle | Flux manuel
SELECT a.segment AS maille, a.be_sinistres_brut AS v1, s.be_sinistres AS v2
FROM actuariat_be a
JOIN scr_volumes s ON s.segment = a.segment AND s.arrete = a.arrete
WHERE a.arrete = $arrete
