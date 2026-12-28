"""Use the level-1 sheet/crop/install workflow for active restaurant sprites."""
from pathlib import Path
import importlib.util
import argparse
import json
import shutil
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('icon_workflow', ROOT / 'tools/restyle-level001-icons.py')
flow = importlib.util.module_from_spec(spec)
spec.loader.exec_module(flow)
flow.OUT = ROOT / 'outputs/Level002_道具描边重绘'
flow.BUNDLE = ROOT / 'assets/bundles/LevelPart/level-restaurant'
flow.MANIFEST = flow.OUT / 'manifest.json'


def remove_transparent_dust(tile):
    pixels = np.array(tile)
    count, labels, stats, _ = cv2.connectedComponentsWithStats((pixels[:, :, 3] > 1).astype(np.uint8))
    if count > 1:
        largest = int(stats[1:, cv2.CC_STAT_AREA].max())
        # Only isolated subpixel flecks in the empty gutters; keep real components.
        keep = stats[:, cv2.CC_STAT_AREA] >= max(6, round(largest * 0.0001))
        keep[0] = False
        pixels[~keep[labels]] = 0
    return flow.Image.fromarray(pixels)


flow.prepare_tile = remove_transparent_dust


def pack():
    assert not flow.MANIFEST.exists(), 'Do not overwrite original snapshots'
    config = flow.read(flow.BUNDLE / 'configs/chapter-02.json')
    items = sorted({i['assetKey']: i for i in config['items']}.values(), key=lambda i: (i['kind'], i['assetKey']))
    guarded = [flow.BUNDLE / 'prefabs/chapters/Level002.prefab', flow.BUNDLE / 'configs/chapter-02.json', flow.BUNDLE / 'configs/scene-items.json']
    manifest = {'mode': 'ink-style-redraw', 'cellSize': 512, 'columns': 3, 'rows': 3, 'instances': len(config['items']),
                'guarded': {}, 'items': [], 'sheets': {}}
    count = (len(items) + 8) // 9
    sheets = [flow.Image.new('RGBA', (1536, 1536)) for _ in range(count)]
    images = []
    flow.OUT.mkdir(parents=True, exist_ok=True)
    for index, item in enumerate(items):
        path = flow.BUNDLE / 'textures' / (item['assetKey'] + '.png')
        im = flow.Image.open(path).convert('RGBA')
        box = flow.bbox(im)
        assert box
        content = im.crop(box)
        scale = min(368 / content.width, 368 / content.height)
        content = content.resize((round(content.width * scale), round(content.height * scale)), flow.Image.Resampling.LANCZOS)
        sheet, cell = divmod(index, 9)
        x, y = cell % 3 * 512 + (512 - content.width) // 2, cell // 3 * 512 + (512 - content.height) // 2
        sheets[sheet].alpha_composite(content, (x, y))
        backup = flow.OUT / 'originals' / path.relative_to(flow.BUNDLE / 'textures/props')
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, backup)
        shutil.copy2(Path(str(path) + '.meta'), Path(str(backup) + '.meta'))
        guarded.append(Path(str(path) + '.meta'))
        manifest['items'].append({'name': path.stem, 'displayName': item['name'], 'assetKey': item['assetKey'],
            'path': path.relative_to(ROOT).as_posix(), 'category': item['kind'], 'size': list(im.size), 'bbox': list(box),
            'sha256': flow.digest(path), 'backup': backup.relative_to(ROOT).as_posix(), 'sheet': sheet + 1, 'cell': cell,
            'inputBox': [x, y, content.width, content.height]})
        images.append((path.stem + '_' + item['name'], im))
    for index, sheet in enumerate(sheets, 1):
        dest = flow.OUT / f'input-sheet-{index}.png'
        sheet.save(dest)
        manifest['sheets'][str(index)] = {'input': dest.relative_to(ROOT).as_posix()}
    manifest['guarded'] = {p.relative_to(ROOT).as_posix(): flow.digest(p) for p in guarded}
    flow.preview(images, flow.OUT / 'before.png')
    flow.write(flow.MANIFEST, manifest)
    print(json.dumps({'icons': len(items), 'instances': len(config['items']), 'sheets': count}))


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
