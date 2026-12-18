"""Read-only long-line orientation check for the dorm/rental batch."""
import json
from pathlib import Path
from PIL import Image
ns={}
source=Path('tools/check-horror-perspective-v2.py').read_text(encoding='utf-8').split('\nresults=')[0]
exec(compile(source,'<read-only-axis-analysis>','exec'),ns)
root=Path('output/imagegen/dorm-rental-horror-20261211')
result={'scope':'Read-only detection of long diagonal segments. Includes tiles, duplicate edges and rotated props; not an all-object perspective pass.','target_degrees':ns['target'],'scenes':{}}
tech=[]
for name in ['dormitory','rental']:
    result['scenes'][name]={}
    for stage,file in [('line','05-lineart-corrected.png'),('final','08-final.png')]:
        d=ns['analyze'](root/name/file)
        result['scenes'][name][stage]=d
        print(name,stage,d['detected_long_diagonal_segments'],d['length_weighted_share_within_2_degrees'])
    p=root/name/'08-final.png'
    with Image.open(p) as im:tech.append({'scene':name,'size':list(im.size),'mode':im.mode,'bytes':p.stat().st_size})
(root/'artwork-axis-checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
(root/'technical-checks.json').write_text(json.dumps(tech,ensure_ascii=False,indent=2),encoding='utf-8')
print(tech)
