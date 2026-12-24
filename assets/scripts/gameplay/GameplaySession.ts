import { _decorator, Component, Node, UITransform, EventTouch, Sprite, SpriteFrame, Label, Color,
    BlockInputEvents, Vec3, tween, Graphics, game, Game } from 'cc';
import { CollectionModel, OrderDefinition } from '../core/CollectionModel';
import { ItemDefinition } from '../core/Level';
import { NAMES } from '../core/ItemArt';
import { find, label, node } from '../ui/common/UiView';
import { DialogueSession, DialogueLine, paginateDialogue } from './DialogueSession';
import { StoryChapter, ChapterEvents } from './StoryChapter';
import { itemCard } from '../ui/gameplay/ItemCardView';
import { ChapterSceneView } from '../levels/ChapterSceneView';
import { uiNode, uiText, uiPosition } from '../ui/gameplay/UiBindings';
import { DialogueView } from '../ui/gameplay/DialogueView';
import { GameplayHud } from '../ui/gameplay/GameplayHud';
import { ChapterViewport } from '../levels/ChapterViewport';
import { UiClickFeedback } from '../ui/common/UiClickFeedback';
const { ccclass } = _decorator;
interface TombItem extends ItemDefinition { box: number[]; }
export interface GameplayLayout { items: TombItem[]; orders: OrderDefinition[]; }

@ccclass('GameplaySession')
export class GameplaySession extends Component {
    layout!: GameplayLayout;
    sceneView!:ChapterSceneView;
    dialogueNode!: Node;
    coins = 0;
    chapter!: StoryChapter;
    characterFrames = new Map<string,SpriteFrame>();
    failureLine: DialogueLine | null = null;
    onExit?: () => void;
    onSettings?: () => void;
    onFinished?: (won: boolean, elapsed: number, steps: number) => void;
    private model!: CollectionModel;
    private story = new DialogueSession();
    private busy = false;
    private afterDialogue: (() => void) | null = null;
    private ended = false;
    private hud!:Node;
    private hudView!:GameplayHud;
    private paused=false;
    private background=false;
    private menuButtons:Record<string,Node>={};
    private dialogueView!:DialogueView;
    private notice!: Label;
    private portraits = new Map<string, SpriteFrame>();
    private lastAdvance = 0;
    private collectMessage = '按工单找旧物；被压住的要先移开上层。';
    private events = new ChapterEvents();
    private blockedFeedback:{selected:string;blocker:string|null}|null=null;

