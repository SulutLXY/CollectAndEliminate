import { Node, Graphics, Color } from 'cc';
import { node, label } from '../common/UiView';
/** UI-only thumbnail for provisional items without an authored icon. */
export function itemCard(parent:Node,id:string,title:string,box:number[]):Node{
    const n=node(id,parent,box[0],box[1],box[2],box[3]),g=n.addComponent(Graphics);
    g.fillColor=new Color(210,196,169,255);g.roundRect(-box[2]/2,-box[3]/2,box[2],box[3],7);g.fill();
    const text=label(n,'Caption',title,[0,0,box[2]-10,box[3]-10],25,'#283544');text.node.setPosition(0,0);return n;
}
