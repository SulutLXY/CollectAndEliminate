import { _decorator, Component, Node, Animation, Vec3, Quat, isValid } from 'cc';
import { UiMotion } from '../services/UiMotion';
import { UI_ANIMATIONS } from '../config/UiAnimationCatalog';
const {ccclass}=_decorator;
/** Sample the authored clip on a neutral driver, then apply its pose relative to the item. */
@ccclass('CollectibleShake')
export class CollectibleShake extends Component {
    private driver:Node|null=null;
    private animation:Animation|null=null;
    private rest:{position:Vec3;scale:Vec3;rotation:Quat}|null=null;
    private pending=false;
    private playing=false;
    private generation=0;
    private plays=0;
    private rotation=new Quat();
    private finished=():void=>{this.cancel();};
    onLoad():void {
        this.rest={position:this.node.position.clone(),scale:this.node.scale.clone(),rotation:this.node.rotation.clone()};
        this.driver=new Node('ShakeTipsDriver');this.driver.layer=this.node.layer;this.node.addChild(this.driver);
    }
    async play():Promise<void>{
        if(this.pending||this.playing||!this.driver||!this.enabledInHierarchy)return;
        const generation=++this.generation;this.pending=true;
        try{
            const motion=UiMotion.current;if(!motion)throw new Error('遮挡动画服务未初始化');
            const animation=await motion.prepare(this.driver,'shakeTips');
            if(!animation||!isValid(this,true)||generation!==this.generation||!this.enabledInHierarchy)return;
            this.animation=animation;animation.off(Animation.EventType.FINISHED,this.finished,this);
            animation.once(Animation.EventType.FINISHED,this.finished,this);
            this.driver.setScale(Vec3.ONE);this.driver.setRotationFromEuler(Vec3.ZERO);
            this.pending=false;this.playing=true;this.plays++;animation.play(UI_ANIMATIONS.shakeTips);
        }catch(error){if(isValid(this,true)&&generation===this.generation)this.cancel();console.warn('[Blocked item animation]',error);}
        finally{if(generation===this.generation)this.pending=false;}
    }
    lateUpdate():void{
        if(!this.playing||!this.rest||!this.driver)return;
        const delta=this.driver.scale;
        this.node.setScale(this.rest.scale.x*delta.x,this.rest.scale.y*delta.y,this.rest.scale.z*delta.z);
        Quat.multiply(this.rotation,this.rest.rotation,this.driver.rotation);this.node.setRotation(this.rotation);
    }
    cancel():void{
        this.generation++;this.pending=false;this.playing=false;
        if(this.animation&&isValid(this.animation)){this.animation.off(Animation.EventType.FINISHED,this.finished,this);this.animation.stop();}
        if(this.rest&&isValid(this.node,true)){this.node.setPosition(this.rest.position);this.node.setScale(this.rest.scale);this.node.setRotation(this.rest.rotation);}
        if(this.driver&&isValid(this.driver,true)){this.driver.setScale(Vec3.ONE);this.driver.setRotationFromEuler(Vec3.ZERO);}
    }
    onDisable():void{this.cancel();}
    snapshot(){const s=this.node.scale,q=this.node.rotation,p=this.node.position;return {playing:this.playing,pending:this.pending,plays:this.plays,position:{x:p.x,y:p.y,z:p.z},scale:{x:s.x,y:s.y,z:s.z},rotation:{x:q.x,y:q.y,z:q.z,w:q.w}};}
}
