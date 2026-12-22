import { _decorator, Component, Node, Label, UITransform } from 'cc';
const { ccclass, property } = _decorator;
@ccclass('CollectionProgress')
export class CollectionProgress extends Component {
    @property(Label) count:Label=null!;
    @property(Label) percent:Label=null!;
    @property(Node) fill:Node=null!;
    @property fullWidth=314;
    private value={count:0,total:0,ratio:0,percent:0};
    render(value:{count:number;total:number;ratio:number;percent:number}):void {
        if(!this.count||!this.percent||!this.fill||this.fullWidth<=0)throw new Error('收藏进度组件引用不完整');
        this.value=value;this.count.string=`已收集 ${value.count}/${value.total}`;this.percent.string=`${value.percent}%`;
        this.fill.active=value.count>0;const t=this.fill.getComponent(UITransform)!;t.setContentSize(this.fullWidth*value.ratio,t.height);
    }
    snapshot(){return {...this.value,fillVisible:this.fill.active,fillWidth:this.fill.getComponent(UITransform)!.width,fullWidth:this.fullWidth};}
}
