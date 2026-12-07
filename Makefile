# Common tasks for the translation workbench + benchmark.
# Usage: make <target>
PY := .venv/bin/python

.PHONY: setup test model-up model-down model-status bench-corpus bench-18b bench-7b report

setup:
	python3 -m venv .venv
	.venv/bin/python -m pip install -r requirements.txt

test:
	$(PY) -m unittest discover -s tests -v

model-up:            ## start all registry models (or MODEL=<key> for one)
	@if [ -n "$(MODEL)" ]; then ./scripts/model_ctl.sh start $(MODEL); \
	else for m in hy-mt1.5-1.8b hy-mt3-7b hy-mt3-1.8b qwen3.5-9b-judge; do ./scripts/model_ctl.sh start $$m; done; fi

model-down:          ## stop all registry models (or MODEL=<key>)
	@if [ -n "$(MODEL)" ]; then ./scripts/model_ctl.sh stop $(MODEL); \
	else for m in hy-mt1.5-1.8b hy-mt3-7b hy-mt3-1.8b qwen3.5-9b-judge; do ./scripts/model_ctl.sh stop $$m; done; fi

model-status:
	./scripts/model_ctl.sh status

model-mem:
	./scripts/model_ctl.sh mem

bench-corpus:
	$(PY) -m benchmark corpus

bench-18b:           ## re-run 1.8B vs 1.8B benchmark
	$(PY) -m benchmark run hy-mt1.5-1.8b hy-mt3-1.8b hy-mt3-1.8b-t015 \
		--out benchmark/results/2026-12-07_18b_vs_18b/results.json
	$(PY) -m benchmark judge hy-mt1.5-1.8b hy-mt3-1.8b \
		--results benchmark/results/2026-12-07_18b_vs_18b/results.json

bench-7b:            ## re-run 7B vs 1.8B benchmark
	$(PY) -m benchmark run hy-mt1.5-1.8b hy-mt3-7b hy-mt3-7b-t015 \
		--out benchmark/results/2026-12-07_hy-mt3-7b_vs_hy-mt1.5/results.json
	$(PY) -m benchmark judge hy-mt1.5-1.8b hy-mt3-7b \
		--results benchmark/results/2026-12-07_hy-mt3-7b_vs_hy-mt1.5/results.json

report:
	$(PY) -m benchmark report benchmark/results/$(RUN)/results.json
