import { _decorator, Component, Node, Label, Color, EventTouch } from 'cc';
import { CollectionCategory } from './CollectionState';
const { ccclass, property } = _decorator;
const categories:CollectionCategory[]=['all','daily','odd'];
@ccclass('CollectionTabs')
export class CollectionTabs extends Component {
    @property([Node]) buttons:Node[]=[];
    @property([Node]) selected:Node[]=[];
    @property([Node]) unselected:Node[]=[];
    @property([Node]) underlines:Node[]=[];
    @property([Label]) labels:Label[]=[];
    private category:CollectionCategory='all';private change:((category:CollectionCategory)=>void)|null=null;
    onLoad():void {this.buttons.forEach((n,i)=>n.on(Node.EventType.TOUCH_END,(event:EventTouch)=>{event.propagationStopped=true;this.change?.(categories[i]);}));}
    render(category:CollectionCategory,change:(category:CollectionCategory)=>void):void {
        if([this.buttons,this.selected,this.unselected,this.underlines,this.labels].some(a=>a.length!==3))throw new Error('收藏分类组件须绑定3个标签');
        this.category=category;this.change=change;categories.forEach((c,i)=>{const active=c===category;this.selected[i].active=active;this.unselected[i].active=!active;this.underlines[i].active=active;this.labels[i].color=new Color().fromHEX(active?'#f0e5cf':'#233344');});
    }
    snapshot(){return this.category;}
}
