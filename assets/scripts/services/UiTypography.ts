import { Font, Label, Node } from 'cc';
import { BundleLoader } from './BundleLoader';
export type UiFontRole='body'|'title';
/** Project fonts are loaded before mounting the first page. */
export class UiTypography {
    private static fonts:Partial<Record<UiFontRole,Font>>={};
    static async load(loader:BundleLoader):Promise<void>{
        const bundle=await loader.load('MainUI');
        await Promise.all(([['body','RelicUISans-Regular'],['title','RelicUISerif-ExtraBold']] as const).map(async([role,name])=>{
            this.fonts[role]=await new Promise<Font>((resolve,reject)=>bundle.load('ui-fonts/'+name,Font,(e,a)=>e?reject(e):resolve(a)));
        }));
    }
    static role(name:string,size:number):UiFontRole{return /title|chapter|heading/i.test(name)||size>=40?'title':'body';}
    static apply(label:Label,role:UiFontRole=this.role(label.node.name,label.fontSize)):void{
        const font=this.fonts[role];if(font){label.font=font;label.useSystemFont=false;}
    }
    static applyTree(root:Node):void{for(const text of root.getComponentsInChildren(Label))if(!text.font)this.apply(text);}
    static snapshot(root:Node|null){return root?root.getComponentsInChildren(Label).filter(l=>l.node.activeInHierarchy).map(l=>({name:l.node.name,text:l.string,font:l.font?.name||null,system:l.useSystemFont,size:l.fontSize})):[];}
}
