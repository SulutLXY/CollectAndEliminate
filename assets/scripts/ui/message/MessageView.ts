import { Notice, UiView } from '../common/UiView';
export class MessageView extends UiView {
    options:Notice={title:'消息提示',body:'',primary:'知道了'};
    start():void{
        this.modal();const o=this.options;
        this.replace('消息提示_标题','title',o.title,[110,570,407,54],36,'#f0e5cf');
        this.hide('提示正文_发现未登记遗物');
        if(!o.relic)this.hide('旧饭盒_发现插画');
        this.replace('提示正文_发现未登记遗物','body',o.body,[123,o.relic?805:680,505,o.relic?95:190],30,'#233344',false);
        this.replace('前往查看_文字','primary',o.primary||'知道了',[420,935,184,54],33,'#f0e5cf');
        if(o.secondary)this.replace('稍后再说_文字','secondary',o.secondary,[162,935,180,54],31,'#f0e5cf');
        else{this.hide('稍后再说_文字');this.hide('稍后再说_空白蓝按钮');this.hide('Action_secondary');}
        this.action('primary',()=>{this.context.closeDialog();o.onPrimary?.();});
        this.action('secondary',()=>{this.context.closeDialog();o.onSecondary?.();});
    }
}
