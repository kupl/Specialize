# Active TODO — CPython specialization prover

This file contains only unresolved work. Completed implementation plans and
milestone checklists were removed; their evidence remains in git history,
generated reports, and the README files.

## Current verified baseline

The current source-bound, fail-closed pipeline already provides:

- family-neutral `RuleIR -> MacroEffectIR -> ProofEffectIR` lowering;
- effect-directed obligation generation and the shared positive
  `conditional-dispatch-refinement` schema;
- stage-indexed, kernel-visible lower-obligation role witnesses bound to the
  canonical EffectIR bridge plan;
- helper, direct, and stateful semantic productions without leaf-template
  proof-selection authority;
- typed semantic capability scopes independent of renderer names;
- automatic adapter/blueprint construction from reviewed semantic atoms;
- source-bound generic-path, installer, action, exit, and effect receipts;
- common predicate semantics across guards, installers, and action assertions;
- kernel-checked positive and negative artifacts with fail-closed binding;
- proof-gated C suggestions for counterexample repair and maximal GuardIR/CEGIS
  relaxation, with source re-extraction and kernel-artifact binding;
- whole-inventory kernel audits for CPython 3.14, 3.15, and 3.16.

The latest audited inventories are 84/84 for CPython 3.14 and 91/91 for both
CPython 3.15 and 3.16. These are revision-specific receipts, not a claim that
arbitrary future CPython semantics require no review.

## Intentional human extension boundary

These are required inputs for genuinely new semantics, not bugs to hide with
name matching or a new opcode-specific template:

1. A new primitive helper or predicate needs a reviewed semantic contract:
   source binding, domain, result/exception/state meaning, Rocq interpretation,
   and agreement with the relevant generic operation.
2. A new observable effect needs an EffectIR meaning, observation boundary,
   atomic contract, Rocq state transition, and a soundness/bridge lemma that
   lifts its lower obligations into guarded fast/generic refinement or deopt
   preservation.
3. A genuinely new CPython DSL/C source form needs a source lowering rule. An
   unknown spelling or assertion remains unresolved and fails closed.

A new opcode that only recombines known atoms inside an existing semantic
capability should require none of these additions.

## P0 — Reduce the semantic trust boundary

- [ ] Expand source-bound C verification beyond compact-long
      add/subtract/multiply. Prioritize helpers selected by current proof plans,
      and require a content-addressed C/source receipt before upgrading a
      trusted helper contract to derived evidence.
- [ ] Mechanize the remaining compact-long frontier: `medium_value`,
      `medium_from_stwodigits`, object representation, allocation, and null/
      exception outcomes. Large-integer algorithms must remain separately
      scoped rather than being implied by the compact proof.
- [ ] Reduce manually reviewed generic family/model lemmas by verifying more of
      the guard-directed generic path against C semantics. Source-route hashes
      currently bind those lemmas but do not prove their Rocq interpretation.
- [ ] Add an explicit review workflow for changed contracts across CPython
      revisions: classify source-only drift, known-atom recomposition, changed
      primitive meaning, and changed observation boundary; require reapproval
      only for the latter two.

Completion requires a smaller assumption ledger. Merely renaming a trusted
contract, adding a source hash, or moving it into another catalog is not a
reduction.

## P0 — Extend observable state and deoptimization models

- [ ] Model allocation failure and exceptional stack/control-flow outcomes
      instead of excluding them from the compact helper profile.
- [ ] Model reference-count/ownership observations where they affect visible
      destruction or error behavior.
- [ ] Add a free-threaded profile with atomic cache load/store, memory ordering,
      invalidation, and retry semantics. The current GIL-sequential proof does
      not imply this profile.
- [ ] Cover tracing/profiling, signal handling, and tier-2/JIT observations, or
      keep each as an explicit profile exclusion with a machine-checked reason.
- [ ] Add a restoration-aware deopt schema for a guard that may run after a
      reversible state change. The current positive schema intentionally
      accepts only effect-free or already-restored guard-failure prefixes.

Completion requires Rocq state/observation definitions, lower typed
obligations, bridge lemmas, mutation tests, assumption-ledger entries, and a
kernel-checked positive or refutation example for each new effect class.

## P1 — Generalize lowering and intermediate proof bridges

- [ ] Move the remaining condition-shape/family-context predicate recognition
      from `normalize.py` into the shared typed predicate/source catalog.
      Unknown predicates must continue to fail closed.
- [ ] Extend structural source discovery so known semantic behavior can be
      recognized through verified body/dataflow evidence when helper names or
      wrapper structure change. Do not infer meaning from a function name or a
      partial substring match.
- [ ] Define and test a stable extension package for a new `EffectKind`: source
      lowering, semantic atom schema, obligation rule, renderer capability,
      Rocq model/bridge, fail-closed mutations, and TCB reporting.

Completion means a known semantic atom in a new composition reaches the kernel
without a new family/opcode branch, renderer-name scope, or complete-combination
whitelist.

## P1 — Evaluation and reproducibility still needed for the paper

- [ ] Build and run each current counterexample-repair and safe-relaxation C
      patch against the relevant CPython correctness tests and benchmarks.
      The current 23-patch bundle is proof-bound but intentionally remains
      `materialized-not-runtime-validated`; independent patches must not be
      composed without a new combined proof and runtime run.
- [ ] Run a preregistered post-development frozen held-out evaluation. Report
      positive transfer, concrete refutations, safe rejection, false
      acceptance, and manual semantic additions separately. Do not reuse the
      development inventory as held-out evidence.
- [ ] Measure extraction, EffectIR/goal synthesis, Rocq generation, kernel
      compilation, strict replay time, generated LOC, and manually reviewed
      semantic LOC on each audited revision.
- [ ] Publish golden proof-plan/assumption-set regression data and explicit
      compile-failure/timeout injection results for the final paper artifact.
- [ ] Provide a reproducible container or equivalent locked opam/CPython/CRIS
      environment and a CI recipe that performs source extraction, binding
      validation, kernel checking, and report replay.

## Non-goals unless the paper scope changes

- Inferring arbitrary C semantics from helper names.
- Treating a trusted contract as if Rocq had verified its C implementation.
- Proving free-threaded behavior from the GIL-sequential profile.
- Claiming unseen-version generalization from the 3.14/3.15/3.16 audits alone.
- Verifying trace fusion, loop transformation, or other non-conditional
  optimizations with the current single-dispatch proof schema.
