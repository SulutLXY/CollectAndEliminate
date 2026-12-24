import { _decorator, Component, Label, Node, Sprite, SpriteFrame, UITransform, Vec3 } from 'cc';
import { SettlementData, elapsedText, rewardExplanation } from './SettlementState';
import { find } from '../common/UiView';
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
    @property(Node) retry:Node=null!;
    @property(Node) failureHome:Node=null!;
    @property([Node]) successVisuals:Node[]=[];
    @property([Node]) failureVisuals:Node[]=[];
    @property([Node]) earnedStars:Node[]=[];
    @property(Label) failureReward:Label=null!;
    private data:SettlementData|null=null;
    private elapsedRest:Vec3|null=null;
    private reasonRest:Vec3|null=null;
    private resolveVariants():void {
        const get=(name:string)=>{const n=find(this.node,name);if(!n)throw new Error('结算组件缺少节点：'+name);return n;};
        this.retry=this.retry||find(this.node,'Action_retry')||get('Action_retry-001');
        this.failureHome=this.failureHome||find(this.node,'Action_failure_home')||get('Action_home-001');
        this.retry.name='Action_retry';this.failureHome.name='Action_failure_home';
        if(!this.successVisuals.length||this.successVisuals.some(n=>!n))this.successVisuals=['glow_success','hero_success','coin_reward','text_reward_value','text_reward_explanation'].map(get);
        if(!this.failureVisuals.length||this.failureVisuals.some(n=>!n))this.failureVisuals=['glow_failure','hero_failure','failure_reason_tag','text_reward_failure'].map(get);
        if(!this.earnedStars.length||this.earnedStars.some(n=>!n))this.earnedStars=[1,2,3].map(i=>get('star_success_'+i));
        this.failureReward=this.failureReward||get('text_reward_failure').getComponent(Label)!;
    }
    render(data:SettlementData):void {
        this.resolveVariants();
        this.data=data;
        this.title.string=data.won?'委托完成':'委托未完成';
        this.stage.string=`第${data.levelId}关 · ${data.title}`;
        this.elapsed.string='本次用时 '+elapsedText(data.elapsedMs);
        this.successVisuals.forEach(n=>n.active=data.won);
        this.failureVisuals.forEach(n=>n.active=!data.won);
        this.rewardValue.string=`金币 +${data.coins}`;
        this.failureReward.string='本次未获得奖励';
        const reason=find(this.node,'failure_reason_tag')!;
        if(!this.elapsedRest)this.elapsedRest=this.elapsed.node.position.clone();
        if(!this.reasonRest)this.reasonRest=reason.position.clone();
        this.elapsed.node.setPosition(this.elapsedRest);reason.setPosition(this.reasonRest);
        // The merged authored page places the shared time and failure tag in the
        // same row. Separate them only when their actual rectangles overlap.
        const t=this.elapsed.node.getComponent(UITransform)!,r=reason.getComponent(UITransform)!;
        if(!data.won&&reason.parent===this.elapsed.node.parent&&Math.abs(this.elapsedRest.x-this.reasonRest.x)<(t.width+r.width)/2&&Math.abs(this.elapsedRest.y-this.reasonRest.y)<(t.height+r.height)/2){
            const center=(this.elapsedRest.x+this.reasonRest.x)/2,total=t.width+r.width+40;
            reason.setPosition(center-total/2+r.width/2,this.reasonRest.y,this.reasonRest.z);
            this.elapsed.node.setPosition(center+total/2-t.width/2,this.elapsedRest.y,this.elapsedRest.z);
        }
        for(const name of ['time_rule_0','time_rule_1']){const n=find(this.node,name);if(n)n.active=data.won;}
        this.rewardNote.string=rewardExplanation(data);
        this.earnedStars.forEach((n,i)=>n.active=data.won&&i<data.stars);
        this.primary.active=data.won&&data.nextLevel!==null;
        this.home.active=data.won;this.replay.active=data.won;
        this.retry.active=!data.won;this.failureHome.active=!data.won;
    }
    private point(n:Node){const t=this.node.getComponent(UITransform)!,p=t.convertToNodeSpaceAR(n.getWorldPosition());return {x:p.x+t.width/2,y:t.height/2-p.y};}
    snapshot(){const won=!!this.data?.won,primary=won?this.primary:this.retry;return {data:this.data,title:this.title.string,time:this.elapsed.string,reward:won?this.rewardValue.string:this.failureReward.string,note:won?this.rewardNote.string:'',
        stars:this.earnedStars.map(n=>n.active),
        primary:primary.active?this.point(primary):null,home:this.point(won?this.home:this.failureHome),replay:this.replay.active?this.point(this.replay):null};}
}
