"""Redo restaurant ink from clean originals using the user's explicit icon refs."""
import importlib.util
import argparse
import copy
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('restaurant_ink', ROOT / 'tools/restyle-level002-icons.py')
workflow = importlib.util.module_from_spec(spec)
spec.loader.exec_module(workflow)
flow = workflow.flow
OLD = flow.OUT
flow.OUT = ROOT / 'outputs/Level002_道具描边重绘_返修'
flow.MANIFEST = flow.OUT / 'manifest.json'


def cell_box(sheet, x, y):
    # Generated icons can drift slightly within their gutters. Cut on actual
    # transparent separator runs instead of bisecting a complete icon.
    alpha = workflow.np.array(sheet.getchannel('A')) > 8
    def separators(occupancy):
        length = len(occupancy)
        result = [0]
        for k in (1, 2):
            nominal = round(k * length / 3)
            radius = round(length / 3 * 0.20)
            lo, hi = nominal - radius, nominal + radius
            empty = occupancy[lo:hi] == 0
            padded = workflow.np.r_[False, empty, False].astype(int)
            starts = workflow.np.where(workflow.np.diff(padded) == 1)[0]
            ends = workflow.np.where(workflow.np.diff(padded) == -1)[0]
            assert len(starts), 'No clear transparent separator; inspect atlas'
            index = max(range(len(starts)), key=lambda i: ends[i] - starts[i])
            result.append(lo + (int(starts[index]) + int(ends[index])) // 2)
        return result + [length]
    xs, ys = separators(alpha.sum(axis=0)), separators(alpha.sum(axis=1))
    return xs[x], ys[y], xs[x + 1], ys[y + 1]


flow.cell_box = cell_box


def pack():
    assert not flow.MANIFEST.exists(), 'Preserve existing revision snapshots'
    original = flow.read(OLD / 'manifest.json')
    active = {i['assetKey'] for i in flow.read(flow.BUNDLE / 'configs/chapter-02.json')['items']}
    assert active == {i['assetKey'] for i in original['items']}
    data = copy.deepcopy(original)
    data.pop('installed', None)
    data['mode'] = 'user-explicit-icon-reference-redraw'
    data['guarded'] = {p: flow.digest(ROOT / p) for p in original['guarded']}
    flow.OUT.mkdir(parents=True, exist_ok=True)
    for item in data['items']:
        current, clean = ROOT / item['path'], ROOT / item['backup']
        for folder, source in [('originals', clean), ('previous-rejected', current)]:
            dest = flow.OUT / folder / current.relative_to(flow.BUNDLE / 'textures/props')
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, dest)
            shutil.copy2(Path(str(current) + '.meta'), Path(str(dest) + '.meta'))
            if folder == 'originals': item['backup'] = dest.relative_to(ROOT).as_posix()
        item['sha256'] = flow.digest(current)
        item['originalSHA256'] = flow.digest(clean)
        for key in ['candidate', 'candidateSHA256', 'generatedBBox', 'generatedAspectRatio', 'uniformScale']:
            item.pop(key, None)
    for n, sheet in data['sheets'].items():
        dest = flow.OUT / f'input-sheet-{n}.png'
        shutil.copy2(ROOT / sheet['input'], dest)
        data['sheets'][n] = {'input': dest.relative_to(ROOT).as_posix()}
    shutil.copy2(OLD / 'before.png', flow.OUT / 'before.png')
    flow.write(flow.MANIFEST, data)
    print('72 clean originals packed into 8 sheets; rejected versions separately backed up.')


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('mode', choices=['pack', 'cut', 'verify', 'install'])
    p.add_argument('--sheet', type=int)
    p.add_argument('--generated')
    args = p.parse_args()
    if args.mode == 'pack': pack()
    elif args.mode == 'cut': flow.cut(args.sheet, args.generated)
    elif args.mode == 'install': flow.install()
    else: flow.verify()
