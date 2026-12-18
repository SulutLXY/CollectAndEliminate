import { _decorator, Component, Node, UITransform, Graphics, Color, Label, Layers,
    EventTouch, Vec3, tween, view, ResolutionPolicy } from 'cc';
import { CollectionModel, ItemState } from './core/CollectionModel';
import { demoLevel } from './core/Level';
import { artwork, ItemKind, NAMES } from './core/ItemArt';
import { Point, Polygon } from './core/Geometry';

const { ccclass } = _decorator;
const W = 750, H = 1334;
const C = { bg: '#161f32', ink: '#222b3b', gold: '#edca83', text: '#f4e9d2', muted: '#a0b3b3', jade: '#72b6a4' };

@ccclass('CollectionDemo')
export class CollectionDemo extends Component {
    embedded = false;
    onExit?: () => void;
    onFinished?: (won: boolean, elapsedMs: number, steps: number) => void;
    private beganAt = 0;
    private resultReported = false;
    private model!: CollectionModel;
    private root!: Node;
    private debug = false;
    private busy = false;
    private message = '按上方订单收集，其他旧物先放临时区。';
    private selected = '';
    private hintId = '';
    private itemNodes = new Map<string, Node>();
    private buttons: { x: number; y: number; w: number; h: number; action: () => void }[] = [];

    snapshot(): { status: string; steps: number; remaining: number; busy: boolean } | null {
        return this.model ? { status: this.model.status, steps: this.model.steps, remaining: this.model.remaining, busy: this.busy } : null;
    }

