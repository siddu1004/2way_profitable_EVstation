// Renders paper/drawio/*.drawio to paper/figs/*.png with draw.io's own viewer.
// Viewer: curl -o ../data/raw/viewer-static.min.js https://viewer.diagrams.net/js/viewer-static.min.js
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const dir = path.join(__dirname, 'drawio'), out = path.join(__dirname, 'figs');
const VIEWER = path.join(__dirname, '..', 'data', 'raw', 'viewer-static.min.js');
(async () => {
  const br = await chromium.launch();
  const pg = await br.newPage({ deviceScaleFactor: 4, viewport: { width: 900, height: 900 } });
  for (const f of fs.readdirSync(dir).filter(f => f.endsWith('.drawio')).sort()) {
    await pg.setContent('<html><body style="margin:0;background:#fff"><div id="g"></div></body></html>');
    await pg.addScriptTag({ path: VIEWER });
    await pg.evaluate(xml => {
      const div = document.getElementById('g');
      div.setAttribute('data-mxgraph', JSON.stringify({ xml, toolbar: '', nav: false, border: 8, resize: true }));
      GraphViewer.createViewerForElement(div);
    }, fs.readFileSync(path.join(dir, f), 'utf8'));
    await pg.waitForTimeout(1200);
    const svgs = pg.locator('#g svg');
    let best = null, area = 0;
    for (let i = 0; i < await svgs.count(); i++) {
      const b = await svgs.nth(i).boundingBox();
      if (b && b.width * b.height > area) { area = b.width * b.height; best = svgs.nth(i); }
    }
    await best.screenshot({ path: path.join(out, f.replace('.drawio', '.png')) });
    console.log('exported', f);
  }
  await br.close();
})();
