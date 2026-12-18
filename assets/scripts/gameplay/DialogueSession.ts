export interface DialogueLine { speaker: string; text: string; portrait?: string; direction?: string; }

/** Preserve script wording, splitting long speeches into pages of up to three lines. */
export function paginateDialogue(lines: DialogueLine[], columns = 20): DialogueLine[] {
    const result: DialogueLine[] = [];
    for (const line of lines) {
        let row = '', width = 0, rows: string[] = [];
        const flush = () => { if (row) rows.push(row); row = ''; width = 0; };
        for (const char of Array.from(line.text)) {
            if (char === '\n') { flush(); continue; }
            const units = char.charCodeAt(0) < 128 ? .55 : 1;
            if (width + units > columns) {
                // Keep closing punctuation with its sentence instead of creating
                // a third row or an extra page containing only one full stop.
                if ('，。！？；：、）》」』”’…,.!?;:)]'.includes(char)) { row += char; flush(); continue; }
                flush();
            }
            row += char; width += units;
        }
        flush();
        for (let i = 0; i < rows.length; i += 3) result.push({ ...line, text: rows.slice(i,i+3).join('\n'), direction: i === 0 ? line.direction : undefined });
    }
    return result;
}

/** A queue and a playable-time clock. Wall time spent reading never affects stars. */
export class DialogueSession {
    private lines: DialogueLine[] = [];
    private index = 0;
    private elapsed = 0;
    private last: number;
    private suspended = false;
    constructor(private now: () => number = Date.now) { this.last = now(); }
    get current(): DialogueLine | null { return this.lines[this.index] || null; }
    get active(): boolean { return !!this.current; }
    get position(): number { return this.index + 1; }
    get total(): number { return this.lines.length; }
    private tick(): void {
        const time = this.now();
        if (!this.active && !this.suspended) this.elapsed += Math.max(0, time - this.last);
        this.last = time;
    }
    show(lines: DialogueLine[]): boolean {
        if (this.active || !lines.length) return false;
        this.tick(); this.lines = lines.map(l => ({ ...l })); this.index = 0; return true;
    }
    next(): boolean {
        if (!this.active) return false;
        this.tick(); this.index++; return this.active;
    }
    suspend(value: boolean): void { this.tick(); this.suspended = value; }
    get elapsedMs(): number { this.tick(); return this.elapsed; }
}