    onLoad(): void {
        if (!this.embedded) view.setDesignResolutionSize(W, H, ResolutionPolicy.SHOW_ALL);
        this.root = this.makeNode('Demo', this.node, 0, 0);
        this.root.getComponent(UITransform)!.setContentSize(W, H);
        this.root.on(Node.EventType.TOUCH_END, this.onTouch, this);
        this.restart();
    }
    private restart(): void {
        if (this.busy) return;
        this.model = new CollectionModel(demoLevel());
        this.beganAt = Date.now();
        this.resultReported = false;
        this.selected = this.hintId = '';
        this.message = '按上方订单收集，其他旧物先放临时区。';
        this.render();
    }
    private makeNode(name: string, parent: Node, x: number, y: number): Node {
        const n = new Node(name);
        n.layer = Layers.Enum.UI_2D;
        n.addComponent(UITransform);
        parent.addChild(n);
        n.setPosition(x, y);
        return n;
    }
    private at(name: string, x = 0, y = 0, parent = this.root): Node {
        return this.makeNode(name, parent, x - W / 2, H / 2 - y);
    }
    private graphics(name = 'Paint', parent = this.root): Graphics { return this.at(name, 0, 0, parent).addComponent(Graphics); }
    private color(hex: string): Color { return new Color().fromHEX(hex); }
    private path(g: Graphics, points: Polygon, fill?: string, stroke?: string, width = 2, close = true): void {
        if (!points.length) return;
        g.moveTo(points[0].x, -points[0].y);
        for (let i = 1; i < points.length; i++) g.lineTo(points[i].x, -points[i].y);
        if (close) g.close();
        if (fill) { g.fillColor = this.color(fill); g.fill(); }
        if (stroke && width) { g.strokeColor = this.color(stroke); g.lineWidth = width; g.stroke(); }
    }
    private poly(g: Graphics, coords: number[], fill: string, stroke?: string, width = 2): void {
        this.path(g, Array.from({ length: coords.length / 2 }, (_, i) => ({ x: coords[i * 2], y: coords[i * 2 + 1] })), fill, stroke, width);
    }
    private line(g: Graphics, coords: number[], color: string, width = 2): void {
        this.path(g, Array.from({ length: coords.length / 2 }, (_, i) => ({ x: coords[i * 2], y: coords[i * 2 + 1] })), undefined, color, width, false);
    }
    private rect(g: Graphics, x: number, y: number, w: number, h: number, fill: string, radius = 0, stroke?: string, width = 2): void {
        g.fillColor = this.color(fill);
        if (radius) g.roundRect(x, -y - h, w, h, radius); else g.rect(x, -y - h, w, h);
        g.fill();
        if (stroke) { g.lineWidth = width; g.strokeColor = this.color(stroke); g.stroke(); }
    }
    private oval(g: Graphics, x: number, y: number, rx: number, ry: number, fill: string, stroke?: string, width = 2): void {
        g.fillColor = this.color(fill);
        g.ellipse(x, -y, rx, ry); g.fill();
        if (stroke) { g.lineWidth = width; g.strokeColor = this.color(stroke); g.stroke(); }
    }
    private text(value: string, x: number, y: number, size = 24, color = C.text, width = 660, align: 'left' | 'center' | 'right' = 'center', parent = this.root): Label {
        const n = this.at(value.slice(0, 15), x, y, parent);
        n.getComponent(UITransform)!.setContentSize(width, size * 1.5);
        const l = n.addComponent(Label);
        l.string = value; l.fontSize = size; l.lineHeight = size * 1.35;
        l.fontFamily = 'Microsoft YaHei'; l.color = this.color(color);
        l.horizontalAlign = align === 'left' ? Label.HorizontalAlign.LEFT : align === 'right' ? Label.HorizontalAlign.RIGHT : Label.HorizontalAlign.CENTER;
        l.verticalAlign = Label.VerticalAlign.CENTER;
        l.overflow = Label.Overflow.SHRINK;
        return l;
    }
    private button(label: string, x: number, y: number, w: number, action: () => void, active = false, enabled = true): void {
        const g = this.graphics('Button');
        this.rect(g,x,y,w,64,enabled ? (active ? '#416d66' : '#293b49') : '#24303e',16,active ? C.jade : '#49616a');
        this.text(label,x+w/2,y+32,23,enabled ? (active ? '#d2f0dc' : C.text) : '#687c83',w-12);
        this.buttons.push({x,y,w,h:64,action:()=>{ if(enabled) action(); }});
    }
    private render(): void {
        this.root.children.forEach(n => { n.active = false; n.destroy(); });
        this.buttons = [];
        this.itemNodes.clear();
        this.drawBackdrop();
        this.drawHeader();
        this.drawMarket();
        this.model.items.filter(i=>!i.removed).forEach(i => this.drawItem(i));
        this.drawTray();
        this.drawControls();
        if (this.model.status !== 'playing') this.drawEnd();
    }
    private drawBackdrop(): void {
        const g = this.graphics('Night');
        this.rect(g,0,0,W,H,C.bg);
        this.oval(g,645,110,180,180,'#202b43');
        this.oval(g,658,95,62,62,'#aaa6bc');
        this.oval(g,635,76,56,56,'#202b43');
        for(let i=0;i<35;i++) this.oval(g,35+(i*97)%680,24+(i*47)%220,i%3===0?2:1,1,'#859293');
        this.poly(g,[0,252,0,209,86,175,157,214,269,168,371,217,489,169,589,212,750,169,750,270],'#1b2a3c');
        this.line(g,[0,246,80,214,154,244,266,201,373,247,489,204,588,246,750,202],'#354a58',4);
        this.rect(g,0,1246,750,88,'#121b2b');
    }
    private drawHeader(): void {
        this.text('拾 物 · 集 单',54+90,36,18,C.jade,180,'left');
        this.text('荒村拾遗',54+175,83,46,C.text,350,'left');
        const g = this.graphics('Progress');
        this.rect(g,548,48,148,45,'#293a49',22,'#566167');
        this.text('第一回 · 茶摊',622,70,19,C.gold,138);
        for(let i=0;i<3;i++) {
            const x=39+i*232, order=this.model.slots[i];
            const locked=i===2&&!this.model.thirdUnlocked;
            this.rect(g,x,128,211,100,locked?'#202e3e':'#2c454e',17,locked?'#52616c':'#8a9b83',2);
            if(locked) {
                this.text('＋ 第三订单位',x+105,157,23,C.gold,195);
                this.text('模拟看广告解锁',x+105,198,18,C.muted,195);
                this.buttons.push({x,y:128,w:211,h:100,action:()=>{
                    if(this.model.unlockThird()) { this.message='模拟广告奖励已发放：第三订单位已解锁。';this.render(); }
                }});
            } else if(order) {
                const icon=this.at(`Order ${i}`,x+42,166);icon.setScale(.36,.36,1);this.drawArt(icon,order.kind);
                this.text(`${NAMES[order.kind]} ${order.collected}/${order.required}`,x+138,166,25,C.text,130);
                this.rect(g,x+18,207,175,5,'#172b38',2);
                if(order.collected) this.rect(g,x+18,207,175*order.collected/order.required,5,C.jade,2);
            } else this.text('订单已完成',x+105,177,23,C.jade,195);
        }
        this.text(`已完成 ${this.model.completed.length}/${this.model.totalOrders} 单`,614,111,16,C.muted,190);
    }
    private drawMarket(): void {
        const g = this.graphics('Tea stall');
        this.rect(g,27,252,696,722,'#111b29',27,'#4c626a',2);
        this.rect(g,35,260,680,706,'#334754',22);
        // Stone floor, kept visually distinct from interactive objects.
        for(let r=0;r<10;r++) for(let c=0;c<6;c++) {
            const x=39+c*130-(r%2)*65, y=313+r*70;
            if(x<35) continue;
            this.poly(g,[x,y,x+114,y,x+126,y+56,x+12,y+56],r%2?'#3a4e59':'#3e525e','#2f424e',2);
            this.line(g,[x+15,y+8,x+50,y+8],'#49616a',1);
        }
        this.rect(g,35,260,680,61,'#253b47',20);
        this.rect(g,35,299,680,22,'#253b47');
        this.text('茶  摊  旧  物',165,291,23,C.gold,215);
        this.text(`余下 ${this.model.remaining} 件`,624,291,21,'#bad0ca',130);
        // Three wooden display surfaces.
        for(const y of [389,592,788]) {
            this.rect(g,58,y+79,634,29,'#272f37',5);
            this.poly(g,[64,y,675,y,698,y+91,50,y+91],'#6c5950','#2c3039',3);
            for(let i=1;i<5;i++) this.line(g,[64,y+i*17,681,y+i*17],'#594b47',2);
            this.line(g,[67,y+5,672,y+5],'#95806a',3);
            for(const x of [85,653]) { this.rect(g,x,y+94,12,23,'#4e4341'); this.oval(g,x+6,y+99,2,2,'#a98b68'); }
        }
        // Cloth runner on the centre shelf.
        this.poly(g,[281,592,450,592,461,682,450,720,424,710,404,721,391,710,369,720,351,710,322,721,302,707,290,719], '#85565c','#59424e');
        this.line(g,[299,597,312,693,331,704],'#b67a74',3);
        this.line(g,[439,596,445,681,434,702],'#aa6d6b',2);
        // Lanterns and wall details.
        for(const x of [61,689]) {
            this.line(g,[x,319,x,339],'#cbae79',3);
            this.oval(g,x,354,19,25,'#b98350','#322f35',3);
            this.oval(g,x,354,12,23,'#ecc77c');
            this.line(g,[x,333,x,375],'#b77e4b',2);
            this.line(g,[x,380,x,394],'#cd965f',4);
        }
        this.text(this.debug ? '青色无遮挡 · 红色被遮挡 · 数字为遮挡物数量' : '订单物品直接交付 · 其他物品暂存下方',375,940,20,this.debug ? '#bbd8c7' : '#c0cac1',640);
    }
    private drawArt(node: Node, kind: string): void {
        const g = node.addComponent(Graphics);
        artwork(kind).forEach(s => this.path(g,s.points,s.fill,s.stroke,s.width,s.closed!==false));
    }
    private drawItem(item: ItemState): void {
        const shadow = this.graphics(`Shadow ${item.id}`);
        this.oval(shadow,item.x+5,item.y+38,55*item.scale,12,'#343738');
        const n = this.at(item.id,item.x,item.y);
        n.setScale(item.scale,item.scale,1); n.angle=-item.angle;
        this.drawArt(n,item.kind);
        this.itemNodes.set(item.id,n);
        if(this.debug || this.hintId===item.id || this.selected===item.id) {
            const g=this.graphics(`Outline ${item.id}`);
            const color=this.hintId===item.id?C.gold:item.blockers.size?'#ec9890':'#9be4c5';
            item.polygons.forEach(p=>this.path(g,p,undefined,color,this.hintId===item.id?5:2));
            if(this.debug) {
                this.oval(g,item.x+46,item.y-45,14,14,item.blockers.size?'#9c5a60':'#3e806d');
                this.text(`${item.blockers.size}`,item.x+46,item.y-45,17,C.text,27);
            }
        }
    }
    private drawTray(): void {
        const g=this.graphics('Collection tray');
        this.text('临 时 收 集 区',150,990,17,C.muted,230);
        this.text('订单刷新后自动交付匹配物品',529,990,16,C.muted,340);
        this.rect(g,28,1004,694,119,'#0e1827',23,'#586268',2);
        this.rect(g,35,1011,680,105,'#2b3b47',19);
        for(let i=0;i<7;i++) {
            this.rect(g,49+i*94,1025,87,77,'#192735',13,'#56646b',2);
            this.line(g,[61+i*94,1035,77+i*94,1035],'#6d776f',2);
        }
        this.model.tray.forEach((id,i)=>{
            const n=this.at(`Slot ${i}`,92+i*94,1062);
            n.setScale(.46,.46,1);
            this.drawArt(n,this.model.get(id)!.kind);
        });
        this.text(`${this.model.tray.length} / 7`,652,1138,19,C.muted,100);
        this.text(this.message,310,1138,20,C.gold,550);
    }
    private drawControls(): void {
        this.button('撤销一步',39,1175,207,()=>{
            if(this.model.undo()) { this.message='已撤销，遮挡关系与收集槽一起恢复。'; this.selected=this.hintId=''; this.render(); }
        },false,this.model.canUndo);
        this.button('寻物提示',271,1175,207,()=>{
            const hint=this.model.hint();
            if(hint) { this.hintId=hint.id; this.selected=''; this.message=`试试收集这件${NAMES[hint.kind]}。`; this.render(); }
        },false,this.model.status==='playing');
        this.button(this.debug?'关闭遮挡查看':'查看遮挡',503,1175,207,()=>{ this.debug=!this.debug;this.render(); },this.debug);
        if (!this.embedded) this.text('双订单收集 · 静态 2D',190,1283,19,'#81969c',300);
        if (this.embedded && this.onExit) {
            this.text('返回铺子',100,1283,21,C.jade,155);
            this.buttons.push({x:25,y:1254,w:180,h:60,action:()=>this.onExit?.()});
        }
        this.text('重新开始  ↻',635,1283,21,C.jade,180);
        this.buttons.push({x:535,y:1254,w:185,h:60,action:()=>this.restart()});
        if(this.debug && this.selected) this.drawInspector();
    }
    private drawInspector(): void {
        const item=this.model.get(this.selected);
        if(!item) return;
        const g=this.graphics('Inspector');
        this.rect(g,64,327,622,62,'#172b38',12,'#86b6a3');
        const blockers=[...item.blockers].map(id=>`${NAMES[this.model.get(id)!.kind]} ${id.split('-')[1]}`);
        this.text(`${NAMES[item.kind]} ${item.id}  ·  ${blockers.length?'被遮挡：'+blockers.join('、'):'遮挡集合为空，可收集'}`,375,358,20,C.text,594);
    }
    private drawEnd(): void {
        if (this.embedded && this.onFinished) {
            if (!this.resultReported) {
                this.resultReported = true;
                const won = this.model.status === 'won', elapsed = Date.now() - this.beganAt, steps = this.model.steps;
                this.scheduleOnce(() => this.onFinished?.(won, elapsed, steps), 0);
            }
            return;
        }
        const g=this.graphics('Result');
        this.rect(g,75,474,600,305,'#172735',25,C.gold,3);
        const won=this.model.status==='won';
        this.text(won?'订单齐备，茶香依旧':'临时区已满',375,540,36,C.gold,550);
        this.text(won?'本回订单已全部完成。':'撤销一步，优先收集订单所需物品。',375,605,23,C.text,540);
        this.text(`已交付 ${this.model.deliveredCount} 件  ·  完成 ${this.model.completed.length} 单`,375,651,21,C.muted,540);
        this.button('再玩一次',260,689,230,()=>this.restart(),true);
    }
    private onTouch(event: EventTouch): void {
        if(this.busy) return;
        const ui=event.getUILocation();
        const local=this.root.getComponent(UITransform)!.convertToNodeSpaceAR(new Vec3(ui.x,ui.y,0));
        const p: Point={x:local.x+W/2,y:H/2-local.y};
        for(let i=this.buttons.length-1;i>=0;i--) {
            const b=this.buttons[i];
            if(p.x>=b.x&&p.x<=b.x+b.w&&p.y>=b.y&&p.y<=b.y+b.h) { b.action(); return; }
        }
        if(this.model.status!=='playing') return;
        const item=this.model.pick(p);
        if(!item) return;
        this.selected=item.id;
        const result=this.model.collect(item.id);
        if(!result.ok) {
            this.message=`先移开${[...item.blockers].map(id=>NAMES[this.model.get(id)!.kind]).join('、')}，才能收集${NAMES[item.kind]}。`;
            this.hintId=[...item.blockers][0] || '';
            this.render();
            const n=this.itemNodes.get(item.id);
            if(n) { const origin=n.position.clone(); tween(n).by(.055,{position:new Vec3(-7,0,0)}).by(.055,{position:new Vec3(14,0,0)}).to(.055,{position:origin}).start(); }
            return;
        }
        this.hintId='';
        this.message=result.completedOrders?`完成 ${result.completedOrders} 单，已刷新订单并检查临时区。`:result.destination==='order'?`${NAMES[item.kind]}已交付，计入对应订单。`:`${NAMES[item.kind]}暂存临时区，等待对应订单。`;
        const n=this.itemNodes.get(item.id);
        if(!n) { this.render(); return; }
        this.busy=true;
        n.setSiblingIndex(this.root.children.length-1);
        const targetX=result.destination==='order'?144+result.slot*232:92+result.slot*94;
        const targetY=result.destination==='order'?175:1062;
        tween(n).to(.24,{position:new Vec3(targetX-W/2,H/2-targetY,0),scale:new Vec3(.46,.46,1),angle:0},{easing:'quadInOut'})
            .call(()=>{ this.busy=false;this.render(); }).start();
    }
}
