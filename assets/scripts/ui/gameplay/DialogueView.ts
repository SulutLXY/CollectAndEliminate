import { Node, Sprite, SpriteFrame, UITransform } from 'cc';
import { DialogueLine } from '../../gameplay/DialogueSession';
import { uiNode, uiText } from './UiBindings';
/** Presentation only. The session decides when and what to say. */
export class DialogueView {
    private portrait:Sprite;
    constructor(readonly root:Node){this.portrait=uiNode(root,'Portrait').getComponent(Sprite)!;}
    get defaultPortrait():SpriteFrame{return this.portrait.spriteFrame!;}
    render(line:DialogueLine|null,position:number,total:number,frames:Map<string,SpriteFrame>):void{
        this.root.active=!!line;if(!line)return;
        const frame=frames.get(line.portrait||'bull');this.portrait.node.active=!!frame;
        if(frame){
            this.portrait.spriteFrame=frame;const slot=uiNode(this.root,'PortraitSlot').getComponent(UITransform)!,rect=frame.originalSize;
            const s=Math.min(slot.width/rect.width,slot.height/rect.height),w=rect.width*s,h=rect.height*s;
            this.portrait.node.getComponent(UITransform)!.setContentSize(w,h);this.portrait.node.setPosition(-slot.width/2+w/2,-slot.height/2+h/2);
        }
        uiText(this.root,'Speaker',line.speaker);uiText(this.root,'DialogueBody',line.text);uiText(this.root,'Direction',line.direction?'（'+line.direction+'）':'');uiText(this.root,'Continue',`点击继续 ${position}/${total}`);
    }
}
