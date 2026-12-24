# UI 贴图目录与命名规范

主页及关联页面的 126 张运行贴图统一位于 `assets/bundles/Main_UI/UI/textures/`，继续属于 `MainUI` 分包。每个页面一个目录，按用途再分类：

```text
UI/textures/
  home/         # 22：主页
  levels/       # 11：关卡列表
  collection/   # 25：收集道具
  signin/       # 13：七日签到
  subscribe/    # 12：订阅有礼
  message/      # 6：通用消息
  settings/     # 17：设置
  settlement/   # 20：成功、失败结算
```

文件名使用全小写英文和数字，以单个下划线分隔：`<type>_<page>_<content>[_<state>].png`。按功能描述内容，状态使用 `selected/unselected`、`locked/unlocked`、`on/off`、`success/failure` 等固定词。相同类型存在明确次序时使用 `01/02`；避免无意义的旧切图序号。

| 类型 | 用途目录 | 示例 |
| --- | --- | --- |
| `bg` | backgrounds | `bg_home_warehouse.png` |
| `btn` | buttons | `btn_signin_claim.png` |
| `icon` | icons | `icon_home_share.png` |
| `panel` | panels | `panel_settings_paper.png` |
| `card` | cards | `card_levels_locked.png` |
| `tab` | tabs | `tab_collection_selected.png` |
| `bar` | bars | `bar_collection_progress_fill.png` |
| `line` | decorations | `line_home_status_dividers.png` |
| `character` | characters | `character_home_player.png` |
| `portrait` | portraits | `portrait_home_player.png` |
| `illustration` | illustrations | `illustration_subscribe_ghost_letter.png` |
| `fx` | effects | `fx_settlement_failure_glow.png` |
| `overlay` | overlays | `overlay_settings_dim.png` |
| `toggle` | toggles | `toggle_settings_music_off_track.png` |

资源路径相对 `MainUI` 分包，例如 `UI/textures/home/icons/icon_home_share`。页面配置的 `assetRoot` 为 `MainUI`，`layers[].path` 使用该分包根目录下的路径。预制体仍通过稳定 UUID 引用贴图；目录整理保留了原图片像素、UUID、SpriteFrame 矩形、九宫格边距和采样属性。资源面板的贴图和 SpriteFrame 名称同步为英文。

`configs/ui/asset-catalog.json` 是当前 126 张图片的路径与 UUID 目录，并保留旧路径用于历史 PSD/重绘脚本解析。完整旧名/新名对照见 `docs/generated/ui-texture-organization.csv`；迁移校验和与 UUID 记录见同名 JSON。PSD 图层名、预制体节点名和文字内容作为既有编辑/动画标识保留。

导入及工具约定：

1. 新贴图按上述规则存放，随 `.meta` 入库，并在资源目录中登记 UUID。移动旧贴图应同时移动 `.meta`，保留其 UUID。
2. Python 使用 `asset_locations.ui_texture_dir()`、`resolve_ui_asset()`、`legacy_ui_texture()` 定位贴图；Node 使用 `tools/lib/asset-locations.cjs` 的对应工具。
3. 主页、结算重绘清单已更新为新路径，两套 `--apply` 均已验证重复输出同样的图片。历史 PSD 导入通过目录解析旧路径，不会恢复中文贴图文件。
4. `npm run assets:check` 检查统一目录、英文命名、资源面板名称、UUID 和页面配置路径，也会检查缺失引用。新增贴图后更新目录再运行此检查。

本次验证通过 126 张图片内容校验、全量资产图、类型与业务测试、Web/抖音小游戏构建，以及主页/关联弹窗/收藏状态/成功失败结算的真实浏览器回归。构建验证未替代抖音真机发布环境验收。

现有签到、订阅及玩法页面的进行中预制体调整继续保留；本次资源迁移不将这些布局调整并入提交。
