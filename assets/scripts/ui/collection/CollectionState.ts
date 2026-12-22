export type CollectionCategory='all'|'daily'|'odd';
export interface RelicEntry { id:string;title:string;category:string;story:string; }
export function visibleRelics<T extends RelicEntry>(relics:readonly T[],category:CollectionCategory):T[]{return relics.filter(r=>category==='all'||r.category===category);}
export function collectionProgress(relics:readonly RelicEntry[],owned:readonly string[]){const ids=new Set(relics.map(r=>r.id)),known=new Set(owned.filter(id=>ids.has(id))),count=known.size,total=ids.size,ratio=total?count/total:0;return {count,total,ratio,percent:Math.floor(ratio*100)};}
