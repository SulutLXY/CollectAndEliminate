import { _decorator, Component, Node, Label, Button, UITransform, Vec3, Color, Sprite, game, Game } from 'cc';
import { UiTypography } from '../../services/UiTypography';
import { SignInDayView } from './SignInDayView';
import { signInState } from './SignInState';
const {ccclass,property}=_decorator;
@ccclass('SignInPageView')
export class SignInPageView extends Component {
    @property([SignInDayView]) days:SignInDayView[]=[];
    @property(Label) progress:Label=null!;
    @property(Label) claimText:Label=null!;
    @property(Button) claimButton:Button=null!;
    @property(Node) closeButton:Node=null!;
    @property(Node) todayMarker:Node=null!;
    onRefresh:(()=>void)|null=null;
    private tick=():void=>{this.onRefresh?.();};
    private ensureTodayCaption():void {
        const visual=this.todayMarker.getComponentInChildren(Sprite)?.node||this.todayMarker;
        if(visual.getChildByName('TodayCaption'))return;
        const node=new Node('TodayCaption');visual.addChild(node);node.setPosition(-2,-7);node.setRotationFromEuler(0,0,-12);
        node.addComponent(UITransform).setContentSize(48,28);
        const text=node.addComponent(Label);text.string='今日';text.fontSize=22;text.lineHeight=26;text.enableWrapText=false;text.horizontalAlign=Label.HorizontalAlign.CENTER;text.verticalAlign=Label.VerticalAlign.CENTER;text.color=new Color().fromHEX('#7e3029');UiTypography.apply(text,'title');
    }
    onEnable():void{this.schedule(this.tick,1);game.on(Game.EVENT_SHOW,this.tick,this);}
    onDisable():void{this.unschedule(this.tick);game.off(Game.EVENT_SHOW,this.tick,this);}
    validate():void{if(this.days.length!==7||new Set(this.days).size!==7||!this.progress||!this.claimText||!this.claimButton||!this.closeButton||!this.todayMarker)throw new Error('签到页面须绑定七张奖励卡、进度、领取和关闭按钮');this.days.forEach(day=>day.validate());}
    render(claimed:number,canClaim:boolean,select:(day:number)=>void):void{
        this.validate();this.ensureTodayCaption();const state=signInState(claimed,canClaim);this.progress.string=state.progress;this.claimText.string=state.caption;this.claimButton.interactable=state.available;
        state.days.forEach((day,i)=>this.days[i].render(day,select));
        const today=state.days.findIndex(day=>day.status==='available');this.todayMarker.active=today>=0;
        if(today>=0){this.todayMarker.setParent(this.days[today].todayAnchor);this.todayMarker.setPosition(Vec3.ZERO);}
    }
    private point(n:Node){const t=this.node.getComponent(UITransform)!,p=t.convertToNodeSpaceAR(n.getWorldPosition());return {x:p.x+t.width/2,y:t.height/2-p.y};}
    snapshot(){return {progress:this.progress.string,caption:this.claimText.string,canClaim:this.claimButton.interactable,days:this.days.map(day=>({...day.snapshot(),point:this.point(day.node)})),claim:this.point(this.claimButton.node),close:this.point(this.closeButton),todayVisible:this.todayMarker.active,todayPoint:this.todayMarker.active?this.point(this.todayMarker):null};}
}
