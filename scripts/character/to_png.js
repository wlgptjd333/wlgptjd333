// 얼굴과 무늬 SVG를 PNG로 바꾼다: node scripts/character/to_png.js <출력 폴더>
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
(async () => {
  const out = process.argv[2];
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch();
  for (const f of fs.readdirSync(__dirname).filter((n) => n.endsWith('.svg'))) {
    const svg = fs.readFileSync(path.join(__dirname, f), 'utf8');
    const [, w, h] = svg.match(/width="(\d+)" height="(\d+)"/);
    const p = await b.newPage({ viewport: { width: +w, height: +h } });
    await p.setContent('<style>body{margin:0}svg{display:block}</style>' + svg);
    await p.screenshot({ path: path.join(out, f.replace('.svg', '.png')), omitBackground: true });
    await p.close();
  }
  await b.close();
})();
