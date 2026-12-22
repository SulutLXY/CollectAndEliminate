import { _decorator, Component, Label, Node, Sprite, SpriteFrame, Button, UITransform, Vec3 } from 'cc';
import { SettlementData, elapsedText, rewardExplanation } from './SettlementState';
const {ccclass,property}=_decorator;
@ccclass('SettlementPageView')
export class SettlementPageView extends Component {
    @property(Label) title:Label=null!;
    @property(Label) stage:Label=null!;
    @property(Label) elapsed:Label=null!;
    @property(Label) rewardValue:Label=null!;
    @property(Label) rewardNote:Label=null!;
    @property([Sprite]) stars:Sprite[]=[];
    @property(SpriteFrame) filledStar:SpriteFrame=null!;
    @property(SpriteFrame) emptyStar:SpriteFrame=null!;
    @property(Node) primary:Node=null!;
    @property(Node) home:Node=null!;
    @property(Node) replay:Node=null!;
    private data:SettlementData|null=null;
    render(data:SettlementData):void {
        this.data=data;
        this.title.string=data.won?'委托完成':'委托未完成';
        this.stage.string=`第${data.levelId}关 · ${data.title}`;
        this.elapsed.string='本次用时 '+elapsedText(data.elapsedMs);
        this.rewardValue.string=data.won?`金币 +${data.coins}`:'本次未获得奖励';
        this.rewardNote.string=rewardExplanation(data);
        this.stars.forEach((s,i)=>s.spriteFrame=data.won&&i<data.stars?this.filledStar:this.emptyStar);
        this.primary.active=!data.won||data.nextLevel!==null;
    }
    private point(n:Node){const t=this.node.getComponent(UITransform)!,p=t.convertToNodeSpaceAR(n.getWorldPosition());return {x:p.x+t.width/2,y:t.height/2-p.y};}
    snapshot(){return {data:this.data,title:this.title.string,time:this.elapsed.string,reward:this.rewardValue.string,note:this.rewardNote.string,
        stars:this.stars.map(s=>s.spriteFrame===this.filledStar),
        primary:this.primary.active?this.point(this.primary):null,home:this.point(this.home),replay:this.replay?this.point(this.replay):null};}
}
