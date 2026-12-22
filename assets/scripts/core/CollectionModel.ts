import { contains, intersects, Point, Polygon, transform } from './Geometry';
import { masks, ItemKind } from './ItemArt';
import { ItemDefinition } from './Level';

export interface ItemState extends ItemDefinition { polygons: Polygon[]; blockers: Set<string>; blocks: Set<string>; removed: boolean }
export interface OrderDefinition { id: string; kind: string; required: number }
export interface OrderState extends OrderDefinition { collected: number }
interface Snapshot { removed: string[]; tray: string[]; slots: (OrderState | null)[]; pending: OrderDefinition[]; completed: string[]; steps: number }
export interface ItemDelivery { itemId:string; orderId:string; slot:number; fromTray:boolean }
export type CollectResult = { ok: false; reason: 'blocked' | 'finished' | 'missing'; blockers?: string[] }
    | { ok: true; destination: 'order' | 'tray'; slot: number; delivered: string[]; deliveries:ItemDelivery[]; completedOrders: number; unlocked: string[] };

/** Three per type on the board; each type first requests two, then one later. */
export function demoOrders(): OrderDefinition[] {
    const kinds: ItemKind[] = ['cup', 'hat', 'book', 'pot', 'bag', 'shoe'];
    return [2, 1].reduce((orders, required, batch) => orders.concat(kinds.map(kind => ({
        id: `${kind}-order-${batch}`, kind, required,
    }))), [] as OrderDefinition[]);
}

export class CollectionModel {
    readonly items: ItemState[];
    readonly capacity = 7;
    readonly totalOrders: number;
    slots: (OrderState | null)[] = [null, null, null];
    pending: OrderDefinition[];
    completed: string[] = [];
    thirdUnlocked = false;
    tray: string[] = [];
    steps = 0;
    private history: Snapshot[] = [];

