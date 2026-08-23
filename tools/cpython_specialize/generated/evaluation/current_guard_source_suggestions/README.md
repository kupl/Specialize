# Current proof-bound C source suggestions

This directory was materialized from CPython 3.15.0b4 commit
`0a6fa6274a6c0ab38758302e85e1625920dbd2ad` after regenerating the complete
91-rule proof inventory and guard analysis with the current extractor and Rocq
backend.

The bundle contains two counterexample repairs and 21 maximal kernel-proved
guard relaxations.  Each `.patch` is independent and is paired with a manifest
that binds the exact source revision, source-rule extraction, GuardIR
candidate, Rocq theorem, kernel artifact, and patch hash.  `index.json` binds
all 23 suggestions into one content-addressed bundle.

The counterexample search classified both `CALL_EX_PY` and
`CALL_KW_BOUND_METHOD` as `missing-state-guard`.  It enumerated four bounded
candidates: two existing-guard insertions were source-reextracted,
kernel-proved, and materialized here; two conservative new-deopt candidates
remain `proof-required` and were not published as patches.  The search ID was
`30e828179ea67b48c7d74df0a52ff0f38481222c3561b76260b61529a207db01`.

The GuardIR analysis ran 205 CEGIS searches.  Of these, 175 had a complete
finite-lattice frontier and 30 retained an open obligation.  The materializer
published only the 21 maximal safe relaxations selected from complete
frontiers.

These are review candidates, not automatically applied fixes.  Every manifest
has `runtime_evaluation_required: true` and `upstream_ready: false`.  Patches
that touch the same source region must not be composed without a new combined
extraction, proof, and runtime validation run.
