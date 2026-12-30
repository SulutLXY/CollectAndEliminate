# 第五关雨夜车厢PSD导入与预设搭建

当前素材已更新为82件完整重绘和12张透明图集，见[第五关82道具完整重绘与图集替换](第五关82道具完整重绘与图集替换.md)。下文记录重绘之前的原生PSD导入基线，原位坐标和用户删除对象清单继续保留。

以用户清理并保存后的 `outputs/Level005_雨夜车厢_双图切图/Level005_雨夜车厢_2000分层切图.psd` 为唯一导入来源。当前PSD保留82个道具，较初始112件删除30件；这些对象没有恢复到项目。画布2000×2000，背景和道具全部按PSD当前像素、位置、尺寸和堆叠顺序导入，不对切片再次缩放。

第五关预设为 `assets/bundles/LevelPart/level-car/prefabs/chapters/Level005.prefab`，独立分包 `level-car`。共有83张运行PNG：82个道具、1张背景。座椅、安全座椅、中控等固定结构留在完整背景中。

预设包含 `Background`、`Furniture`、`Items`、`Hotspots`、`StoryAnchors`、`Effects` 六个根节点。背景位于Background，道具逐一放在Items，每件保留原图层编号和名称，配置独立SpriteFrame、收集ID和透明区域轮廓。根与道具缩放均为1，UITransform尺寸直接对应导出的PNG；SpriteFrame不参与自动图集打包，避免再次裁边改变定位。完整背景为2000×2000，玩法页面采用cover-pan，可拖动浏览和缩放。

| 类别 | 运行分类 | 库存 |
| --- | --- | ---: |
| 包装收纳 | package | 23 |
| 布艺雨具 | textile | 11 |
| 书本纸件 | paper | 11 |
| 食品饮具 | food | 9 |
| 儿童玩具 | toy | 11 |
| 护理清洁 | care | 8 |
| 电子工具 | tool | 9 |

库存对应16份每单3—7件、同类至少间隔两单的订单，总需求82件。预设原位布局的完整提示通关模拟通过，暂存峰值4/7。

第五关已注册为 `chapter-05`，槽位/进度号5，标题沿用制作台账“午夜网约车：尾号 0413”。关卡列表、第五关入口、第四关通关后的解锁、分包加载、场景与作者/运行配置均已接入。`web-mobile` 和抖音小游戏构建配置包含新分包；本轮实际构建和浏览器验证针对web-mobile。运行介绍使用车厢整理引导，正式剧情仍由制作台账维护。

原生导入阶段有73个道具图层带遮挡/截断待补全标记。后续82件均已完成重绘替换，当前待补全标记为0，可继续在预设中重新摆放。

| 入口/报告 | 路径 |
| --- | --- |
| 场景预设 | `assets/bundles/LevelPart/level-car/prefabs/chapters/Level005.prefab` |
| 运行素材 | `assets/bundles/LevelPart/level-car/textures/` |
| 作者配置 | `configs/levels/chapters/chapter-05.json` |
| 运行配置 | `assets/bundles/LevelPart/level-car/configs/chapter-05.json` |
| 订单策略 | `configs/levels/car-collection.json` |
| 素材版本 | `configs/art/car-sprite-revision.json` |
| 当前导入清单 | `docs/generated/car-import.json` |
| 资源、像素、坐标验证 | `docs/generated/car-asset-check.json` |
| 完整通关模拟 | `docs/generated/car-layout-check.json` |
| 网页实测与截图 | `docs/generated/car-browser/` |

当前导出目录为 `outputs/Level005_雨夜车厢_双图切图/用户PSD项目导出/d9a0f350b4b7/`。包含项目原尺寸PNG、实际引用PNG拼回预览、导入JSON/CSV，以及导入前作者配置、注册表、生产清单和台账快照。PSD原文件保持未修改。第一至第四关分包内911个既有文件与导入前快照逐字节一致，原关卡注册条目也保持一致；共享目录仅增添第五关登记。

资源检查逐像素比较83张运行PNG与当前PSD图层，核对82个节点原位坐标、UI尺寸、缩放和顺序，并验证30个被删除对象不在第五关库存或预设中。模拟通关、领域测试、TypeScript检查通过，web-mobile构建完成。本地网页实际拾取82件全部通关，暂存峰值4/7；拖动、2倍缩放、提示、撤销均通过，无页面运行错误。`car-smoke.cjs` 的报告记录当前PSD哈希和素材版本；对超出屏幕的大件道具，测试在当前可见区域寻找实际可点击位置。

全局制作表与本轮快照比较，39项原有其他资源缺失记录完全相同，无新增审计错误，第五关无结构或缺件错误。这不代表百关全部内容均已制作完成。

```text
npm run assets:car
npm run car:assetscheck
npm run car:check
npm test
npm run typecheck
npm run test:car:browser
```

本机网页验证使用已安装的Playwright，执行前设置 `UI_PLAYWRIGHT_PATH=C:/Users/EDY/AppData/Roaming/npm/node_modules/openclaw/node_modules/playwright-core`。测试通过本机127.0.0.1服务运行，不向外部网站上传素材。

`assets:car` 在PSD哈希未变化时保护当前预设修改。发布配置使用 `build-level-structure.py --level chapter-05`，仅发布第五关作者配置，同时刷新共用关卡目录与分包列表，避免改写其他关卡配置。以后修改PSD后再次导入会按新PSD重建第五关，导入前自动备份；以后只在Creator中调整预设时，不必重新导入未变化的PSD。

本轮未提交、推送或发布。
