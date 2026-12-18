import { _decorator, Component, Node, UITransform, Graphics, Color, BlockInputEvents, view, ResolutionPolicy, sys, isValid, JsonAsset } from 'cc';
import { DEBUG } from 'cc/env';
import { ROUTES, PageId, DialogId, UI_WIDTH, UI_HEIGHT, RELICS } from '../config/GameConfig';
import { GameStore } from '../domain/GameStore';
import { BundleLoader } from '../services/BundleLoader';
import { PlatformBridge } from '../services/PlatformBridge';
import { UiContext, UiView, Notice, label, node } from '../ui/common/UiView';
import { HomeView } from '../ui/home/HomeView';
import { CollectionView } from '../ui/collection/CollectionView';
import { LevelsView } from '../ui/levels/LevelsView';
import { SignInView } from '../ui/signin/SignInView';
import { SubscribeView } from '../ui/subscribe/SubscribeView';
import { MessageView } from '../ui/message/MessageView';
import { GameplaySession } from '../gameplay/GameplaySession';
import { StoryPortraits } from '../services/StoryPortraits';
import { ScenePreviewSession, PreviewLayout } from '../ui/gameplay/ScenePreviewSession';
import { LevelAssembler, MountedLevel } from '../services/LevelAssembler';
const { ccclass }=_decorator;
@ccclass('AppRoot')
export class AppRoot extends Component implements UiContext {
    store!:GameStore;
    platform=new PlatformBridge();
    private loader=new BundleLoader();
    private portraits=new StoryPortraits(this.loader);
    private assembler=new LevelAssembler(this.loader);
    private assembled:MountedLevel|null=null;
    private failedAttempts=0;
    private content!:Node;
    private overlay!:Node;
    private current:UiView|null=null;
    private pageNode:Node|null=null;
    private dialogNode:Node|null=null;
    private loading:Node|null=null;
    private toastNode:Node|null=null;
    private route='boot';
    private navigating=false;
    private openingDialog=false;
    onLoad():void{
        view.setDesignResolutionSize(UI_WIDTH,UI_HEIGHT,ResolutionPolicy.SHOW_ALL);
        this.node.getComponent(UITransform)?.setContentSize(UI_WIDTH,UI_HEIGHT);
        this.store=new GameStore(sys.localStorage);
        this.content=node('Pages',this.node,0,0,750,1668);
        this.overlay=node('Overlays',this.node,0,0,750,1668);
        if(DEBUG)(globalThis as unknown as Record<string,unknown>).__RELIC_DEBUG__={
            state:()=>({route:this.route,dialog:this.dialogNode?.name||null,loading:!!this.loading,save:this.store.state,
                gameplay:this.pageNode?.getComponent(GameplaySession)?.snapshot()||null,
                preview:this.pageNode?.getComponent(ScenePreviewSession)?.snapshot()||null,
                assembly:this.assembled?{levelId:this.assembled.definition.id,uiProfile:this.assembled.definition.uiProfile,scenePrefab:this.assembled.definition.scene.path}:null,
                visibleRelics:this.route==='collection'?this.pageNode?.children.filter(n=>n.name.startsWith('05_')&&n.active).length:null}),
            page:(id:PageId)=>this.page(id),dialog:(id:DialogId)=>this.dialog(id),
        };
        void this.boot();
    }
    private async boot():Promise<void>{
        try{
            const overlay=await this.loader.create('ui-common','prefabs/common/OverlayRoot');
            this.overlay.destroy();this.overlay=overlay;this.node.addChild(overlay);
            await this.page('home');if(this.store.loadWarning)this.toast(this.store.loadWarning);
        }
        catch(error){this.fail(error);}
    }
    private setLoading(enabled:boolean):void{
        if(this.loading){this.loading.destroy();this.loading=null;}
        if(!enabled)return;
        const n=node('Loading',this.overlay,0,0,750,1668);n.addComponent(BlockInputEvents);
        const g=n.addComponent(Graphics);g.fillColor=new Color(8,18,31,230);g.rect(-375,-834,750,1668);g.fill();
        label(n,'LoadingText','正在整理搬家单……',[90,760,570,80],30,'#eee2ca');this.loading=n;
    }
    async page(id:PageId):Promise<void>{
        if(this.navigating)return;this.navigating=true;this.closeDialog();this.setLoading(true);
        this.clearToast();
        try{
            const route=ROUTES[id],n=await this.loader.create(route.bundle,route.prefab);
            if(!isValid(this.node)){n.destroy();return;}
            this.pageNode?.destroy();this.assembled=null;this.pageNode=n;this.content.addChild(n);
            this.current=id==='home'?new HomeView(this,n):id==='collection'?new CollectionView(this,n):new LevelsView(this,n);
            this.route=id;this.current.start();console.info('[UI] page',id);
        }catch(error){this.fail(error);}finally{this.navigating=false;this.setLoading(false);}
    }
    async dialog(id:DialogId):Promise<void>{await this.openDialog(id);}
    async notice(options:Notice):Promise<void>{await this.openDialog('message',options);}
    private async openDialog(id:DialogId,options?:Notice):Promise<void>{
        if(this.openingDialog||this.navigating)return;this.openingDialog=true;this.setLoading(true);
        try{
            const route=ROUTES[id],n=await this.loader.create(route.bundle,route.prefab);
            this.closeDialog();
            const mask=node('ModalScrim',this.overlay,0,0,750,1668);mask.addComponent(BlockInputEvents);
            const g=mask.addComponent(Graphics);g.fillColor=new Color(0,0,0,155);g.rect(-375,-834,750,1668);g.fill();
            mask.addChild(n);this.dialogNode=mask;
            const controller=id==='signin'?new SignInView(this,n):id==='subscribe'?new SubscribeView(this,n):new MessageView(this,n);
            if(controller instanceof MessageView&&options)controller.options=options;
            controller.start();mask.name=id;console.info('[UI] dialog',id);
        }catch(error){this.fail(error);}finally{this.openingDialog=false;this.setLoading(false);}
    }
    closeDialog():void{if(this.dialogNode){this.dialogNode.active=false;this.dialogNode.destroy();this.dialogNode=null;}this.refresh();}
    refresh():void{this.current?.refresh();}
    private clearToast():void{if(this.toastNode){this.toastNode.active=false;this.toastNode.destroy();this.toastNode=null;}}
    toast(message:string):void{
        if(this.toastNode){this.toastNode.destroy();this.toastNode=null;}
        const n=node('Toast',this.overlay,30,1450,690,110),g=n.addComponent(Graphics);
        g.fillColor=new Color(12,23,35,245);g.roundRect(-345,-55,690,110,12);g.fill();
        label(n,'ToastText',message,[18,774,714,120],27,'#f0e5cf'); // Child coordinates use the common centered canvas convention.
        const text=n.children[0];text.setPosition(0,0);
        this.toastNode=n;this.scheduleOnce(()=>{if(isValid(n))n.destroy();if(this.toastNode===n)this.toastNode=null;},2.5);
        console.info('[UI] toast',message);
    }
    async play(levelId=this.store.currentLevel):Promise<void>{
        if(!this.store.canEnter(levelId)){this.toast('这份委托还在准备中。');return;}
        if(this.navigating)return;this.navigating=true;this.closeDialog();this.setLoading(true);
        this.clearToast();
        let candidate:Node|null=null;
        try{
            const mounted=await this.assembler.load(levelId);candidate=mounted.root;
            if(!mounted.view||!mounted.dialogue)throw new Error('关卡未配置收集模式或对话UI');
            const n=mounted.root,chapter=mounted.view.chapter,dialogue=mounted.dialogue,campaign=await this.assembler.campaign(),registry=await this.assembler.registry();
            const frames=await this.portraits.load([...chapter.intro,...chapter.awakening,...chapter.ending,...chapter.specials.reduce((all,h)=>all.concat(h.lines),[] as typeof chapter.intro),...campaign.failureLines]);
            if(!isValid(this.node)){n.destroy();return;}
            this.pageNode?.destroy();this.assembled=mounted;this.current=null;this.pageNode=n;this.content.addChild(n);
            const demo=n.addComponent(GameplaySession);demo.sceneView=mounted.view;demo.characterFrames=frames;
            demo.failureLine=campaign.failureLines[this.failedAttempts%campaign.failureLines.length];demo.dialogueNode=dialogue;demo.coins=this.store.state.coins;
            demo.onExit=()=>{void this.page('home');};
            demo.onFinished=(won,elapsed,steps)=>{
                if(!won){this.failedAttempts++;void this.notice({title:'搬家箱装满了',body:'先交付订单需要的物品，给搬家箱留一点位置。',primary:'再试一次',secondary:'回铺子',onPrimary:()=>{void this.play(levelId);},onSecondary:()=>{void this.page('home');}});return;}
                try{
                    const reward=this.store.completeLevel(levelId,elapsed,steps);
                    const next=registry.levels.filter(c=>c.mode==='collection'&&c.progressId!>levelId).sort((a,b)=>a.progressId!-b.progressId!)[0],relic=RELICS.find(r=>r.id===reward.newRelic);
                    void this.notice({title:chapter.phaseComplete?'阶段完成':'委托完成',body:`${chapter.title}，获得${reward.coins}金币。${relic?'\n登记遗物：'+relic.title:''}${chapter.phaseComplete?'\n执念还没找到，继续前往下一间。':''}`,primary:next?(chapter.phaseComplete?'继续搬迁':'下一委托'):'回铺子',secondary:relic?'收藏室':'重玩本关',onPrimary:()=>{if(next)void this.play(next.progressId!);else void this.page('home');},onSecondary:()=>{if(relic)void this.page('collection');else void this.play(levelId);}});
                }catch(error){this.fail(error);}
            };
            n.active=true;this.route='gameplay';console.info('[UI] page gameplay',levelId);
        }catch(error){if(candidate&&candidate!==this.pageNode)candidate.destroy();this.fail(error);}finally{this.navigating=false;this.setLoading(false);}
    }
    async preview(levelId:string):Promise<void>{
        if(this.navigating)return;this.navigating=true;this.closeDialog();this.clearToast();this.setLoading(true);
        try{
            const mounted=await this.assembler.load(levelId),n=mounted.root;
            if(mounted.definition.mode!=='preview'){n.destroy();throw new Error('未配置场景查看UI');}
            if(!isValid(this.node)){n.destroy();return;}
            this.pageNode?.destroy();this.assembled=mounted;this.pageNode=n;this.current=null;this.content.addChild(n);
            const component=n.addComponent(ScenePreviewSession);component.layout=mounted.data as PreviewLayout;component.scenes={complete:mounted.scene,...mounted.alternates};component.onExit=()=>{void this.page('levels');};
            this.route='preview';n.active=true;console.info('[UI] page preview',levelId);
        }catch(error){this.fail(error);}finally{this.navigating=false;this.setLoading(false);}
    }
    private fail(error:unknown):void{console.error('[UI]',error);this.toast('工单没有装好，请稍后重试。');}
}
