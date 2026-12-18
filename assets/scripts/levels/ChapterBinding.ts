import { _decorator, Component } from 'cc';
const { ccclass, property } = _decorator;
/** Stable scene identity. No orders, rewards, UI state or click handlers live here. */
@ccclass('ChapterBinding')
export class ChapterBinding extends Component {
    @property id = '';
    @property assetKey = '';
    @property role = 'item';
}
