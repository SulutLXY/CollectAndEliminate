import { _decorator, Component, Node, Label, BlockInputEvents, Animation, Vec3, isValid } from 'cc';
import { OrderState } from '../../core/CollectionModel';
import { UiMotion } from '../../services/UiMotion';
import { UI_ANIMATIONS } from '../../config/UiAnimationCatalog';
const { ccclass, property } = _decorator;
@ccclass('OrderCardView')
export class OrderCardView extends Component {
    @property(Node) activePanel:Node=null!;
    @property(Node) lockedPanel:Node=null!;
    @property(Label) progress:Label=null!;
    @property(Node) target:Node=null!;
    @property([Node]) activeAdIcons:Node[]=[];
    @property(Node) npc:Node=null!;
    private driver:Node|null=null;
    private animation:Animation|null=null;
    private rest:Vec3|null=null;
    private reference=new Vec3(0.4,0.4,1);
    private queued=0;
    private playing=false;
    private pending=false;
    private generation=0;
    private plays=0;
    onLoad():void {
        this.validate();this.rest=this.npc.scale.clone();
        this.driver=new Node('GetItemAnimationDriver');this.driver.layer=this.node.layer;this.node.addChild(this.driver);
    }
    validate():void {
        // Creator can save a new serialized field as null while its prefab is open.
        // Resolve only within this card, so repeated NPC names never cross-bind slots.
        if(!this.npc){
            const candidates=this.node.children.filter(child=>/^item_NPC(?:[-_]\d+)?$/.test(child.name));
            if(candidates.length===1)this.npc=candidates[0];
        }
        if(!this.activePanel||!this.lockedPanel||!this.progress||!this.target||!this.npc)throw new Error('订单卡缺少组件引用：'+this.node.name);
    }
    /** Queue one full response per actual delivery, including items drained from the tray. */
    receiveItem():void {
        if(!this.enabledInHierarchy||!this.activePanel.active||this.lockedPanel.active)return;
        this.queued++;void this.playNext();
    }
    private finished=():void=>{
        this.playing=false;if(this.rest)this.npc.setScale(this.rest);void this.playNext();
    };
    private async playNext():Promise<void>{
        if(this.pending||this.playing||!this.queued||!this.driver||!this.enabledInHierarchy)return;
        const generation=this.generation;this.pending=true;
        try{
            const motion=UiMotion.current;if(!motion)throw new Error('NPC 动画服务未初始化');
            const animation=await motion.prepare(this.driver,'getItem');
            if(!animation||!isValid(this,true)||generation!==this.generation||!this.enabledInHierarchy)return;
            this.animation=animation;animation.off(Animation.EventType.FINISHED,this.finished,this);
            animation.once(Animation.EventType.FINISHED,this.finished,this);
            // Sample the clip's first frame to normalize its authored 0.4 scale.
            animation.play(UI_ANIMATIONS.getItem);const state=animation.getState(UI_ANIMATIONS.getItem)!;state.time=0;state.sample();
            this.reference.set(this.driver.scale);this.queued--;this.plays++;this.playing=true;
        }catch(error){if(isValid(this,true)&&generation===this.generation)this.cancelReceipt();console.warn('[NPC receipt animation]',error);}
        finally{if(generation===this.generation)this.pending=false;}
    }
    lateUpdate():void {
        if(!this.playing||!this.rest||!this.driver)return;
        const s=this.driver.scale,b=this.reference;
        this.npc.setScale(this.rest.x*(b.x?s.x/b.x:1),this.rest.y*(b.y?s.y/b.y:1),this.rest.z*(b.z?s.z/b.z:1));
    }
    cancelReceipt():void {
        this.generation++;this.queued=0;this.pending=false;this.playing=false;
        if(this.animation&&isValid(this.animation)){this.animation.off(Animation.EventType.FINISHED,this.finished,this);this.animation.stop();}
        if(this.rest&&isValid(this.npc,true))this.npc.setScale(this.rest);
    }
    onDisable():void {this.cancelReceipt();}
    receiptSnapshot(){return {plays:this.plays,queued:this.queued,playing:this.playing,pending:this.pending,scale:{x:this.npc.scale.x,y:this.npc.scale.y,z:this.npc.scale.z}};}
    render(order:OrderState|null,locked:boolean,nameOf:(kind:string)=>string):void {
        this.validate();if(!this.node.getComponent(BlockInputEvents))this.node.addComponent(BlockInputEvents);
        this.activePanel.active=!locked;this.lockedPanel.active=locked;
        this.activeAdIcons.forEach(n=>n.active=false);
        this.progress.string=order?`${nameOf(order.kind)} ${order.collected}/${order.required}`:'已搬完';
        const text=this.lockedPanel.getComponentInChildren(Label);if(text)text.string='工位待开放';
    }
}
