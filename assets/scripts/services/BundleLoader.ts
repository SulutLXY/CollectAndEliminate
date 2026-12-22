import { assetManager, AssetManager, Prefab, instantiate, Node } from 'cc';
export class BundleLoader {
    private pending = new Map<string, Promise<AssetManager.Bundle>>();
    private prefabs = new Map<string, Promise<Prefab>>();
    private ready = new Set<string>();
    load(name: string): Promise<AssetManager.Bundle> {
        const loaded = assetManager.getBundle(name);
        if (loaded) return Promise.resolve(loaded);
        if (!this.pending.has(name)) {
            const request = new Promise<AssetManager.Bundle>((resolve, reject) => assetManager.loadBundle(name, (error, bundle) => error ? reject(error) : resolve(bundle)));
            this.pending.set(name, request);
            request.catch(() => this.pending.delete(name));
        }
        return this.pending.get(name)!;
    }
    async prepare(bundleName: string, path: string): Promise<Prefab> {
        const key = bundleName + '/' + path;
        if (!this.prefabs.has(key)) {
            const request = this.load(bundleName).then(bundle => new Promise<Prefab>((resolve, reject) => bundle.load(path, Prefab, (error, prefab) => error ? reject(error) : resolve(prefab)))).then(prefab=>{this.ready.add(key);return prefab;});
            this.prefabs.set(key, request);
            request.catch(() => this.prefabs.delete(key));
        }
        return this.prefabs.get(key)!;
    }
    async create(bundleName:string,path:string):Promise<Node>{return instantiate(await this.prepare(bundleName,path));}
    snapshot(){return {readyPrefabs:Array.from(this.ready)};}
}
