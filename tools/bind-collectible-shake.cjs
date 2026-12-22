const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const {root,bundleDir,relative}=require('./lib/asset-locations.cjs');
const uuid=JSON.parse(fs.readFileSync(path.join(root,'assets/scripts/levels/CollectibleShake.ts.meta'))).uuid.replaceAll('-',''),chars='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';let type=uuid.slice(0,5);for(let i=5;i<32;i+=3){const n=parseInt(uuid.slice(i,i+3),16);type+=chars[n>>6]+chars[n&63];}
const registry=JSON.parse(fs.readFileSync(path.join(root,'configs/levels/registry.json'))),levels=[];
for(const level of registry.levels.filter(l=>l.mode==='collection')){
 const file=path.join(bundleDir(level.scene.bundle),level.scene.path+'.prefab'),source=fs.readFileSync(file,'utf8'),a=JSON.parse(source),original=a.map(o=>JSON.parse(JSON.stringify(o))),items=a.filter(o=>o.role==='item');let added=0;
 for(const b of items){const n=a[b.node.__id__];if(n._components.some(r=>a[r.__id__].__type__===type))continue;
  const info=a.length;a.push({__type__:'cc.CompPrefabInfo',fileId:crypto.randomUUID().replaceAll('-','').slice(0,22)});const component=a.length;a.push({__type__:type,_name:'',_objFlags:0,__editorExtras__:{},node:{__id__:b.node.__id__},_enabled:true,__prefab:{__id__:info},_id:''});n._components.push({__id__:component});added++;
 }
 for(let i=0;i<original.length;i++)if(original[i].__type__==='cc.Node'){const old=original[i],current={...a[i],_components:old._components};assert.deepEqual(current,old,'Authored node transform/hierarchy changed');}
 assert.equal(fs.readFileSync(file,'utf8'),source,'Prefab changed during binding; save and retry');
 if(added){const backup=path.join(root,'.tmp/collectible-shake-before',relative(file));fs.mkdirSync(path.dirname(backup),{recursive:true});if(!fs.existsSync(backup))fs.writeFileSync(backup,source);fs.writeFileSync(file,JSON.stringify(a,null,2)+'\n');}
 levels.push({level:level.id,prefab:relative(file),items:items.length,added});
}
fs.writeFileSync(path.join(root,'docs/generated/collectible-shake-bindings.json'),JSON.stringify({animation:'An_ShakeTips',levels,authoredTransformsAndHierarchyPreserved:true},null,2)+'\n');console.log(JSON.stringify(levels));
