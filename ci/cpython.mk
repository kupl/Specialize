LOCAL_ROCQ := $(wildcard _opam/bin/rocq)
ROCQ ?= $(if $(LOCAL_ROCQ),$(LOCAL_ROCQ),rocq)
ifneq ($(LOCAL_ROCQ),)
export PATH := $(abspath _opam/bin):$(PATH)
endif

CPYTHON_PINNED_VERSION ?= 3.15.0b4
CPYTHON_PINNED_COMMIT ?= 0a6fa6274a6c0ab38758302e85e1625920dbd2ad
CPYTHON_GUARD_REPAIR ?= ci/patches/cpython-3.15.0b4-recursion-guards.patch

include Makefile

check-cpython-environment:
	$(PYTHON) -m ci.cpython_environment \
		--project-root . \
		--cpython-root $(CPYTHON_ROOT) \
		--expected-version $(CPYTHON_PINNED_VERSION) \
		--expected-commit $(CPYTHON_PINNED_COMMIT) \
		--require-source-clean

check-cpython-python-tests: check-cpython-environment
	CPYTHON_ROOT=$(abspath $(CPYTHON_ROOT)) $(PYTHON) -m unittest discover \
		-s tools/cpython_specialize/tests -p 'test_*.py'

check-cpython-fresh-specializations: check-cpython-environment
	$(PYTHON) -m ci.cpython_fresh_pipeline \
		--project-root . --cpython-root $(CPYTHON_ROOT) \
		--expected-version $(CPYTHON_PINNED_VERSION) \
		--expected-commit $(CPYTHON_PINNED_COMMIT)

check-cpython-repaired-source:
	$(PYTHON) -m ci.cpython_source_repair \
		--project-root . --cpython-root $(CPYTHON_ROOT) \
		--patch $(CPYTHON_GUARD_REPAIR) \
		--expected-version $(CPYTHON_PINNED_VERSION) \
		--expected-commit $(CPYTHON_PINNED_COMMIT)

check-cpython-fresh-repaired-specializations: check-cpython-repaired-source
	$(PYTHON) -m ci.cpython_fresh_pipeline \
		--project-root . --cpython-root $(CPYTHON_ROOT) \
		--expected-version $(CPYTHON_PINNED_VERSION) \
		--expected-commit $(CPYTHON_PINNED_COMMIT) \
		--expect-repaired-guards

check-cpython-repaired-runtime: check-cpython-repaired-source
	$(CPYTHON_ROOT)/python \
		tools/cpython_specialize/repro_recursion_failures.py \
		--expect guarded-equivalence

check-cpython-portable-guard-replay: check-cpython-environment
	$(PYTHON) -m ci.cpython_guard_replay \
		--report $(CPYTHON_GUARD_ANALYSIS_REPORT) \
		--project-root . --runtime-python $(CPYTHON_ROOT)/python

check-cpython-portable-research-evaluation:
	$(PYTHON) -m ci.cpython_research_evaluation \
		--config tools/cpython_specialize/research_evaluation_config.json \
		--expected tools/cpython_specialize/generated/evaluation/CPythonRQ1RQ2ResearchEvaluation.json \
		--project-root .

# Deterministic clean-checkout gate. Runtime A/B interpreter rebuilds remain a
# separate expensive job; this gate validates their immutable reports/hashes.
check-cpython-ci: check-cpython-environment
	$(MAKE) -f ci/cpython.mk check-cpython-python-tests \
		CPYTHON_ROOT=$(abspath $(CPYTHON_ROOT))
	$(MAKE) -f ci/cpython.mk check-cpython-fresh-specializations \
		CPYTHON_ROOT=$(abspath $(CPYTHON_ROOT))
	$(MAKE) -f ci/cpython.mk check-cpython-portable-guard-replay \
		CPYTHON_ROOT=$(abspath $(CPYTHON_ROOT))
	$(MAKE) -f ci/cpython.mk check-cpython-portable-research-evaluation

check-cpython-repaired-ci: check-cpython-repaired-source
	$(MAKE) -f ci/cpython.mk check-cpython-fresh-repaired-specializations \
		CPYTHON_ROOT=$(abspath $(CPYTHON_ROOT))
	$(MAKE) -f ci/cpython.mk check-cpython-repaired-runtime \
		CPYTHON_ROOT=$(abspath $(CPYTHON_ROOT))

.PHONY: check-cpython-environment check-cpython-python-tests \
	check-cpython-fresh-specializations \
	check-cpython-repaired-source \
	check-cpython-fresh-repaired-specializations \
	check-cpython-repaired-runtime check-cpython-repaired-ci \
	check-cpython-portable-guard-replay \
	check-cpython-portable-research-evaluation check-cpython-ci
