import { SUBSCRIPTION_TEMPLATE_IDS } from '../config/GameConfig';
interface DouyinApi {
    shareAppMessage?: (options: Record<string, unknown>) => void;
    requestSubscribeMessage?: (options: Record<string, unknown>) => void;
}
export class PlatformBridge {
    private get api(): DouyinApi | undefined { return (globalThis as unknown as { tt?: DouyinApi }).tt; }
    share(): boolean {
        if (!this.api?.shareAppMessage) return false;
        this.api.shareAppMessage({ title: '拾遗司招人啦，来帮怪客搬个家！' });
        return true;
    }
    subscribe(): Promise<'accepted' | 'declined' | 'unavailable'> {
        const api = this.api;
        if (!api?.requestSubscribeMessage || !SUBSCRIPTION_TEMPLATE_IDS.length) return Promise.resolve('unavailable');
        return new Promise(resolve => {
            let done = false;
            const finish = (value: 'accepted' | 'declined') => { if (!done) { done = true; resolve(value); } };
            try {
                api.requestSubscribeMessage!({ tmplIds: [...SUBSCRIPTION_TEMPLATE_IDS],
                    success: (result: Record<string, unknown>) => finish(SUBSCRIPTION_TEMPLATE_IDS.some(id => result[id] === 'accept') ? 'accepted' : 'declined'),
                    fail: () => finish('declined'),
                });
            } catch { finish('declined'); }
        });
    }
}
