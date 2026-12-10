// Image d'aperçu de la vitrine (LinkedIn, messageries) : docs/apercu.png, 1200 × 627 px.
// Tirée de docs/index.html : titre et carte du verdict, sans les sections du dessous.
// À relancer après python scripts/construire_vitrine.py si les chiffres changent :
//   NODE_PATH=$(npm root -g) node scripts/apercu_vitrine.cjs
const path = require('path');
const { chromium } = require('playwright');
(async () => {
  const racine = path.resolve(__dirname, '..');
  const b = await chromium.launch();
  const pg = await (await b.newContext({ viewport: { width: 1200, height: 900 }, colorScheme: 'light' })).newPage();
  await pg.goto('file://' + path.join(racine, 'docs', 'index.html'));
  await pg.addStyleTag({ content: '.badges,.chapo,.cta,.vigs,section,footer{display:none!important} ' +
    'header{border:0} h1{font-size:40px!important;margin-top:8px!important} body{padding-top:34px}' });
  await pg.screenshot({ path: path.join(racine, 'docs', 'apercu.png'), clip: { x: 0, y: 0, width: 1200, height: 627 } });
  await b.close();
})();
