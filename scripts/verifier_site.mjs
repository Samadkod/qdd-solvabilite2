// Vérification horaire du site public (GitHub Actions) : ouvre l'application, la réveille si elle est en veille,
// et échoue si elle affiche une erreur ou si la Synthèse n'apparaît pas. Un échec déclenche un e-mail de GitHub.
import { chromium } from "playwright";

// Adresse publique unique de l'application (celle que connaissent les visiteurs ; elle lance streamlit_assurance.py).
// La seconde adresse (qdd-solvabilite2-…) est supprimée par le propriétaire le 07/12/2026 : même code, réglages en double.
const URLS = process.env.URL_SITE ? [process.env.URL_SITE] : [
  "https://appassurancepy-c8qx6jv2si6vydsyodtnwo.streamlit.app/?page=synthese",
];

async function texte(page) {
  let t = "";
  for (const f of page.frames()) t += (await f.locator("body").innerText().catch(() => "")) + "\n";
  return t;
}

async function verifier(navigateur, url) {
  const page = await navigateur.newPage();
  let t = "";
  try {
    await page.goto(url, { timeout: 120000 });
    for (let i = 0; i < 24; i++) {                     // jusqu'à 4 minutes (réveil compris)
      await page.waitForTimeout(10000);
      t = await texte(page);
      if (/get this app back up/i.test(t)) {            // site en veille : on le réveille
        for (const f of page.frames()) await f.getByText(/get this app back up/i).first().click().catch(() => {});
        continue;
      }
      if (/Error running app|Traceback/i.test(t) || /Pilotage de la qualité des données/.test(t)) break;
    }
  } finally {
    await page.close();
  }
  if (/Error running app|Traceback/i.test(t)) return `ÉCHEC : ${url} affiche une erreur.`;
  if (!/Pilotage de la qualité des données/.test(t)) return `ÉCHEC : ${url} n'affiche pas la Synthèse.`;
  console.log(`OK : ${url} est en ligne et la Synthèse s'affiche.`);
  return "";
}

const navigateur = await chromium.launch();
let echecs = [];
try {
  echecs = (await Promise.all(URLS.map((u) => verifier(navigateur, u)))).filter(Boolean);
} finally {
  await navigateur.close();
}
for (const e of echecs) console.error(e);
if (echecs.length) process.exit(1);
