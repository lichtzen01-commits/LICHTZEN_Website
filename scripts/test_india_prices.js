// Lamp price lookup used by the India quote list and PI. Run: node scripts/test_india_prices.js
const assert = require('assert');
const {bandPrice} = require('../deploy/site/assets/india.js');
const P = require('../content/prices.json');
const hg = P.mercury.map(b => [b.arc_from_mm, b.inr]);
assert.strictEqual(bandPrice(hg, 0), 0);
assert.strictEqual(bandPrice(hg, ''), 0);
assert.strictEqual(bandPrice(null, 500), 0);
assert.strictEqual(bandPrice(hg, 50), hg[0][1]);                 // shorter than the first band: first band price
hg.forEach(([mm, v], k) => {
  assert.strictEqual(bandPrice(hg, mm), v, mm + ' mm starts its band');
  if (k) assert.strictEqual(bandPrice(hg, mm - 1), hg[k - 1][1], (mm - 1) + ' mm stays in the band below');
});
assert.strictEqual(bandPrice(hg, 3000), hg[hg.length - 1][1]);
console.log('india prices: ok');
