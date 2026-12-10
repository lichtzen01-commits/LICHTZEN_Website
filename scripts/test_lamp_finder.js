// Search tests for the UV Lamp Finder (section 6 of the brief). Run: node scripts/test_lamp_finder.js
// The records below are a TEST FIXTURE that exercises the matching rules. They are not published and are not lamp data.
const assert = require('assert');
const {key1, key2, search, specSearch} = require('../deploy/site/assets/lamp-finder.js');

const L = (id, code, o = {}) => Object.assign({id, code, issuer: o.issuer || 'TEST', family: o.family || 'Hg', dopant: o.dopant || null,
  aliases: o.aliases || [], specs: o.specs || [], group: 'test'}, {k1: [code, ...(o.aliases || [])].map(key1), k2: [code, ...(o.aliases || [])].map(key2)});
const db = {
  lamps: [
    L('t-1', 'H04-L41', {specs: [{f: 'power_w', v: 4000}, {f: 'emit_mm', v: 250}, {f: 'overall_mm', v: 350}]}),
    L('t-2', 'H04-L428-220'),
    L('t-3', 'M04-L41', {family: 'MH'}),
    L('t-4', 'T1080NA3H', {issuer: 'IST', family: 'MH', dopant: 'Ga'}),
    L('t-5', '193008', {issuer: 'CureUV', family: 'MH', dopant: 'Ga', specs: [{f: 'overall_mm', v: 1000}]}),
    L('t-6', 'H184-L41'),
    L('t-7', 'GA-LAMP', {family: 'MH'}),            // called "metal" in the field, no dopant in the source
  ],
  relations: [{a: 't-5', b: 't-4', type: 'supplier-alt', src: 's3'}],
  equipment: [{id: 'e-1', code: 'ECS-4011GX', maker: 'TEST', k1: [key1('ECS-4011GX')], k2: [key2('ECS-4011GX')],
    lamps: [{id: 't-1', rel: 'fits', src: 's1'}, {id: 't-3', rel: 'fits', src: 's2'}]}],
};
const ids = q => search(db, q).filter(r => r.score >= 80).map(r => r.rec.id);
let n = 0;
const t = (name, fn) => { fn(); n++; console.log('ok -', name); };

t('H04-L41 / h04 l41 / full-width find the same record and keep the original code', () => {
  for (const q of ['H04-L41', 'h04 l41', 'Ｈ０４－Ｌ４１', 'h04_l41', 'H04 - L41']) {
    const r = search(db, q);
    assert.strictEqual(r[0].rec.id, 't-1', q);
    assert.strictEqual(r[0].rec.code, 'H04-L41');
  }
  assert.strictEqual(search(db, 'H04-L41')[0].reason, 'Original part number matches');
});
t('H04-L41 and H04-L428-220 stay separate', () => {
  assert.deepStrictEqual(ids('H04-L41'), ['t-1']);
  assert.deepStrictEqual(ids('H04-L428-220'), ['t-2']);
});
t('ECS-4011GX shows the equipment first, with each lamp and its own source', () => {
  const r = search(db, 'ECS-4011GX');
  assert.strictEqual(r[0].kind, 'equipment');
  assert.deepStrictEqual(r[0].rec.lamps.map(x => [x.id, x.src]), [['t-1', 's1'], ['t-3', 's2']]);
});
t('T1080NA3H and 193008 are separate records; dimensions stay with the CureUV record', () => {
  assert.deepStrictEqual(ids('T1080NA3H'), ['t-4']);
  assert.deepStrictEqual(ids('193008'), ['t-5']);
  assert.strictEqual(db.lamps.find(l => l.id === 't-4').specs.length, 0);
});
t('4 kW with emitting length 250 mm compares the emitting length only', () => {
  const r = specSearch(db, {pmin: 4, pmax: 4, unit: 'kW', basis: 'emit_mm', lmin: 250, lmax: 250, family: '', maker: ''});
  assert.deepStrictEqual(r.map(l => l.id), ['t-1']);
  const r2 = specSearch(db, {pmin: '', pmax: '', unit: 'W', basis: 'arc_mm', lmin: 250, lmax: 250, family: '', maker: ''});
  assert.deepStrictEqual(r2, []);          // the 250 mm value is an emitting length, not an arc length
});
t('the supplier replacement link is found from either code, one step only', () => {
  for (const [q, other] of [['T1080NA3H', 't-5'], ['193008', 't-4']]) {
    const rel = search(db, q).find(r => r.rel);
    assert.strictEqual(rel.rec.id, other, q);
    assert.strictEqual(rel.rel.src, 's3');
  }
  assert.ok(!search(db, 'H04-L41').some(r => r.rel));
});
t('FS-H184-L41DX and H184-L41 are not merged', () => {
  assert.deepStrictEqual(ids('FS-H184-L41DX'), []);      // not in the public data
  assert.ok(!search(db, 'FS-H184-L41DX').some(r => r.score >= 80));
});
t('gallium filter returns only records whose source states gallium', () => {
  assert.deepStrictEqual(specSearch(db, {family: 'Ga', pmin: '', pmax: '', lmin: '', lmax: '', unit: 'W', basis: 'arc_mm', maker: ''}).map(l => l.id), ['t-4', 't-5']);
});
t('a numeric part number is kept as a string with leading zeros', () => {
  assert.strictEqual(key1('0091348'), '0091348');
  assert.notStrictEqual(key2('080091348'), key2('80091348'));
});
console.log(`${n} tests passed`);
