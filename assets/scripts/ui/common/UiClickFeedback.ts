import { _decorator, Component, Node, Animation, Button, CCString, Vec3, isValid } from 'cc';
import { UiMotion } from '../../services/UiMotion';
import { UI_ANIMATIONS } from '../../config/UiAnimationCatalog';
const {ccclass,property}=_decorator;
@ccclass('UiClickFeedback')
export class UiClickFeedback extends Component {
    @property(Node) visual:Node=null!;
    @property(CCString) animationKey='buttonClick';
    private animation:Animation|null=null;
    private plays=0;
    onLoad():void {
        if(!this.visual)throw new Error('点击反馈缺少可见内容节点');
        this.node.on(Node.EventType.TOUCH_START,this.press,this);
        this.node.on(Node.EventType.TOUCH_CANCEL,this.restore,this);
        void this.prepare();
    }
    private async prepare():Promise<void>{try{const animation=await UiMotion.current?.prepare(this.visual,this.animationKey);if(isValid(this)&&animation){this.animation=animation;animation.on(Animation.EventType.FINISHED,this.restore,this);}}catch(error){console.warn('[Click animation]',error);}}
    private press():void {
        if(!this.enabledInHierarchy||this.node.getComponent(Button)?.interactable===false||!this.animation)return;
        this.animation.stop();this.visual.setScale(Vec3.ONE);this.animation.play(UI_ANIMATIONS[this.animationKey as keyof typeof UI_ANIMATIONS]);this.plays++;
    }
    private restore():void {if(this.animation&&isValid(this.animation))this.animation.stop();if(this.visual&&isValid(this.visual))this.visual.setScale(Vec3.ONE);}
    onDisable():void{this.restore();}
    snapshot(){return {name:this.node.name,animation:this.animationKey,ready:!!this.animation,enabled:this.enabledInHierarchy&&this.node.getComponent(Button)?.interactable!==false,plays:this.plays,running:!!this.animation?.getState(UI_ANIMATIONS[this.animationKey as keyof typeof UI_ANIMATIONS])?.isPlaying,scale:this.visual?.scale.x};}
}
