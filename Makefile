# The project's own build. People, agents and GitHub all run these same commands. Needs: Lean (see core/lean-toolchain), Python 3.12+, requirements.txt
PY ?= python3
export PYTHONDONTWRITEBYTECODE = 1

.PHONY: check contracts core unit api proofs boundaries governance bugs release test-environment clean

check: boundaries governance proofs unit api          ## everything a change has to pass, cheapest first

core:                                                 ## the proved core, as a program
	@cd core && lake build core

contracts:                                            ## do the promises make sense to Lean? Needs no code yet
	@cd core && lake build Shop.Contracts

boundaries:                                           ## the shell keeps to architecture.toml
	@$(PY) checks/boundaries.py

governance:                                           ## laws, rules, contracts: all connected
	@$(PY) checks/governance.py

proofs:                                               ## the core keeps its promises
	@$(PY) checks/proofs.py

unit:                                                 ## the shell's own small parts
	@$(PY) -m pytest -q tests/unit

api: core                                             ## the running shop, over HTTP: scenarios, bad requests, leaks
	@$(PY) -m behave -q --no-capture --no-snippets features
	@$(PY) -m pytest -q tests/api

bugs: core                                            ## plants bugs and sees who notices. Reports, never blocks
	@$(PY) checks/planted_bugs.py

release: core                                         ## what gets deployed, in dist/
	@$(PY) deploy/release.py

test-environment: release                             ## deploys dist/ over the data of the version before, and tests it there
	@$(PY) deploy/test_environment.py

clean:
	rm -rf dist core/.lake .pytest_cache .hypothesis
