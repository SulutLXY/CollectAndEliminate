const assert=require('node:assert/strict');
const {CollectionModel}=require('../assets/scripts/core/CollectionModel.ts');
const {DialogueSession}=require('../assets/scripts/gameplay/DialogueSession.ts');
const layout=require('../configs/art/tomb-stage.json');
const fs=require('node:fs'),path=require('node:path');

let time=0;const session=new DialogueSession(()=>time);
time=2500;assert.equal(session.elapsedMs,2500);
const lines=[{speaker:'牛头',text:'第一句'},{speaker:'马面',text:'第二句'}];
assert(session.show(lines));assert(!session.show(lines),'an active conversation cannot be replaced');
time+=30000;assert.equal(session.elapsedMs,2500);assert(session.next());assert.equal(session.current.speaker,'马面');
time+=15000;assert.equal(session.next(),false);assert.equal(session.current,null);
time+=1000;assert.equal(session.elapsedMs,3500);
session.suspend(true);time+=40000;session.suspend(false);time+=500;assert.equal(session.elapsedMs,4000);
assert(!session.next());assert.equal(session.elapsedMs,4000);
console.log('PASS dialogue sequence and playable-time clock exclude reading and background time');

const model=new CollectionModel(layout.items,layout.orders);
for(const order of layout.orders)assert.equal(layout.items.filter(i=>i.kind===order.kind).length,order.required);
assert(model.items.some(i=>i.blockers.size),'the PSD scene has actual occlusion');
const originallyBlocked=model.items.find(i=>i.blockers.size);
assert.equal(model.collect(originallyBlocked.id).reason,'blocked');
const untouched=JSON.stringify(layout.items[0].hitPolygons);
model.items[0].polygons[0][0].x+=.01;
assert.equal(JSON.stringify(layout.items[0].hitPolygons),untouched,'model masks must not mutate imported layout');
const fresh=new CollectionModel(layout.items,layout.orders);
while(fresh.status==='playing'){
 const item=fresh.hint();assert(item,'available item');
 assert.equal(fresh.collect(item.id).ok,true);
}
assert.equal(fresh.status,'won');assert.equal(fresh.steps,19);assert.equal(fresh.remaining,0);assert.equal(fresh.tray.length,0);
for(const layer of layout.layers){
 const p=path.join(__dirname,'../assets/bundles/level-tomb',layer.path+'.png');
 const bytes=fs.readFileSync(p);
 if(/立绘/.test(layer.name))assert(bytes.readUInt32BE(16)<=512&&bytes.readUInt32BE(20)<=512);
}
console.log('PASS authored tomb masks, blocked selection, all six order inventories and 19-item completion without ads');
