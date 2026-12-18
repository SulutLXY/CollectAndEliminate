import { UiView } from '../common/UiView';
export class SubscribeView extends UiView {
    private busy=false;
    start():void{
        this.modal();this.action('claim',async()=>{
            if(this.busy||this.context.store.state.subscribed)return;
            this.busy=true;
            try{
                const result=await this.context.platform.subscribe();
                if(result==='unavailable'){this.context.toast('订阅功能暂未开放。');return;}
                if(result!=='accepted'){this.context.toast('未完成订阅，本次没有领取奖励。');return;}
                const awarded=this.context.store.grantSubscription(true);
                this.context.toast(awarded?'订阅成功，收到300金币和1张提示券。':'奖励已经领过了。');
                this.refresh();this.context.refresh();
            }finally{this.busy=false;}
        });this.refresh();
    }
    refresh():void{
        this.replace('订阅领取_文字','subscribe',this.context.store.state.subscribed?'奖励已领取':'订阅领取',[278,1125,193,50],35,'#f0e5cf');
    }
}
