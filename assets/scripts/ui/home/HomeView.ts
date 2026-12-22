import { LEVELS } from '../../config/GameConfig';
import { UiView } from '../common/UiView';
export class HomeView extends UiView {
    start(): void {
        this.action('start', () => this.context.play());
        this.action('collection', () => this.context.page('collection'));
        this.action('levels', () => this.context.page('levels'));
        this.action('signin', () => this.context.dialog('signin'));
        this.action('subscribe', () => this.context.dialog('subscribe'));
        this.action('settings', () => this.settings());
        this.action('share', () => { if (!this.context.platform.share()) this.context.toast('请在抖音内分享这份搬家委托。'); });
        this.action('favorite', () => this.context.toast('可在抖音右上角菜单中收藏游戏。'));
        this.action('ranking', () => this.context.notice({ title: '搬迁记录', body: `已完成 ${Object.keys(this.context.store.state.records).length} 份委托\n排行榜尚未开放，先把这一单搬好。`, primary: '知道了' }));
        this.refresh();
    }
    refresh(): void {
        const s = this.context.store.state, level = this.context.store.currentLevel;
        this.replace('等级徽章_Lv12', 'level', `Lv.${this.context.store.level}`, [143,137,120,40], 31, '#f0e5cf');
        this.replace('金币数量_1280', 'coins', String(s.coins), [361,138,92,40], 31, '#f0e5cf');
        this.replace('关卡标题_第12关夜班搬迁', 'chapter', `第${level}关 · ${LEVELS[level-1].title}`, [180,238,402,53], 37, '#f0e5cf');
    }
    private settings(): Promise<void> {return this.context.dialog('settings');}
}
