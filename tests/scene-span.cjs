const assert=require('node:assert/strict');
const {freeSceneSpan}=require('../assets/scripts/ui/gameplay/SceneSpan.ts');
const area={top:265,bottom:1668};
assert.deepEqual(freeSceneSpan(area,[]),area);
assert.deepEqual(freeSceneSpan(area,[{top:84,bottom:340},{top:356,bottom:495}]),{top:495,bottom:1668});
assert.deepEqual(freeSceneSpan(area,[{top:1240,bottom:1495},{top:1520,bottom:1660}]),{top:265,bottom:1240});
assert.deepEqual(freeSceneSpan(area,[{top:1300,bottom:1500},{top:200,bottom:400},{top:350,bottom:500}]),{top:500,bottom:1300});
assert.deepEqual(freeSceneSpan(area,[{top:0,bottom:80},{top:1700,bottom:1900}]),area);
assert.equal(freeSceneSpan(area,[{top:0,bottom:1800}]),null);
console.log('PASS playable scene region with top, bottom, mixed, overlapping and fully occupied HUD layouts');

{
 const {scenePanExtent}=require('../assets/scripts/ui/gameplay/SceneSpan.ts');
 assert.equal(scenePanExtent(750,750),0);
 assert.equal(scenePanExtent(600,750),0);
 assert.equal(scenePanExtent(750.00001,750),0);
 assert.equal(scenePanExtent(1254,750),252);
 assert.equal(scenePanExtent(1500,750),375);
 assert.equal(scenePanExtent(3142,1571),785.5);
 console.log('PASS scene pan extents: fitted/undersized axes lock, float noise ignored, overflow and 2x zoom limits.');
}