    constructor(definitions: ItemDefinition[], orders = demoOrders()) {
        if (new Set(definitions.map(d => d.id)).size !== definitions.length) throw new Error('物品 ID 必须唯一');
        if (new Set(orders.map(o => o.id)).size !== orders.length || orders.some(o => !Number.isInteger(o.required) || o.required < 1)) throw new Error('订单 ID 必须唯一，数量必须为正整数');
        this.totalOrders = orders.length;
        this.pending = orders.map(o => ({ ...o }));
        this.items = definitions.map(d => ({ ...d, removed: false, blockers: new Set<string>(), blocks: new Set<string>(),
            polygons: (d.hitPolygons || masks(d.kind).map(p => transform(p, d.x, d.y, d.scale, d.angle))).map(p => p.map(v => ({ ...v }))) }))
            .sort((a, b) => a.order - b.order || a.id.localeCompare(b.id));
        for (let i = 0; i < this.items.length; i++) {
            for (let j = i + 1; j < this.items.length; j++) {
                const lower = this.items[i], upper = this.items[j];
                if (lower.polygons.some(a => upper.polygons.some(b => intersects(a, b)))) {
                    lower.blockers.add(upper.id);
                    upper.blocks.add(lower.id);
                }
            }
        }
        this.settle([]);
    }
    get remaining(): number { return this.items.filter(i => !i.removed).length; }
    get deliveredCount(): number { return this.items.filter(i => i.removed).length - this.tray.length; }
    get status(): 'playing' | 'won' | 'lost' {
        if (this.completed.length === this.totalOrders) return 'won';
        return this.tray.length >= this.capacity ? 'lost' : 'playing';
    }
    get canUndo(): boolean { return this.history.length > 0; }
    get(id: string): ItemState | undefined { return this.items.find(i => i.id === id); }
    available(): ItemState[] { return this.items.filter(i => !i.removed && i.blockers.size === 0); }
    /** Highest rendered blocker of this item itself; never follow another item's blockers. */
    farthestBlocker(id:string):ItemState|undefined {
        const selected=this.get(id);if(!selected||selected.removed)return undefined;
        for(let i=this.items.length-1;i>=0;i--){const candidate=this.items[i];if(!candidate.removed&&selected.blockers.has(candidate.id))return candidate;}
        return undefined;
    }
    pick(point: Point): ItemState | undefined {
        // Shared render/pick order, including ties. Never click through opaque artwork.
        for (let i = this.items.length - 1; i >= 0; i--) {
            const item = this.items[i];
            if (!item.removed && item.polygons.some(p => contains(p, point))) return item;
        }
        return undefined;
    }
    private snapshot(): Snapshot {
        return { removed: this.items.filter(i => i.removed).map(i => i.id), tray: [...this.tray],
            slots: this.slots.map(s => s ? { ...s } : null), pending: this.pending.map(o => ({ ...o })),
            completed: [...this.completed], steps: this.steps };
    }
    private fillSlots(): void {
        for (let i = 0; i < (this.thirdUnlocked ? 3 : 2); i++) {
            if (this.slots[i]) continue;
            const at = this.pending.findIndex(o => !this.slots.some(s => s && s.kind === o.kind));
            if (at !== -1) this.slots[i] = { ...this.pending.splice(at, 1)[0], collected: 0 };
        }
    }
    /** Drain matching buffered items, repeating when completed orders refresh. */
    private settle(delivered: string[], deliveries:ItemDelivery[]=[]): void {
        let changed = true;
        while (changed) {
            changed = false;
            this.fillSlots();
            for (let i = 0; i < this.slots.length; i++) {
                const order = this.slots[i];
                if (!order) continue;
                for (let j = 0; j < this.tray.length && order.collected < order.required;) {
                    const id = this.tray[j];
                    if (this.get(id)!.kind !== order.kind) { j++; continue; }
                    this.tray.splice(j, 1);
                    order.collected++;
                    delivered.push(id);
                    deliveries.push({itemId:id,orderId:order.id,slot:i,fromTray:true});
                }
                if (order.collected === order.required) {
                    this.completed.push(order.id);
                    this.slots[i] = null;
                    changed = true;
                }
            }
        }
    }
    collect(id: string): CollectResult {
        if (this.status !== 'playing') return { ok: false, reason: 'finished' };
        const item = this.get(id);
        if (!item || item.removed) return { ok: false, reason: 'missing' };
        if (item.blockers.size) return { ok: false, reason: 'blocked', blockers: [...item.blockers] };
        this.history.push(this.snapshot());
        const orderSlot = this.slots.findIndex(s => s && s.kind === item.kind);
        const destination = orderSlot === -1 ? 'tray' : 'order';
        const slot = orderSlot === -1 ? this.tray.length : orderSlot;
        const before = this.completed.length;
        const delivered: string[] = [];
        const deliveries:ItemDelivery[]=[];
        item.removed = true;
        this.steps++;
        const unlocked: string[] = [];
        item.blocks.forEach(otherId => {
            const other = this.get(otherId)!;
            other.blockers.delete(id);
            if (!other.removed && other.blockers.size === 0) unlocked.push(otherId);
        });
        if (orderSlot !== -1) {
            deliveries.push({itemId:id,orderId:this.slots[orderSlot]!.id,slot:orderSlot,fromTray:false});
            this.slots[orderSlot]!.collected++;
            delivered.push(id);
        } else this.tray.push(id);
        this.settle(delivered,deliveries);
        return { ok: true, destination, slot, delivered, deliveries, completedOrders: this.completed.length - before, unlocked };
    }
    /** Production integration must invoke this only from the rewarded-ad success callback. */
    unlockThird(): boolean {
        if (this.thirdUnlocked || this.status !== 'playing') return false;
        this.thirdUnlocked = true;
        this.settle([]);
        // A separate rewarded action establishes a new undo boundary.
        this.history = [];
        return true;
    }
    undo(): boolean {
        const snapshot = this.history.pop();
        if (!snapshot) return false;
        this.tray = snapshot.tray;
        this.slots = snapshot.slots;
        this.pending = snapshot.pending;
        this.completed = snapshot.completed;
        this.steps = snapshot.steps;
        this.items.forEach(i => { i.removed = snapshot.removed.indexOf(i.id) !== -1; i.blockers.clear(); });
        this.items.forEach(upper => {
            if (!upper.removed) upper.blocks.forEach(lower => this.get(lower)!.blockers.add(upper.id));
        });
        return true;
    }
    hint(): ItemState | undefined {
        return this.available().sort((a, b) => {
            const target = (i: ItemState) => Number(this.slots.some(s => s && s.kind === i.kind));
            return target(b) - target(a) || b.blocks.size - a.blocks.size;
        })[0];
    }
}
