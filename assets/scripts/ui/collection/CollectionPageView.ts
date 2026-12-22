import { _decorator, Component, Node, Prefab, SpriteFrame, UITransform, instantiate } from 'cc';
import { RelicCardView } from './RelicCardView';
import { CollectionTabs } from './CollectionTabs';
import { CollectionProgress } from './CollectionProgress';
const { ccclass, property } = _decorator;
@ccclass('CollectionPageView')
export class CollectionPageView extends Component {
    @property(Prefab) cardPrefab:Prefab=null!;
    @property(Prefab) tabsPrefab:Prefab=null!;
    @property(Prefab) progressPrefab:Prefab=null!;
    @property([Node]) slots:Node[]=[];
    @property(Node) tabsSlot:Node=null!;
    @property(Node) progressSlot:Node=null!;
    @property(Node) back:Node=null!;
    @property([String]) iconIds:string[]=[];
    @property([SpriteFrame]) icons:SpriteFrame[]=[];
    @property([String]) embeddedLockIds:string[]=['bell'];
    cards:RelicCardView[]=[];tabs!:CollectionTabs;progress!:CollectionProgress;
    mount():void {
        if(!this.cardPrefab||!this.tabsPrefab||!this.progressPrefab||!this.tabsSlot||!this.progressSlot||!this.back||!this.slots.length||this.icons.length!==this.iconIds.length||new Set(this.iconIds).size!==this.iconIds.length)throw new Error('收藏页面组件引用不完整');
        if(this.cards.length)return;
        this.cards=this.slots.map(slot=>{slot.children.forEach(n=>n.active=false);const n=instantiate(this.cardPrefab);slot.addChild(n);n.setPosition(0,0);const card=n.getComponent(RelicCardView);if(!card)throw new Error('收藏卡片预制体缺少RelicCardView');return card;});
        const tabs=instantiate(this.tabsPrefab);this.tabsSlot.addChild(tabs);tabs.setPosition(0,0);this.tabs=tabs.getComponent(CollectionTabs)!;
        const progress=instantiate(this.progressPrefab);this.progressSlot.addChild(progress);progress.setPosition(0,0);this.progress=progress.getComponent(CollectionProgress)!;
        if(!this.tabs||!this.progress)throw new Error('收藏分类或进度预制体缺少组件');
    }
    icon(id:string):SpriteFrame|null {return this.icons[this.iconIds.indexOf(id)]||null;}
    private point(n:Node){const t=this.node.getComponent(UITransform)!,p=t.convertToNodeSpaceAR(n.getWorldPosition());return {x:p.x+t.width/2,y:t.height/2-p.y};}
    snapshot(){return {cards:this.cards.map(c=>({...c.snapshot(),visible:c.node.active,point:this.point(c.node)})),category:this.tabs.snapshot(),progress:this.progress.snapshot(),tabs:this.tabs.buttons.map(n=>this.point(n)),back:this.point(this.back)};}
}
