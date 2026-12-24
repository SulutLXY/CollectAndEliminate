# UI PNG 与背景 JPG

本轮对统一 UI 目录、共享角色立绘/表情和玩法 HUD 共 172 张 PNG 做无损压缩。六张场景背景（主页、关卡列表、收藏室、仓库、餐馆、直播客厅）改为 JPG，原尺寸、UUID、SpriteFrame、九宫格及页面绑定保留。透明控件继续使用 PNG。

总计 27,753,800 → 16,450,015 字节，减少 40.73%。PNG 逐张验证解码后的 RGBA 像素完全一致；JPG 为有损压缩，六张背景均通过 PSNR≥32 dB 的原图对比。直播客厅原图约 0.22% 的边缘像素带轻微半透明，转换 JPG 时保留其 RGB，去掉无用途的边缘 alpha。

用户指定 Photoshop 8 档（High）。本机未安装 Photoshop，实际采用 Pillow `quality='high'` 的 Photoshop High 兼容量化表，优化编码、非渐进 JPEG；没有把 PS 的 0–12 档简单当作 libjpeg 的 0–100 数值，也不声明为 Photoshop 原生导出或字节完全相同。预设来源为 [Pillow JpegPresets 文档](https://pillow.readthedocs.io/en/stable/reference/JpegPresets.html)。脚本逐张校验输出 JPEG 的量化表与预设一致。

`configs/assets/image-formats.json` 记录六张背景的旧 PNG 到新 JPG 的映射和质量策略；UI 资源目录及重绘清单已同步新后缀。后续导入/重绘调用 `compress_ui_images.save_runtime_image()`；必须从原始无损源图输出 JPEG，避免反复转码已有 JPG。

完整逐文件体积、UUID、尺寸及背景 PSNR 见 `docs/generated/image-compression.json`。本机原文件备份在 `.tmp/image-compression-originals/`。执行 `python tools/compress_ui_images.py --verify` 检查已交付文件；脚本默认防止重复覆盖，后续修改应使用对应源图和保存函数重新导出。

Web/抖音构建与浏览器资源加载用于运行验证。旧 PSD 逐 PNG 无损母版对照不适用于已转成有损 JPG 的运行背景；原始无损源资料继续保留。
