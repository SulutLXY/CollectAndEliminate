# 100关配置与资源查账表

第一关旧仓库已实际导入，表格现包含其共享PNG和全部实例引用。本文初始数量说明保留作记录；最新数量及文件状态以 `audit.json`、`assets.csv` 为准，资源别名通过 `reuseOf` 列指向同一份真实文件。

制作配置源目录：`configs/campaigns/human-unclaimed-v2`。资产工作目录：`assets/production/human-unclaimed-v2`。更新配置后运行 `npm run campaign:tables` 刷新这里的表格；CSV可用Excel/WPS打开，表格不是配置源。

| 表格 | 用途 |
| --- | --- |
| [关卡总排布](levels.csv) | 100关、剧情单元阶段、资源组、对应场景Prefab、类别、角色及配置路径 |
| [道具配置](props.csv) | 993条逐关类别分配；同名类别共用资源ID，具体款式可扩展 |
| [特别遗物](key-props.csv) | 原稿明确列出的关键物与跨关纸箱、发现事件 |
| [对白序列](dialogues.csv) | 500组关前/关中/关键物/关后/失败配置，附来源情节 |
| [对白引用草稿](dialogue-quotes.csv) | 201条原稿引号片段，待确认说话人及文字用途 |
| [剧情视频](videos.csv) | 300个关前/关中/关后交付槽，大部分可选，尚未启用 |
| [触发事件](triggers.csv) | 500个事件与对白、视频的关联 |
| [角色配置](characters.csv) | 立绘、表情资源引用；单元内复用角色身份 |
| [资产台账](assets.csv) | 1110项资产登记的路径、状态、实际存在、字节、SHA256、UUID及使用关卡 |
| [使用关系](asset-usages.csv) | 资源ID与关卡的4302条使用关系 |
| [既有项目资产](existing-project-assets.csv) | 503份既有PNG/Prefab等资产的文件核对 |
| [复用候选](reuse-candidates.csv) | 按名称找到的110条候选，需核对造型后确认 |
| [未交付文件](missing-assets.csv) | 931项规划中的缺件，含可选视频，不代表931项均为必须制作 |
| [关联校验](audit.json) | 配置图关联与数量核验，不代表关卡已制作完成 |
| [重跑保护验证](verification.json) | 保留手工配置/Prefab编辑、拦截悬空资源及未交付关卡 |

已有文件共179份，其中79份是原项目图片就地引用，100份是本次新建的场景Prefab空骨架。待制作媒体没有用空PNG或假视频代替，正式台词仍需按对白配置补充；原稿叙事与引用已保留。
