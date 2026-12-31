# 第六关产科失物招领PSD导入与预设搭建

本文保留最初 `native-maternity-psd-v1` 导入记录。当前用户清理后的126件已切换为完整重绘版本，见[第六关126道具清理重绘与图集替换](第六关126道具清理重绘与图集替换.md)。以下186件、187张PNG和49份工单为历史数据。

最初从用户提供的 `拾遗司_产科失物招领_道具独立拆层01.psd` 导入。画布2000×2000，保留186个可见道具层和1张底图，共187张运行PNG；按PSD原像素、位置和图层顺序搭建，没有额外缩放。

预设为 `assets/bundles/LevelPart/level-maternity/prefabs/chapters/Level006.prefab`，包含Background、Furniture、Items、Hotspots、StoryAnchors、Effects六个根。道具逐件位于Items，保留原编号与名称，独立SpriteFrame、收集ID和透明区域点击轮廓齐备。根和道具缩放为1，UI尺寸与PNG匹配。素材在 `textures/props/<分类>/source-v1/`，背景为 `textures/backgrounds/maternity-v1.png`。

| 分类 | kind | 库存 |
| --- | --- | ---: |
| 包装收纳 | package | 51 |
| 床品毛毯 | bedding | 24 |
| 衣物布艺 | textile | 54 |
| 母婴饮具 | food | 14 |
| 儿童玩具 | toy | 11 |
| 护理用品 | care | 7 |
| 随身器具 | tool | 9 |
| 登记纸件 | paper | 16 |

49份每单3—4件交错订单覆盖全部186件，同类至少间隔两单。原位布局提示模拟完整通关，暂存峰值6/7，无需解锁第三工单。订单设计只改变批量和顺序，未移动道具。

第六关登记为chapter-06，槽位/进度号6，显示“产科失物招领”。第六个列表入口、第五关通关后的解锁、独立分包level-maternity、网页和抖音构建配置均接入。

显示方式采用native-pan：场景交互区位于工单和暂存栏下方，进入时原尺寸显示，支持拖动与1—2倍缩放。实际验证发现，铺满到工单背后的cover-pan会使原PSD最顶端道具被HUD遮住，故仅第六关使用已有的native-pan模式。其他五关显示方式和共享视口代码保持原样。

本轮是原生切片入库，遮挡缺口与画框截断按PSD保留，未重绘完整物体。8层触及画布边缘，186层的遮挡完整度待后续美术复核。隐藏的整张堆叠参考不作为道具；原PSD缺号070、089保持，不补造或重新编号。

原稿摆放情况：底图与堆叠图的家具位置不完全对应，PSD合成中独立座椅和底图座椅同时可见，登记板、消毒液、收纳篮等也有背景固定版本。项目忠实保留当前PSD，不自动删除独立层或重排家具；后续可在预设调整摆放，或提供对齐后的底图替换。像素一致性检查不代表完成了这部分场景美术校正。

运行引导使用失物分类登记文案。百关制作台账中原第六关网约车剧情的源稿、对白及单元大纲保持独立，新增runtimeTitle记录当前场景名，避免把旧网约车剧情直接挂入产科场景。

用户原文件未修改，项目内原样归档一份：`outputs/Level006_产科失物招领_PSD导入/源PSD/c9bcd55b3243/拾遗司_产科失物招领_道具独立拆层01.psd`。原尺寸PNG、项目引用PNG拼回图、坐标CSV、8类素材总览和导入前快照在 `outputs/Level006_产科失物招领_PSD导入/用户PSD项目导出/c9bcd55b3243/`。

187张PNG与PSD图层逐像素检查通过，186个节点坐标、尺寸、顺序、缩放与绑定通过；第一至第五关1103个既有文件逐字节保持。项目拼回与原PSD合成的平均像素误差为0.017。领域和TypeScript检查通过。全局审计39条既有其他缺件与导入前快照逐项一致，没有新增第六关错误。

| 入口/报告 | 路径 |
| --- | --- |
| 作者配置 | `configs/levels/chapters/chapter-06.json` |
| 运行配置 | `assets/bundles/LevelPart/level-maternity/configs/chapter-06.json` |
| 订单策略 | `configs/levels/maternity-collection.json` |
| 素材版本 | `configs/art/maternity-sprite-revision.json` |
| 导入清单 | `docs/generated/maternity-import.json` |
| 资源像素与坐标校验 | `docs/generated/maternity-asset-check.json` |
| 通关模拟 | `docs/generated/maternity-layout-check.json` |
| 网页实测与截图 | `docs/generated/maternity-browser/` |

```text
npm run assets:maternity
npm run maternity:assetscheck
npm run maternity:check
npm test
npm run typecheck
```

`assets:maternity` 在源PSD未变化时保护当前预设与订单；只在需要时搜索可通关订单，然后只发布chapter-06并刷新共享目录。以后PSD另存其他位置时，可运行 `python tools/import-level006-maternity.py --source "新的PSD完整路径"`，接着运行订单检查和 `python tools/build-level-structure.py --level chapter-06`。

本机网页测试设置 `UI_PLAYWRIGHT_PATH=C:/Users/EDY/AppData/Roaming/npm/node_modules/openclaw/node_modules/playwright-core` 后运行 `npm run test:maternity:browser`。测试通过127.0.0.1执行186次拾取、拖动、2倍缩放、提示和撤销，网页报告的sourceMode、sourceSHA256及scenePresentation应与当前导入匹配。

本轮web-mobile构建与网页实测完成：原尺寸视口下186件全部拾取通关，暂存峰值6/7，拖动、2倍缩放、提示和撤销通过，页面运行错误0；顶部道具可点击。原cover-pan遮挡截图保存在导出目录的 `诊断记录/` 供问题追溯。汇总证据见导出总目录 `验证汇总.json`。本轮未提交或推送。
