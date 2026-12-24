import { BlockInputEvents } from 'cc';
import { UiView } from '../common/UiView';
import { SettlementPageView } from './SettlementPageView';
import { SettlementData } from './SettlementState';
export class SettlementView extends UiView {
    data!:SettlementData;
    start():void {
        this.root.addComponent(BlockInputEvents);
        const view=this.root.getComponent(SettlementPageView);if(!view)throw new Error('结算页缺少 SettlementPageView');
        view.render(this.data);
        this.action('home',()=>this.context.page('home'));
        this.action('failure_home',()=>this.context.page('home'));
        this.action('replay',()=>this.context.play(this.data.levelId));
        this.action('next',()=>this.data.nextLevel!==null?this.context.play(this.data.nextLevel):this.context.page('home'));
        this.action('retry',()=>this.context.play(this.data.levelId));
    }
    snapshot(){return this.root.getComponent(SettlementPageView)!.snapshot();}
}
