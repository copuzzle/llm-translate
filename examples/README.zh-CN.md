[English](README.md) | **简体中文**

# 格式实例

新克隆不包含原书及本机缓存。请提供自己的输入并运行 init；仅在已备齐 books/ 本地数据时运行下面的实例命令。

此目录演示如何把书籍信息放入配置，而不是公共实现。可用 `templates/pdf.json`、`templates/epub.json`、`templates/markdown.json` 为任意新书创建项目。

| 配置 | 格式 | 展示的能力 |
|---|---|---|
| lawson.json | PDF | 按页原文旁路、章节标题、旧页译文缓存导入 |
| evals.json | EPUB | 术语、人工修订、参考文献保留、图注与代码中文阅读对照 |

实例引用 `books/` 下已迁入数据，新流程的 work/cache/output 放在各书 `workflow/` 子目录，与旧记录和成品分开。旧专用脚本已归档，不能再从 books 中调用。

```bash
.venv/bin/python -m booktranslate prepare examples/lawson.json
.venv/bin/python -m booktranslate import-cache examples/lawson.json --from books/lawson/work
.venv/bin/python -m booktranslate status examples/lawson.json

.venv/bin/python -m booktranslate prepare examples/evals.json
.venv/bin/python -m booktranslate import-cache examples/evals.json --from books/evals
.venv/bin/python -m booktranslate build examples/evals.json --preview
.venv/bin/python -m booktranslate audit examples/evals.json --preview
```

PDF 的历史原文通过 `pdf.text_source` 复用，导入仅按源文本匹配，不按页号强行套用。EPUB 的新提取覆盖更多零散文本和标签，因此任务计数与旧 manifest 不同；已有正文缓存仍可导入。人工 reviewed/overrides 由示例配置引用，不做不可见的全局术语替换。

旧副本是当时的快照，状态以新流程 status 为准。新管线生成的译稿不应假定与历史成品完全相同；历史成品仍在原 output 目录，未经覆盖。
