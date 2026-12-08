[English](en/epub.md) | [文档索引](README.zh-CN.md)

# EPUB 输入流程

## 适用范围与包发现

面向可解析、无加密的 EPUB 2/3。先读取 `META-INF/container.xml` 查找 OPF，再按 OPF manifest 发现 XHTML、NCX、EPUB 3 nav，并读取 spine 的阅读顺序。不假定 OPF 位于根目录，不假定存在 toc.ncx、stylesheet.css 或固定章节文件名。

```text
EPUB → container / OPF / spine
     → 正文块、零散文本、目录/链接标签、可选代码阅读对照
     → 翻译缓存与保护标记检查
     → 回填 XHTML / NCX / 元数据，保留原资产
     → EPUB → 结构审计 → 可选 Calibre PDF → 视觉审查
```

## 提取与保护规则

正文按段落、标题、列表项、表格单元格等最末层块翻译。嵌套块之外的直接文本另建任务，覆盖混合内容和导航标签。普通强调等内联样式可能在块级回填中展平；不追求逐标签复刻所有排版。

代码、公式、SVG、链接、脚注上标和显式 `translate="no"` 内容保留结构，用 ZXQ000QXZ 形式的标记承载。翻译前后检查标记计数，再回填原内容。链接显示文字另行翻译，URL 与锚点保持；原索引锚点继续可达。

`epub` 字段：

| 配置 | 默认值 | 作用 |
|---|---|---|
| preserve_documents | [] | 文档包路径正则表达式；保留匹配文档正文，标题仍可翻译，例如参考文献 |
| localize_references | true | 将 Chapter/Figure/Table/Example 的数字引用显示为中文 |
| example_notes | false | 从代码块中的 Python 字符串、注释或非 Python 示例抽取自然语言，另附中文阅读对照 |

`figure_notes` 为可选的图片文件名 → 中文说明字典，不替换原图。存在同名图片时应先检查映射是否歧义。附注仅为译者辅助，不能冒充原书正文。

可选图内 OCR：

```bash
swift scripts/ocr.swift '/absolute/path/png-directory' > figure-ocr.json
```

该脚本仅识别 PNG 中的英文，不自动翻译、不修改图像。将校对后的中文解释写入 figure_notes，再 build。

## 构建与审计

build 会更新 OPF 标题与语言、保留原 spine、写回翻译后的 NCX/nav，独立加入中文样式和机器译稿说明。mimetype 位于 ZIP 第一项且不压缩；原图、字体等资源按原路径保留。翻译缺失时只允许预览构建。

audit 核对：

- pre、code、math、svg 的数量和文字序列。
- 原有 ID 锚点是否丢失、是否残留保护标记。
- XHTML/NCX 的内部链接、图片目标和片段锚点。
- 图片、SVG 与字体资产字节是否变化。
- 译文数字变化，单独输出 numeric-review.json 供人工复核。

检查通过仍不能证明引用语义位置正确、所有样式/资源依赖均符合 EPUB 标准，或完全没有漏译。当前审计不是 EPUBCheck 的替代品，也没有处理 DRM、复杂脚本内容、所有媒体叠加规范或自动修复非法 XHTML。PDF 版另需查看长表格、代码换行、脚注和公式；EPUB 本身通过审计不代表 PDF 版面正确。
