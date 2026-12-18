import { ellipse, Polygon } from './Geometry';

export type ItemKind = 'cup' | 'pot' | 'hat' | 'bag' | 'book' | 'shoe' | 'mirror' | 'jade' | 'tripod' | 'scroll' | 'coin';
export interface Shape { points: Polygon; fill?: string; stroke?: string; width?: number; solid?: boolean; closed?: boolean }
export const NAMES: Record<string, string> = { cup: '茶杯', pot: '茶壶', hat: '草帽', bag: '布袋', book: '古籍', shoe: '草鞋', mirror: '铜镜', jade: '玉佩', tripod: '铜鼎', scroll: '竹简', coin: '铜钱' };
const ink = '#302c38';
const poly = (coords: number[], fill: string, solid = false, stroke = ink, width = 3): Shape => ({
    points: Array.from({ length: coords.length / 2 }, (_, i) => ({ x: coords[i * 2], y: coords[i * 2 + 1] })),
    fill, solid, stroke, width,
});
const oval = (x: number, y: number, rx: number, ry: number, fill: string, solid = false, stroke = ink, width = 3): Shape => ({
    points: ellipse(x, y, rx, ry), fill, solid, stroke, width,
});
const line = (coords: number[], stroke: string, width = 2): Shape => ({ ...poly(coords, '', false, stroke, width), closed: false });

/** The solid painted polygons ARE the hit/occlusion mask. Decorations never enlarge it. */
export function artwork(kind: string): Shape[] {
    switch (kind) {
    case 'cup': return [
        oval(0, 24, 23, 6, '#769b96', true),
        poly([-39,-21, -29,20, -17,29, 17,29, 29,20, 39,-21], '#c9e5d4', true),
        poly([-31,-12, -23,16, -14,21, -19,-12], '#eaf1d7', false, '#eaf1d7', 1),
        oval(0,-21,39,12,'#edf3da',true), oval(0,-21,31,7,'#776442'),
        line([-25,8,-9,16,9,16,25,8], '#4d8b7b', 3),
        oval(0,5,5,8,'#538b78',false,'#538b78',1),
        line([-9,3,9,9], '#538b78', 2),
    ];
    case 'pot': return [
        // A handle made of separate strips leaves its centre transparent to picking.
        poly([42,-32,69,-32,83,-16,82,15,66,34,47,32,48,20,62,19,69,9,69,-11,61,-20,45,-20], '#b66c49', true),
        poly([-43,-15,-64,-22,-83,-43,-85,-22,-72,8,-45,23], '#c88350', true),
        oval(0,6,55,43,'#ba704e',true),
        oval(-13,0,31,29,'#cf8a59',false,'#cf8a59',1),
        oval(0,-28,40,12,'#d69a62',true),
        oval(0,-38,10,9,'#b66c49',true),
        line([-29,-23,-14,-18,13,-18,29,-23], '#f1c58b', 2),
        line([-30,31,-12,39,14,38,30,31], '#8e503e', 3),
    ];
    case 'hat': {
        const shapes = [oval(0,20,83,29,'#bf883e',true),
            poly([-77,14,-51,-12,-23,-48,0,-59,23,-48,51,-12,77,14,47,27,0,32,-47,27], '#e1b95c',true),
            line([-69,12,-35,20,0,23,35,20,69,12], '#8e693b',3)];
        for (const x of [-48,-24,0,24,48]) shapes.push(line([x * .25,-47, x * .65,-12, x,23], '#ac813e', 2));
        shapes.push(line([-47,-13,-22,-7,0,-5,22,-7,47,-13], '#f6d581',3));
        shapes.push(line([-28,-40,-14,-35,0,-33,14,-35,28,-40], '#ac813e',2));
        return shapes;
    }
    case 'bag': return [
        poly([-19,-39,-34,-60,-8,-55,4,-64,29,-55,19,-37], '#d98b7b',true),
        poly([-20,-35,-43,-8,-51,21,-42,43,-19,51,21,51,45,40,50,16,37,-10,19,-35], '#b95960',true),
        poly([-13,-28,-29,3,-29,29,-16,41,0,44,-11,20], '#d77777',false,'#d77777',1),
        line([23,-17,33,10,29,35], '#8c4658',3),
        line([-25,-35,0,-31,24,-35], '#efd18c',5),
        oval(0,-32,6,6,'#f0cc80'),
        line([-3,-31,-22,-24,-25,-32,-14,-38,0,-32,17,-40,27,-34,23,-26,4,-30], '#f0cc80',3),
        line([0,-27,-9,-7,2,1,10,-10,4,-28], '#efd18c',3),
    ];
    case 'book': return [
        poly([-60,-42,48,-42,62,-31,62,42,-49,42,-60,31], '#e7d3a5',true),
        line([-49,30,53,30], '#b39d7c',2), line([-49,35,53,35], '#b39d7c',2),
        poly([-60,-42,48,-42,48,26,-60,26], '#497484',true),
        poly([-60,-42,-45,-42,-45,26,-60,26], '#355366',false),
        poly([8,-32,36,-32,36,12,8,12], '#f0dfb8'),
        line([-53,-26,-43,-26], '#e8c69b',3), line([-53,12,-43,12], '#e8c69b',3),
        line([17,-22,28,-22,22,-17,15,-12,29,-12], '#514737',2),
        line([16,-3,29,-3,23,5], '#514737',2),
    ];
    case 'shoe': {
        const shapes: Shape[] = [];
        for (const dx of [-27,27]) {
            shapes.push(oval(dx,0,25,56,'#d8ad5f',true));
            shapes.push(oval(dx,-8,18,39,'#b98545',false,'#96673a',2));
            shapes.push(line([dx-19,8,dx-8,-22,dx,-29,dx+8,-22,dx+19,8], '#f1d38a',6));
            for (let y = 12; y <= 43; y += 8) shapes.push(line([dx-18,y,dx+18,y], '#92683e',2));
            shapes.push(line([dx,-18,dx,42], '#e5c17c',3));
        }
        return shapes;
    }
    }
}
export function masks(kind: string): Polygon[] { return (artwork(kind) || []).filter(s => s.solid).map(s => s.points); }
