export interface SceneSpan { top:number; bottom:number; }
/** Only content outside the full viewport permits panning; ignore float noise. */
export function scenePanExtent(contentSize:number,viewportSize:number):number {
    const overflow=contentSize-viewportSize;
    return overflow>.01?overflow/2:0;
}
/** Keep the largest continuous playable area after excluding HUD rows. */
export function freeSceneSpan(area:SceneSpan,blocked:SceneSpan[]):SceneSpan|null {
    const rows=blocked.filter(b=>b.bottom>area.top&&b.top<area.bottom).slice().sort((a,b)=>a.top-b.top);
    let start=area.top,best:SceneSpan|null=null;
    const offer=(top:number,bottom:number)=>{if(bottom>top&&(!best||bottom-top>best.bottom-best.top))best={top,bottom};};
    for(const row of rows){offer(start,Math.max(area.top,row.top));start=Math.max(start,Math.min(area.bottom,row.bottom));}
    offer(start,area.bottom);return best;
}
