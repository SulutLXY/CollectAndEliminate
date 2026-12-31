"""Pack, crop and install level-3 icons using the approved atlas workflow."""
import argparse
import importlib.util
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('approved_atlas_workflow', ROOT / 'tools/restyle-level002-icons-redo.py')
approved = importlib.util.module_from_spec(spec)
spec.loader.exec_module(approved)
flow = approved.flow
flow.BUNDLE = ROOT / 'assets/bundles/LevelPart/level-livestream'
flow.OUT = ROOT / 'outputs/Level003_道具描边重绘'
flow.MANIFEST = flow.OUT / 'manifest.json'


def pack(chapter='chapter-03', level='Level003'):
    assert not flow.MANIFEST.exists(), 'Preserve existing backups'
    config = flow.read(flow.BUNDLE / f'configs/{chapter}.json')
    items = sorted({i['assetKey']: i for i in config['items']}.values(), key=lambda i: (i['kind'], i['assetKey']))
    guarded = [flow.BUNDLE / f'prefabs/chapters/{level}.prefab', flow.BUNDLE / f'configs/{chapter}.json', flow.BUNDLE / 'configs/scene-items.json']
    manifest = {'mode': 'user-explicit-icon-reference-redraw', 'cellSize': 512, 'columns': 3, 'rows': 3,
                'instances': len(config['items']), 'guarded': {}, 'items': [], 'sheets': {}}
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
        content = content.resize((max(1, round(content.width * scale)), max(1, round(content.height * scale))), flow.Image.Resampling.LANCZOS)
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
        images.append((item['name'], im))
    for index, sheet in enumerate(sheets, 1):
        dest = flow.OUT / f'input-sheet-{index}.png'
        sheet.save(dest)
        manifest['sheets'][str(index)] = {'input': dest.relative_to(ROOT).as_posix(),
                                         'count': sum(i['sheet'] == index for i in manifest['items'])}
    manifest['guarded'] = {p.relative_to(ROOT).as_posix(): flow.digest(p) for p in guarded}
    flow.preview(images, flow.OUT / 'before.png')
    flow.write(flow.MANIFEST, manifest)
    print(f'{len(items)} icons, {len(config["items"])} instances, {count} sheets; originals and metadata backed up.')


def single(name, generated):
    manifest = flow.read(flow.MANIFEST)
    matches = [i for i in manifest['items'] if i['name'].startswith(name + '_')]
    assert len(matches) == 1
    item = matches[0]
    source = Path(generated)
    retained = flow.OUT / ('single-source-' + name + '.png')
    shutil.copy2(source, retained)
    im = flow.prepare_tile(flow.Image.open(source).convert('RGBA'))
    assert im.getchannel('A').getextrema()[0] == 0
    art = im.crop(flow.bbox(im))
    box = item['bbox']
    scale = min((box[2] - box[0]) / art.width, (box[3] - box[1]) / art.height)
    art = art.resize((round(art.width * scale), round(art.height * scale)), flow.Image.Resampling.LANCZOS)
    canvas = flow.Image.new('RGBA', tuple(item['size']))
    canvas.alpha_composite(art, (round((box[0] + box[2] - art.width) / 2), round((box[1] + box[3] - art.height) / 2)))
    dest = ROOT / item['candidate']
    canvas.save(dest)
    item.update(candidateSHA256=flow.digest(dest), singleSource=retained.relative_to(ROOT).as_posix(),
                uniformScale=scale, correction='Restore original four labels: 400, 300, 200, 100')
    flow.write(flow.MANIFEST, manifest)
    print('Single corrected icon fitted uniformly into original canvas.')


def comparison():
    manifest = flow.read(flow.MANIFEST)
    canvas = flow.Image.new('RGB', (1040, 550), (39, 45, 53))
    d = flow.ImageDraw.Draw(canvas)
    font = flow.ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 22)
    d.text((15, 8), '原图', font=font, fill='white')
    d.text((15, 283), '描边重绘', font=font, fill='white')
    for column, ident in enumerate(['001', '028', '053', '089']):
        item = next(i for i in manifest['items'] if i['name'].startswith(ident + '_'))
        for row, rel in enumerate([item['backup'], item['candidate']]):
            im = flow.Image.open(ROOT / rel).convert('RGBA')
            im = im.crop(flow.bbox(im))
            scale = min(220 / im.width, 200 / im.height)
            im = im.resize((round(im.width * scale), round(im.height * scale)), flow.Image.Resampling.LANCZOS)
            canvas.paste(im, (column * 260 + (260 - im.width) // 2, row * 275 + 45 + (200 - im.height) // 2), im)
    canvas.save(flow.OUT / 'comparison.png')


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('mode', choices=['pack', 'cut', 'single', 'comparison', 'verify', 'install'])
    p.add_argument('--sheet', type=int)
    p.add_argument('--generated')
    p.add_argument('--name')
    args = p.parse_args()
    if args.mode == 'pack': pack()
    elif args.mode == 'cut': flow.cut(args.sheet, args.generated)
    elif args.mode == 'single': single(args.name, args.generated)
    elif args.mode == 'comparison': comparison()
    elif args.mode == 'install': flow.install()
    else: flow.verify()
