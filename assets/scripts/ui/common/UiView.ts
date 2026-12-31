import { Node, UITransform, Label, Color, Sprite, Layers, BlockInputEvents, Button, EventTouch } from 'cc';
import { GameStore } from '../../domain/GameStore';
import { PlatformBridge } from '../../services/PlatformBridge';
import { UiTypography } from '../../services/UiTypography';
import { PageId, DialogId } from '../../config/GameConfig';
export interface Notice { title: string; body: string; primary?: string; secondary?: string; onPrimary?: () => void; onSecondary?: () => void; relic?: boolean }
export interface UiContext {
    store: GameStore; platform: PlatformBridge;
    page(id: PageId): Promise<void>; dialog(id: DialogId): Promise<void>; closeDialog(): void; preview(id:string): Promise<void>;
    notice(options: Notice): Promise<void>; toast(message: string): void; play(levelId?: number): Promise<void>; refresh(): void;
}
export function node(name: string, parent: Node, x: number, y: number, w: number, h: number): Node {
    const n = new Node(name); n.layer = Layers.Enum.UI_2D; n.addComponent(UITransform).setContentSize(w, h);
    parent.addChild(n); n.setPosition(x + w / 2 - 375, 834 - y - h / 2); return n;
}
export function find(root: Node, name: string): Node | null {
    if (root.name === name) return root;
    for (const child of root.children) { const found = find(child, name); if (found) return found; }
    return null;
}
export function all(root: Node, predicate: (n: Node) => boolean): Node[] {
    return root.children.reduce((list, n) => list.concat(predicate(n) ? [n] : [], all(n, predicate)), [] as Node[]);
}
export function label(parent: Node, name: string, value: string, box: number[], fontSize = 30, color = '#233344'): Label {
    const existing = find(parent, name); if (existing) { const l = existing.getComponent(Label); if (l) { l.string = value; l.color = new Color().fromHEX(color); return l; } }
    const n = node(name, parent, box[0], box[1], box[2], box[3]), l = n.addComponent(Label);
    l.string = value; l.fontSize = fontSize; l.lineHeight = fontSize * 1.35; UiTypography.apply(l);
    l.color = new Color().fromHEX(color); l.horizontalAlign = Label.HorizontalAlign.CENTER;
    l.verticalAlign = Label.VerticalAlign.CENTER; l.overflow = Label.Overflow.SHRINK; return l;
}
export class UiView {
    constructor(protected context: UiContext, readonly root: Node) {}
    start(): void {}
    refresh(): void {}
    protected hide(name: string): void { const n = find(this.root, name); if (n) n.active = false; }
    protected hideMatching(test: (name: string) => boolean, scope = this.root): void { all(scope, n => test(n.name)).forEach(n => n.active = false); }
    protected action(id: string, callback: () => void | Promise<void>): void {
        const hit = find(this.root, 'Action_' + id);
        hit?.on(Node.EventType.TOUCH_END, (event: EventTouch) => {
            event.propagationStopped = true;
            if(hit.getComponent(Button)?.interactable===false||!hit.getComponent(UITransform)?.hitTest(event.getLocation()))return;
            try { const result = callback(); if (result) result.catch(error => this.context.toast(error instanceof Error ? error.message : '操作未完成，请重试。')); }
            catch (error) { this.context.toast(error instanceof Error ? error.message : '操作未完成，请重试。'); }
        });
    }
    protected replace(original: string, name: string, value: string, box: number[], size = 30, color = '#233344', authored=true): Label {
        const existing=find(this.root,original)?.getComponent(Label);
        if(authored&&existing){existing.node.active=true;existing.string=value;if(!existing.font&&!existing.useSystemFont)UiTypography.apply(existing);return existing;}
        this.hide(original); return label(this.root.getChildByName('WindowVisual')||this.root, 'Data_' + name, value, box, size, color);
    }
    protected grayscale(n: Node, enabled: boolean): void { all(n, child => !!child.getComponent(Sprite)).forEach(child => child.getComponent(Sprite)!.grayscale = enabled); }
    protected modal(): void { this.root.addComponent(BlockInputEvents); this.action('close', () => this.context.closeDialog()); }
}
