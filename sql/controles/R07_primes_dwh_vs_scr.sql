-- R07 | Rapprochement | Primes acquises : entrepôt vs volumes de primes de l'outil SCR, par segment (flux F04)
-- Critères : exhaustivité, exactitude | Fréquence : trimestrielle
SELECT d.segment AS maille, d.v1, s.primes_acquises AS v2
FROM (SELECT segment, SUM(prime_acquise) AS v1 FROM dwh_contrats WHERE arrete = $arrete GROUP BY segment) d
JOIN scr_volumes s ON s.segment = d.segment AND s.arrete = $arrete
