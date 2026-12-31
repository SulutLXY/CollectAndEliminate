const assert = require('node:assert/strict');
const { GameStore, shanghaiDate, initialSave } = require('../assets/scripts/domain/GameStore.ts');
const { LEVELS } = require('../assets/scripts/config/GameConfig.ts');
const activeLevels=LEVELS.filter(level=>level.playable).map(level=>level.id);
const lastActive=activeLevels[activeLevels.length-1];
function memory() { const values = new Map(); return { getItem: k => values.get(k) || null, setItem: (k,v) => values.set(k,v) }; }
function test(name, run) { run(); console.log('PASS ' + name); }
test('fresh save starts with real zero balances and only the authored first level playable', () => {
  const s = new GameStore(memory()); assert.equal(s.state.coins,0); assert.equal(s.state.relics.length,0);
  assert.equal(s.canEnter(1),true); assert.equal(s.canEnter(2),false); assert.equal(s.canEnter(-1),false);
});
test('sign-in uses Shanghai midnight and cannot be claimed twice on a date', () => {
  const s=new GameStore(memory()),before=Date.parse('2026-12-09T15:59:00Z'),after=Date.parse('2026-12-09T16:01:00Z');
  assert.equal(shanghaiDate(before),'2026-12-09'); assert.equal(shanghaiDate(after),'2026-12-10');
  assert.equal(s.claimDaily(before).coins,100);assert.equal(s.claimDaily(before).ok,false);
  assert.equal(s.claimDaily(after).coins,150);assert.equal(s.state.coins,250);
  assert.equal(s.claimDaily(before).ok,false); // Backdating never grants the older day again.
});
test('declined subscription never grants; accepted subscription grants only once across reloads', () => {
  const storage=memory(),s=new GameStore(storage);assert.equal(s.grantSubscription(false),false);
  assert.equal(s.state.coins,0);assert.equal(s.grantSubscription(true),true);
  const next=new GameStore(storage);assert.equal(next.grantSubscription(true),false);
  assert.equal(next.state.coins,300);assert.equal(next.state.hints,1);
});
test('repeat clears improve best records without duplicating first-clear relic or coins', () => {
  const storage=memory(),s=new GameStore(storage);
  assert.equal(s.completeLevel(1,180000,6).newRelic,null);
  const replay=new GameStore(storage);assert.equal(replay.completeLevel(1,60000,18).coins,0);
  assert.equal(replay.state.coins,100);assert.deepEqual(replay.state.relics,[]);
  assert.equal(replay.state.records[1].stars,3);assert.equal(replay.state.records[1].bestTimeMs,60000);
  assert.equal(replay.currentLevel,2);assert.equal(replay.canEnter(2),true);
  assert.throws(()=>replay.completeLevel(3,100,1));assert.throws(()=>replay.completeLevel(1,NaN,1));
  assert.equal(replay.completeLevel(2,10000,99).newRelic,null);
  assert.deepEqual(replay.state.relics,[]); // Restaurant scene has no office feeding-machine relic.
  assert.equal(replay.completeLevel(2,10000,8).newRelic,null);
  assert.equal(replay.state.coins,200);
});
test('failed storage writes leave both reward and claim state unchanged', () => {
  const s=new GameStore({getItem:()=>null,setItem:()=>{throw new Error('disk full');}});
  assert.throws(()=>s.claimDaily());assert.equal(s.state.coins,0);assert.equal(s.state.daily.claimed,0);
});
test('the seventh sign-in grants the pictured gift box once, not unadvertised coins', () => {
  const s=new GameStore(memory()),start=Date.parse('2026-12-01T00:00:00Z');
  for(let i=0;i<7;i++)assert.equal(s.claimDaily(start+i*86400000).ok,true);
  assert.equal(s.state.giftBoxes,1);assert.equal(s.state.coins,1350);
  assert.equal(s.claimDaily(start+7*86400000).ok,false);assert.equal(s.state.giftBoxes,1);
});
test('invalid persisted data recovers cleanly rather than poisoning reward arithmetic', () => {
  const s=new GameStore({getItem:()=>'{"version":1,"coins":"100"}',setItem:()=>{}});
  assert.ok(s.loadWarning);assert.equal(s.state.coins,0);assert.equal(s.claimDaily().ok,true);
});
test('old tomb progress is archived while balances and collected relics survive the story migration',()=>{
 const old=initialSave();delete old.campaign;old.coins=250;old.relics=['lunchbox'];old.records={'1':{stars:3,bestTimeMs:1000}};old.unlockedLevel=2;old.receipts=['daily:2026-12-08','level:1'];
 const storage=memory();storage.setItem('relic-moving.save.v1',JSON.stringify(old));
 const s=new GameStore(storage);assert.equal(s.currentLevel,1);assert.equal(s.state.coins,250);assert.deepEqual(s.state.relics,['lunchbox']);
 assert.equal(s.state.legacyProgress.records['1'].stars,3);assert.equal(s.state.records['1'],undefined);assert(!s.state.receipts.includes('level:1'));
 s.completeLevel(1,1000,6);assert.equal(s.state.coins,350);assert.equal(new GameStore(storage).currentLevel,2);
});
test('registered levels unlock in order and unregistered levels cannot be entered',()=>{
 const s=new GameStore(memory());
 for(const id of activeLevels){assert(s.canEnter(id));if(id<lastActive)assert(!s.canEnter(id+1));s.completeLevel(id,1000,12);}
 assert.equal(s.currentLevel,lastActive);assert(!s.canEnter(lastActive+1));assert(!s.canEnter(8));assert.deepEqual(s.state.relics,[]);assert.equal(s.state.coins,100*activeLevels.length);
 assert.equal(s.completeLevel(lastActive,1000,12).coins,0);assert.equal(s.state.coins,100*activeLevels.length);
});
test('retired-level saves retain rewards and records while resuming at the last active level',()=>{
 const old=initialSave();old.unlockedLevel=7;old.coins=700;old.records={'7':{stars:3,bestTimeMs:1000}};old.relics=['temple-key'];
 const storage=memory();storage.setItem('relic-moving.save.v1',JSON.stringify(old));const s=new GameStore(storage);
 assert.equal(s.currentLevel,lastActive);assert(s.canEnter(lastActive));assert(!s.canEnter(lastActive+1));assert(!s.canEnter(7));assert.equal(s.state.coins,700);assert.equal(s.state.records[7].stars,3);assert.deepEqual(s.state.relics,['temple-key']);
});
test('a retired middle level resumes at the previous playable level and skips its slot on completion',()=>{
 if(LEVELS[4]?.playable||!LEVELS[5]?.playable)return;
 const old=initialSave();old.unlockedLevel=5;old.coins=500;old.records={'4':{stars:3,bestTimeMs:1000},'5':{stars:2,bestTimeMs:2000}};old.receipts=['level:4','level:5'];
 const storage=memory();storage.setItem('relic-moving.save.v1',JSON.stringify(old));const s=new GameStore(storage);
 assert.equal(s.currentLevel,4);assert(!s.canEnter(5));assert.equal(s.state.coins,500);assert.equal(s.state.records[5].stars,2);
 assert.equal(s.completeLevel(4,1000,12).coins,0);assert.equal(s.currentLevel,6);assert(s.canEnter(6));assert.equal(s.state.coins,500);
});
