import { JsonAsset, Node, UITransform, Vec3, Mask, isValid } from 'cc';
import { ChapterViewport } from '../levels/ChapterViewport';
import { BundleLoader } from './BundleLoader';
import { AssetRef, LevelRegistry, LevelDefinition, CollectionLevelConfig, validateLevelRegistry, validateCollectionConfig } from '../config/LevelDefinition';
import { find } from '../ui/common/UiView';
import { ChapterSceneView } from '../levels/ChapterSceneView';
import { DialogueLine } from '../gameplay/DialogueSession';
export interface MountedLevel { root:Node;definition:LevelDefinition;scene:Node;alternates:Record<string,Node>;dialogue:Node|null;data:unknown;view:ChapterSceneView|null; }
/** The single composition boundary: no prefab has a static UI-to-chapter reference. */
export class LevelAssembler {
    private catalog:Promise<LevelRegistry>|null=null;
    constructor(private loader:BundleLoader){}
    registry():Promise<LevelRegistry>{
        if(!this.catalog){this.catalog=this.loader.load('level-config').then(b=>new Promise<LevelRegistry>((resolve,reject)=>b.load('configs/levels',JsonAsset,(e,a)=>{if(e){reject(e);return;}try{const r=a.json as LevelRegistry;validateLevelRegistry(r);resolve(r);}catch(error){reject(error);}})));this.catalog.catch(()=>this.catalog=null);}
        return this.catalog;
    }
    private async json(ref:AssetRef):Promise<unknown>{const b=await this.loader.load(ref.bundle);return new Promise((resolve,reject)=>b.load(ref.path,JsonAsset,(e,a)=>e?reject(e):resolve(JSON.parse(JSON.stringify(a.json)))));}
    async campaign():Promise<{failureLines:DialogueLine[]}>{return this.json((await this.registry()).campaign) as Promise<{failureLines:DialogueLine[]}>;}
    async load(id:string|number):Promise<MountedLevel>{
        const registry=await this.registry(),definition=registry.levels.find(l=>typeof id==='number'?l.progressId===id:l.id===id);
        if(!definition)throw new Error('未登记关卡：'+id);const profile=registry.uiProfiles[definition.uiProfile];
        const nodes:Node[]=[];const create=async(ref:AssetRef)=>{const n=await this.loader.create(ref.bundle,ref.path);nodes.push(n);return n;};
        const alternatives=Object.entries(definition.alternates||{});
        const requests=[create(profile.page),create(definition.scene),this.json(definition.config),profile.dialogue?create(profile.dialogue):Promise.resolve(null),...alternatives.map(([,r])=>create(r))];
        const results=await Promise.all(requests.map(p=>p.then(value=>({value,error:null as unknown}),error=>({value:null,error}))));const failure=results.find(r=>r.error);
        if(failure){nodes.forEach(n=>n.destroy());throw failure.error;}
        const values=results.map(r=>r.value),root=values[0] as Node,scene=values[1] as Node;root.active=false;
        try{
            const required=definition.mode==='collection'?['HudRoot','SceneSlot','DialogueSlot','Action_back','Action_hint','Action_undo','Action_review','TrayContent','Coins','StageTitle','GameplayNotice','Order_0','Order_1']:['HudRoot','SceneSlot','DialogueSlot','Action_original','Action_complete','Action_empty','Action_back','Title','Selection','SelectionText'];
            if(definition.mode==='collection')required.push(...Array.from({length:7},(_,i)=>'TraySlot_'+i),'OrderTarget_0','OrderTarget_1');
            for(const name of required)if(!find(root,name))throw new Error('UI接口节点缺失：'+name);
            const mount=find(root,'SceneSlot'),overlay=find(root,'DialogueSlot');if(!mount||!overlay)throw new Error('UI缺少标准挂载点');
            const target=mount.getComponent(UITransform)!,[w,h]=definition.designSize,scale=definition.scenePresentation==='native-pan'?1:Math.min(target.width/w,target.height/h);
            const content=scene.getComponent(UITransform)!;if(content.width!==w||content.height!==h)throw new Error('场景设计尺寸与目录不一致：'+definition.id);
            const attach=(n:Node)=>{mount.addChild(n);n.setPosition(Vec3.ZERO);n.setScale(scale,scale,1);};attach(scene);
            const alternates:Record<string,Node>={};alternatives.forEach(([key],i)=>{const n=values[i+4] as Node;attach(n);n.active=false;alternates[key]=n;});
            if(definition.scenePresentation==='native-pan'){
                const mask=mount.getComponent(Mask)||mount.addComponent(Mask);mask.type=Mask.Type.GRAPHICS_RECT;
                const viewport=mount.addComponent(ChapterViewport);viewport.scenes=[scene,...Object.values(alternates)];
            }
            const dialogue=values[3] as Node|null;if(dialogue)overlay.addChild(dialogue);
            if(dialogue)for(const name of ['PortraitSlot','Portrait','Speaker','DialogueBody','Direction','Continue'])if(!find(dialogue,name))throw new Error('对话UI接口节点缺失：'+name);
            const data=values[2];if((data as {id:string}).id!==definition.id)throw new Error('配置ID与关卡目录不一致：'+definition.id);
            if(definition.mode==='collection'){
                const config=data as CollectionLevelConfig;validateCollectionConfig(config);
                if(config.id!==definition.id||config.story.id!==definition.progressId)throw new Error('关卡配置ID与目录不匹配：'+definition.id);
            }
            const view=definition.mode==='collection'?new ChapterSceneView(scene,data as CollectionLevelConfig):null;
            return {root,scene,definition,alternates,dialogue,data,view};
        }catch(error){if(isValid(root))root.destroy();nodes.filter(n=>!n.parent&&isValid(n)).forEach(n=>n.destroy());throw error;}
    }
}
