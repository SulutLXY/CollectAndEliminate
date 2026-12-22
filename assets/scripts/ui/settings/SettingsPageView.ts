import { _decorator, Component, Label, Node, UITransform } from 'cc';
const {ccclass,property}=_decorator;
@ccclass('SettingsPageView')
export class SettingsPageView extends Component {
    @property(Label) paused:Label=null!;
    @property(Label) continueLabel:Label=null!;
    @property(Node) musicOn:Node=null!;
    @property(Node) musicOff:Node=null!;
    @property(Node) soundOn:Node=null!;
    @property(Node) soundOff:Node=null!;
    @property(Node) music:Node=null!;
    @property(Node) sound:Node=null!;
    @property(Node) home:Node=null!;
    @property(Node) resume:Node=null!;
    private settings={music:true,sound:true};
    render(settings:{music:boolean;sound:boolean},inGame:boolean):void {
        this.settings={...settings};this.musicOn.active=settings.music;this.musicOff.active=!settings.music;
        this.soundOn.active=settings.sound;this.soundOff.active=!settings.sound;
        this.paused.string=inGame?'游戏已暂停':'声音设置';this.continueLabel.string=inGame?'继续游戏':'完成';
    }
    private point(n:Node){const t=this.node.getComponent(UITransform)!,p=t.convertToNodeSpaceAR(n.getWorldPosition());return {x:p.x+t.width/2,y:t.height/2-p.y};}
    snapshot(){return {...this.settings,musicPoint:this.point(this.music),soundPoint:this.point(this.sound),home:this.point(this.home),resume:this.point(this.resume)};}
}
