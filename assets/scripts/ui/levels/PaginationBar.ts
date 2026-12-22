import { _decorator, Component, Node, Label, Sprite, EventTouch } from 'cc';
import { UiClickFeedback } from '../common/UiClickFeedback';
const { ccclass, property } = _decorator;
@ccclass('PaginationBar')
export class PaginationBar extends Component {
    @property(Node) previous:Node=null!;
    @property(Node) next:Node=null!;
    @property(Label) indicator:Label=null!;
    private page=0;private count=1;private change:((page:number)=>void)|null=null;
    onLoad():void {
        this.previous.on(Node.EventType.TOUCH_END,this.prev,this);this.next.on(Node.EventType.TOUCH_END,this.forward,this);
    }
    private prev(event:EventTouch):void {event.propagationStopped=true;if(this.page>0)this.change?.(this.page-1);}
    private forward(event:EventTouch):void {event.propagationStopped=true;if(this.page+1<this.count)this.change?.(this.page+1);}
    render(page:number,count:number,change:(page:number)=>void):void {
        this.page=page;this.count=count;this.change=change;this.indicator.string=`${page+1} / ${count}`;
        this.previous.getComponentsInChildren(Sprite).forEach(s=>s.grayscale=page===0);
        this.next.getComponentsInChildren(Sprite).forEach(s=>s.grayscale=page+1>=count);
        const previous=this.previous.getComponent(UiClickFeedback),next=this.next.getComponent(UiClickFeedback);if(previous)previous.enabled=page>0;if(next)next.enabled=page+1<count;
    }
    snapshot(){return {page:this.page+1,count:this.count,previousEnabled:this.page>0,nextEnabled:this.page+1<this.count};}
}
