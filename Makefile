# Common tasks for the translation workbench + benchmark.
# Usage: make <target>
PY := .venv/bin/python

.PHONY: setup test model-up model-down model-status bench-corpus bench-compare report

setup:
	python3 -m venv .venv
	.venv/bin/python -m pip install -r requirements.txt

test:
	$(PY) -m unittest discover -s tests -v

model-up:            ## start all registry models (or MODEL=<key> for one)
	@if [ -n "$(MODEL)" ]; then ./scripts/model_ctl.sh start $(MODEL); \
	else for m in hy-mt3-7b hy-mt3-1.8b qwen3.5-9b-judge; do ./scripts/model_ctl.sh start $$m; done; fi

model-down:          ## stop all registry models (or MODEL=<key>)
	@if [ -n "$(MODEL)" ]; then ./scripts/model_ctl.sh stop $(MODEL); \
	else for m in hy-mt3-7b hy-mt3-1.8b qwen3.5-9b-judge; do ./scripts/model_ctl.sh stop $$m; done; fi

model-status:
	./scripts/model_ctl.sh status

model-mem:
	./scripts/model_ctl.sh mem

bench-corpus:
	$(PY) -m benchmark corpus

# Set RUN to a fresh name; never overwrite archived experimental evidence.
bench-compare:
	@test -n "$(RUN)" || { echo 'Set RUN=<new-run-id>'; exit 2; }
	@test ! -e "benchmark/results/$(RUN)" || { echo 'Choose a new RUN; output already exists'; exit 2; }
	$(PY) -m benchmark run hy-mt3-1.8b hy-mt3-7b \
		--out benchmark/results/$(RUN)/results.json
	$(PY) -m benchmark judge hy-mt3-1.8b hy-mt3-7b \
		--results benchmark/results/$(RUN)/results.json

report:
	$(PY) -m benchmark report benchmark/results/$(RUN)/results.json
