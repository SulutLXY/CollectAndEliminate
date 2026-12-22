import { LEVEL_CATALOG } from './GeneratedLevelCatalog';
export type PageId = 'home' | 'collection' | 'levels';
export type DialogId = 'message' | 'signin' | 'subscribe' | 'success' | 'failure' | 'settings';
export const UI_WIDTH = 750;
export const UI_HEIGHT = 1668;
export const ROUTES = {
    success: { bundle: 'MainUI', prefab: 'ui-settlement/prefabs/SuccessSettlement' },
    failure: { bundle: 'MainUI', prefab: 'ui-settlement/prefabs/FailureSettlement' },
    settings: { bundle: 'MainUI', prefab: 'ui-settings/prefabs/SettingsDialog' },
    home: { bundle: 'MainUI', prefab: 'ui-home/prefabs/home/HomePage' },
    collection: { bundle: 'MainUI', prefab: 'ui-collection/prefabs/collection/CollectionPage' },
    levels: { bundle: 'MainUI', prefab: 'ui-levels/prefabs/levels/LevelsPage' },
    message: { bundle: 'MainUI', prefab: 'ui-message/prefabs/message/MessageDialog' },
    signin: { bundle: 'MainUI', prefab: 'ui-signin/prefabs/signin/SignInDialog' },
    subscribe: { bundle: 'MainUI', prefab: 'ui-subscribe/prefabs/subscribe/SubscribeDialog' },
} as const;
export const LEVELS = LEVEL_CATALOG;
export const RELICS = [
    { id: 'lunchbox', title: '旧饭盒', category: 'daily', story: '盒盖上的小花已经褪了色，锁扣却被人修过好几回。第一份搬迁工单的主人说，空盒子也得带走，往后还要好好吃饭。' },
    { id: 'scarf', title: '红围巾', category: 'daily', story: '围巾两头长短不一，补丁也不整齐。可每逢风起，总有人先把它往同行的人脖子上围。' },
    { id: 'feeder', title: '自动喂食器', cardTitle:'发条玩具', category: 'odd', story: '阿哲最后惦记的不是上线，是年糕的下一顿饭。年糕已由玩家收养，生死簿里却查无此猫。' },
    { id: 'umbrella', title: '旧雨伞', category: 'daily', story: '伞面漏着一处雨，伞柄却磨得发亮。撑伞的人一路偏着手，淋湿的总是自己那半边。' },
    { id: 'cup', title: '搪瓷杯', category: 'daily', story: '杯口磕掉一块瓷，里面的茶垢刷不干净。夜班的人一闻到那股茶香，就知道还有同事没下班。' },
    { id: 'ticket', title: '旧车票', category: 'daily', story: '一张已经过期的单程票，起点是北城，终点是南镇。背面写着：到了以后，记得报个平安。' },
    { id: 'tiger', title: '布老虎', category: 'odd', story: '布老虎的眼睛一大一小，每晚都很认真地守着床头。搬家时，它要求把自己放在箱子最上面。' },
    { id: 'camera', title: '旧相机', category: 'daily', story: '快门早就坏了，主人还是舍不得丢。他说，有些人的笑脸，摸着相机就能想起来。' },
    { id: 'temple-key', title: '城隍庙钥匙', cardTitle:'留声机', category: 'odd', story: '八十八年，每天开门迎人，锁门送神。老庙祝把钥匙交给玩家：替我，锁最后一次门。' },
    { id: 'comb', title: '木梳', category: 'daily', story: '梳齿缺了两根，被人用红线仔细缠好。有人约好了，最后一次梳头要慢一点。' },
    { id: 'shoes', title: '旧布鞋', category: 'daily', story: '鞋底厚厚纳了几层，走过很远的路。它们停在门口，鞋尖仍朝着回家的方向。' },
    { id: 'bell', title: '铜铃', category: 'odd', story: '铜铃声音不大，整间铺子却都会应一声。搬家单上写着：请勿包得太紧，它还要叫人吃饭。' },
] as const;
export const SIGN_IN_COINS = [100, 150, 200, 250, 300, 350, 0];
export const SUBSCRIPTION_REWARD = { coins: 300, hints: 1 };
// Fill only with approved template IDs from the actual Douyin game console.
export const SUBSCRIPTION_TEMPLATE_IDS: string[] = [];
