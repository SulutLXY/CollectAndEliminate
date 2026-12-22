const assert = require('node:assert/strict');
const { CollectionModel, demoOrders } = require('../assets/scripts/core/CollectionModel.ts');
const { demoLevel } = require('../assets/scripts/core/Level.ts');
const { intersects, contains } = require('../assets/scripts/core/Geometry.ts');
const { artwork } = require('../assets/scripts/core/ItemArt.ts');
let passed = 0;
function test(name, run) { run(); passed++; console.log(`PASS ${name}`); }
function item(id, kind, x = 0, y = 0, order = 0) { return { id, kind, x, y, order, angle: 0, scale: 1 }; }
function collect(model, id) { const result = model.collect(id); assert.equal(result.ok, true, id); return result; }
function plain(model) {
  return JSON.stringify({ items: model.items.map(i => ({id:i.id,removed:i.removed,blockers:[...i.blockers].sort()})),
    tray:model.tray,slots:model.slots,pending:model.pending,completed:model.completed,steps:model.steps,status:model.status });
}

test('two active categories, locked third slot, and exact order counts', () => {
  const m = new CollectionModel(demoLevel());
  assert.deepEqual(m.slots.map(s => s?.kind || null), ['cup','hat',null]);
  assert.equal(m.items.filter(i => i.kind === 'cup').length, 3);
  const secondBefore = JSON.stringify(m.slots[1]);
  collect(m,'cup-0'); collect(m,'cup-1');
  assert.equal(m.slots[0].kind,'book');
  assert.equal(m.completed.length,1);
  assert.equal(JSON.stringify(m.slots[1]),secondBefore);
  const result = collect(m,'cup-2');
  assert.equal(result.destination,'tray');
  assert.deepEqual(m.tray,['cup-2']);
});
test('ten scene teapots can satisfy a five-teapot order without consuming the rest', () => {
  const defs=Array.from({length:10},(_,i)=>item(`p${i}`,'pot',i*300,0));
  const orders=[{id:'pots',kind:'pot',required:5},{id:'hats',kind:'hat',required:1},{id:'books',kind:'book',required:2}];
  const m=new CollectionModel(defs,orders);
  for(let i=0;i<5;i++) assert.equal(collect(m,`p${i}`).destination,'order');
  assert.equal(m.slots[0].kind,'book');
  assert.equal(m.remaining,5);assert.equal(m.deliveredCount,5);
  assert.equal(collect(m,'p5').destination,'tray');
  assert.deepEqual(m.tray,['p5']);assert.equal(m.slots[0].collected,0);
});
test('unrelated high layers do not block either independent collection chain', () => {
  const m = new CollectionModel(demoLevel());
  assert.deepEqual([...m.get('pot-0').blockers],['cup-0','cup-1']);
  assert.deepEqual([...m.get('bag-0').blockers],['hat-0']);
  assert.equal(m.collect('pot-0').reason,'blocked');
  collect(m,'cup-0');
  assert.deepEqual([...m.get('pot-0').blockers],['cup-1']);
  collect(m,'cup-1');assert.equal(m.get('pot-0').blockers.size,0);
  assert.deepEqual([...m.get('bag-0').blockers],['hat-0']);
  collect(m,'hat-0');
  assert.equal(m.get('bag-0').blockers.size,0);
});
test('multiple real blockers must all be removed', () => {
  const m = new CollectionModel([item('pot','pot'),item('a','cup',-47,20,1),item('b','cup',47,20,2)]);
  assert.deepEqual([...m.get('pot').blockers],['a','b']);
  collect(m,'a');
  assert.deepEqual([...m.get('pot').blockers],['b']);
  assert.equal(m.collect('pot').reason,'blocked');
  collect(m,'b'); assert.equal(m.get('pot').blockers.size,0);
});
test('exact geometry rejects overlapping bounding boxes and empty handle space', () => {
  const a=[{x:0,y:0},{x:10,y:0},{x:0,y:10}];
  const b=[{x:8,y:8},{x:10,y:8},{x:8,y:10}];
  assert.equal(intersects(a,b),false);
  assert.equal(contains(a,{x:1,y:1}),true);
  const m = new CollectionModel([item('pot','pot')]);
  assert.equal(m.pick({x:60,y:0}),undefined);
  assert.equal(m.pick({x:0,y:0}).id,'pot');
});
test('picking the opaque foreground cannot click through to a lower item', () => {
  const m = new CollectionModel([item('low','cup'),item('high','cup',0,0,1)]);
  assert.equal(m.pick({x:0,y:0}).id,'high');
  assert.equal(m.collect('low').reason,'blocked');
  collect(m,'high'); assert.equal(m.pick({x:0,y:0}).id,'low');
});
test('a completed order drains exactly the required buffered amount on refresh', () => {
  const defs=[item('c','cup',0,0),item('h','hat',300,0),item('b1','book',600,0),item('b2','book',900,0),item('b3','book',1200,0)];
  const orders=[{id:'c',kind:'cup',required:1},{id:'h',kind:'hat',required:1},{id:'b',kind:'book',required:2}];
  const m = new CollectionModel(defs,orders);
  collect(m,'b1');collect(m,'b2');collect(m,'b3');
  assert.equal(m.tray.length,3);
  const result=collect(m,'c');
  assert.equal(result.completedOrders,2);
  assert.deepEqual(result.delivered,['c','b1','b2']);
  assert.deepEqual(result.deliveries,[
    {itemId:'c',orderId:'c',slot:0,fromTray:false},
    {itemId:'b1',orderId:'b',slot:0,fromTray:true},
    {itemId:'b2',orderId:'b',slot:0,fromTray:true},
  ],'recipient is captured before the completed slot is replaced');
  assert.deepEqual(m.tray,['b3']);
  assert.equal(m.slots[1].kind,'hat');
});
test('temporary storage never clears three matching non-target objects', () => {
  const m = new CollectionModel(Array.from({length:3},(_,i)=>item(`p${i}`,'pot',i*300,0)));
  for(let i=0;i<3;i++) assert.deepEqual(collect(m,`p${i}`).deliveries,[]);
  assert.equal(m.tray.length,3);
  assert.equal(m.completed.length,0);
});
test('reward unlock adds exactly one slot and can promote buffered objects', () => {
  const m = new CollectionModel([item('b','book'),item('c','cup',300,0)]);
  collect(m,'b'); assert.equal(m.tray.length,1);
  assert.equal(m.unlockThird(),true);
  assert.equal(m.slots[2].kind,'book');
  assert.equal(m.slots[2].collected,1);
  assert.equal(m.tray.length,0);
  assert.equal(m.unlockThird(),false);
  collect(m,'c');m.undo();assert.equal(m.thirdUnlocked,true);
});
test('undo restores an order refresh, buffered promotions, and blocker sets', () => {
  const m = new CollectionModel(demoLevel());
  collect(m,'shoe-0');collect(m,'shoe-1');collect(m,'book-0');collect(m,'book-1');collect(m,'cup-0');
  const before=plain(m);
  const r=collect(m,'cup-1');assert.equal(r.completedOrders,2);
  assert.equal(m.undo(),true);assert.equal(plain(m),before);
});
test('seven non-target objects fill storage; undo recovers the failed game', () => {
  const m=new CollectionModel(Array.from({length:7},(_,i)=>item(`p${i}`,'pot',i*300,0)));
  for(let i=0;i<7;i++) collect(m,`p${i}`);
  assert.equal(m.status,'lost');assert.equal(m.tray.length,7);
  assert.equal(m.collect('p0').reason,'finished');
  m.undo();assert.equal(m.status,'playing');assert.equal(m.tray.length,6);
});
test('the full demo is solvable with two slots and without a rewarded unlock', () => {
  const m = new CollectionModel(demoLevel());
  const sequence=['cup-0','cup-1','shoe-0','shoe-1','book-0','book-1','pot-0','pot-1',
    'hat-0','hat-1','bag-0','bag-1','hat-2','cup-2','shoe-2','book-2','bag-2','pot-2'];
  for(const id of sequence) collect(m,id);
  assert.equal(m.status,'won'); assert.equal(m.remaining,0); assert.equal(m.tray.length,0);
  assert.equal(m.completed.length,12);assert.equal(m.thirdUnlocked,false);
  for(let i=0;i<18;i++) assert.equal(m.undo(),true);
  assert.equal(plain(m),plain(new CollectionModel(demoLevel())));
});
test('level inventory matches all order requirements and every kind has a painted mask', () => {
  const defs=demoLevel();const orders=demoOrders();
  for(const kind of ['cup','pot','hat','bag','book','shoe']) {
    assert.equal(defs.filter(i=>i.kind===kind).length,orders.filter(o=>o.kind===kind).reduce((n,o)=>n+o.required,0));
    assert.ok(artwork(kind).some(s=>s.solid&&s.fill));
  }
});
console.log(`\n${passed} gameplay checks passed.`);
