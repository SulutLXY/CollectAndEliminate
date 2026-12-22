# 100关制作配置入口

第一关已导入原尺寸旧仓库，资产台账指向 `assets/bundles/LevelPart/level-warehouse/prefabs/chapters/Level001.prefab`，取代原空骨架；其设计尺寸为1254×1254，运行场景scale=1并支持拖动。详见 `docs/15-第一关旧仓库原尺寸入库.md`，下述production目录为其他关卡的通用交付布局。

`catalog.json` 是100关的排布表：正式编号、关名、前后关、连续剧情单元、每10关资源组。`assets.json` 是共享资源身份及交付路径台账；`characters.json` 管角色立绘和表情。修改这些JSON及每关配置，再执行 `npm run campaign:tables` 更新查账表。

## 每关文件

例如 `levels/level-001`：

| 文件 | 编辑内容 |
| --- | --- |
| `level.json` | 关号、标题、剧情单元阶段、出场角色、前后关、关联配置路径、制作状态 |
| `scene.json` | 唯一主场景、背景资源ID、独立Prefab资源ID、原图PSD路径、复用候选 |
| `props.json` | 收集类别、共享道具资源ID、可扩展款式、数量、特别遗物、场景实例绑定 |
| `dialogues.json` | 关前/关中/发现关键物/关后/失败五类对白序列、原稿情节、引号片段草稿 |
| `cutscenes.json` | 关前/关中/关后三类视频槽、资源ID、字幕序列、触发点、跳过及无视频回退 |
| `triggers.json` | 进入、收集进度、关键物发现、结束、失败五种触发事件 |

五类对白序列已登记来源情节，原文引号片段在 `quoteDrafts`；正式逐句台词写入 `sequences.<phase>.lines`，每句建议包含 `id/speakerId/text/portraitAssetId/voiceAssetId/direction`。大纲没有完整逐句剧本，所有引号片段需复核属于人物对白、系统提示还是物件文字，不能自动播放成台词。

视频300条是100关×3种阶段的配置槽；除原稿明确要求的第1关开场外，其余默认可选、disabled，不表示需要制作300段视频。成片缺失时配置回退对白，MP4、PNG缺失都在缺件表真实标注。

## 资产路径

```text
assets/production/human-unclaimed-v2/
  shared/
    backgrounds/scene-<ID>/background.png       # 同一地点底图复用
    props/category-<ID>/primary.png            # 类别代表款，后续可增加不同造型
    story-props/story-carton.png               # 1/53/100共用故事纸箱
    characters/<角色ID>/portrait.png
  chapters/chapter-01/                         # 第1—10关；共10组
    prefabs/scenes/Level001.prefab             # 每关独立、已创建空骨架
    textures/backgrounds/level-001/            # 本关背景变体交付位
    textures/decor/level-001/
    textures/unique-props/level-001/
    videos/level-001/{opening,during,ending}/
    audio/level-001/
outputs/campaigns/human-unclaimed-v2/           # PSD/视频工程等源文件，不入游戏包
```

以上媒体文件名是台账约定的交付路径，缺件时只创建目录，不伪造空PNG/MP4。100个场景Prefab已创建Background/Furniture/Items/Hotspots/StoryAnchors/Effects根节点，等待实际美术拼接；位置、大小和层级在Prefab编辑。初始750×1048为页面槽位参考，接正式PSD时修改场景配置设计尺寸及根UITransform。

同类不等于同款：`category.assetIds/variants`可关联多种不同造型；同款实例直接共用同一assetId。特殊物件保留独立身份，确认可复用后将引用统一到同一assetId。相同场景底图默认共享，昼夜、损坏等状态通过`scene.variantAssetIds`加变体，不复制整套资源。

已有角色与宿舍母版就地引用原路径，不复制；`reuse-candidates.csv`另外列出与既有图片名称匹配的复用候选，仍需人工核对造型及风格。NPC按连续单元共享身份，明确回访人物另有全局ID。

`assets/production`是Creator内的待制作资产目录，带稳定.meta和Prefab；当前不是已启用分包。每组在catalog中登记未来`level-campaign-01`等分包名。准备完成后才迁入/启用运行Bundle，并建立`runtimeBinding`及对应业务配置，避免把近千个待交付资源写进当前可玩版本。现有七关运行配置入口仍是`configs/levels/registry.json`。

## 查账与校验

```powershell
npm run campaign:scaffold   # 只补缺失配置/目录/骨架，保留已有编辑
npm run campaign:tables     # 从当前配置重新导出CSV与实际文件清单
npm run campaign:audit      # 核对100关、资源/角色/视频/对白/事件关联
```

表格输出到 `docs/generated/campaign-100`，使用UTF-8 BOM，可直接用Excel/WPS打开：

- `levels.csv`：100关总排布、场景、类别、角色、特别遗物。
- `props.csv` / `key-props.csv`：逐关道具类别、共享引用、特别遗物。
- `dialogues.csv` / `dialogue-quotes.csv`：五类对白序列及原稿引号片段。
- `videos.csv` / `triggers.csv`：视频交付槽和触发事件。
- `characters.csv`：角色立绘与表情引用。
- `assets.csv` / `asset-usages.csv`：资产ID、文件路径、使用关卡、实际存在、字节、SHA256、Creator UUID。
- `existing-project-assets.csv` / `reuse-candidates.csv`：既有项目资源与可复用候选。
- `missing-assets.csv` / `.json`：所有未交付文件，含是否必需。
- `audit.json`：关联校验结果和各类数量。

`audit.passed`只表示配置引用与目录关系有效，不能据此称为素材或关卡完成。已入库/已批准资产若文件丢失会报错；规划中缺件正常列为待办。交付审核后更新asset.status与reviewStatus，再刷新台账；不要靠手改CSV作为唯一记录。

`python tools/campaign-production.py audit --ready-level level-001` 可做交付缺件预检，当前未交付时应返回失败。正式运行接入仍需要订单数量、物件轮廓、剧情逐句审核和试玩验收。
