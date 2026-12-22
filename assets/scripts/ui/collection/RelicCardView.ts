import { _decorator, Component, Node, Sprite, SpriteFrame, Label, UITransform, EventTouch, Color, Mask, Graphics } from 'cc';
import { RelicEntry } from './CollectionState';
const { ccclass, property } = _decorator;
@ccclass('RelicCardView')
export class RelicCardView extends Component {
    @property(Sprite) icon:Sprite=null!;
    @property(Node) artworkClip:Node=null!;
    @property(Label) fallback:Label=null!;
    @property(Label) title:Label=null!;
    @property(Label) status:Label=null!;
    @property(Node) lock:Node=null!;
    @property(Node) check:Node=null!;
    private relic:RelicEntry|null=null;private owned=false;private select:((id:string)=>void)|null=null;
    onLoad():void {this.node.on(Node.EventType.TOUCH_END,(event:EventTouch)=>{event.propagationStopped=true;if(this.relic)this.select?.(this.relic.id);});}
    render(relic:RelicEntry,owned:boolean,frame:SpriteFrame|null,select:(id:string)=>void,hideEmbeddedLock=false):void {
        if(!this.icon||!this.artworkClip||!this.fallback||!this.title||!this.status||!this.lock||!this.check)throw new Error('收藏卡片组件引用不完整');
        this.relic=relic;this.owned=owned;this.select=select;this.node.active=true;
        this.icon.node.active=!!frame;this.title.node.active=!!frame;this.fallback.node.active=!frame;
        if(frame){const size=frame.originalSize,scale=Math.min(165/size.width,140/size.height),width=size.width*scale,height=size.height*scale;this.icon.sizeMode=Sprite.SizeMode.CUSTOM;this.icon.spriteFrame=frame;this.icon.node.getComponent(UITransform)!.setContentSize(width,height);this.icon.grayscale=!owned;this.artworkClip.getComponent(UITransform)!.setContentSize(width,height);
            let mask=this.artworkClip.getComponent(Mask);if(hideEmbeddedLock&&!mask)mask=this.artworkClip.addComponent(Mask);
            if(mask){mask.enabled=hideEmbeddedLock;if(hideEmbeddedLock){mask.type=Mask.Type.GRAPHICS_STENCIL;const g=this.artworkClip.getComponent(Graphics)!;g.clear();const left=-width/2,right=width/2,bottom=-height/2,top=height/2,cutX=left+width*128/157,cutY=top-height*36/145;g.moveTo(left,bottom);g.lineTo(right,bottom);g.lineTo(right,cutY);g.lineTo(cutX,cutY);g.lineTo(cutX,top);g.lineTo(left,top);g.close();g.fill();}}
        }
        this.title.string=relic.title;this.fallback.string=relic.title;this.fallback.color=new Color().fromHEX(owned?'#65502f':'#69757a');
        this.status.string=owned?'已收集':'未收集';this.lock.active=!owned;this.check.active=owned;
    }
    snapshot(){return {id:this.relic?.id,title:this.relic?.title,owned:this.owned,iconVisible:this.icon.node.active,locked:this.lock.active,checked:this.check.active};}
}
