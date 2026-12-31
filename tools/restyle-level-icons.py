"""Run the approved original/atlas/crop/verify workflow for levels 4 and 6."""
import argparse
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('level_ink_workflow', ROOT / 'tools/restyle-level003-icons.py')
workflow = importlib.util.module_from_spec(spec)
spec.loader.exec_module(workflow)
flow = workflow.flow
_global_cell_box = flow.cell_box


def row_cell_box(sheet, x, y):
    # Each generated row can shift sideways independently. Use its own actual
    # transparent gutters so wide blankets retain breathing room on both sides.
    _, top, _, bottom = _global_cell_box(sheet, x, y)
    import numpy as np
    occupied = np.asarray(sheet.getchannel('A'))[top:bottom].max(axis=0) > 8
    dividers = [0]
    for k in (1, 2):
        nominal = round(k * sheet.width / 3)
        radius = round(sheet.width / 3 * .20)
        lo, hi = nominal - radius, nominal + radius
        runs = np.diff(np.r_[False, ~occupied[lo:hi], False].astype(int))
        starts, ends = np.where(runs == 1)[0], np.where(runs == -1)[0]
        assert len(starts), 'No transparent row gutter; inspect atlas'
        i = max(range(len(starts)), key=lambda i: ends[i] - starts[i])
        dividers.append(lo + (int(starts[i]) + int(ends[i])) // 2)
    dividers.append(sheet.width)
    return dividers[x], top, dividers[x + 1], bottom


flow.cell_box = row_cell_box


def comparison():
    manifest = flow.read(flow.MANIFEST)
    groups = list(dict.fromkeys(i['category'] for i in manifest['items']))
    chosen = [next(i for i in manifest['items'] if i['category'] == kind) for kind in groups[:4]]
    canvas = flow.Image.new('RGB', (1040, 550), (39, 45, 53))
    d = flow.ImageDraw.Draw(canvas)
    font = flow.ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 22)
    d.text((15, 8), '原图', font=font, fill='white')
    d.text((15, 283), '描边重绘', font=font, fill='white')
    for column, item in enumerate(chosen):
        for row, rel in enumerate([item['backup'], item['candidate']]):
            im = flow.Image.open(ROOT / rel).convert('RGBA')
            im = im.crop(flow.bbox(im))
            scale = min(220 / im.width, 200 / im.height)
            im = im.resize((round(im.width * scale), round(im.height * scale)), flow.Image.Resampling.LANCZOS)
            canvas.paste(im, (column * 260 + (260 - im.width) // 2, row * 275 + 45 + (200 - im.height) // 2), im)
    canvas.save(flow.OUT / 'comparison.png')


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('mode', choices=['pack', 'cut', 'verify', 'install', 'comparison'])
    p.add_argument('--level', type=int, required=True, choices=[4, 6])
    p.add_argument('--sheet', type=int)
    p.add_argument('--generated')
    args = p.parse_args()
    bundle = {4: 'level-kitchen', 6: 'level-maternity'}[args.level]
    flow.BUNDLE = ROOT / 'assets/bundles/LevelPart' / bundle
    flow.OUT = ROOT / f'outputs/Level{args.level:03}_道具描边重绘'
    flow.MANIFEST = flow.OUT / 'manifest.json'
    if args.mode == 'pack': workflow.pack(f'chapter-{args.level:02}', f'Level{args.level:03}')
    elif args.mode == 'cut': flow.cut(args.sheet, args.generated)
    elif args.mode == 'install': flow.install()
    elif args.mode == 'comparison': comparison()
    else: flow.verify()
