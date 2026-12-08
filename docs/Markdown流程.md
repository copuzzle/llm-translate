[English](en/markdown.md) | [文档索引](README.zh-CN.md)

# Markdown 输入流程

[English](en/markdown.md) | [文档索引](README.zh-CN.md)

UTF-8 `.md`、`.markdown` 使用相同的 init / prepare / translate / build / audit 命令。
输出为 `output/translated.md`，预览为 `preview.md`；原文保持不变，重复 translate 可续跑。

采用保守逐行处理：代码围栏、缩进代码、文件头 YAML、引用定义、空行与分隔线直接保留。
行内代码、链接和图片整体（包括标签）、HTML 标签及 URL 使用保护标记；标题、列表前缀和原换行单独回填。
与 EPUB 不同，Markdown 链接标签不翻译。

尚未实现完整 CommonMark/GFM 解析。复杂嵌套、表格、HTML 块及数学公式需人工检查。
模型引入换行会阻止构建；完整构建拒绝缺译文，预览保留未译原文。
审计比较输出与保护回填结果，不代表翻译准确性。
