const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'..');
assert(!fs.existsSync(path.join(root,'assets/bundles/Main_UI/ui-settlement/prefabs/FailureSettlement.prefab')),'retired standalone failure prefab must not return');
const merged=JSON.parse(fs.readFileSync(path.join(root,'assets/bundles/Main_UI/ui-settlement/prefabs/SuccessSettlement.prefab')));
const view=merged.find(n=>'successVisuals'in n);
assert(view&&view.successVisuals.length&&view.failureVisuals.length,'both result states must bind to the merged page');
assert.equal(view.earnedStars.length,3);
assert.notEqual(view.primary.__id__,view.retry.__id__);assert.notEqual(view.home.__id__,view.failureHome.__id__);
for(const ref of [...view.successVisuals,...view.failureVisuals,...view.earnedStars,view.primary,view.retry,view.home,view.failureHome])assert.equal(merged[ref.__id__].__type__,'cc.Node');
for(const file of ['ui-settlement/prefabs/SuccessSettlement.prefab','ui-settings/prefabs/SettingsDialog.prefab']){
 const a=JSON.parse(fs.readFileSync(path.join(root,'assets/bundles/Main_UI',file))),rootId=a[0].data.__id__,ids=new Set();
 for(const [i,n] of a.entries()){
  if(n.__type__==='cc.Node'){
   const info=a[n._prefab?.__id__];assert.equal(info?.__type__,'cc.PrefabInfo',`${file} node ${i} lacks editor PrefabInfo`);
   assert.equal(info.root.__id__,rootId);assert.equal(info.asset.__id__,0);
   assert(info.fileId&&!ids.has(info.fileId),'missing or duplicate node fileId');ids.add(info.fileId);
  }else if(n.node&&'_enabled'in n){
   const info=a[n.__prefab?.__id__];assert.equal(info?.__type__,'cc.CompPrefabInfo',`${file} component ${i} lacks editor identity`);
   assert(info.fileId&&!ids.has(info.fileId),'missing or duplicate component fileId');ids.add(info.fileId);
  }
 }
}
console.log('PASS merged settlement/settings prefabs: root, all node/component editor identity and unique file IDs.');
