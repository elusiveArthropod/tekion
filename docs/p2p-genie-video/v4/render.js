const { chromium } = require('playwright');
(async () => {
  const [,, mode, out, a, b, page] = process.argv;
  const br = await chromium.launch(); const pg = await br.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
  await pg.goto('file://' + __dirname + '/' + (page || 'p2p-v4.html')); await pg.evaluate(() => document.fonts.ready);
  if (mode === 'stills') {
    for (const t of a.split(',')) { await pg.evaluate(t => seek(t), +t); await pg.screenshot({ path: `${out}/t${t}.png` }); }
  } else {
    const fps = 30, n0 = +a, n1 = +b;
    for (let i = n0; i < n1; i++) { await pg.evaluate(t => seek(t), i / fps); await pg.screenshot({ path: `${out}/f_${String(i).padStart(5,'0')}.jpg`, type: 'jpeg', quality: 92 }); }
  }
  await br.close();
})();
