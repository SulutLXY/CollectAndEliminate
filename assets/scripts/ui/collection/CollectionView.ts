import { Node, EventTouch } from 'cc';
import { RELICS } from '../../config/GameConfig';
import { UiView } from '../common/UiView';
import { CollectionCategory, collectionProgress, visibleRelics } from './CollectionState';
import { CollectionPageView } from './CollectionPageView';
export class CollectionView extends UiView {
    private category:CollectionCategory='all';
    private pageView!:CollectionPageView;
    start():void {
        const page=this.root.getComponent(CollectionPageView);if(!page)throw new Error('收藏页面缺少CollectionPageView');this.pageView=page;page.mount();
        page.back.on(Node.EventType.TOUCH_END,(event:EventTouch)=>{event.propagationStopped=true;void this.context.page('home');});
        this.refresh();
    }
    refresh():void {
        if(!this.pageView)return;
        const visible=visibleRelics(RELICS,this.category);
        if(visible.length>this.pageView.cards.length)throw new Error('收藏卡片插槽不足，请增加页面插槽');
        this.pageView.progress.render(collectionProgress(RELICS,this.context.store.state.relics));
        this.pageView.tabs.render(this.category,category=>{this.category=category;this.refresh();});
        this.pageView.cards.forEach((card,index)=>{const relic=visible[index];if(!relic){card.node.active=false;return;}card.render(relic,this.context.store.owns(relic.id),this.pageView.icon(relic.id),id=>this.select(id),this.pageView.embeddedLockIds.includes(relic.id));});
    }
    private select(id:string):void {
        const relic=RELICS.find(r=>r.id===id);if(!relic)return;
        if(!this.context.store.owns(id)){this.context.toast('完成对应委托后，就能收下这件遗物。');return;}
        void this.context.notice({title:relic.title,body:relic.story,primary:'收好故事'});
    }
    snapshot(){return this.pageView.snapshot();}
}
