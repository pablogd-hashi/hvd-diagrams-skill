// Render SVG files to PNG previews in headless Chromium.
// Usage: node render_png.js '[["in.svg","out.png",2], ...]'
let chromium;
try { ({ chromium } = require('playwright')); } catch (e) {
  console.error('playwright is not installed: npm i -g playwright && npx playwright install chromium');
  process.exit(1);
}
const fs = require('fs');
(async () => {
  const b = await chromium.launch();
  for (const [svg, png, scale] of JSON.parse(process.argv[2])) {
    const s = fs.readFileSync(svg, 'utf8');
    const m = s.match(/width="(\d+)" height="(\d+)"/);
    const p = await b.newPage({ viewport: { width: +m[1], height: +m[2] }, deviceScaleFactor: scale });
    await p.setContent(`<html><body style="margin:0">${s}</body></html>`);
    await p.evaluate(() => document.fonts.ready);
    await p.screenshot({ path: png, clip: { x: 0, y: 0, width: +m[1], height: +m[2] } });
    await p.close();
  }
  await b.close();
})();
