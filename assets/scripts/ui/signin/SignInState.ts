import { SIGN_IN_COINS } from '../../config/GameConfig';
export interface SignInDayState { day:number;reward:string;kind:'coins'|'giftBox';amount:number;status:'available'|'claimed'|'locked'; }
export function signInState(claimed:number,canClaim:boolean){
    const complete=claimed>=7,available=!complete&&canClaim;
    const days:SignInDayState[]=SIGN_IN_COINS.map((coins,i)=>({day:i+1,kind:i===6?'giftBox':'coins',amount:i===6?1:coins,reward:i===6?'搬家礼箱×1':`金币×${coins}`,status:i<claimed?'claimed':available&&i===claimed?'available':'locked'}));
    return {days,claimed,available,caption:complete?'本期已领完':available?'领取奖励':'今日已领取',progress:`已签到${claimed}天`};
}
