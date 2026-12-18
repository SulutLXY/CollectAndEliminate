import { instantiate, Sprite } from 'cc';
import { UiView, find } from '../common/UiView';
const S=750/841;
export class SignInView extends UiView {
    start():void{
        const neutral=find(this.root,'第4天_空白奖励卡')?.getComponent(Sprite);
        const third=find(this.root,'第3天_空白奖励卡')?.getComponent(Sprite);
        if(neutral&&third)third.spriteFrame=neutral.spriteFrame;
        this.modal();this.action('claim',()=>{
            const result=this.context.store.claimDaily();
            this.context.toast(result.ok?(result.day===7?'第7天签到，收到1份搬家礼箱。':`第${result.day}天签到，收到${result.coins}金币。`):'今天已经领过奖励了。');
            this.refresh();this.context.refresh();
        });this.refresh();
    }
    refresh():void{
        const d=this.context.store.state.daily,can=this.context.store.canClaimDaily();
        this.replace('已签到2天_文字','days',`已签到${d.claimed}天`,[123,522,245,44],30);
        this.replace('领取奖励_文字','claim',d.claimed===7?'本期已领完':can?'领取奖励':'今日已领取',[285,1208,187,50],35,'#f0e5cf');
        this.hideMatching(n=>n.includes('_已领取对勾')||n.includes('_锁定图标'));
        const lockSource=find(this.root,'第4天_锁定图标'),checkSource=find(this.root,'第1天_已领取对勾');
        const day=Math.min(d.claimed+(can?1:0),7);
        for(let i=0;i<6;i++){
            const x=[140,338,533][i%3],y=[648,860][Math.floor(i/3)];
            for(const [suffix,source,on] of [['lock',lockSource,i>=d.claimed&&i+1!==day],['check',checkSource,i<d.claimed]] as const){
                let icon=find(this.root,'Data_'+suffix+'_'+i);
                if(!icon&&source){icon=instantiate(source);icon.name='Data_'+suffix+'_'+i;this.root.addChild(icon);}
                if(icon){icon.active=on;icon.setPosition((x+153)*S-375,834-(y+58)*S);}
            }
        }
        const mark=find(this.root,'今日_纸签'),border=find(this.root,'第3天_今日金色描边');
        if(mark){mark.active=day<=6&&can;mark.setPosition((670+[140,338,533][(day-1)%3]-533)*S-375,834-(656+((day-1)>=3?212:0))*S);}
        if(border){border.active=day<=6&&can;border.setPosition(([140,338,533][(day-1)%3]+87)*S-375,834-([648,860][Math.floor((day-1)/3)]+95)*S);}
    }
}
