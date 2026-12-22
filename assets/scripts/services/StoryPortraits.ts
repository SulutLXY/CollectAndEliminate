import { JsonAsset, SpriteFrame } from 'cc';
import { BundleLoader } from './BundleLoader';
import { DialogueLine } from '../gameplay/DialogueSession';
interface Catalog { characters: Record<string,{expressions:Record<string,{spriteFramePath:string}>}>; }
export class StoryPortraits {
    private requests=new Map<string,Promise<SpriteFrame>>();
    constructor(private loader:BundleLoader){}
    async load(lines:DialogueLine[]):Promise<Map<string,SpriteFrame>> {
        const bundle=await this.loader.load('MainUI');
        const catalog=await new Promise<JsonAsset>((resolve,reject)=>bundle.load('characters/configs/characters',JsonAsset,(e,a)=>e?reject(e):resolve(a)));
        const data=catalog.json as Catalog;
        const keys=Array.from(new Set(lines.map(l=>l.portrait).filter(k=>k&&k!=='none')));
        const frames=await Promise.all(keys.map(async key=>{
            const [character,expression]=key!.split(':');const item=data.characters[character]?.expressions[expression];
            if(!item)throw new Error('未登记的剧情表情：'+key);
            if(!this.requests.has(key!)){
                const request=new Promise<SpriteFrame>((resolve,reject)=>bundle.load('characters/'+item.spriteFramePath,SpriteFrame,(e,a)=>e?reject(e):resolve(a)));
                this.requests.set(key!,request);request.catch(()=>this.requests.delete(key!));
            }
            return [key!,await this.requests.get(key!)!] as const;
        }));
        return new Map(frames);
    }
}
