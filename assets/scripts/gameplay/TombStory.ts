import { DialogueLine } from './DialogueSession';
export const TOMB_STORY: Record<'intro' | 'firstOrder' | 'ending', DialogueLine[]> = {
    intro: [
        { speaker: '牛头搬运员', text: '别碰棺材！那是客户的床，\n搬坏了要扣咱俩工资。', portrait: 'bull' },
        { speaker: '牛头搬运员', text: '看上面的工单，先找铜镜和玉佩。\n点一下没被压住的物件，我来搬。', portrait: 'bull' },
        { speaker: '马面搬运员', text: '暂时用不上的会放进中间七个格子。\n别塞满——咱们的车比客户的嘴还小。', portrait: 'horse' },
    ],
    firstOrder: [
        { speaker: '幽灵客服', text: '第一单已签收。系统提示：\n客户的四块玉佩，不支持合成一块。', portrait: 'service' },
        { speaker: '牛头搬运员', text: '继续按新工单找，暂存物会自动交付。\n干咱这行，最怕客户说“还有一点点”。', portrait: 'bull' },
    ],
    ending: [
        { speaker: '幽灵客服', text: '古墓搬迁清点完毕！客户补充备注：\n床不用搬，明天他还回来午睡。', portrait: 'service' },
        { speaker: '牛头搬运员', text: '收工。门口还有个旧饭盒，登记一下。\n甭管活人死人，总得好好吃饭。', portrait: 'bull' },
    ],
};
