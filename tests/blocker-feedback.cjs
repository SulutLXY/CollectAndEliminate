const assert=require('node:assert/strict');
const {CollectionModel}=require('../assets/scripts/core/CollectionModel.ts');
function rect(id,order,l,t,r,b){return {id,order,kind:'cup',x:(l+r)/2,y:(t+b)/2,scale:1,angle:0,hitPolygons:[[{x:l,y:t},{x:r,y:t},{x:r,y:b},{x:l,y:b}]]};}
const defs=[rect('A',0,0,0,100,100),rect('B',1,70,0,140,40),rect('E',5,0,70,40,140),rect('C',20,120,0,180,40),rect('D',30,0,120,40,180),rect('unrelated',100,400,400,450,450)];
const model=new CollectionModel(defs);
assert.deepEqual([...model.get('A').blockers],['B','E']);assert(model.get('B').blockers.has('C'));assert(model.get('E').blockers.has('D'));
const before=JSON.stringify({steps:model.steps,tray:model.tray,slots:model.slots,remaining:model.remaining});
assert.equal(model.farthestBlocker('A').id,'E','only the highest of A\'s own blockers is selected');assert.equal(model.collect('A').reason,'blocked');
assert.equal(JSON.stringify({steps:model.steps,tray:model.tray,slots:model.slots,remaining:model.remaining}),before,'feedback does not change gameplay state');
assert.equal(model.farthestBlocker('B').id,'C','C only participates when B is the selected item');
assert.equal(model.collect('D').ok,true);assert.equal(model.collect('E').ok,true);assert.equal(model.farthestBlocker('A').id,'B','removed E is not selected again, even though C still blocks B');
assert.equal(model.undo(),true);assert.equal(model.farthestBlocker('A').id,'E','undo restores the correct candidate');
assert.equal(model.farthestBlocker('unrelated'),undefined);assert.equal(model.farthestBlocker('missing'),undefined);assert.equal(model.farthestBlocker('D'),undefined);
const tied=new CollectionModel([rect('A',0,0,0,100,100),rect('B',1,0,0,40,40),rect('E',1,60,60,100,100)]);
assert.equal(tied.farthestBlocker('A').id,'E','same-order ties use the same deterministic rendering/picking order');
assert.equal(tied.pick({x:80,y:80}).id,'E','opaque foreground still receives the click');
console.log('PASS blocker feedback: highest overlapping blocker only, no transitive C/D or unrelated objects, removal/undo and render-order ties');
