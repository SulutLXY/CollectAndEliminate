import { _decorator, Component, Node, Label, Sprite, SpriteFrame, EventTouch, Color } from 'cc';
import { LevelCardState } from './LevelCardState';
const { ccclass, property } = _decorator;
@ccclass('LevelCardView')
export class LevelCardView extends Component {
    @property(Sprite) body:Sprite=null!;
    @property(Sprite) header:Sprite=null!;
    @property(SpriteFrame) normalBody:SpriteFrame=null!;
    @property(SpriteFrame) lockedBody:SpriteFrame=null!;
    @property(SpriteFrame) normalHeader:SpriteFrame=null!;
    @property(SpriteFrame) lockedHeader:SpriteFrame=null!;
    @property(Label) number:Label=null!;
    @property(Label) title:Label=null!;
    @property(Label) status:Label=null!;
    @property(Label) time:Label=null!;
    @property(Node) lock:Node=null!;
    @property(Node) current:Node=null!;
    private state:LevelCardState|null=null;
    private onSelect:((id:number)=>void)|null=null;
    onLoad():void {this.node.on(Node.EventType.TOUCH_END,this.select,this);}
    private select(event:EventTouch):void {event.propagationStopped=true;if(this.state)this.onSelect?.(this.state.id);}
    render(state:LevelCardState,onSelect:(id:number)=>void):void {
        if(!this.body||!this.header||!this.number||!this.title||!this.status||!this.time||!this.lock||!this.current)throw new Error('关卡卡片引用不完整');
        this.state=state;this.onSelect=onSelect;this.node.active=true;
        this.body.spriteFrame=state.locked?this.lockedBody:this.normalBody;this.header.spriteFrame=state.locked?this.lockedHeader:this.normalHeader;
        this.number.string=`第${state.id}关`;this.title.string=state.title;this.status.string=state.status;this.time.string=state.time;
        this.title.color=new Color().fromHEX(state.locked?'#536779':'#223343');this.status.color=new Color().fromHEX(state.status.includes('★')?'#be8b2f':'#596d7d');
        this.lock.active=state.locked;this.current.active=state.current;
    }
    snapshot(){return this.state;}
}
