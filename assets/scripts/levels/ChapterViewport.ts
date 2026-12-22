import { _decorator, Component, Node, EventTouch, UITransform, Vec3 } from 'cc';
const { ccclass } = _decorator;
/** Move a native-size chapter inside its UI viewport; never scale chapter content. */
@ccclass('ChapterViewport')
export class ChapterViewport extends Component {
    scenes:Node[]=[];
    canPan:()=>boolean=()=>true;
    private down=new Vec3();
    private origin=new Vec3();
    private dragging=false;
    private point(e:EventTouch):Vec3 {const p=e.getUILocation();return this.node.getComponent(UITransform)!.convertToNodeSpaceAR(new Vec3(p.x,p.y));}
    onLoad():void {
        this.node.on(Node.EventType.TOUCH_START,this.startPan,this,true);
        this.node.on(Node.EventType.TOUCH_MOVE,this.movePan,this,true);
        this.node.on(Node.EventType.TOUCH_END,this.endPan,this,true);
        this.node.on(Node.EventType.TOUCH_CANCEL,this.endPan,this,true);
    }
    private startPan(e:EventTouch):void {if(!this.canPan())return;this.down=this.point(e);this.origin=this.scenes[0].position.clone();this.dragging=false;}
    private movePan(e:EventTouch):void {if(!this.canPan())return;const p=this.point(e),dx=p.x-this.down.x,dy=p.y-this.down.y;if(Math.abs(dx)+Math.abs(dy)>8)this.dragging=true;if(this.dragging){this.moveTo(this.origin.x+dx,this.origin.y+dy);e.propagationStopped=true;}}
    private endPan(e:EventTouch):void {if(this.dragging)e.propagationStopped=true;this.dragging=false;}
    moveTo(x:number,y:number):void {
        const view=this.node.getComponent(UITransform)!,content=this.scenes[0].getComponent(UITransform)!;
        const bx=Math.max(0,(content.width-view.width)/2),by=Math.max(0,(content.height-view.height)/2);
        this.scenes.forEach(s=>s.setPosition(Math.max(-bx,Math.min(bx,x)),Math.max(-by,Math.min(by,y))));
    }
    reveal(target:Node):void {
        const t=this.node.getComponent(UITransform)!,p=t.convertToNodeSpaceAR(target.getWorldPosition()),pos=this.scenes[0].position;
        this.moveTo(pos.x-p.x,pos.y-p.y);
    }
    snapshot(){const s=this.scenes[0],v=this.node.getComponent(UITransform)!;return {position:{x:s.position.x,y:s.position.y},scale:s.scale.x,viewportSize:[v.width,v.height]};}
}
