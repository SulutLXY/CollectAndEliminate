import { _decorator, Component, Node, Label, UITransform, Vec3, Sprite, Mask } from 'cc';
import { ChapterBinding } from '../../levels/ChapterBinding';
import { OrderCardView } from './OrderCardView';
import { TrayView } from './TrayView';
import { freeSceneSpan } from './SceneSpan';
const { ccclass, property } = _decorator;
@ccclass('GameplayHud')
export class GameplayHud extends Component {
    @property([OrderCardView]) orders:OrderCardView[]=[];
    @property(TrayView) tray:TrayView=null!;
    @property(Label) coins:Label=null!;
    @property(Label) title:Label=null!;
    @property(Label) notice:Label=null!;
    @property(Node) settings:Node=null!;
    private sceneBackdrop:Node|null=null;
    validate():void {
        if(this.orders.length!==3||new Set(this.orders).size!==3||!this.tray||!this.coins||!this.title||!this.notice||!this.settings)throw new Error('玩法HUD组件引用不完整');
        this.orders.forEach(v=>v.validate());this.tray.validate();
    }
    point(root:Node,target:Node):{x:number;y:number}{const t=root.getComponent(UITransform)!,p=t.convertToNodeSpaceAR(target.getWorldPosition());return {x:p.x+t.width/2,y:t.height/2-p.y};}
    snapshot(root:Node){return {background:this.sceneBackdrop?this.bounds(root,this.sceneBackdrop):null,settings:this.point(root,this.settings),orders:this.orders.map(v=>({text:v.progress.string,locked:v.lockedPanel.active,target:this.point(root,v.target),receipt:v.receiptSnapshot()})),tray:this.tray.slots.map(n=>this.point(root,n)),trayIcons:this.tray.slots.map(slot=>{const n=slot.getChildByName('ItemIcon');return n?.active?this.point(root,n):null;}),trayFits:this.tray.slots.map(slot=>{const n=slot.getChildByName('ItemIcon');if(!n?.active)return true;const a=n.getComponent(UITransform)!,b=slot.getComponent(UITransform)!;return a.width<=b.width&&a.height<=b.height;})};}
    /** Relocate the chapter's sole background; keep all collectibles in SceneSlot. */
    extendSceneBackground(root:Node,scene:Node):void {
        const source=scene.getComponentsInChildren(ChapterBinding).find(b=>b.assetKey.startsWith('backgrounds/'))?.node.getComponent(Sprite);
        if(!source?.spriteFrame)return;
        const r=root.getComponent(UITransform)!,top=Math.max(0,Math.min(...this.orders.map(v=>this.bounds(root,v.npc).top))),height=r.height-top;
        const backdrop=new Node('SceneBackdrop');backdrop.layer=root.layer;root.addChild(backdrop);backdrop.setSiblingIndex(1);backdrop.setPosition(0,r.height/2-top-height/2);
        backdrop.addComponent(UITransform).setContentSize(r.width,height);backdrop.addComponent(Mask).type=Mask.Type.GRAPHICS_RECT;
        const image=source.node;image.setParent(backdrop);image.setPosition(0,0);image.setScale(1,1,1);
        source.sizeMode=Sprite.SizeMode.CUSTOM;
        const size=source.spriteFrame.originalSize,scale=Math.max(r.width/size.width,height/size.height);
        image.getComponent(UITransform)!.setContentSize(size.width*scale,size.height*scale);
        this.sceneBackdrop=backdrop;
    }
    private bounds(root:Node,target:Node){
        const t=target.getComponent(UITransform)!,r=root.getComponent(UITransform)!,a=t.anchorPoint;
        const corners=[[-a.x,-a.y],[1-a.x,-a.y],[-a.x,1-a.y],[1-a.x,1-a.y]].map(([x,y])=>r.convertToNodeSpaceAR(t.convertToWorldSpaceAR(new Vec3(x*t.width,y*t.height))));
        return {left:Math.min(...corners.map(p=>p.x)),right:Math.max(...corners.map(p=>p.x)),top:r.height/2-Math.max(...corners.map(p=>p.y)),bottom:r.height/2-Math.min(...corners.map(p=>p.y))};
    }
    fitScene(root:Node,mount:Node):void {
        const t=mount.getComponent(UITransform)!,area=this.bounds(root,mount),center=this.point(root,mount);
        const blocked=[...this.orders.map(v=>v.node),this.tray.node].map(n=>this.bounds(root,n)).filter(b=>b.right>area.left&&b.left<area.right);
        const span=freeSceneSpan(area,blocked);if(!span)throw new Error('场景与订单模块没有可用交互空间');
        const height=span.bottom-span.top,r=root.getComponent(UITransform)!;
        t.setContentSize(t.width,t.height*height/(area.bottom-area.top));
        const world=r.convertToWorldSpaceAR(new Vec3(center.x-r.width/2,r.height/2-span.top-height*(1-t.anchorPoint.y)));
        mount.setPosition(mount.parent!.getComponent(UITransform)!.convertToNodeSpaceAR(world));
        // Feedback stays inside the playable area regardless of the authored HUD position.
        const notice=this.bounds(root,this.notice.node);
        if(notice.top<span.top||notice.bottom>span.bottom){
            const position=r.convertToWorldSpaceAR(new Vec3(0,r.height/2-span.top-22));
            this.notice.node.setPosition(this.notice.node.parent!.getComponent(UITransform)!.convertToNodeSpaceAR(position));}
    }
}
