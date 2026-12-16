// Lamp price lookup used by the India quote list and PI. Run: node scripts/test_india_prices.js
const assert = require('assert');
const {bandPrice, linePrice} = require('../deploy/site/assets/india.js');
const P = require('../content/prices.json');
const hg = P.mercury.map(b => [b.arc_from_mm, b.inr]);
assert.strictEqual(bandPrice(hg, 0), 0);
assert.strictEqual(bandPrice(hg, ''), 0);
assert.strictEqual(bandPrice(null, 500), 0);
assert.strictEqual(bandPrice(hg, 50), hg[0][1]);                 // shorter than the first point: first price
hg.forEach(([mm, v]) => assert.strictEqual(bandPrice(hg, mm), v, mm + ' mm is a set price point'));
assert.strictEqual(bandPrice(hg, 3000), hg[hg.length - 1][1]);   // longer than the last point: last price
const pts = [[100, 9900], [500, 13900], [1000, 19900]];
assert.strictEqual(bandPrice(pts, 200), 10900);                  // +₹1,000 per 100 mm between 100 and 500
assert.strictEqual(bandPrice(pts, 600), 15100);                  // +₹1,200 per 100 mm between 500 and 1000
assert.strictEqual(bandPrice(pts, 501), 15100);                  // 501 mm rounds up to 600 mm
assert.strictEqual(bandPrice(pts, 770), 17500);                  // 800 mm
assert.strictEqual(bandPrice([[100, 1000], [400, 2000]], 200), 1300);  // 1333.3 rounds to the nearest ₹100
const max = P.online_max_qty;
assert.ok(max >= 1, 'online_max_qty set');
assert.strictEqual(linePrice(hg, 500, max, max), bandPrice(hg, 500), 'up to the limit: band price');
assert.strictEqual(linePrice(hg, 500, max + 1, max), 0, 'over the limit: volume quote, no price');
assert.strictEqual(linePrice(hg, 500, 99, undefined), bandPrice(hg, 500), 'no limit set: band price');
const {perHour} = require('../deploy/site/assets/india.js');
assert.strictEqual(perHour(9900, P.rated_life_h.mercury), 9.9);
assert.strictEqual(perHour(12900, 800), 16.1);                 // 16.125 rounds to one decimal
assert.strictEqual(perHour(0, 1000), 0);
assert.strictEqual(perHour(9900, 0), 0);
console.log('india prices: ok');
