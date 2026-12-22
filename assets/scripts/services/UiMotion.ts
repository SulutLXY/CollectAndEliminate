import { Animation, AnimationClip, Node, isValid, assetManager } from 'cc';
import { UI_ANIMATIONS, UI_ANIMATION_DIRECTORY } from '../config/UiAnimationCatalog';
import { BundleLoader } from './BundleLoader';
export class UiMotion {
    static current:UiMotion|null=null;
    private clips=new Map<string,Promise<AnimationClip>>();
    constructor(private loader:BundleLoader){UiMotion.current=this;}
    private clip(key:keyof typeof UI_ANIMATIONS):Promise<AnimationClip>{
        // These authored clips import as CCON binary (.bin); Creator 3.8.8 omits
        // their extension map in this project. Use the public request extension
        // instead of letting the loader guess JSON.
        const name=UI_ANIMATIONS[key];if(!this.clips.has(name)){const request=this.loader.load('MainUI').then(()=>new Promise<AnimationClip>((resolve,reject)=>assetManager.loadAny({path:UI_ANIMATION_DIRECTORY+name,bundle:'MainUI',type:AnimationClip,ext:'.cconb'},(e,a:AnimationClip)=>e?reject(e):resolve(a))));this.clips.set(name,request);request.catch(()=>this.clips.delete(name));}return this.clips.get(name)!;
    }
    async warm():Promise<void>{await Promise.all([this.clip('windowOpen'),this.clip('buttonClick'),this.clip('shakeTips'),this.clip('getItem')]);}
    async verify(){return Promise.all((Object.keys(UI_ANIMATIONS) as (keyof typeof UI_ANIMATIONS)[]).map(async key=>{const clip=await this.clip(key);return {key,name:clip.name,duration:clip.duration};}));}
    async prepare(target:Node,key:string):Promise<Animation|null>{
        if(!(key in UI_ANIMATIONS))throw new Error('未登记动画：'+key);
        const clip=await this.clip(key as keyof typeof UI_ANIMATIONS);if(!isValid(target,true))return null;
        const animation=target.getComponent(Animation)||target.addComponent(Animation);
        if(!animation.getState(clip.name))animation.addClip(clip);animation.defaultClip=clip;return animation;
    }
    async playOnce(target:Node,key:string):Promise<void>{
        try{const animation=await this.prepare(target,key);if(!animation||!target.activeInHierarchy)return;const scale=target.scale.clone(),rotation=target.eulerAngles.clone();animation.once(Animation.EventType.FINISHED,()=>{if(isValid(target,true)){target.setScale(scale);target.setRotationFromEuler(rotation);}});animation.play();}catch(error){console.warn('[UI animation]',error);}
    }
    async windowOpen(target:Node):Promise<void>{
        try{const animation=await this.prepare(target,'windowOpen');if(!animation||!target.activeInHierarchy)return;animation.play();
        }catch(error){console.warn('[UI animation]',error);}
    }
}
