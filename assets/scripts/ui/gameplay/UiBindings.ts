import { Node, Label, UITransform, Vec3 } from 'cc';
import { find } from '../common/UiView';
export function uiNode(root:Node,name:string):Node {const n=find(root,name);if(!n)throw new Error('缺少UI接口节点：'+name);return n;}
export function uiText(root:Node,name:string,value:string):Label {const l=uiNode(root,name).getComponent(Label);if(!l)throw new Error('UI文字组件缺失：'+name);l.string=value;return l;}
export function uiPosition(root:Node,target:Node):Vec3{return root.getComponent(UITransform)!.convertToNodeSpaceAR(target.getWorldPosition());}
