import { _decorator, Component, Animation, CCString, Vec3, isValid } from 'cc';
import { UiMotion } from '../../services/UiMotion';
import { UI_ANIMATIONS } from '../../config/UiAnimationCatalog';
const {ccclass,property}=_decorator;
@ccclass('UiIdleMotion')
export class UiIdleMotion extends Component {
    @property(CCString) animationKey='gameflow';
    private animation:Animation|null=null;
    private generation=0;
    onEnable():void{const generation=++this.generation;void this.play(generation);}
    private async play(generation:number):Promise<void>{try{const animation=await UiMotion.current?.prepare(this.node,this.animationKey);if(animation&&isValid(this)&&this.enabledInHierarchy&&this.generation===generation){this.animation=animation;animation.play(UI_ANIMATIONS[this.animationKey as keyof typeof UI_ANIMATIONS]);}}catch(error){console.warn('[Idle animation]',error);}}
    onDisable():void{this.generation++;if(this.animation&&isValid(this.animation))this.animation.stop();this.node.setPosition(Vec3.ZERO);this.node.setScale(Vec3.ONE);this.node.setRotationFromEuler(Vec3.ZERO);}
}
