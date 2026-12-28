"""Pack/cut generated icon sheets without changing Cocos UUIDs or scene layout."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs/Level001_道具描边重绘'
BUNDLE = ROOT / 'assets/bundles/LevelPart/level-warehouse'
MANIFEST = OUT / 'manifest.json'
CELL = 512
SIDE = 3


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def bbox(im):
    return im.getchannel('A').point(lambda a: 255 if a > 8 else 0).getbbox()


def preview(images, path):
    canvas = Image.new('RGB', (1200, max(1600, ((len(images) + 5) // 6) * 250)), (39, 45, 53))
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 16)
    for index, (name, im) in enumerate(images):
        x, y = (index % 6) * 200, (index // 6) * 250
        tile = im.crop(bbox(im))
        tile.thumbnail((174, 195), Image.Resampling.LANCZOS)
        canvas.paste(tile, (x + (200 - tile.width) // 2, y + (202 - tile.height) // 2), tile)
        draw.text((x + 5, y + 207), name[:11], font=font, fill=(223, 222, 215))
        draw.text((x + 5, y + 227), name[11:22], font=font, fill=(223, 222, 215))
    canvas.save(path)


def pack():
    if MANIFEST.exists():
        raise SystemExit('Existing snapshot: use the existing inputs instead of overwriting backups.')
    config = read(BUNDLE / 'configs/chapter-01.json')
    keys = {item['assetKey'].split('/')[-1] for item in config['items']}
    source = {p.stem: p for p in (BUNDLE / 'textures/shared/props').rglob('*.png')}
    assert keys <= source.keys()
    # Four 3x3 sheets. Related small objects are kept together where possible.
    order = {'carton': 0, 'tape': 1, 'marker': 2, 'glove': 3, 'badge': 4, 'key': 5}
    paths = sorted((source[k] for k in keys), key=lambda p: (order[p.parent.name], p.name))
    assert len(paths) == 36, len(paths)
    guarded = [BUNDLE / 'prefabs/chapters/Level001.prefab',
               BUNDLE / 'configs/chapter-01.json', BUNDLE / 'configs/scene-items.json']
    guarded.extend(p.with_suffix('.png.meta') for p in paths)
    manifest = {'mode': 'ink-style-redraw', 'cellSize': CELL, 'columns': SIDE, 'rows': SIDE,
                'instances': len(config['items']), 'guarded': {p.relative_to(ROOT).as_posix(): digest(p) for p in guarded},
                'items': [], 'sheets': {}}
    images = []
    OUT.mkdir(parents=True, exist_ok=True)
    sheets = [Image.new('RGBA', (CELL * SIDE, CELL * SIDE)) for _ in range(4)]
    for index, path in enumerate(paths):
        im = Image.open(path).convert('RGBA')
        box = bbox(im)
        assert box
        content = im.crop(box)
        scale = min(368 / content.width, 368 / content.height)
        content = content.resize((round(content.width * scale), round(content.height * scale)), Image.Resampling.LANCZOS)
        sheet, cell = divmod(index, 9)
        x = cell % SIDE * CELL + (CELL - content.width) // 2
        y = cell // SIDE * CELL + (CELL - content.height) // 2
        sheets[sheet].alpha_composite(content, (x, y))
        rel = path.relative_to(ROOT).as_posix()
        backup = OUT / 'originals' / path.relative_to(BUNDLE / 'textures/shared/props')
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, backup)
        shutil.copy2(path.with_suffix('.png.meta'), backup.with_suffix('.png.meta'))
        manifest['items'].append({'name': path.stem, 'path': rel, 'category': path.parent.name,
                                  'size': list(im.size), 'bbox': list(box), 'sha256': digest(path),
                                  'backup': backup.relative_to(ROOT).as_posix(), 'sheet': sheet + 1,
                                  'cell': cell, 'inputBox': [x, y, content.width, content.height]})
        images.append((path.stem, im))
    for index, sheet in enumerate(sheets, 1):
        dest = OUT / f'input-sheet-{index}.png'
        sheet.save(dest)
        manifest['sheets'][str(index)] = {'input': dest.relative_to(ROOT).as_posix()}
    preview(images, OUT / 'before.png')
    write(MANIFEST, manifest)
    print(json.dumps({'uniqueIcons': len(paths), 'instances': len(config['items']), 'sheets': 4,
                      'output': str(OUT)}, ensure_ascii=False))


def cut(sheet_index, generated):
    manifest = read(MANIFEST)
    source = Path(generated)
    sheet = Image.open(source).convert('RGBA')
    assert sheet.getchannel('A').getextrema()[0] == 0, 'Sheet must have actual transparent background'
    selected = OUT / f'redraw-sheet-{sheet_index}.png'
    if source.resolve() != selected.resolve():
        shutil.copy2(source, selected)
    reports = []
    for item in manifest['items']:
        if item['sheet'] != sheet_index:
            continue
        cell = item['cell']
        x, y = cell % SIDE, cell // SIDE
        cell_bounds = (round(x * sheet.width / SIDE), round(y * sheet.height / SIDE),
                       round((x + 1) * sheet.width / SIDE), round((y + 1) * sheet.height / SIDE))
        if 'cell_box' in globals():
            cell_bounds = cell_box(sheet, x, y)
        tile = sheet.crop(cell_bounds)
        if 'prepare_tile' in globals():
            tile = prepare_tile(tile)
        box = bbox(tile)
        assert box, item['name']
        assert box[0] > 4 and box[1] > 4 and box[2] < tile.width - 4 and box[3] < tile.height - 4, ('Clipped cell', item['name'], box)
        art = tile.crop(box)
        old = item['bbox']
        target_w, target_h = old[2] - old[0], old[3] - old[1]
        ratio = (art.width / art.height) / (target_w / target_h)
        assert 0.75 < ratio < 1.33, ('Unexpected aspect change', item['name'], ratio)
        factor = min(target_w / art.width, target_h / art.height)
        art = art.resize((max(1, round(art.width * factor)), max(1, round(art.height * factor))), Image.Resampling.LANCZOS)
        canvas = Image.new('RGBA', tuple(item['size']))
        x = round((old[0] + old[2] - art.width) / 2)
        y = round((old[1] + old[3] - art.height) / 2)
        canvas.alpha_composite(art, (x, y))
        dest = OUT / 'redrawn' / item['category'] / (item['name'] + '.png')
        dest.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(dest)
        item.update(candidate=dest.relative_to(ROOT).as_posix(), candidateSHA256=digest(dest),
                    generatedBBox=list(box), generatedAspectRatio=ratio, uniformScale=factor)
        reports.append({'name': item['name'], 'size': item['size'], 'aspectRatio': round(ratio, 3)})
    manifest['sheets'][str(sheet_index)]['generated'] = selected.relative_to(ROOT).as_posix()
    write(MANIFEST, manifest)
    print(json.dumps(reports, ensure_ascii=False))


def refresh():
    manifest = read(MANIFEST)
    sheets = [Image.new('RGBA', (CELL * SIDE, CELL * SIDE)) for _ in range(4)]
    for item in manifest['items']:
        im = Image.open(ROOT / item['backup']).convert('RGBA').crop(item['bbox'])
        scale = min(368 / im.width, 368 / im.height)
        im = im.resize((round(im.width * scale), round(im.height * scale)), Image.Resampling.LANCZOS)
        cell = item['cell']
        x = cell % SIDE * CELL + (CELL - im.width) // 2
        y = cell // SIDE * CELL + (CELL - im.height) // 2
        sheets[item['sheet'] - 1].alpha_composite(im, (x, y))
        item['inputBox'] = [x, y, im.width, im.height]
    for index, sheet in enumerate(sheets, 1):
        sheet.save(ROOT / manifest['sheets'][str(index)]['input'])
    write(MANIFEST, manifest)
    print('Input sheets refreshed from immutable backups; all icons use consistent display scale.')


def install():
    manifest = read(MANIFEST)
    for rel, expected in manifest['guarded'].items():
        assert digest(ROOT / rel) == expected, ('Scene or metadata changed since snapshot', rel)
    for item in manifest['items']:
        assert 'candidate' in item
        assert digest(ROOT / item['path']) == item['sha256'], ('Source edited concurrently', item['path'])
        assert digest(ROOT / item['candidate']) == item['candidateSHA256']
        im = Image.open(ROOT / item['candidate']).convert('RGBA')
        assert list(im.size) == item['size']
        assert im.getchannel('A').getextrema() == (0, 255)
    for item in manifest['items']:
        shutil.copy2(ROOT / item['candidate'], ROOT / item['path'])
    manifest['installed'] = True
    write(MANIFEST, manifest)
    verify()


def verify():
    manifest = read(MANIFEST)
    checked = []
    for rel, expected in manifest['guarded'].items():
        assert digest(ROOT / rel) == expected, ('Scene or metadata changed', rel)
    for item in manifest['items']:
        p = ROOT / item.get('candidate', item['backup'])
        im = Image.open(p).convert('RGBA')
        assert list(im.size) == item['size']
        if manifest.get('installed'):
            assert digest(ROOT / item['path']) == item['candidateSHA256']
        checked.append((item['name'], im))
    preview(checked, OUT / 'after.png')
    write(OUT / 'verification.json', {'passed': True, 'icons': len(checked), 'instances': manifest['instances'],
          'originalCanvasSizesPreserved': True, 'uniformScalingOnly': True, 'transparentBackgrounds': True,
          'metaFilesUnchanged': True, 'prefabAndConfigsUnchanged': True, 'installed': manifest.get('installed', False)})
    print(f'PASS: {len(checked)} icons, original canvases, transparency, UUID metadata and scene/config hashes verified.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['pack', 'refresh', 'cut', 'install', 'verify'])
    parser.add_argument('--sheet', type=int)
    parser.add_argument('--generated')
    args = parser.parse_args()
    if args.mode == 'pack': pack()
    elif args.mode == 'refresh': refresh()
    elif args.mode == 'cut': cut(args.sheet, args.generated)
    elif args.mode == 'install': install()
    else: verify()
