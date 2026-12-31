"""Export the reviewed bag/textile type list, keeping missing art separate."""
from pathlib import Path
import json
R=Path(__file__).resolve().parents[1];c=json.loads((R/'configs/assets/prop-catalog.json').read_text('utf8'));r=json.loads((R/'docs/generated/prop-subtype-refinement.json').read_text('utf8'));assets=[a for a in c['assets'] if not a['retired'] and (R/a['file']).exists()]
bags=['paper_bag','cloth_bag','drawstring_bag','wallet','pouch','handbag','shoulder_bag','backpack','travel_bag','carry_case'];textiles=['blanket','quilt','pillow','scarf','towel','dishcloth','cloth']
lines=['# 包类与织物细分类','','本次按原图和物品本体分类。两张深蓝花纹薄型拉链包已由用户确认为钱包。所有道具仍集中在 `assets/Props`，原 bag、bedding 文件夹已清空移除。','','图片内容、图片UUID、关卡摆放与工单规则保持原样；只调整目录、assetKey、图鉴名称和资源引用。原工单分类保存在 collectionKinds，供后续玩法设计核对。','']
for title,kinds in [('包类',bags),('织物',textiles)]:
    lines+=['## '+title,'','|物品类型|英文文件夹|现存图片|场景节点|','|---|---|---:|---:|']
    for kind in kinds:
        rows=[a for a in assets if a['type']==kind];lines.append(f"|{c['types'][kind]}|{kind}|{len(rows)}|{sum(a['placedCount'] for a in rows)}|")
    for kind in kinds:
        rows=[a for a in assets if a['type']==kind];lines+=['','### '+c['types'][kind],'']+[f"- {a['name']}（第{a['level']}关，摆放{a['placedCount']}件）" for a in rows]
lines+=['','## 同步纠正的误分类','','- 白色叠布_中上 → 白色带盖收纳盒，归 storage。','- 小熊方巾_中间 → 小熊婴儿背心，归 clothes。','- 蓝色云朵盒_右桌 → 拉链收纳包，归 pouch。','- 黄色小提盒_中右 → 手提包，归 handbag。','- 深蓝手提箱_右下 → 手提箱，归 carry_case。','- 长条流苏围巾从 bedding、cloth 移入 scarf。','','## 缺失素材与验证边界','','以下记录对应图片在本次移动前就已不存在，保持删除状态，不重建文件；留档图片只用于核对。', '']
for a in c['missingAssets']:lines.append(f"- {a['name']}：当前仍有{a['placedCount']}个场景节点引用。")
lines+=['','目前只有第二关灰色手套仍有场景引用。第四关当前预设170件、配置179件；第六关预设104件、配置126件，这些设计缺项不在本次资产细分中修改。','','验证：`python -X utf8 tools/check-prop-catalog.py --compare-snapshot --allow-known-missing`。该选项只允许清单中已记录的缺图，不会忽略新增缺图；完整资源检查仍应先修复缺失图片。','']
text='\n'.join(lines);(R/'docs/包类与织物细分类.md').write_text(text,'utf8');(R/'outputs/01a27375-prop-review/包类与织物细分类.md').write_text(text,'utf8');print('Exported bag/textile type lists and current missing-image notes.')
