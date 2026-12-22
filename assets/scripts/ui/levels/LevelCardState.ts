export interface LevelEntry { id:number;title:string;playable:boolean;previewId?:string|null; }
export interface CardRecord { stars:number;bestTimeMs:number; }
export interface LevelCardState { id:number;title:string;status:string;time:string;locked:boolean;current:boolean; }
export function levelCardState(level:LevelEntry,unlockedLevel:number,record?:CardRecord):LevelCardState {
    const locked=!level.previewId&&(!level.playable||level.id>unlockedLevel);
    const seconds=record?Math.floor(record.bestTimeMs/1000):0;
    return {id:level.id,title:locked?'未解锁':level.title,locked,current:!locked&&level.playable&&level.id===unlockedLevel,
        status:locked?'':level.previewId?'查看场景':record?'★'.repeat(record.stars)+'☆'.repeat(3-record.stars):'待接单',
        time:locked?'':record?`${Math.floor(seconds/60).toString().padStart(2,'0')}:${(seconds%60).toString().padStart(2,'0')}`:'--:--'};
}
export function levelPageCount(count:number,size:number):number {if(!Number.isInteger(size)||size<1)throw new Error('关卡页容量无效');return Math.max(1,Math.ceil(count/size));}
