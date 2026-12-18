import { _decorator, Component, Node, Sprite, Color, Graphics, EventTouch, UITransform, Vec3 } from 'cc';
import { find } from '../common/UiView';
import { contains, Polygon } from '../../core/Geometry';
import { ChapterBinding } from '../../levels/ChapterBinding';
import { uiText } from './UiBindings';
const { ccclass }=_decorator;
interface SceneLayer { id:string;name:string;selectable:boolean;shape?:number[][]; }
interface PlacedLayer { id:string;name:string;selectable:boolean;box:number[];polygons?:Polygon[]; }
export interface PreviewLayout { title:string;variants:Record<string,SceneLayer[]>; }
@ccclass('ScenePreviewSession')
export class ScenePreviewSession extends Component {
    layout!:PreviewLayout;
    scenes!:Record<string,Node>;
    onExit?:()=>void;
    private variant='complete';
    private empty=false;
    private selected='';
    private outline!:Node;
    private hud!:Node;
    private sceneBindings=new Map<string,ChapterBinding[]>();
    private placed=new Map<string,PlacedLayer[]>();
    private displayRect:number[]=[];
    private scale=1;
    private sourceSize:number[]=[];
    onLoad():void{
        for(const key of Object.keys(this.scenes)){
            const scene=this.scenes[key];
            const all=scene.getComponentsInChildren(ChapterBinding);this.sceneBindings.set(key,all);const bindings=new Map(all.map(b=>[b.id,b]));
            const hierarchy=all.map(b=>b.id);
            this.placed.set(key,this.layout.variants[key].map(layer=>{
                if(!layer.selectable)return {...layer,box:[]};const binding=bindings.get(layer.id);if(!binding)throw new Error('缺少预览场景实例ID：'+layer.id);
                const t=binding.node.getComponent(UITransform)!,r=scene.getComponent(UITransform)!;
                const point=(u:number,v:number)=>{const q=r.convertToNodeSpaceAR(t.convertToWorldSpaceAR(new Vec3((u-t.anchorX)*t.width,(1-v-t.anchorY)*t.height)));return {x:q.x+r.width/2,y:r.height/2-q.y};};
                const polygons=layer.shape?.map(poly=>Array.from({length:poly.length/2},(_,i)=>point(poly[i*2],poly[i*2+1])));
                const corners=[point(0,0),point(0,1),point(1,0),point(1,1)],left=Math.min(...corners.map(p=>p.x)),top=Math.min(...corners.map(p=>p.y));
                return {...layer,polygons,box:[left,top,Math.max(...corners.map(p=>p.x))-left,Math.max(...corners.map(p=>p.y))-top]};
            }).sort((a,b)=>hierarchy.indexOf(a.id)-hierarchy.indexOf(b.id)));
        }
        this.hud=find(this.node,'HudRoot')!;
        const primary=this.scenes.complete,t=primary.getComponent(UITransform)!,host=this.node.getComponent(UITransform)!,p=host.convertToNodeSpaceAR(primary.getWorldPosition()),s=primary.scale.x;
        this.displayRect=[p.x+host.width/2-t.width*s/2,host.height/2-p.y-t.height*s/2,t.width*s,t.height*s];this.scale=s;this.sourceSize=[t.width,t.height];
        uiText(this.hud,'Title',this.layout.title);
        this.outline=find(this.hud,'Selection')!;
        this.button('original',()=>this.switchTo('original'));
        if(!this.scenes.original)find(this.hud,'Action_original')!.active=false;
        this.button('complete',()=>this.switchTo('complete'));
        this.button('empty',()=>{this.empty=!this.empty;this.selected='';this.refresh();});
        this.button('back',()=>this.onExit?.());
        this.node.on(Node.EventType.TOUCH_END,this.pick,this);this.refresh();
    }
    private button(id:string,action:()=>void):void{
        const n=find(this.hud,'Action_'+id);if(!n)throw new Error('缺少UI按钮：'+id);
        n.on(Node.EventType.TOUCH_END,(event:EventTouch)=>{event.propagationStopped=true;action();});
    }
    private switchTo(variant:string):void{this.variant=variant;this.empty=false;this.selected='';this.refresh();}
    private refresh():void{
        if(this.scenes.original)this.scenes.original.active=this.variant==='original'&&!this.empty;
        const complete=this.scenes.complete;complete.active=this.variant==='complete'||this.empty;
        // Stable roles identify the background independently of sibling order.
        this.sceneBindings.get('complete')!.forEach(b=>b.node.active=!this.empty||b.role==='background');
        this.outline.getComponent(Graphics)?.clear();
        uiText(this.hud,'Prompt',this.variant==='original'?'原画对照':'轻点场景里的道具，查看独立图层');
        uiText(this.hud,'SelectionText',this.empty?'场景已清空':this.variant==='original'?'原画对照':this.selected||'点击任一道具');
        uiText(this.hud,'VariantText',this.empty?'空房背景':this.variant==='original'?'原图构图':'场景道具');
    }
    private pick(event:EventTouch):void{
        if(this.empty)return;
        const p=event.getUILocation(),host=this.node.getComponent(UITransform)!,local=host.convertToNodeSpaceAR(new Vec3(p.x,p.y));
        const [x,y,w,h]=this.displayRect,point={x:(local.x+host.width/2-x)/this.scale,y:(host.height/2-local.y-y)/this.scale};
        if(point.x<0||point.x>this.sourceSize[0]||point.y<0||point.y>this.sourceSize[1])return;
        const layer=this.placed.get(this.variant)!.slice().reverse().find(l=>l.selectable&&l.polygons?.some(poly=>contains(poly,point)));
        if(!layer)return;this.selected=layer.name;this.refresh();
        const [bx,by,bw,bh]=layer.box,s=this.scale,g=this.outline.getComponent(Graphics)||this.outline.addComponent(Graphics);
        g.strokeColor=new Color(255,219,102,255);g.lineWidth=3;g.rect(x+bx*s-host.width/2,host.height/2-y-(by+bh)*s,bw*s,bh*s);g.stroke();
    }
    snapshot(){return {variant:this.variant,empty:this.empty,selected:this.selected,layers:this.layout?.variants[this.variant].length||0};}
}
