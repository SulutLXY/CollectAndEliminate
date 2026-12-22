const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const {CollectionModel}=require('../assets/scripts/core/CollectionModel.ts');
const {ChapterEvents}=require('../assets/scripts/gameplay/StoryChapter.ts');
const {paginateDialogue}=require('../assets/scripts/gameplay/DialogueSession.ts');
const {LEVELS}=require('../assets/scripts/config/GameConfig.ts');
const campaign=require('../configs/story/story-chapters.json');
assert.equal(campaign.chapters.length,7);assert.equal(campaign.failureLines.length,3);
assert.equal(crypto.createHash('sha256').update(fs.readFileSync(path.join(__dirname,'..',campaign.source))).digest('hex'),campaign.sourceSHA256);
assert.deepEqual(campaign.chapters.map(c=>c.intro.length),[10,9,7,6,8,9,6]);
for(const chapter of campaign.chapters){
 const current=require('../configs/levels/chapters/chapter-'+String(chapter.id).padStart(2,'0')+'.json');
 if(LEVELS[chapter.id-1].playable){assert.equal(LEVELS[chapter.id-1].title,current.story.title);assert.equal(LEVELS[chapter.id-1].relicId,current.story.relicId);}
 const model=new CollectionModel(chapter.items,chapter.orders);
 if(chapter.essentialId){const key=model.get(chapter.essentialId);assert.equal(key.blockers.size,chapter.items.length-1);assert.equal(model.collect(key.id).reason,'blocked');assert(chapter.awakening.length);}
 for(const order of chapter.orders)assert.equal(chapter.items.filter(i=>i.kind===order.kind).length,order.required);
 while(model.status==='playing'){const item=model.hint();assert(item);assert(model.collect(item.id).ok);}
 assert.equal(model.status,'won','chapter '+chapter.id);assert.equal(model.remaining,0);assert.equal(model.tray.length,0);
 for(const lines of [chapter.intro,chapter.awakening,chapter.ending,...chapter.specials.map(h=>h.lines)]){
  const pages=paginateDialogue(lines);
  assert.equal(pages.map(l=>l.text.replace(/\n/g,'')).join(''),lines.map(l=>l.text.replace(/\n/g,'')).join(''),'pagination must preserve every script character');
  assert(pages.every(l=>l.text.split('\n').length<=3));
 }
}
console.log('PASS seven source-script chapters, lossless three-line pagination, matching metadata and all authored map inventories');
const chapter=campaign.chapters[2],events=new ChapterEvents();
assert.equal(events.take('awakening',chapter.awakening).length,4);assert.equal(events.take('awakening',chapter.awakening).length,0);
assert.equal(new ChapterEvents().take('awakening',chapter.awakening).length,4,'new attempts reset triggers');
assert.deepEqual(campaign.chapters.filter(c=>c.phaseComplete).map(c=>c.id),[3,5,6]);
assert(!campaign.chapters[4].essentialId&&!campaign.chapters[5].essentialId,'temple transition stages must not invent a revelation');
const six=campaign.chapters[5],failure=new CollectionModel(six.items,six.orders);
while(failure.status==='playing'){
 const wrong=failure.available().find(i=>!failure.slots.some(s=>s&&s.kind===i.kind));assert(wrong);failure.collect(wrong.id);
}
assert.equal(failure.status,'lost');assert.equal(failure.tray.length,7);
console.log('PASS once-per-attempt revelations, multi-stage continuity and a real seven-slot failure route');
