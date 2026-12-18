import { ItemKind } from './ItemArt';
import { Polygon } from './Geometry';
export interface ItemDefinition { id: string; kind: string; x: number; y: number; scale: number; angle: number; order: number; /** Optional authored masks in board coordinates, extracted from PNG alpha. */ hitPolygons?: Polygon[] }
/** Only placement and draw order are authored. No blocker IDs are hard-coded. */
export function demoLevel(): ItemDefinition[] {
    const items: ItemDefinition[] = [];
    const add = (id: string, kind: ItemKind, x: number, y: number, order: number, angle = 0, scale = 1) =>
        items.push({ id, kind, x, y, order, angle, scale });
    for (let i = 0; i < 3; i++) {
        const x = 150 + i * 220;
        add(`pot-${i}`, 'pot', x, 421 + (i % 2) * 8, 10 + i, -8 + i * 8, .94);
        add(`cup-${i}`, 'cup', x - 25, 456 + (i % 2) * 8, 20 + i, -10 + i * 7, 1.02);
        add(`bag-${i}`, 'bag', x - 4, 651, 30 + i, -8 + i * 8, 1.06);
        add(`hat-${i}`, 'hat', x + 12, 602 + (i % 2) * 7, 40 + i, -13 + i * 10, .96);
        add(`book-${i}`, 'book', x - 5, 828, 50 + i, -12 + i * 10, 1.03);
        add(`shoe-${i}`, 'shoe', x + 20, 844, 60 + i, 12 - i * 9, .86);
    }
    // The left teapot has TWO cups in front; the middle teapot remains unobstructed.
    // These are placements only: the geometry code discovers both relationships.
    items.find(i => i.id === 'cup-0')!.x = 105;
    items.find(i => i.id === 'cup-1')!.x = 205;
    items.find(i => i.id === 'cup-1')!.y = 456;
    return items.sort((a, b) => a.order - b.order);
}
