/** Engine-independent 2D geometry. Coordinates use the artwork's top-left convention. */
export interface Point { x: number; y: number }
export type Polygon = Point[];
const EPS = 0.00001;

function cross(a: Point, b: Point, c: Point): number {
    return (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x);
}
function onSegment(p: Point, a: Point, b: Point): boolean {
    return Math.abs(cross(a, b, p)) < EPS && p.x >= Math.min(a.x, b.x) - EPS
        && p.x <= Math.max(a.x, b.x) + EPS && p.y >= Math.min(a.y, b.y) - EPS
        && p.y <= Math.max(a.y, b.y) + EPS;
}
export function contains(poly: Polygon, p: Point): boolean {
    let inside = false;
    for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
        const a = poly[i], b = poly[j];
        if (onSegment(p, a, b)) return true;
        if ((a.y > p.y) !== (b.y > p.y)
            && p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x) inside = !inside;
    }
    return inside;
}
function segmentsMeet(a: Point, b: Point, c: Point, d: Point): boolean {
    const abC = cross(a, b, c), abD = cross(a, b, d);
    const cdA = cross(c, d, a), cdB = cross(c, d, b);
    return (abC * abD < 0 && cdA * cdB < 0)
        || onSegment(c, a, b) || onSegment(d, a, b)
        || onSegment(a, c, d) || onSegment(b, c, d);
}
export function intersects(a: Polygon, b: Polygon): boolean {
    const bounds = (p: Polygon) => ({
        l: Math.min(...p.map(v => v.x)), r: Math.max(...p.map(v => v.x)),
        t: Math.min(...p.map(v => v.y)), b: Math.max(...p.map(v => v.y)),
    });
    const aa = bounds(a), bb = bounds(b);
    if (aa.r < bb.l || bb.r < aa.l || aa.b < bb.t || bb.b < aa.t) return false;
    for (let i = 0; i < a.length; i++) {
        for (let j = 0; j < b.length; j++) {
            if (segmentsMeet(a[i], a[(i + 1) % a.length], b[j], b[(j + 1) % b.length])) return true;
        }
    }
    return contains(a, b[0]) || contains(b, a[0]);
}
export function transform(poly: Polygon, x: number, y: number, scale: number, angle: number): Polygon {
    const r = angle * Math.PI / 180, c = Math.cos(r), s = Math.sin(r);
    return poly.map(p => ({ x: x + scale * (p.x * c - p.y * s), y: y + scale * (p.x * s + p.y * c) }));
}
export function ellipse(x: number, y: number, rx: number, ry: number): Polygon {
    return Array.from({ length: 32 }, (_, i) => {
        const r = i / 32 * Math.PI * 2;
        return { x: x + Math.cos(r) * rx, y: y + Math.sin(r) * ry };
    });
}
