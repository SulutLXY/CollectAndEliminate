const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {validateLevelRegistry,validateCollectionConfig}=require('../assets/scripts/config/LevelDefinition.ts');
const {CollectionModel}=require('../assets/scripts/core/CollectionModel.ts');
const catalog=require('../configs/levels/registry.json');
const clone=v=>JSON.parse(JSON.stringify(v));
validateLevelRegistry(catalog);
const dup=clone(catalog);dup.levels.push(clone(dup.levels[0]));assert.throws(()=>validateLevelRegistry(dup),/重复/);
const mixed=clone(catalog);mixed.levels[0].scene.bundle='ui-gameplay';assert.throws(()=>validateLevelRegistry(mixed),/混用/);
const slot=clone(catalog);slot.levels[1].slotId=slot.levels[0].slotId;assert.throws(()=>validateLevelRegistry(slot),/入口/);
const dialogue=clone(catalog);dialogue.uiProfiles.collection.dialogue.bundle='level-stories';assert.throws(()=>validateLevelRegistry(dialogue),/混用/);
for(const level of catalog.levels.filter(l=>l.mode==='collection')){
 const config=JSON.parse(fs.readFileSync(path.join(__dirname,'../configs/levels/chapters',level.id+'.json'),'utf8'));validateCollectionConfig(config);
 const short=clone(config);short.orders[0].required=9999;assert.throws(()=>validateCollectionConfig(short),/缺货/);
 const invalid=clone(config);invalid.items[0].shape=[[0,0,2,0,1,1]];assert.throws(()=>validateCollectionConfig(invalid),/轮廓/);
}
console.log('PASS registry rejects duplicates, mixed UI/scene references and invalid inventory/geometry');
const m=new CollectionModel([{id:'custom-1',kind:'new-noodles-kind',x:0,y:0,scale:1,angle:0,order:0,hitPolygons:[[{x:0,y:0},{x:30,y:0},{x:30,y:30},{x:0,y:30}]]}],[{id:'custom-order',kind:'new-noodles-kind',required:1}]);
assert(m.collect('custom-1').ok);assert.equal(m.status,'won');
console.log('PASS new configured categories work without changes to legacy vector artwork or UI code');
