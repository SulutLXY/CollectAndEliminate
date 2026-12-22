import { _decorator, Component, Label, Sprite, SpriteFrame, Node, Button, UITransform, EventTouch } from 'cc';
import { SignInDayState } from './SignInState';
import { UiClickFeedback } from '../common/UiClickFeedback';
import { UiMotion } from '../../services/UiMotion';
const {ccclass,property}=_decorator;
@ccclass('SignInDayView')
export class SignInDayView extends Component {
    @property(Label) dayLabel:Label=null!;
    @property(Label) rewardLabel:Label=null!;
    @property(Sprite) rewardIcon:Sprite=null!;
    @property(Sprite) statusIcon:Sprite=null!;
    @property(Node) highlight:Node=null!;
    @property(Node) todayAnchor:Node=null!;
    @property(SpriteFrame) claimedFrame:SpriteFrame=null!;
    @property(SpriteFrame) lockedFrame:SpriteFrame=null!;
    @property(SpriteFrame) coinFrame:SpriteFrame=null!;
    @property(SpriteFrame) giftBoxFrame:SpriteFrame=null!;
    private state:SignInDayState|null=null;
    private select:((day:number)=>void)|null=null;
    private iconSize={width:0,height:0};
    onLoad():void {
        this.validate();const size=this.statusIcon.node.getComponent(UITransform)!;this.iconSize={width:size.width,height:size.height};
        this.node.on(Node.EventType.TOUCH_END,(event:EventTouch)=>{event.propagationStopped=true;if(this.state?.status==='available'&&this.node.getComponent(UITransform)?.hitTest(event.getLocation()))this.select?.(this.state.day);});
    }
    validate():void{if(!this.dayLabel||!this.rewardLabel||!this.rewardIcon||!this.statusIcon||!this.highlight||!this.todayAnchor||!this.claimedFrame||!this.lockedFrame||!this.coinFrame||!this.giftBoxFrame)throw new Error('签到奖励卡组件引用不完整');}
    render(state:SignInDayState,select:(day:number)=>void):void {
        this.validate();this.state=state;this.select=select;this.dayLabel.string=`第${state.day}天`;this.rewardLabel.string=state.reward;
        this.rewardIcon.sizeMode=Sprite.SizeMode.CUSTOM;this.rewardIcon.spriteFrame=state.kind==='giftBox'?this.giftBoxFrame:this.coinFrame;
        const available=state.status==='available';this.highlight.active=available;this.statusIcon.node.active=!available;
        const frame=state.status==='claimed'?this.claimedFrame:this.lockedFrame;this.statusIcon.sizeMode=Sprite.SizeMode.CUSTOM;this.statusIcon.spriteFrame=frame;
        const width=this.iconSize.width||41,height=this.iconSize.height||37,ratio=Math.min(width/frame.rect.width,height/frame.rect.height);
        this.statusIcon.node.getComponent(UITransform)!.setContentSize(frame.rect.width*ratio,frame.rect.height*ratio);
        const button=this.node.getComponent(Button);if(button)button.interactable=available;
        const feedback=this.node.getComponent(UiClickFeedback);if(feedback)feedback.enabled=available;
    }
    celebrate():void{void UiMotion.current?.playOnce(this.rewardIcon.node,'comboTips');}
    snapshot(){return {...this.state,highlight:this.highlight.active,statusVisible:this.statusIcon.node.active,statusFrame:this.statusIcon.spriteFrame?.name,dayText:this.dayLabel.string,rewardText:this.rewardLabel.string,icon:this.rewardIcon.spriteFrame?.name,rewardScale:this.rewardIcon.node.scale.x};}
}
