import { _decorator, Component, Node, Sprite, SpriteFrame, UITransform, Layers, BlockInputEvents } from 'cc';
const { ccclass, property } = _decorator;
@ccclass('TrayView')
export class TrayView extends Component {
    @property([Node]) slots:Node[]=[];
    validate():void {if(this.slots.length!==7||new Set(this.slots).size!==7||this.slots.some(n=>!n?.getComponent(UITransform)))throw new Error('暂存栏必须绑定7个独立格子');}
    render(ids:string[],icon:(id:string)=>{frame:SpriteFrame;width:number;height:number}|null):void {
        this.validate();if(!this.node.getComponent(BlockInputEvents))this.node.addComponent(BlockInputEvents);
        this.slots.forEach((slot,i)=>{
            let n=slot.getChildByName('ItemIcon');if(!n){n=new Node('ItemIcon');n.layer=Layers.Enum.UI_2D;n.addComponent(UITransform);n.addComponent(Sprite);slot.addChild(n);}
            const source=ids[i]?icon(ids[i]):null;n.active=!!source;if(!source)return;
            const bounds=slot.getComponent(UITransform)!,scale=Math.min((bounds.width-12)/source.width,(bounds.height-12)/source.height);
            const sprite=n.getComponent(Sprite)!;sprite.sizeMode=Sprite.SizeMode.CUSTOM;sprite.spriteFrame=source.frame;
            n.getComponent(UITransform)!.setContentSize(source.width*scale,source.height*scale);n.setPosition(0,0);
        });
    }
}
