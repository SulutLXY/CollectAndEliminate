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
import { SettlementView } from '../ui/settlement/SettlementView';
import { SettlementData } from '../ui/settlement/SettlementState';
import { SettingsView } from '../ui/settings/SettingsView';
import { GameAudio } from '../services/GameAudio';
import { StoryPortraits } from '../services/StoryPortraits';
import { UiTypography } from '../services/UiTypography';
import { UiMotion } from '../services/UiMotion';
import { UiClickFeedback } from '../ui/common/UiClickFeedback';
import { ScenePreviewSession, PreviewLayout } from '../ui/gameplay/ScenePreviewSession';
import { LevelAssembler, MountedLevel } from '../services/LevelAssembler';
const { ccclass }=_decorator;
@ccclass('AppRoot')
export class AppRoot extends Component implements UiContext {
    store!:GameStore;
    platform=new PlatformBridge();
    private loader=new BundleLoader();
    private motion=new UiMotion(this.loader);
    private portraits=new StoryPortraits(this.loader);
    private assembler=new LevelAssembler(this.loader);
    private assembled:MountedLevel|null=null;
    private failedAttempts=0;
    private content!:Node;
    private overlay!:Node;
    private current:UiView|null=null;
    private pageNode:Node|null=null;
    private dialogNode:Node|null=null;
    private modalView:UiView|null=null;
    private loading:Node|null=null;
    private toastNode:Node|null=null;
    private route='boot';
    private navigating=false;
    private openingDialog=false;
    private pages=new Map<PageId,{node:Node;view:UiView}>();
    private warming=new Map<number,Promise<void>>();
    private warmedLevels=new Set<number>();
    private uiWarm=false;
    private loadingShown=0;
    onLoad():void{
        view.setDesignResolutionSize(UI_WIDTH,UI_HEIGHT,ResolutionPolicy.SHOW_ALL);
        this.node.getComponent(UITransform)?.setContentSize(UI_WIDTH,UI_HEIGHT);
        this.store=new GameStore(sys.localStorage);
        this.content=node('Pages',this.node,0,0,750,1668);
        this.overlay=node('Overlays',this.node,0,0,750,1668);
        if(DEBUG)(globalThis as unknown as Record<string,unknown>).__RELIC_DEBUG__={
            state:()=>({route:this.route,dialog:this.dialogNode?.name||null,loading:!!this.loading,loadingVisible:!!this.loading?.getComponent(Graphics),loadingShown:this.loadingShown,preload:{ui:this.uiWarm,levels:Array.from(this.warmedLevels),...this.loader.snapshot()},cachedPages:Array.from(this.pages.keys()),save:this.store.state,
                gameplay:this.pageNode?.getComponent(GameplaySession)?.snapshot()||null,
                levels:this.current instanceof LevelsView?this.current.snapshot():null,
                collection:this.current instanceof CollectionView?this.current.snapshot():null,
                signin:this.modalView instanceof SignInView?this.modalView.snapshot():null,
                settlement:this.modalView instanceof SettlementView?this.modalView.snapshot():null,
                settings:this.modalView instanceof SettingsView?this.modalView.snapshot():null,
                preview:this.pageNode?.getComponent(ScenePreviewSession)?.snapshot()||null,
                assembly:this.assembled?{levelId:this.assembled.definition.id,uiProfile:this.assembled.definition.uiProfile,scenePrefab:this.assembled.definition.scene.path}:null,
                visibleRelics:this.current instanceof CollectionView?this.current.snapshot().cards.filter(c=>c.visible).length:null}),
            page:(id:PageId)=>this.page(id),dialog:(id:DialogId)=>this.dialog(id),
            gameplayAction:(action:'hint'|'undo')=>this.pageNode?.getComponent(GameplaySession)?.debugAction(action),
            text:()=>UiTypography.snapshot(this.dialogNode||this.pageNode),animations:()=>this.motion.verify(),
            feedback:()=>{const root=this.dialogNode||this.pageNode;if(!root)return [];const t=root.getComponent(UITransform)!;return root.getComponentsInChildren(UiClickFeedback).filter(c=>c.node.activeInHierarchy).map(c=>{const p=t.convertToNodeSpaceAR(c.node.getWorldPosition());return {...c.snapshot(),id:c.node.uuid,point:{x:p.x+t.width/2,y:t.height/2-p.y}};});},
        };
        void this.boot();
    }
    private async boot():Promise<void>{
        try{
            await UiTypography.load(this.loader);
            const overlay=await this.loader.create('MainUI','ui-common/prefabs/common/OverlayRoot');
            this.overlay.destroy();this.overlay=overlay;this.node.addChild(overlay);
            await this.page('home');if(this.store.loadWarning)this.toast(this.store.loadWarning);
            this.scheduleOnce(()=>{void this.warmUi();},.3);
        }
        catch(error){this.fail(error);}
    }
    private setLoading(enabled:boolean):void{
        this.unschedule(this.showLoading);
        if(this.loading){this.loading.active=false;this.loading.destroy();this.loading=null;}
        if(!enabled)return;
        const n=node('Loading',this.overlay,0,0,750,1668);n.addComponent(BlockInputEvents);
        this.loading=n;this.scheduleOnce(this.showLoading,.25);
    }
    private showLoading=():void=>{
        const n=this.loading;if(!n||!isValid(n))return;this.loadingShown++;
        const g=n.addComponent(Graphics);g.fillColor=new Color(8,18,31,230);g.rect(-375,-834,750,1668);g.fill();
        label(n,'LoadingText','正在整理搬家单……',[90,760,570,80],30,'#eee2ca');
    };
    private async warmUi():Promise<void>{
        let ready=true;
        await this.motion.warm().catch(error=>console.warn('[Preload] animation',error));
        for(const id of ['levels','collection','message','signin','subscribe','success','failure','settings'] as const){if(!isValid(this.node))return;const route=ROUTES[id];try{await this.loader.prepare(route.bundle,route.prefab);}catch(error){ready=false;console.warn('[Preload] UI',id,error);}}
        this.uiWarm=ready;
    }
    private prepareLevel(id:number):Promise<void>{
        if(!this.warming.has(id)){
            const request=this.assembler.prepare(id).then(async config=>{const chapter=config.story,campaign=await this.assembler.campaign();await this.portraits.load([...chapter.intro,...chapter.awakening,...chapter.ending,...chapter.specials.reduce((all,h)=>all.concat(h.lines),[] as typeof chapter.intro),...campaign.failureLines]);this.warmedLevels.add(id);});
            this.warming.set(id,request);request.catch(()=>this.warming.delete(id));
        }
        return this.warming.get(id)!;
    }
    private leavePage():void {
        if(!this.pageNode)return;
        if(Array.from(this.pages.values()).some(p=>p.node===this.pageNode))this.pageNode.active=false;
        else this.pageNode.destroy();
    }
    async page(id:PageId):Promise<void>{
        if(this.navigating)return;this.navigating=true;this.clearDialog();this.setLoading(true);
        this.clearToast();
        try{
            const cached=this.pages.get(id),route=ROUTES[id],n=cached?.node||await this.loader.create(route.bundle,route.prefab);
            if(!isValid(this.node)){n.destroy();return;}
            this.leavePage();this.assembled=null;this.pageNode=n;if(!n.parent)this.content.addChild(n);n.active=true;
            this.current=cached?.view||(id==='home'?new HomeView(this,n):id==='collection'?new CollectionView(this,n):new LevelsView(this,n));
            this.route=id;if(cached)this.current.refresh();else{this.current.start();this.pages.set(id,{node:n,view:this.current});}console.info('[UI] page',id);
            UiTypography.applyTree(n);
            if(id==='home')this.scheduleOnce(()=>{void this.prepareLevel(this.store.currentLevel).catch(error=>console.warn('[Preload] level',error));},.3);
        }catch(error){this.fail(error);}finally{this.navigating=false;this.setLoading(false);}
    }
    async dialog(id:DialogId):Promise<void>{await this.openDialog(id);}
    async notice(options:Notice):Promise<void>{await this.openDialog('message',options);}
    private async openDialog(id:DialogId,options?:Notice|SettlementData):Promise<void>{
        if(this.openingDialog||this.navigating)return;this.openingDialog=true;this.setLoading(true);
        const session=this.pageNode?.getComponent(GameplaySession);if(id==='settings')session?.setPaused(true);
        try{
            const route=ROUTES[id],n=await this.loader.create(route.bundle,route.prefab);
            this.clearDialog();
            const mask=node('ModalScrim',this.overlay,0,0,750,1668);mask.addComponent(BlockInputEvents);
            const g=mask.addComponent(Graphics);g.fillColor=new Color(0,0,0,['success','failure','settings'].includes(id)?0:155);g.rect(-375,-834,750,1668);g.fill();
            mask.addChild(n);this.dialogNode=mask;
            const controller=id==='signin'?new SignInView(this,n):id==='subscribe'?new SubscribeView(this,n):id==='settings'?new SettingsView(this,n):(id==='success'||id==='failure')?new SettlementView(this,n):new MessageView(this,n);
            if(controller instanceof MessageView&&options)controller.options=options as Notice;
            if(controller instanceof SettlementView){if(!options)throw new Error('结算缺少本次数据');controller.data=options as SettlementData;}
            if(controller instanceof SettingsView){controller.inGame=!!session;session?.setPaused(true);}
            controller.start();this.modalView=controller;mask.name=id;console.info('[UI] dialog',id);
            UiTypography.applyTree(n);void this.motion.windowOpen(n.getChildByName('WindowVisual')||n);
        }catch(error){session?.setPaused(false);this.fail(error);}finally{this.openingDialog=false;this.setLoading(false);}
    }
    closeDialog():void {
        if(this.modalView instanceof SettlementView){void this.page('home');return;}
        this.clearDialog();
    }
    private clearDialog():void {
        if(this.dialogNode){this.dialogNode.active=false;this.dialogNode.destroy();this.dialogNode=null;}
        this.modalView=null;this.pageNode?.getComponent(GameplaySession)?.setPaused(false);this.refresh();
    }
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
        if(this.navigating)return;this.navigating=true;this.clearDialog();this.setLoading(true);
        this.clearToast();
        let candidate:Node|null=null;
        try{
            await this.prepareLevel(levelId);
            const mounted=await this.assembler.load(levelId);candidate=mounted.root;
            if(!mounted.view||!mounted.dialogue)throw new Error('关卡未配置收集模式或对话UI');
            const n=mounted.root,chapter=mounted.view.chapter,dialogue=mounted.dialogue,campaign=await this.assembler.campaign(),registry=await this.assembler.registry();
            const frames=await this.portraits.load([...chapter.intro,...chapter.awakening,...chapter.ending,...chapter.specials.reduce((all,h)=>all.concat(h.lines),[] as typeof chapter.intro),...campaign.failureLines]);
            if(!isValid(this.node)){n.destroy();return;}
            this.leavePage();this.assembled=mounted;this.current=null;this.pageNode=n;this.content.addChild(n);
            const demo=n.addComponent(GameplaySession);demo.sceneView=mounted.view;demo.characterFrames=frames;
            demo.failureLine=campaign.failureLines[this.failedAttempts%campaign.failureLines.length];demo.dialogueNode=dialogue;demo.coins=this.store.state.coins;
            demo.onExit=()=>{void this.page('home');};demo.onSettings=()=>{void this.dialog('settings');};
            demo.onFinished=(won,elapsed,steps)=>{
                if(!won){this.failedAttempts++;void this.openDialog('failure',{won:false,levelId,title:chapter.title,elapsedMs:elapsed,stars:0,coins:0,nextLevel:null});return;}
                try{
                    const reward=this.store.completeLevel(levelId,elapsed,steps);
                    const next=registry.levels.filter(c=>c.mode==='collection'&&c.progressId!>levelId).sort((a,b)=>a.progressId!-b.progressId!)[0];
                    if(next)void this.prepareLevel(next.progressId!).catch(error=>console.warn('[Preload] next level',error));
                    void this.openDialog('success',{won:true,levelId,title:chapter.title,elapsedMs:elapsed,stars:reward.stars,
                        coins:reward.coins,nextLevel:next?.progressId||null,relicName:RELICS.find(r=>r.id===reward.newRelic)?.title||null});
                }catch(error){this.fail(error);}
            };
            n.active=true;GameAudio.apply(this.store.state.settings);this.route='gameplay';console.info('[UI] page gameplay',levelId);
            UiTypography.applyTree(n);
        }catch(error){if(candidate&&candidate!==this.pageNode)candidate.destroy();this.fail(error);}finally{this.navigating=false;this.setLoading(false);}
    }
    async preview(levelId:string):Promise<void>{
        if(this.navigating)return;this.navigating=true;this.clearDialog();this.clearToast();this.setLoading(true);
        try{
            const mounted=await this.assembler.load(levelId),n=mounted.root;
            if(mounted.definition.mode!=='preview'){n.destroy();throw new Error('未配置场景查看UI');}
            if(!isValid(this.node)){n.destroy();return;}
            this.leavePage();this.assembled=mounted;this.pageNode=n;this.current=null;this.content.addChild(n);
            const component=n.addComponent(ScenePreviewSession);component.layout=mounted.data as PreviewLayout;component.scenes={complete:mounted.scene,...mounted.alternates};component.onExit=()=>{void this.page('levels');};
            this.route='preview';n.active=true;console.info('[UI] page preview',levelId);
        }catch(error){this.fail(error);}finally{this.navigating=false;this.setLoading(false);}
    }
    private fail(error:unknown):void{console.error('[UI]',error);this.toast('工单没有装好，请稍后重试。');}
}
