// Vérification quotidienne du site public (GitHub Actions) : ouvre l'application, la réveille si elle est en veille,
// et échoue si elle affiche une erreur ou si la Synthèse n'apparaît pas. Un échec déclenche un e-mail de GitHub.
import { chromium } from "playwright";

const URL = process.env.URL_SITE || "https://appassurancepy-c8qx6jv2si6vydsyodtnwo.streamlit.app/?page=synthese";

async function texte(page) {
  let t = "";
  for (const f of page.frames()) t += (await f.locator("body").innerText().catch(() => "")) + "\n";
  return t;
}

const navigateur = await chromium.launch();
const page = await navigateur.newPage();
let t = "";
try {
  await page.goto(URL, { timeout: 120000 });
  for (let i = 0; i < 24; i++) {                       // jusqu'à 4 minutes (réveil compris)
    await page.waitForTimeout(10000);
    t = await texte(page);
    if (/get this app back up/i.test(t)) {              // site en veille : on le réveille
      for (const f of page.frames()) await f.getByText(/get this app back up/i).first().click().catch(() => {});
      continue;
    }
    if (/Error running app|Traceback/i.test(t) || /Pilotage de la qualité des données/.test(t)) break;
  }
} finally {
  await navigateur.close();
}
if (/Error running app|Traceback/i.test(t)) { console.error("ÉCHEC : le site affiche une erreur."); process.exit(1); }
if (!/Pilotage de la qualité des données/.test(t)) { console.error("ÉCHEC : la Synthèse ne s'affiche pas."); process.exit(1); }
console.log("OK : le site est en ligne et la Synthèse s'affiche.");
