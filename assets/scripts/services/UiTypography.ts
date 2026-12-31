import { Font, Label, Node } from 'cc';
import { BundleLoader } from './BundleLoader';
export type UiFontRole='body'|'title';
/** Body uses the system font; the one project serif face supplies styled titles. */
export class UiTypography {
    private static titleFont:Font|null=null;
    static async load(loader:BundleLoader):Promise<void>{
        const bundle=await loader.load('MainUI');
        this.titleFont=await new Promise<Font>((resolve,reject)=>bundle.load('ui-fonts/noto-serif-sc',Font,(e,a)=>e?reject(e):resolve(a)));
    }
    static role(name:string,size:number):UiFontRole{return /title|chapter|heading/i.test(name)||size>=40?'title':'body';}
    static apply(label:Label,role:UiFontRole=this.role(label.node.name,label.fontSize)):void{
        if(role==='title'&&this.titleFont){label.font=this.titleFont;label.useSystemFont=false;label.isBold=true;}
        else{label.font=null;label.useSystemFont=true;label.fontFamily='sans-serif';}
    }
    static applyTree(root:Node):void{for(const text of root.getComponentsInChildren(Label))if(!text.font){text.useSystemFont=true;if(!text.fontFamily)text.fontFamily='sans-serif';}}
    static snapshot(root:Node|null){return root?root.getComponentsInChildren(Label).filter(l=>l.node.activeInHierarchy).map(l=>({name:l.node.name,text:l.string,font:l.font?.name||null,system:l.useSystemFont,bold:l.isBold,size:l.fontSize})):[];}
}