    onLoad(): void {
        this.dialogueNode.active=false;
        this.chapter=this.sceneView.chapter;this.layout=this.chapter;this.collectMessage='备注：'+this.chapter.remark;
        this.hud=find(this.node,'HudRoot')!;
        this.hudView=this.hud.getComponent(GameplayHud)!;this.hudView.validate();
        this.model = new CollectionModel(this.layout.items, this.layout.orders);
        this.notice=this.hudView.notice;this.notice.string='';this.hudView.coins.string=String(this.coins);this.hudView.title.string=this.chapter.title;
        this.hudView.settings.on(Node.EventType.TOUCH_END,(event:EventTouch)=>{event.propagationStopped=true;if(!this.story.active&&!this.busy&&!this.ended)this.onSettings?.();});
        const viewport=this.sceneView.root.parent?.getComponent(ChapterViewport);if(viewport)viewport.canPan=()=>!this.story.active&&!this.busy&&!this.ended&&!this.paused;
        // Keep the source locked order visual, but do not simulate successful ads.
        for (const [key, name] of [['horse','OrderPortrait_horse'],['service','OrderPortrait_service']]) {
            const frame = find(this.hud, name)?.getComponent(Sprite)?.spriteFrame;
            if (frame) this.portraits.set(key, frame);
        }
        this.dialogueView=new DialogueView(this.dialogueNode);this.portraits.set('bull',this.dialogueView.defaultPortrait);
        this.dialogueNode.addComponent(BlockInputEvents);
        this.dialogueNode.on(Node.EventType.TOUCH_END, (event: EventTouch) => {
            event.propagationStopped = true;
            if (Date.now() - this.lastAdvance < 180) return;
            this.lastAdvance = Date.now();
            this.story.next(); this.renderDialogue();
            if (!this.story.active) { const done = this.afterDialogue; this.afterDialogue = null; done?.(); }
        });
        this.node.on(Node.EventType.TOUCH_END, this.touch, this);
        game.on(Game.EVENT_HIDE, this.hideGame, this);
        game.on(Game.EVENT_SHOW, this.showGame, this);
        this.characterFrames.forEach((frame,key)=>this.portraits.set(key,frame));
        this.refresh(); this.show(this.chapter.intro);
    }
    onDestroy(): void {
        game.off(Game.EVENT_HIDE, this.hideGame, this); game.off(Game.EVENT_SHOW, this.showGame, this);
    }
    private hideGame(): void { this.background=true;this.story.suspend(true); }
    private showGame(): void { this.story.suspend(!!this.paused); }
    snapshot() {
        if (!this.model) return null;
        return { chapterId:this.chapter?.id||null, status: this.model.status, steps: this.model.steps, remaining: this.model.remaining, busy: this.busy,
            board:this.layout.items,orderDefinitions:this.chapter.orders,hotspots:this.chapter.specials,
            boardToUi:this.sceneView.coordinateMap(this.node),
            blockedFeedback:this.blockedFeedback,shakes:this.sceneView.shakeSnapshot(),
            ui:{...this.hudView.snapshot(this.node),scene:this.sceneBounds(),menu:Object.entries(this.menuButtons).reduce((map,[key,n])=>{map[key]=this.hudView.point(this.node,n);return map;},{} as Record<string,{x:number;y:number}>)},
            settingsOpen:!!this.paused,
            viewport:this.sceneView.viewportSnapshot(),
            awakened:this.events.has('awakening'),
            elapsedMs: this.story.elapsedMs, dialogue: this.story.current ? { ...this.story.current, position: this.story.position, total: this.story.total } : null,
            tray: [...this.model.tray], orders: this.model.slots.map(s => s ? { ...s } : null) };
    }
    private sceneBounds(){const area=this.hudView.playableBounds();if(area)return area;const mount=this.sceneView.root.parent!,size=mount.getComponent(UITransform)!,center=this.hudView.point(this.node,mount);return {x:center.x-size.width/2,y:center.y-size.height/2,width:size.width,height:size.height};}
    setPaused(paused:boolean):void {this.paused=paused;this.story.suspend(paused||this.background||this.ended);}
    /** Development-only caller is registered by AppRoot under DEBUG. */
    debugAction(action:'hint'|'undo'):void {
        if(this.busy||this.story.active||this.ended)return;
        if(action==='hint')this.hint();
        else if(this.model.undo()){this.hudView.orders.forEach(card=>card.cancelReceipt());this.sceneView.clearHint();this.refresh();}
    }
    private show(lines: DialogueLine[], after?: () => void): void {
        if (!this.story.show(paginateDialogue(lines))) return;
        this.afterDialogue = after || null; this.lastAdvance = Date.now(); this.renderDialogue();
    }
    private renderDialogue(): void {
        this.dialogueView.render(this.story.current,this.story.position,this.story.total,this.portraits);
    }
    private say(message: string): void { this.collectMessage = message; this.notice.string = message; }
    private refresh(): void {
        this.sceneView.refresh(this.model.items);
        this.hudView.tray.render(this.model.tray,id=>{const source=this.sceneView.icon(id);if(!source?.spriteFrame)return null;const size=source.node.getComponent(UITransform)!;return {frame:source.spriteFrame,width:size.width,height:size.height};});
        this.hudView.orders.forEach((card,i)=>card.render(this.model.slots[i],i===2&&!this.model.thirdUnlocked,kind=>this.nameOf(kind)));
        this.notice.string=this.collectMessage;
    }
    private hint(): void {
        const target = this.model.hint();if (!target) return;
        this.sceneView.showHint(target.id);
        this.say(`试试这件${this.nameOf(target.kind)}。`);
    }
    private nameOf(kind:string):string{return this.chapter?.kindNames[kind]||NAMES[kind as keyof typeof NAMES]||kind;}
    private touch(event: EventTouch): void {
        if (this.busy || this.story.active || this.paused || this.ended || this.model.status!=='playing') return;
        const point=this.sceneView.pointer(event);if(!point)return;
        const extra=this.chapter?.specials.find(h=>point.x>=h.box[0]&&point.x<=h.box[0]+h.box[2]&&point.y>=h.box[1]&&point.y<=h.box[1]+h.box[3]);
        if(extra){const lines=this.events.take(extra.id,extra.lines);if(lines.length)this.show(lines);else this.say('已经查看过了，继续搬家吧。');return;}
        const item=this.model.pick(point);if (!item) return;
        const result=this.model.collect(item.id);
        if (result.ok===false) {
            if(result.reason==='blocked'){const blocker=this.model.farthestBlocker(item.id);this.blockedFeedback={selected:item.id,blocker:blocker?.id||null};if(blocker)this.sceneView.shake(blocker.id);}
            this.say('这件被压住了，先搬走上面的物件。');return;
        }
        this.sceneView.clearHint();this.busy=true;
        this.say(result.destination==='order'?`${this.nameOf(item.kind)}已交付。`:`${this.nameOf(item.kind)}已放入暂存栏。`);
        const dest=uiPosition(this.node,result.destination==='order'?this.hudView.orders[result.slot].target:this.hudView.tray.slots[result.slot]);
        this.sceneView.animate(item.id,this.node,dest,()=>{
            this.busy=false;this.refresh();
            result.deliveries.forEach(delivery=>this.hudView.orders[delivery.slot].receiveItem());
            if(this.chapter){
                const awakening=item.id===this.chapter.essentialId?this.events.take('awakening',this.chapter.awakening):[];
                if(awakening.length&&this.chapter.revealLabel)this.sceneView.setLabel(this.chapter.revealLabel.id,this.chapter.revealLabel.text);
                if(this.model.status==='won'){
                    this.ended=true;const lines=[...awakening,...this.events.take('ending',this.chapter.ending)];
                    if(lines.length)this.show(lines,()=>this.finish(true));else this.finish(true);
                }else if(this.model.status==='lost'){
                    this.ended=true;if(this.failureLine)this.show([this.failureLine],()=>this.finish(false));else this.finish(false);
                }else if(awakening.length)this.show(awakening);
                return;
            }
        });
    }
    private finish(won:boolean): void {const elapsed=this.story.elapsedMs;this.story.suspend(true);this.onFinished?.(won,elapsed,this.model.steps);}
}
