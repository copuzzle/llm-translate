[English](README.md) | **简体中文**

# 模型评测工作台（benchmark）

可复用的翻译模型迭代评测工具：语料固定、配置驱动、盲评消除位置偏差、结果+内存归档。

## 快速开始

```bash
# 0) 启动被测模型（注册表在 models.json）
./scripts/model_ctl.sh start hy-mt3-1.8b
./scripts/model_ctl.sh start hy-mt3-7b

# 1) 默认直接使用已入库的 corpus/testset.jsonl
# 可选重建需本机 books/* 缓存：.venv/bin/python -m benchmark corpus

# 2) 跑译文 + 延迟
.venv/bin/python -m benchmark run hy-mt3-1.8b hy-mt3-7b --out benchmark/results/my-run/results.json

# 3) 释放翻译模型内存，启动裁判
./scripts/model_ctl.sh stop hy-mt3-1.8b
./scripts/model_ctl.sh stop hy-mt3-7b
./scripts/model_ctl.sh start qwen3.5-9b-judge
# 两轮交换顺序，只统计一致偏好
.venv/bin/python -m benchmark judge hy-mt3-1.8b hy-mt3-7b --results benchmark/results/my-run/results.json

# 4) 汇总报告
.venv/bin/python -m benchmark report benchmark/results/my-run/results.json

# 5) 可选：记录正在运行的翻译模型内存（须在第 3 步停止它们之前执行）
.venv/bin/python -m benchmark mem hy-mt3-1.8b hy-mt3-7b
```

## 接入一个新模型（迭代新模型时只做这三步）

1. 把权重放进共享 llama 目录 `../llama/models/`（**保持上游官方文件名**），在 `models.json` 增加一项
   （label/gguf/port/context/kind/params）；`gguf` 只写文件名，目录由 `LLAMA_MODELS_DIR` 决定。
2. `./scripts/model_ctl.sh start <新key>` 启动。
3. 跑上面第 2–4 步，与基线（如 `hy-mt3-1.8b`）对比。

国内从 ModelScope 下载（比 HF 快，支持断点续传）：

```bash
cd ~/Documents/ChatGPT/llama/models
curl -L -C - -o Qwen3.5-9B-Q5_K_M.gguf \
  https://modelscope.cn/models/unsloth/Qwen3.5-9B-GGUF/resolve/master/Qwen3.5-9B-Q5_K_M.gguf
shasum -a 256 Qwen3.5-9B-Q5_K_M.gguf   # 与站点 X-Linked-Etag 对照
```

`kind` 支持以下用途：
- `chat`：`/v1/chat/completions`（Hy-MT3 等 chat 模板模型）
- `judge`：同样是 chat 请求，但走 `/v1/chat/completions` 且由 `benchmark/judge.py` 调用。
  思考开关写在注册表里：Qwen3.5 用 `"chat_template_kwargs": {"enable_thinking": false}`（走 chat 模板参数）。

## 评测方法要点

⚠️ **一次只跑必要的 server**：M2 Pro / 32GB 上同时常驻 5 个大模型会耗尽 Metal 显存，
推理时报 `Compute error`（日志里是 `Insufficient Memory`），容易误判成模型损坏。
`make model-up` 会启全部，内存不够时用 `MODEL=<key>` 单个启。

- **语料**：40 段技术英文 + 人工参考，`corpus/testset.jsonl`（重建需要本地原缓存，CLI 不提供 seed 参数）。
- **指标**：chrF / charBLEU / 术语保留 / 长度比 / 延迟。
  ⚠️ 参考译文来自旧模型修订版，chrF/BLEU 有系统性偏差；术语保留把"LLM→大语言模型"
  合法翻译计为丢失。**以盲评（judge）为主要判据，其余仅供记录。**
- **盲评**：中性裁判（默认 Qwen3.5-9B，Q5_K_M，关闭思考）对 A/B 随机排序判优劣，两轮交换顺序，
  只统计两轮都偏好同一模型的"一致胜出"，减少位置偏差，但不能消除裁判偏差或证明人工级质量。

## 结果归档

每次评测在 `results/<run-id>/` 下保存 `results.json`（逐段译文+延迟）、
`judge_verdicts.json`（盲评明细）、`summary.json`（汇总）。每次使用新的 run-id，不覆盖历史证据。历史结论见 [结果归档](results/README.zh-CN.md)。

`make bench-compare RUN=new-run-id` 比较 Hy-MT3-1.8B 与 Hy-MT3-7B，需预先启动所需服务；目标目录已存在时拒绝覆盖。
