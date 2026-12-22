import { _decorator, Component, Node, Prefab, instantiate, UITransform } from 'cc';
import { LevelCardView } from './LevelCardView';
import { PaginationBar } from './PaginationBar';
const { ccclass, property } = _decorator;
@ccclass('LevelsPageView')
export class LevelsPageView extends Component {
    @property(Prefab) cardPrefab:Prefab=null!;
    @property(Prefab) paginationPrefab:Prefab=null!;
    @property([Node]) slots:Node[]=[];
    @property(Node) paginationSlot:Node=null!;
    @property(Node) back:Node=null!;
    @property(Node) help:Node=null!;
    cards:LevelCardView[]=[];
    pagination!:PaginationBar;
    mount():void {
        if(!this.cardPrefab||!this.paginationPrefab||!this.paginationSlot||!this.back||!this.help||!this.slots.length)throw new Error('关卡列表组件引用不完整');
        if(this.cards.length)return;
        this.cards=this.slots.map(slot=>{slot.children.forEach(n=>n.active=false);const n=instantiate(this.cardPrefab);slot.addChild(n);n.setPosition(0,0);const view=n.getComponent(LevelCardView);if(!view)throw new Error('关卡卡片预制体缺少LevelCardView');return view;});
        const footer=instantiate(this.paginationPrefab);this.paginationSlot.addChild(footer);footer.setPosition(0,0);this.pagination=footer.getComponent(PaginationBar)!;if(!this.pagination)throw new Error('翻页预制体缺少PaginationBar');
    }
    private point(n:Node){const t=this.node.getComponent(UITransform)!,p=t.convertToNodeSpaceAR(n.getWorldPosition());return {x:p.x+t.width/2,y:t.height/2-p.y};}
    snapshot(){return {cards:this.cards.map(c=>({...c.snapshot(),visible:c.node.active,point:this.point(c.node)})),pagination:this.pagination?.snapshot(),back:this.point(this.back),help:this.point(this.help),previous:this.pagination?this.point(this.pagination.previous):null,next:this.pagination?this.point(this.pagination.next):null};}
}
