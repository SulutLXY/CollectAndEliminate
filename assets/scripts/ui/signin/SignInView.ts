import { UiView } from '../common/UiView';
import { SignInPageView } from './SignInPageView';
export class SignInView extends UiView {
    private page!:SignInPageView;
    private claiming=false;
    private rendered='';
    start():void{
        const page=this.root.getComponent(SignInPageView);if(!page)throw new Error('签到预制体缺少SignInPageView');this.page=page;page.validate();
        page.onRefresh=()=>this.refresh();this.modal();this.action('claim',()=>this.claim());this.refresh();
    }
    private claim(day?:number):void{
        if(this.claiming||!this.context.store.canClaimDaily()||(day!==undefined&&day!==this.context.store.state.daily.claimed+1))return;
        this.claiming=true;
        try{
            const result=this.context.store.claimDaily();if(!result.ok)return;
            this.refresh();this.context.refresh();this.page.days[result.day-1].celebrate();
            this.context.toast(result.day===7?'第7天签到，收到1份搬家礼箱。':`第${result.day}天签到，收到${result.coins}金币。`);
        }catch{this.context.toast('签到未保存，请稍后重试。');this.refresh();}
        finally{this.claiming=false;}
    }
    refresh():void{if(!this.page)return;const claimed=this.context.store.state.daily.claimed,can=this.context.store.canClaimDaily(),signature=claimed+':'+can;if(signature===this.rendered)return;this.page.render(claimed,can,day=>this.claim(day));this.rendered=signature;}
    snapshot(){return this.page.snapshot();}
}
