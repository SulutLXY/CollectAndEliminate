import { LEVELS, SIGN_IN_COINS, SUBSCRIPTION_REWARD } from '../config/GameConfig';
export interface StoragePort { getItem(key: string): string | null; setItem(key: string, value: string): void }
export interface LevelRecord { stars: number; bestTimeMs: number }
export interface SaveData {
    campaign?: string;
    legacyProgress?: { records: Record<string,LevelRecord>; unlockedLevel:number; receipts:string[] };
    version: 1; coins: number; hints: number; giftBoxes: number; experience: number;
    unlockedLevel: number; records: Record<string, LevelRecord>; relics: string[];
    daily: { claimed: number; lastDate: string }; subscribed: boolean;
    settings: { music: boolean; sound: boolean }; receipts: string[];
}
const KEY = 'relic-moving.save.v1';
export function shanghaiDate(now = Date.now()): string { return new Date(now + 8 * 3600000).toISOString().slice(0, 10); }
export function initialSave(): SaveData {
    return { version: 1, campaign:'script-seven-v1', coins: 0, hints: 0, giftBoxes: 0, experience: 0, unlockedLevel: 1, records: {}, relics: [],
        daily: { claimed: 0, lastDate: '' }, subscribed: false, settings: { music: true, sound: true }, receipts: [] };
}
function validSave(value: unknown): value is SaveData {
    const s = value as SaveData;
    return !!s && s.version === 1 && Number.isSafeInteger(s.coins) && s.coins >= 0 && Number.isSafeInteger(s.hints) && s.hints >= 0
        && Number.isSafeInteger(s.giftBoxes) && s.giftBoxes >= 0 && Number.isFinite(s.experience) && s.experience >= 0 && Number.isInteger(s.unlockedLevel) && s.unlockedLevel >= 1 && s.unlockedLevel <= LEVELS.length
        && !!s.records && typeof s.records === 'object' && !Array.isArray(s.records)
        && Object.values(s.records).every(r => !!r && Number.isFinite(r.bestTimeMs) && r.bestTimeMs >= 0 && Number.isInteger(r.stars) && r.stars >= 1 && r.stars <= 3)
        && Array.isArray(s.relics) && s.relics.every(x => typeof x === 'string')
        && !!s.daily && Number.isInteger(s.daily.claimed) && s.daily.claimed >= 0 && s.daily.claimed <= 7 && typeof s.daily.lastDate === 'string'
        && typeof s.subscribed === 'boolean' && !!s.settings && typeof s.settings.music === 'boolean' && typeof s.settings.sound === 'boolean'
        && Array.isArray(s.receipts) && s.receipts.every(x => typeof x === 'string');
}
/** Local prototype ledger. Production rewards/date verification require the server. */
export class GameStore {
    private data: SaveData;
    loadWarning = '';
    constructor(private storage: StoragePort) {
        this.data = initialSave();
        try {
            const raw = storage.getItem(KEY);
            if (raw) {
                const value = JSON.parse(raw);
                if (value && value.version === 1 && value.giftBoxes === undefined) value.giftBoxes = 0;
                if (!validSave(value)) throw new Error('invalid save');
                if(value.campaign!=='script-seven-v1'){
                    value.legacyProgress={records:value.records,unlockedLevel:value.unlockedLevel,receipts:value.receipts.filter(r=>r.startsWith('level:'))};
                    value.records={};value.unlockedLevel=1;value.receipts=value.receipts.filter(r=>!r.startsWith('level:'));value.campaign='script-seven-v1';
                    this.loadWarning='新剧情已开放，从入职培训开始。原金币、收藏与旧试玩记录已保留。';
                }
                const lastPlayable = LEVELS.filter(l=>l.playable).slice(-1)[0]?.id || 1;
                value.unlockedLevel = Math.min(value.unlockedLevel,lastPlayable);
                if(!LEVELS.some(l=>l.playable&&l.id===value.unlockedLevel)){
                    value.unlockedLevel=LEVELS.filter(l=>l.playable&&l.id<=value.unlockedLevel).slice(-1)[0]?.id||1;
                    this.loadWarning='原委托已下线，已返回最近的可用委托。金币和完成记录已保留。';
                }
                this.data = value;
            }
        } catch { this.loadWarning = '未能读取旧记录，本次使用新进度。'; }
    }
    get state(): Readonly<SaveData> { return JSON.parse(JSON.stringify(this.data)); }
    private commit(update: (draft: SaveData) => void): void {
        const draft = JSON.parse(JSON.stringify(this.data)) as SaveData;
        update(draft);
        if (!validSave(draft)) throw new Error('存档数据不合法');
        this.storage.setItem(KEY, JSON.stringify(draft)); // Publish state only after durable write succeeds.
        this.data = draft;
    }
    get currentLevel(): number { return this.data.unlockedLevel; }
    get level(): number { return Math.floor(this.data.experience / 100) + 1; }
    owns(id: string): boolean { return this.data.relics.includes(id); }
    canEnter(id: number): boolean { return !!LEVELS.find(l => l.id === id && l.playable) && id <= this.data.unlockedLevel; }
    canClaimDaily(now = Date.now()): boolean {
        return this.data.daily.claimed < 7 && this.data.daily.lastDate < shanghaiDate(now);
    }
    claimDaily(now = Date.now()): { ok: boolean; coins: number; day: number } {
        if (!this.canClaimDaily(now)) return { ok: false, coins: 0, day: this.data.daily.claimed };
        const date = shanghaiDate(now), day = this.data.daily.claimed + 1, coins = SIGN_IN_COINS[day - 1];
        this.commit(d => { d.coins += coins; if(day === 7) d.giftBoxes++; d.daily = { claimed: day, lastDate: date }; d.receipts.push('daily:' + date); });
        return { ok: true, coins, day };
    }
    grantSubscription(accepted: boolean): boolean {
        if (!accepted || this.data.subscribed) return false;
        this.commit(d => { d.subscribed = true; d.coins += SUBSCRIPTION_REWARD.coins; d.hints += SUBSCRIPTION_REWARD.hints; d.receipts.push('subscription:first'); });
        return true;
    }
    completeLevel(id: number, elapsed: number, steps: number): { coins: number; newRelic: string | null; stars: number } {
        if (!this.canEnter(id) || !Number.isFinite(elapsed) || elapsed < 0 || !Number.isInteger(steps) || steps < 0) throw new Error('无效的关卡结算');
        const cfg = LEVELS[id - 1], first = !this.data.receipts.includes('level:' + id);
        const stars = elapsed <= 120000 ? 3 : elapsed <= 240000 ? 2 : 1;
        const newRelic = first && cfg.relicId && !this.owns(cfg.relicId) ? cfg.relicId : null;
        this.commit(d => {
            const old = d.records[id];
            d.records[id] = { stars: Math.max(old?.stars || 0, stars), bestTimeMs: old ? Math.min(old.bestTimeMs, elapsed) : elapsed };
            if (first) { d.coins += 100; d.experience += 50; d.receipts.push('level:' + id); }
            d.unlockedLevel = Math.max(d.unlockedLevel, LEVELS.find(l=>l.id>id&&l.playable)?.id||id);
            if (newRelic) d.relics.push(newRelic);
        });
        return { coins: first ? 100 : 0, newRelic, stars };
    }
    toggleSetting(key: 'music' | 'sound'): void { this.commit(d => { d.settings[key] = !d.settings[key]; }); }
}
