import { _decorator, Component, Node, EventTouch, EventMouse, UITransform, Vec3 } from 'cc';
import { scenePanExtent } from '../ui/gameplay/SceneSpan';
const { ccclass } = _decorator;
/** One transform for the complete authored chapter: background, props and hotspots. */
@ccclass('ChapterViewport')
export class ChapterViewport extends Component {
    scenes:Node[]=[];
    baseScale=1;
    topInset=0;
    readonly maxZoom=2;
    private zoom=1;
    canPan:()=>boolean=()=>true;
    private down=new Vec3();
    private origin=new Vec3();
    private dragging=false;
    private active=false;
    private multi=false;
    private pinchDistance=0;
    private pinchZoom=1;
    private pinchContent=new Vec3();
    private local(p:{x:number;y:number}):Vec3{return this.node.getComponent(UITransform)!.convertToNodeSpaceAR(new Vec3(p.x,p.y));}
    allowsInput(p:{x:number;y:number}):boolean {
        const q=this.local(p),t=this.node.getComponent(UITransform)!;
        return q.x>=-t.width/2&&q.x<=t.width/2&&q.y>=-t.height/2&&q.y<=t.height/2-this.topInset;
    }
    onLoad():void {
        this.node.on(Node.EventType.TOUCH_START,this.startPan,this,true);
        this.node.on(Node.EventType.TOUCH_MOVE,this.movePan,this,true);
        this.node.on(Node.EventType.TOUCH_END,this.endPan,this,true);
        this.node.on(Node.EventType.TOUCH_CANCEL,this.endPan,this,true);
        this.node.on(Node.EventType.MOUSE_WHEEL,this.wheel,this);
    }
    private startPan(e:EventTouch):void {
        if(!this.canPan()||!this.allowsInput(e.getUILocation()))return;
        this.active=true;const touches=e.getAllTouches();
        if(touches.length>=2){
            const a=this.local(touches[0].getUILocation()),b=this.local(touches[1].getUILocation()),pos=this.scenes[0].position,s=this.scenes[0].scale.x;
            this.multi=true;this.dragging=true;this.pinchDistance=Math.hypot(a.x-b.x,a.y-b.y);this.pinchZoom=this.zoom;
            this.pinchContent.set(((a.x+b.x)/2-pos.x)/s,((a.y+b.y)/2-pos.y)/s,0);e.propagationStopped=true;
        }else{this.down=this.local(e.getUILocation());this.origin=this.scenes[0].position.clone();this.dragging=false;}
    }
    private movePan(e:EventTouch):void {
        if(!this.active||!this.canPan())return;const touches=e.getAllTouches();
        if(this.multi){
            if(touches.length>=2&&this.pinchDistance>0){
                const a=this.local(touches[0].getUILocation()),b=this.local(touches[1].getUILocation());
                this.setZoom(this.pinchZoom*Math.hypot(a.x-b.x,a.y-b.y)/this.pinchDistance);
                const s=this.scenes[0].scale.x;this.moveTo((a.x+b.x)/2-this.pinchContent.x*s,(a.y+b.y)/2-this.pinchContent.y*s);
            }
            e.propagationStopped=true;return;
        }
        const p=this.local(e.getUILocation()),dx=p.x-this.down.x,dy=p.y-this.down.y;
        if(Math.abs(dx)+Math.abs(dy)>8)this.dragging=true;
        if(this.dragging){this.moveTo(this.origin.x+dx,this.origin.y+dy);e.propagationStopped=true;}
    }
    private endPan(e:EventTouch):void {
        if(this.dragging||this.multi)e.propagationStopped=true;
        if(e.getAllTouches().length===0){this.active=false;this.dragging=false;this.multi=false;}
    }
    private wheel(e:EventMouse):void {
        if(!this.canPan()||!this.allowsInput(e.getUILocation()))return;
        this.setZoom(this.zoom*Math.exp(e.getScrollY()*.001),this.local(e.getUILocation()));e.propagationStopped=true;
    }
    /** Zoom is relative to the initial fitted chapter; clamp to 1x..2x. */
    setZoom(value:number,anchor?:Vec3):void {
        if(!Number.isFinite(value)||!this.scenes.length)return;
        const a=anchor||new Vec3(0,-this.topInset/2),old=this.scenes[0],ratio=Math.max(1,Math.min(this.maxZoom,value))/this.zoom,pos=old.position.clone();
        this.zoom=Math.max(1,Math.min(this.maxZoom,value));this.scenes.forEach(s=>s.setScale(this.baseScale*this.zoom,this.baseScale*this.zoom,1));
        this.moveTo(a.x-(a.x-pos.x)*ratio,a.y-(a.y-pos.y)*ratio);
    }
    moveTo(x:number,y:number):void {
        const view=this.node.getComponent(UITransform)!,scene=this.scenes[0],content=scene.getComponent(UITransform)!;
        const bx=scenePanExtent(content.width*scene.scale.x,view.width),by=scenePanExtent(content.height*scene.scale.y,view.height);
        // HUD insets constrain input/focus only. They must never enlarge pan limits.
        this.scenes.forEach(s=>s.setPosition(bx?Math.max(-bx,Math.min(bx,x)):0,by?Math.max(-by,Math.min(by,y)):0));
    }
    reveal(target:Node):void {
        const t=this.node.getComponent(UITransform)!,p=t.convertToNodeSpaceAR(target.getWorldPosition()),pos=this.scenes[0].position;
        this.moveTo(pos.x-p.x,pos.y-p.y-this.topInset/2);
    }
    /** Entry point for a future find-item button. */
    focus(target:Node,zoom=2):void{this.setZoom(zoom);this.reveal(target);}
    snapshot(){const s=this.scenes[0],v=this.node.getComponent(UITransform)!;return {position:{x:s.position.x,y:s.position.y},scale:s.scale.x,baseScale:this.baseScale,zoom:this.zoom,maxZoom:this.maxZoom,topInset:this.topInset,viewportSize:[v.width,v.height]};}
}
