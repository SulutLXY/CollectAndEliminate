import { Node, EventTouch } from 'cc';
import { LEVELS } from '../../config/GameConfig';
import { UiView } from '../common/UiView';
import { LevelsPageView } from './LevelsPageView';
import { levelCardState, levelPageCount } from './LevelCardState';
export class LevelsView extends UiView {
    private pageView!:LevelsPageView;
    private pageIndex=0;
    start():void {
        const page=this.root.getComponent(LevelsPageView);if(!page)throw new Error('关卡页面缺少LevelsPageView');this.pageView=page;page.mount();
        page.back.on(Node.EventType.TOUCH_END,(event:EventTouch)=>{event.propagationStopped=true;void this.context.page('home');});
        page.help.on(Node.EventType.TOUCH_END,(event:EventTouch)=>{event.propagationStopped=true;void this.context.notice({title:'搬迁须知',body:'按顺序完成委托，即可解锁下一处住址。\n已完成的委托可以重玩，首次奖励只领取一次。',primary:'知道了'});});
        this.refresh();
    }
    refresh():void {
        if(!this.pageView)return;
        const size=this.pageView.cards.length,count=levelPageCount(LEVELS.length,size),state=this.context.store.state;
        this.pageIndex=Math.min(this.pageIndex,count-1);
        this.pageView.cards.forEach((card,index)=>{
            const level=LEVELS[this.pageIndex*size+index];if(!level){card.node.active=false;return;}
            card.render(levelCardState(level,state.unlockedLevel,state.records[level.id]),id=>this.select(id));
        });
        this.pageView.pagination.render(this.pageIndex,count,page=>{this.pageIndex=page;this.refresh();});
    }
    private select(id:number):void {
        const level=LEVELS.find(l=>l.id===id);if(!level)return;
        if(level.previewId){void this.context.preview(level.previewId);return;}
        if(!level.playable){this.context.toast('这份委托还在准备中。');return;}
        if(!this.context.store.canEnter(id)){this.context.toast('先完成前面的搬迁委托。');return;}
        void this.context.play(id);
    }
    snapshot(){return this.pageView.snapshot();}
}
