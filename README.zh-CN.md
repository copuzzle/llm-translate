**简体中文** | [English](README.md)

# PDF / EPUB / Markdown 翻译工作台

可指定目标语言的本地书籍翻译流程，以及可复用的翻译模型评测工作台。翻译按**输入格式**组织：新书通过项目配置接入，共用模型调用、缓存、断点续跑和检查入口；评测用于比较不同模型的质量、延迟与内存，为选型提供依据。

| 输入 | 工作方式 | 默认输出 |
|---|---|---|
| 有文字层的 PDF | 按页提取 → 翻译 → 目标语言排版 → 附原版图表页 | HTML + PDF |
| Markdown | 保护代码和链接 → 逐行翻译 → 回填 | Markdown |
| EPUB 2 / EPUB 3 | 发现 OPF 与阅读顺序 → 结构化提取 → 翻译 → 回填、保留资源 | EPUB，可选转换 PDF |

扫描 PDF 会列为待 OCR 页，当前不包含自动整书 OCR。仅支持无加密、可解析的 EPUB；复杂版式仍需人工验证。现有两本书是配置与缓存复用示例，公共流程不依赖它们。

## 环境与安装

- Python 3.11+，当前基线为 Python 3.13 / macOS ARM64。
- 模型运行时与权重放在 `$LLAMA_HOME`（默认 `$HOME/Documents/ChatGPT/llama`），不在本仓库；默认运行时为 llama.cpp b13043。
- PDF 排版依赖本机 Chrome；EPUB 转 PDF 依赖 Calibre；图内 OCR 辅助依赖 macOS Swift / Vision。

```bash
make setup
# 等价于：
# python3 -m venv .venv
# .venv/bin/python -m pip install -r requirements.txt
```

### 安装 llama.cpp 运行时（macOS ARM64）

