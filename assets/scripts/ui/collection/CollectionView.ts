import { instantiate, Sprite } from 'cc';
import { RELICS } from '../../config/GameConfig';
import { UiView, find, label } from '../common/UiView';
const S=750/841;
export class CollectionView extends UiView {
    private category='all';
    start(): void {
        this.action('back', () => this.context.page('home'));
        for (const id of ['all','daily','odd']) this.action(id, () => { this.category=id; this.refresh(); });
        RELICS.forEach((relic,i) => this.action('relic_'+i, () => {
            if (!this.context.store.owns(relic.id)) { this.context.toast('完成对应委托后，就能收下这件遗物。'); return; }
            return this.context.notice({title:relic.title,body:relic.story,primary:'收好故事'});
        }));
        this.refresh();
    }
    refresh(): void {
        const count=RELICS.filter(r=>this.context.store.owns(r.id)).length;
        this.replace('收集计数_6比24','count',`已收集 ${count}/${RELICS.length}`,[335,225,210,45],30,'#f0e5cf');
        this.replace('进度文字_25百分比','percent',`${Math.floor(count/RELICS.length*100)}%`,[466,275,75,26],20,'#f0e5cf');
        const fill=find(this.root,'进度条_填充25百分比');
        if(fill){fill.active=count>0;fill.setScale(count/RELICS.length/.25,1,1);}
        const selected=find(this.root,'全部_选中刷纹底板'), underline=find(this.root,'全部_红色下划线');
        const dx=this.category==='all'?0:this.category==='daily'?240*S:475*S;
        if(selected) selected.setPosition(173*S-375+dx,834-442*S);
        if(selected) selected.setSiblingIndex(2);
        if(underline) underline.setPosition(176*S-375+dx,834-472*S);
        this.replace('全部_文字','tab_all','全部',[104,365,105,49],34,this.category==='all'?'#f0e5cf':'#233344');
        this.replace('日常旧物_文字','tab_daily','日常旧物',[284,365,164,49],31,this.category==='daily'?'#f0e5cf':'#233344');
        this.replace('奇趣物件_文字','tab_odd','奇趣物件',[497,365,164,49],31,this.category==='odd'?'#f0e5cf':'#233344');
        let visible=0;
        const lockSource=find(this.root,'布老虎_锁定图标');
        const checkSource=find(this.root,'旧饭盒_绿色对勾');
        RELICS.forEach((relic,i)=>{
            const artTitle='cardTitle' in relic?relic.cardTitle:relic.title;
            const g=find(this.root,`05_${String(i+1).padStart(2,'0')}_${artTitle}`),hit=find(this.root,'Action_relic_'+i);
            if(!g||!hit)return;
            const show=this.category==='all'||relic.category===this.category;g.active=hit.active=show;
            if(!show)return;
            const x=[61,311,562][i%3],y=[516,795,1081,1347][Math.floor(i/3)];
            const targetX=[61,311,562][visible%3],targetY=[516,795,1081,1347][Math.floor(visible/3)];visible++;
            g.setPosition((targetX-x)*S,(y-targetY)*S);
            hit.setPosition((targetX+113)*S-375,834-(targetY+130)*S);
            const owns=this.context.store.owns(relic.id),icon=find(g,artTitle+'_图标')?.getComponent(Sprite);
            if(icon)icon.grayscale=!owns;
            if('cardTitle' in relic){
                if(icon)icon.node.active=false;
                this.hideMatching(n=>n.includes(artTitle)&&n.includes('名称'),g);
                label(g,'StoryRelic_'+i,relic.title,[(x+20)*S,(y+52)*S,190*S,110*S],27,owns?'#65502f':'#69757a');
            }
            this.hideMatching(n=>n.endsWith('_已收集')||n.endsWith('_未收集')||n.endsWith('_绿色对勾')||n.endsWith('_锁定图标'),g);
            const statusY=[724,1008,1285,1549][Math.floor(i/3)];
            label(g,'Data_status_'+i,owns?'已收集':'未收集',[(x+55)*S,statusY*S,115*S,32*S],23,'#293a49');
            for(const [suffix,source,on] of [['lock',lockSource,!owns],['check',checkSource,owns]] as const){
                let mark=find(g,'Data_'+suffix+'_'+i);
                if(!mark&&source){mark=instantiate(source);mark.name='Data_'+suffix+'_'+i;g.addChild(mark);}
                if(mark){mark.active=on;mark.setPosition((x+197)*S-375,834-(y+24)*S);}
            }
        });
    }
}
