import { AudioSource, director } from 'cc';
/** Apply saved channel settings to mounted audio sources; music nodes use Music/BGM names. */
export class GameAudio {
    private static volumes=new WeakMap<AudioSource,number>();
    static apply(settings:{music:boolean;sound:boolean}):void {
        for(const source of director.getScene()?.getComponentsInChildren(AudioSource)||[]){
            if(!this.volumes.has(source))this.volumes.set(source,source.volume);
            const enabled=/music|bgm/i.test(source.node.name)?settings.music:settings.sound;
            source.volume=enabled?this.volumes.get(source)!:0;
        }
    }
}
