import { UiView } from '../common/UiView';
import { SettingsPageView } from './SettingsPageView';
import { GameAudio } from '../../services/GameAudio';
export class SettingsView extends UiView {
    inGame=true;
    start():void {
        this.modal();this.refresh();
        for(const key of ['music','sound'] as const)this.action(key,()=>{
            this.context.store.toggleSetting(key);GameAudio.apply(this.context.store.state.settings);this.refresh();
        });
        this.action('home',()=>this.context.page('home'));
        this.action('continue',()=>this.context.closeDialog());
    }
    refresh():void{this.root.getComponent(SettingsPageView)!.render(this.context.store.state.settings,this.inGame);}
    snapshot(){return this.root.getComponent(SettingsPageView)!.snapshot();}
}
