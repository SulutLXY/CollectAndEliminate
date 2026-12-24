import { OrderDefinition } from '../core/CollectionModel';
import { StoryChapter } from '../gameplay/StoryChapter';
export interface AssetRef { bundle:string; path:string; }
export interface LevelDefinition {
    id:string; title:string;slotId:number;progressId?:number; mode:'collection'|'preview'; uiProfile:string;
    scene:AssetRef; config:AssetRef; designSize:number[]; alternates?:Record<string,AssetRef>;
    scenePresentation?:'contain'|'native-pan'|'cover-pan';
}
export interface LevelRegistry { version:1;campaign:AssetRef;uiProfiles:Record<string,{page:AssetRef;dialogue?:AssetRef}>;levels:LevelDefinition[]; }
export interface ItemBindingConfig { id:string;assetKey:string;kind:string;name:string;shape:number[][]; }
export type LevelStoryConfig=Omit<StoryChapter,'items'|'orders'|'specials'> & {specials:Omit<StoryChapter['specials'][number],'box'>[]};
export interface CollectionLevelConfig { version:1;id:string;items:ItemBindingConfig[];orders:OrderDefinition[];story:LevelStoryConfig; }
export function validateLevelRegistry(data:LevelRegistry):void{
    if(!data||data.version!==1||!Array.isArray(data.levels)||!data.uiProfiles)throw new Error('关卡目录版本无效');
    const ref=(r:AssetRef)=>{if(!r||!r.bundle||!r.path||r.path.includes('..')||r.path.startsWith('/')||r.path.includes('\\'))throw new Error('非法资源引用');};
    ref(data.campaign);
    for(const profile of Object.values(data.uiProfiles)){
        ref(profile.page);if(profile.dialogue)ref(profile.dialogue);
        if(!profile.page.bundle.startsWith('ui-')||(profile.dialogue&&!profile.dialogue.bundle.startsWith('ui-')))throw new Error('UI/章节资源目录混用');
    }
    const ids=new Set<string>(),progress=new Set<number>(),slots=new Set<number>();
    for(const level of data.levels){
        if(!level.id||ids.has(level.id))throw new Error('重复或空关卡ID：'+level.id);ids.add(level.id);
        if(!Number.isInteger(level.slotId)||level.slotId<1||slots.has(level.slotId))throw new Error('重复或非法关卡入口编号');slots.add(level.slotId);
        if(!['collection','preview'].includes(level.mode))throw new Error('未知关卡模式：'+level.id);
        if(level.mode==='collection'&&(!Number.isInteger(level.progressId)||level.progressId!==level.slotId))throw new Error('正式关卡进度编号须与入口一致：'+level.id);
        if(level.progressId!==undefined){if(progress.has(level.progressId))throw new Error('重复剧情关卡编号');progress.add(level.progressId);}
        if(!data.uiProfiles[level.uiProfile]||level.designSize.length!==2||level.designSize.some(n=>!Number.isFinite(n)||n<=0))throw new Error('关卡UI或尺寸配置无效：'+level.id);
        if(level.mode==='collection'&&!data.uiProfiles[level.uiProfile].dialogue)throw new Error('收集模式缺少对话UI：'+level.id);
        if(!data.uiProfiles[level.uiProfile].page.bundle.startsWith('ui-')||!level.scene.bundle.startsWith('level-'))throw new Error('UI/章节资源目录混用：'+level.id);
        const refs=[level.scene,level.config,data.uiProfiles[level.uiProfile].page,...Object.values(level.alternates||{})];
        for(const r of refs)ref(r);
        if(!level.config.bundle.startsWith('level-')||Object.values(level.alternates||{}).some(r=>!r.bundle.startsWith('level-')))throw new Error('UI/章节资源目录混用：'+level.id);
    }
}
export function validateCollectionConfig(config:CollectionLevelConfig):void{
    if(config.version!==1||!config.id||!Array.isArray(config.items)||!Array.isArray(config.orders)||!config.story)throw new Error('关卡配置结构无效');
    const ids=new Set<string>(),stock=new Map<string,number>(),demand=new Map<string,number>();
    for(const item of config.items){
        if(!item.id||ids.has(item.id)||!item.kind||!item.assetKey)throw new Error('道具标识或类型无效：'+item.id);ids.add(item.id);
        if(['x','y','box','order'].some(k=>k in item))throw new Error('道具摆放必须编辑场景预制体：'+item.id);
        if(!item.shape.length||item.shape.some(p=>p.length<6||p.length%2!==0||p.some(n=>!Number.isFinite(n)||n<0||n>1)))throw new Error('无效归一化轮廓：'+item.id);
        stock.set(item.kind,(stock.get(item.kind)||0)+1);
    }
    const orderIds=new Set<string>();
    for(const order of config.orders){if(orderIds.has(order.id)||!Number.isInteger(order.required)||order.required<1)throw new Error('订单标识或数量无效');orderIds.add(order.id);demand.set(order.kind,(demand.get(order.kind)||0)+order.required);}
    for(const [kind,count] of Array.from(demand.entries()))if((stock.get(kind)||0)<count)throw new Error('订单缺货：'+kind);
    if(config.story.essentialId&&!ids.has(config.story.essentialId))throw new Error('执念物绑定不存在：'+config.story.essentialId);
}
