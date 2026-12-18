import { LEVELS } from '../../config/GameConfig';
import { UiView, all, find, label } from '../common/UiView';
const S=750/841;
function time(ms:number):string {const sec=Math.floor(ms/1000);return `${Math.floor(sec/60).toString().padStart(2,'0')}:${(sec%60).toString().padStart(2,'0')}`;}
export class LevelsView extends UiView {
    start():void{
        this.action('back',()=>this.context.page('home'));
        this.action('help',()=>this.context.notice({title:'搬迁须知',body:'按顺序完成委托，即可解锁下一处住址。\n已完成的委托可以重玩，首次奖励只领取一次。',primary:'知道了'}));
        this.action('prev',()=>this.context.toast('已经是第一页了。'));
        this.action('next',()=>this.context.toast('后续委托正在准备中。'));
        LEVELS.forEach(cfg=>this.action('level_'+cfg.id,()=>{
            if(cfg.previewId)return this.context.preview(cfg.previewId);
            if(cfg.id>this.context.store.currentLevel){this.context.toast('先完成前面的搬迁委托。');return;}
            if(!cfg.playable){this.context.toast('这份委托还在准备中，先回铺子歇歇。');return;}
            return this.context.play(cfg.id);
        }));this.refresh();
    }
    refresh():void{
        const state=this.context.store.state;
        this.replace('页数_1比27','page','1 / 1',[323,1415,109,53],32,'#f0e5cf');
        this.hide('当前_纸签');
        LEVELS.forEach((cfg,i)=>{
            const group=all(this.root,n=>n.name.startsWith(`03_第${String(cfg.id).padStart(2,'0')}关`))[0];if(!group)return;
            const x=[26,294,562][i%3],y=[372,654,940,1234][Math.floor(i/3)];
            this.hideMatching(n=>n.includes('_关卡名称_')||n.includes('_星级')||n.includes('_用时')||n.includes('_时钟')||n.includes('_锁定图标')||n.includes('_未解锁文字')||n==='第8关_当前红框',group);
            const unlocked=cfg.id<=state.unlockedLevel||!!cfg.previewId,record=state.records[cfg.id];
            label(group,'Data_name_'+cfg.id,unlocked?cfg.title:'未解锁',[(x+23)*S,(y+48)*S,213*S,60*S],31,unlocked?'#223343':'#536779');
            label(group,'Data_state_'+cfg.id,cfg.previewId?'查看场景':unlocked?(record?'★'.repeat(record.stars)+'☆'.repeat(3-record.stars):cfg.playable?'待接单':'准备中'):'🔒',[(x+42)*S,(y+112)*S,180*S,53*S],30,record?'#be8b2f':'#596d7d');
            label(group,'Data_time_'+cfg.id,record?time(record.bestTimeMs):unlocked?'--:--':'',[(x+50)*S,(y+181)*S,160*S,42*S],28,'#34495b');
            if(cfg.id===state.unlockedLevel)label(group,'Data_current','当前',[(x+179)*S,(y-12)*S,70*S,33*S],21,'#883d30');
        });
    }
}
