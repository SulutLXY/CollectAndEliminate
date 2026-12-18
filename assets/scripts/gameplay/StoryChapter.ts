import { ItemDefinition } from '../core/Level';
import { OrderDefinition } from '../core/CollectionModel';
import { DialogueLine } from './DialogueSession';
export interface StoryItem extends ItemDefinition { box: number[]; name?: string; }
export interface StoryHotspot { id: string; title: string; box: number[]; lines: DialogueLine[]; }
export interface StoryChapter {
    id: number; title: string; room: string; atmosphere: string; furniture: string[]; client: string; remark: string;
    chain: string | null; phaseComplete: boolean; kindNames: Record<string,string>;
    items: StoryItem[]; orders: OrderDefinition[]; essentialId: string | null; essentialName: string | null;
    intro: DialogueLine[]; awakening: DialogueLine[]; ending: DialogueLine[]; specials: StoryHotspot[];
    relicId: string | null; provisionalInventory: boolean;
    revealLabel?:{id:string;text:string};
}
export interface StoryCampaign { version: number; campaign: string; failureLines: DialogueLine[]; chapters: StoryChapter[]; }

/** Events are once per attempt; undoing a pickup never repeats its revelation. */
export class ChapterEvents {
    private fired = new Set<string>();
    take(id: string, lines: DialogueLine[]): DialogueLine[] {
        if (this.fired.has(id)) return [];
        this.fired.add(id); return lines;
    }
    has(id: string): boolean { return this.fired.has(id); }
}
