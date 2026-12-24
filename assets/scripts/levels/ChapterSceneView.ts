import { Node, UITransform, Vec3, Quat, Sprite, Label, Graphics, Color, Layers, tween, EventTouch } from 'cc';
import { ChapterBinding } from './ChapterBinding';
import { CollectionLevelConfig } from '../config/LevelDefinition';
import { ItemState } from '../core/CollectionModel';
import { StoryChapter, StoryItem } from '../gameplay/StoryChapter';
import { ChapterViewport } from './ChapterViewport';
import { CollectibleShake } from './CollectibleShake';
/** Owns only the mounted chapter. Prefab transforms, not UI coordinates, place items. */
export class ChapterSceneView {
    private bindings=new Map<string,ChapterBinding>();
    private initial=new Map<string,{position:Vec3;scale:Vec3;rotation:Quat}>();
    private hint:Node;
    readonly chapter:StoryChapter;
    constructor(readonly root:Node,config:CollectionLevelConfig){
        for(const binding of root.getComponentsInChildren(ChapterBinding)){
            if(!binding.id||this.bindings.has(binding.id))throw new Error('场景绑定ID为空或重复：'+binding.id);
            this.bindings.set(binding.id,binding);this.initial.set(binding.id,{position:binding.node.position.clone(),scale:binding.node.scale.clone(),rotation:binding.node.rotation.clone()});
            if(binding.role==='item'&&!binding.node.getComponent(CollectibleShake))binding.node.addComponent(CollectibleShake);
        }
        const items:StoryItem[]=config.items.map((entry,index)=>{
            const b=this.bindings.get(entry.id);if(!b||b.role!=='item'||b.assetKey!==entry.assetKey)throw new Error('场景道具与关卡配置不匹配：'+entry.id);
            const box=this.box(b.node),polygons=entry.shape.map(shape=>Array.from({length:shape.length/2},(_,i)=>this.normalizedPoint(b.node,shape[i*2],shape[i*2+1])));
            return {id:entry.id,kind:entry.kind,name:entry.name,x:box[0]+box[2]/2,y:box[1]+box[3]/2,box,scale:1,angle:0,order:index,hitPolygons:polygons};
        });
        // Scene hierarchy is the rendering and occlusion authority.
        const order=root.getComponentsInChildren(ChapterBinding).filter(b=>b.role==='item').map(b=>b.id);
        if(order.length!==items.length)throw new Error('场景有未登记道具或配置缺项');items.forEach(i=>i.order=order.indexOf(i.id));
        const specials=config.story.specials.map(h=>{const b=this.bindings.get(h.id);if(!b||b.role!=='hotspot')throw new Error('缺少剧情触发节点：'+h.id);return {...h,box:this.box(b.node)};});
        if(config.story.revealLabel&&!this.bindings.get(config.story.revealLabel.id)?.node.getComponent(Label))throw new Error('缺少剧情文字绑定：'+config.story.revealLabel.id);
        this.chapter={...config.story,items,orders:config.orders,specials};
        this.hint=new Node('SceneHint');this.hint.layer=Layers.Enum.UI_2D;this.hint.addComponent(UITransform);root.addChild(this.hint);
    }
    private normalizedPoint(n:Node,u:number,v:number):{x:number;y:number}{
        const t=n.getComponent(UITransform)!;const world=t.convertToWorldSpaceAR(new Vec3((u-t.anchorX)*t.width,(1-v-t.anchorY)*t.height));
        const r=this.root.getComponent(UITransform)!,p=r.convertToNodeSpaceAR(world);return {x:p.x+r.width/2,y:r.height/2-p.y};
    }
    private box(n:Node):number[]{
        const corners=[[0,0],[0,1],[1,0],[1,1]].map(([u,v])=>this.normalizedPoint(n,u,v));
        const x=Math.min(...corners.map(p=>p.x)),y=Math.min(...corners.map(p=>p.y));return [x,y,Math.max(...corners.map(p=>p.x))-x,Math.max(...corners.map(p=>p.y))-y];
    }
    pointer(event:EventTouch):{x:number;y:number}|null{
        const viewport=this.root.parent?.getComponent(ChapterViewport);if(viewport&&!viewport.allowsInput(event.getUILocation()))return null;
        const p=event.getUILocation(),t=this.root.getComponent(UITransform)!,q=t.convertToNodeSpaceAR(new Vec3(p.x,p.y));
        const result={x:q.x+t.width/2,y:t.height/2-q.y};return result.x<0||result.x>t.width||result.y<0||result.y>t.height?null:result;
    }
    coordinateMap(ui:Node):{offsetX:number;offsetY:number;scaleX:number;scaleY:number}{
        const r=this.root.getComponent(UITransform)!,t=ui.getComponent(UITransform)!;
        const convert=(x:number,y:number)=>{const q=t.convertToNodeSpaceAR(r.convertToWorldSpaceAR(new Vec3(x-r.width/2,r.height/2-y)));return {x:q.x+t.width/2,y:t.height/2-q.y};};
        const a=convert(0,0),b=convert(1,1);return {offsetX:a.x,offsetY:a.y,scaleX:b.x-a.x,scaleY:b.y-a.y};
    }
    refresh(items:ItemState[]):void{
        for(const item of items){
            const b=this.bindings.get(item.id)!,start=this.initial.get(item.id)!;b.node.getComponent(CollectibleShake)?.cancel();b.node.active=!item.removed;b.node.setPosition(start.position);b.node.setScale(start.scale);b.node.setRotation(start.rotation);
            const caption=b.node.getChildByName('Caption')?.getComponent(Label);
            if(caption&&item.id===this.chapter.essentialId)caption.string=item.blockers.size?'尚未整理的箱底':this.chapter.essentialName!;
        }
    }
    icon(id:string):Sprite|null {const b=this.bindings.get(id)!;return b.assetKey.startsWith('prototype/')?null:b.node.getComponent(Sprite);}
    setLabel(id:string,value:string):void{const l=this.bindings.get(id)?.node.getComponent(Label);if(!l)throw new Error('缺少场景文字绑定：'+id);l.string=value;}
    clearHint():void{this.hint.getComponent(Graphics)?.clear();}
    showHint(id:string):void{
        this.bindings.get(id)!.node.getComponent(CollectibleShake)?.cancel();
        this.root.parent?.getComponent(ChapterViewport)?.reveal(this.bindings.get(id)!.node);
        this.clearHint();const [x,y,w,h]=this.box(this.bindings.get(id)!.node),t=this.root.getComponent(UITransform)!;
        const g=this.hint.getComponent(Graphics)||this.hint.addComponent(Graphics);g.strokeColor=new Color(255,221,100,255);g.lineWidth=4;g.roundRect(x-t.width/2-4,t.height/2-y-h-4,w+8,h+8,10);g.stroke();
    }
    viewportSnapshot(){return this.root.parent?.getComponent(ChapterViewport)?.snapshot()||null;}
    /** Find-item integration: zoom the entire chapter and reveal an uncollected item. */
    focusItem(id:string,zoom=2):boolean {
        const binding=this.bindings.get(id),viewport=this.root.parent?.getComponent(ChapterViewport);
        if(!binding||binding.role!=='item'||!binding.node.active||!viewport)return false;
        viewport.focus(binding.node,zoom);this.showHint(id);return true;
    }
    shake(id:string):void{const binding=this.bindings.get(id);if(binding?.role==='item')void binding.node.getComponent(CollectibleShake)?.play();}
    shakeSnapshot(){return Array.from(this.bindings.values()).filter(b=>b.role==='item').map(b=>({id:b.id,...b.node.getComponent(CollectibleShake)?.snapshot()}));}
    animate(id:string,ui:Node,destination:Vec3,done:()=>void):void{
        const n=this.bindings.get(id)!.node,parent=n.parent!,index=n.getSiblingIndex(),start=this.initial.get(id)!;
        n.getComponent(CollectibleShake)?.cancel();
        n.setParent(ui,true);const scale=n.scale.clone();
        tween(n).to(.23,{position:destination,scale:new Vec3(scale.x*.35,scale.y*.35,1)}).call(()=>{n.setParent(parent,false);n.setSiblingIndex(index);n.setPosition(start.position);n.setScale(start.scale);n.setRotation(start.rotation);done();}).start();
    }
}