`llama-b13043` 是 [ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp) 的 **b13043** 构建在本地的目录名，不是模型。预编译包来自官方 GitHub 的 [b13043 Release](https://github.com/ggml-org/llama.cpp/releases/tag/b13043)，Apple Silicon Mac 无需从源码编译。在本仓库根目录执行：

```bash
export LLAMA_HOME="${LLAMA_HOME:-$HOME/Documents/ChatGPT/llama}"
mkdir -p "$LLAMA_HOME/runtime"
curl --fail --location --retry 3 \
  https://github.com/ggml-org/llama.cpp/releases/download/b13043/llama-b13043-bin-macos-arm64.tar.gz \
  -o "$LLAMA_HOME/runtime/llama-b13043-bin-macos-arm64.tar.gz"
tar -xzf "$LLAMA_HOME/runtime/llama-b13043-bin-macos-arm64.tar.gz" \
  -C "$LLAMA_HOME/runtime"
"$LLAMA_HOME/runtime/llama-b13043/llama-server" --version
```

版本输出应包含 build `13043`、commit `6606b17dd`。请保留解压后的整个目录，包括 `.dylib` 动态库。启动脚本默认使用此处的 `llama-server`；如安装到其他位置，将 `LLAMA_SERVER` 设为可执行文件的绝对路径。该压缩包只包含推理运行时；启动模型前，还需单独获取 GGUF 权重，放到 `$LLAMA_HOME/models/`（或设置 `LLAMA_MODELS_DIR`）。此包仅适用于 macOS ARM64；其他平台需选择上游对应构建，并显式设置 `LLAMA_SERVER` 路径。

## 快速开始

先按[来源与运行环境](docs/来源与运行环境.md)下载 GGUF 权重，再启动书籍翻译的默认模型 Hy-MT3-7B（`:18266`）：

```bash
./scripts/model_ctl.sh start hy-mt3-7b
```

另一个终端：

```bash
.venv/bin/python -m booktranslate init '/absolute/path/book.epub' --project projects/my-book --title '书名·简体中文译稿'
.venv/bin/python -m booktranslate prepare projects/my-book/project.json
.venv/bin/python -m booktranslate status projects/my-book/project.json
.venv/bin/python -m booktranslate translate projects/my-book/project.json --limit 3
.venv/bin/python -m booktranslate build projects/my-book/project.json --preview
.venv/bin/python -m booktranslate audit projects/my-book/project.json --preview
```

PDF 用法相同，`init` 自动识别格式。去掉 `--limit` 翻译剩余内容；去掉 `--preview` 构建完整译稿。PDF 构建需要 Chrome；EPUB 转 PDF 使用 Calibre，可用 `python -m booktranslate export-pdf` 或 `scripts/epub_pdf.sh`。

## 模型管理

`benchmark/models.json` 是唯一的模型注册表（label / gguf / port / context / slots / kind / params）。`scripts/model_ctl.sh` 按注册表统一启停，不再需要手工拼 llama-server 参数：

```bash
./scripts/model_ctl.sh start <key>     # 启动
./scripts/model_ctl.sh stop <key>      # 按端口停止
./scripts/model_ctl.sh status          # 查看端口、文件大小、RSS/footprint
./scripts/model_ctl.sh mem [<key>...]  # 记录内存占用
make model-up MODEL=hy-mt3-7b          # 只启动一个（Makefile 等价入口）
```

| key | 角色 | 请求形态 | 端口 |
|---|---|---|---|
| `hy-mt3-7b` | 书籍翻译默认模型 | `chat` | 18266 |
| `hy-mt3-1.8b` | 同规模对照 | `chat` | 18268 |
| `qwen3.5-9b-judge` | 盲评裁判（默认） | `judge` / chat | 18267 |

`hy-mt3-7b-t015`、`hy-mt3-1.8b-t015` 是 temperature=0.15 的实验变体，与基座共用权重和端口，不能和基座同时启动。

⚠️ 一次只启动需要的服务。M2 Pro / 32GB 上同时常驻多个大模型会耗尽 Metal 显存，推理时报 `Compute error`（日志中为 `Insufficient Memory`），容易被误判成模型损坏。启动全部模型时用 `make model-up` 前先确认内存。

权重统一存放在 `$LLAMA_HOME/models/`（保持上游文件名；本机可用 `MANIFEST.json` 记录清单）；运行时在 `$LLAMA_HOME/runtime/llama-b13043/`。可用 `LLAMA_HOME`、`LLAMA_SERVER`、`LLAMA_MODELS_DIR` 覆盖路径，详见[来源与运行环境](docs/来源与运行环境.md)。

## 模型评测

评测语料固定为 40 段技术英文（16 短 / 16 中 / 8 长，附人工参考），以盲评为主要判据：中性裁判对 A/B 随机排序，两轮交换顺序，只统计两轮偏好一致的“一致胜出”。chrF / charBLEU / 术语保留只作记录——参考译文来自旧模型修订版，指标存在系统性偏差。

```bash
./scripts/model_ctl.sh start hy-mt3-1.8b
./scripts/model_ctl.sh start hy-mt3-7b

.venv/bin/python -m benchmark run hy-mt3-1.8b hy-mt3-7b \
  --out benchmark/results/my-run/results.json
./scripts/model_ctl.sh stop hy-mt3-1.8b
./scripts/model_ctl.sh stop hy-mt3-7b
./scripts/model_ctl.sh start qwen3.5-9b-judge
.venv/bin/python -m benchmark judge hy-mt3-1.8b hy-mt3-7b \
  --results benchmark/results/my-run/results.json
.venv/bin/python -m benchmark report benchmark/results/my-run/results.json
```

完整流程、新增模型接入和参数覆盖见[评测工作台](benchmark/README.zh-CN.md)，历史结论见[结果归档](benchmark/results/README.zh-CN.md)。

当前翻译服务：

- 翻译默认使用 Hy-MT3-7B chat；仅支持 OpenAI-compatible chat 服务。

## 文档

中英文指南见[文档索引](docs/README.zh-CN.md)。通过 `--target-language` 选择目标语言，默认 `zh-CN`。

- [使用文档](docs/使用文档.md)：统一命令、项目配置、缓存和排错。
- [PDF 流程](docs/PDF流程.md)：文字提取、扫描页处理、图表与分页。
- [Markdown 流程](docs/Markdown流程.md)：保守逐行翻译、代码与链接保护。
- [EPUB 流程](docs/EPUB流程.md)：OPF、导航、代码/公式/链接保护与结构检查。
- [架构与质量控制](docs/流程与质量控制.md)：公共模块、格式适配器、测试和限制。
- [历史来源与迁移](docs/来源与运行环境.md)：两次原实践的来源、运行环境和权重清单。
- [示例项目](examples/README.zh-CN.md)：迁入的两本书如何作为格式实例复用。
- [模型评测](benchmark/README.zh-CN.md)：可复用的翻译模型迭代评测；[结果归档](benchmark/results/README.zh-CN.md)。

## 项目结构

```text
booktranslate/        核心包：配置、缓存、模型请求、断点续跑
  formats/            PDF / EPUB 格式适配器（prepare/build/audit）
benchmark/            模型评测工作台：语料、运行器、指标、盲评裁判、内存测量
  models.json         模型注册表（新增模型只改这里）
  corpus/             固定评测语料（含人工参考）
  results/            历史评测结果 + 内存数据（归档，入 Git）
runtime/              本机运行环境记录（pip-freeze）与服务日志（不入 Git）
templates/            可复用的 PDF / EPUB 默认配置
projects/             新书项目，自行创建，默认不入 Git
examples/             两种格式的现有书籍配置示例
books/                已迁入的书籍数据、人工修订与历史成品
scripts/
  model_ctl.sh        模型服务统一管理（start/stop/status/mem）
  start_qwen35_chat.sh 历史脚本：Qwen3.5 Q4 下载与启动
  epub_pdf.sh         EPUB → PDF（Calibre）
  status.py           批量查看示例项目状态
archive/              原始脚本及被替换的专用脚本，只作历史追溯
provenance/           来源记录、迁移清单与验证记录
tests/                与书名无关的流程集成测试
docs/history/         旧版整理文档，非当前操作入口
pyproject.toml        包元数据、依赖与命令入口
Makefile              常用任务（setup/test/model-*/bench-*）
```

## 验证与备份

```bash
make test
# 等价于：.venv/bin/python -m unittest discover -s tests -v
```

测试使用临时生成的 PDF/EPUB/Markdown 和本地假模型服务，不调用真实模型。大型输入、缓存、输出、二进制及 `.venv` 被 Git 忽略；备份时需另外包含输入、项目配置、cache、人工修订、work 和 output，离线运行还需保存模型权重与运行时目录。

模型权重不放在本仓库，统一存在共享的 llama 目录 `$LLAMA_HOME/models/`（本机可用 `MANIFEST.json` 记录清单与来源）；本仓库只登记官方文件名，可用 `LLAMA_MODELS_DIR` 整体搬迁权重目录。

## Agent 开发与复用

开发入口见 [AGENTS.md](AGENTS.md)，模块职责见[架构说明](docs/architecture.md)，
行为约定见[翻译规格](docs/specs/translation.md)。其他 Agent 可加载
[booktranslate skill](skills/booktranslate/SKILL.md)，通过安装后的 CLI 调用。
`model.kind: "chat"` 可接 OpenAI-compatible 服务，同时配置 `url` 和 `name`；
默认使用 chat / hy-mt3-7b；仅支持 chat 服务。`TRANSLATE_WORKERS` 控制单次命令内并行度。
切换模型时使用独立 cache；同一项目不支持多进程并发写入。

## 指定输出语言

```bash
.venv/bin/python -m booktranslate init /absolute/path/book.epub --project projects/book-fr --target-language fr
.venv/bin/python -m booktranslate text '你好，世界！' --target-language en
```

已有项目可修改 project.json 的 `target_language`。支持 en、fr、de、es、ja、ko、ar、zh-CN、zh-TW 等语言标签，实际语言质量取决于模型。默认仍为 zh-CN；其他目标的 work/cache/output 使用语言子目录，切换语言不会静默复用另一种语言的译文。新目标需重新 prepare，并提供该目标语言的术语与人工修订。详见[多语言说明](docs/多语言.md)。

## 翻译指定 Markdown 文件

启动配置中的模型服务后执行（支持 `.md`、`.markdown`）：

```bash
python -m booktranslate init /absolute/path/article.md --project projects/article
python -m booktranslate prepare projects/article/project.json
TRANSLATE_WORKERS=4 python -m booktranslate translate projects/article/project.json
python -m booktranslate build projects/article/project.json
python -m booktranslate audit projects/article/project.json
```

译文位于 `projects/article/output/translated.md`。可编辑项目 JSON 的 `model`
选择服务；重复 translate 可断点续跑。源文件保持原位。
Markdown 使用保守的逐行模式，保留代码围栏、缩进代码、文件头 YAML、行内代码、
链接整体（包括标签）、HTML 标签和 URL。标题与列表前缀保留；复杂嵌套、表格、
HTML 块和数学公式尚无完整语法级保证，需人工检查。模型引入换行会阻止构建。

## 直接翻译一句话

无需创建项目（先启动对应模型服务）：

```bash
.venv/bin/python -m booktranslate text "Hello, world!"
# OpenAI-compatible chat 服务
.venv/bin/python -m booktranslate text "How does this work?" --kind chat --url http://127.0.0.1:18266/v1/chat/completions --model hy-mt3-7b
# Agent 获取 JSON
.venv/bin/python -m booktranslate text "Hello!" --json
```

stdout 仅输出所选目标语言的译文（默认 zh-CN）；`--json` 输出 `{"translation":"…"}`。
支持 `--timeout`（秒）、`TRANSLATE_URL` 及既有凭据环境变量；不创建缓存或项目文件。

## 在 macOS 上识别单张图片

在仓库根目录运行脚本。它使用 macOS Swift 和 Vision 在本地识别简体中文和英文。

```bash
./scripts/ocr_image.swift "/path/to/image.png"
./scripts/ocr_image.swift "/path/to/image.png" --json
./scripts/ocr_image.swift "/path/to/image.png" --output result.json
```

默认在标准输出打印纯文本。JSON 包含 `lines` 数组，未检测到文字时为空。使用 `--output` 写入新文件，已有路径会报错。
