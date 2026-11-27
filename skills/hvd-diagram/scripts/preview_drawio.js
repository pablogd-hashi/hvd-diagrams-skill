// Render .drawio files to PNG with the mxGraph library (the engine draw.io is built on), to check the
// draw.io output without the desktop app. Needs playwright and a local mxClient.js:
//   npm pack mxgraph@4.2.2 && tar xzf mxgraph-4.2.2.tgz   ->  package/javascript/mxClient.js
// Usage: MXCLIENT=/path/to/mxClient.js node preview_drawio.js in.drawio out.png [scale]
const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const [inp, out, scale] = process.argv.slice(2);
  const xml = fs.readFileSync(inp, 'utf8');
  const lib = fs.readFileSync(process.env.MXCLIENT, 'utf8');
  const w = +xml.match(/pageWidth="(\d+)"/)[1], h = +xml.match(/pageHeight="(\d+)"/)[1];
  const bg = (xml.match(/background="([^"]+)"/) || [0, '#FFFFFF'])[1];
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: +(scale || 2) });
  await p.setContent(`<html><body style="margin:0"><div id="g" style="width:${w}px;height:${h}px;background:${bg};overflow:hidden"></div></body></html>`);
  await p.addScriptTag({ content: 'window.mxLoadResources=false;window.mxLoadStylesheets=false;window.mxBasePath=".";' });
  await p.addScriptTag({ content: lib });
  const err = await p.evaluate((xml) => {
    try {
      const doc = mxUtils.parseXml(xml);
      const model = doc.getElementsByTagName('mxGraphModel')[0];
      const graph = new mxGraph(document.getElementById('g'));
      graph.setHtmlLabels(false);
      new mxCodec(model.ownerDocument).decode(model, graph.getModel());
      return null;
    } catch (e) { return String(e); }
  }, xml);
  if (err) { console.error(err); process.exit(1); }
  await p.evaluate(() => document.fonts.ready);
  await p.screenshot({ path: out });
  await b.close();
})();
