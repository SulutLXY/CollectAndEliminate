export interface SettlementData {
    won:boolean; levelId:number; title:string; elapsedMs:number; stars:number;
    coins:number; nextLevel:number|null; relicName?:string|null;
}
export function elapsedText(milliseconds:number):string {
    const seconds=Math.floor(Math.max(0,milliseconds)/1000);
    return `${String(Math.floor(seconds/60)).padStart(2,'0')}:${String(seconds%60).padStart(2,'0')}`;
}
export function rewardExplanation(data:SettlementData):string {
    if(!data.won)return '先交付工单需要的物品，再收集其他旧物。';
    const note=data.coins>0?'首次完成委托奖励':'首通奖励已领取，本次不重复发放';
    return data.relicName?`${note}\n登记遗物：${data.relicName}`:note;
}
