const assert=require('node:assert/strict');
const {signInState}=require('../assets/scripts/ui/signin/SignInState.ts');
for(let claimed=0;claimed<=7;claimed++)for(const can of [false,true]){
 const s=signInState(claimed,can);assert.equal(s.days.length,7);assert.equal(s.days.filter(d=>d.status==='claimed').length,claimed);
 assert.equal(s.days.filter(d=>d.status==='available').length,claimed<7&&can?1:0);
 if(claimed<7&&can)assert.equal(s.days[claimed].status,'available');
 assert.deepEqual(s.days.map(d=>d.day),[1,2,3,4,5,6,7]);assert.equal(s.days[6].kind,'giftBox');assert.equal(s.days[6].amount,1);
 assert.deepEqual(s.days.slice(0,6).map(d=>d.amount),[100,150,200,250,300,350]);
 assert.equal(s.available,claimed<7&&can);if(claimed===7)assert.equal(s.caption,'本期已领完');
}
console.log('PASS seven-day UI state: exact rewards, available/claimed/locked, gift box and completed button state');
