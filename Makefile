.PHONY: setup test eval check scenarios stability export ci
setup: ; pip install -e '.[dev]'
scenarios: ; python3 eval/gen_scenarios.py
test: ; python3 -m pytest -q
check: ; python3 eval/check_hardcoding.py
eval: ; python3 -m eval.harness out && python3 -m eval.harness out_ho scenarios_heldout
stability: ; python3 -m eval.stability
export: ; python3 -m eval.export
ci: check test eval stability
