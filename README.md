# CRIS-examples
This repository contains examples from CRIS.
## Build
Requirement: opam (>=2.0.0), Coq 8.20.0
- clone its submodules
```
git submodule init
git submodule update
```
- Install dependencies with opam
```
./configure
```
- Build CRIS and the examples
```
make -j4
```

## CPython specialization template prover

The current pinned research baseline is CPython 3.15.0b4. The implementation is
a source-bound, fail-closed proof-schema framework that emits kernel-checked
conditional refinement or refutation certificates under explicit semantic
contracts. It is not a fully automatic end-to-end verifier of arbitrary
CPython C semantics.

The extractor discovers all 91 specialization family members and uniquely
matches all 91 rules without opcode-name proof dispatch. Rocq accepts positive
refinement proofs for 89 rules and known-schema witnesses for two failure
regions. Complete pinned-inventory coverage is not evidence of unseen-version
generalization. Generic/helper agreement, some cache-location stability facts,
allocation, and free-threaded behavior remain trusted or profile-excluded as
recorded in each plan and assumption ledger.

Production selection is now performed by one family-neutral typed layout
grammar and three typed-effect productions: reviewed-helper, direct, and
stateful transition.  The old family leaf matcher has no production authority.
After a production has established complete typed evidence, 49 compact
renderer terminals (2 helper, 11 direct, 36 structural) project only the small
constructor parameters needed by an existing Rocq backend.  They contain no
copied guard, action, runtime-effect, stack/cache-layout, or proof-schema
profile.

All direct and stateful source facts bind through one reviewed atomic catalog.
Its 1,185 materialized entries are instances of 27 parameterized semantic
schemas, so repeated scope, protocol, offset, role, and effect values are
arguments rather than duplicated semantic records.  The pipeline lowers a
rule to `TypedLayoutIR`, canonical whole-macro `MacroEffectIR`, and name-erased
`ProofEffectIR`, creates typed proof
obligations, checks exact atomic coverage, assembles the helper/direct contract
or stateful `StructuralProofBlueprint`, renders the Rocq instance, and submits
it to the kernel. Unknown atoms and source drift fail closed without falling
back to a leaf adapter.

`MacroEffectIR` composes action, cleanup, guard, and auxiliary members into one
symbolic stack transition and typed cache-read footprint.  A consuming action
and a retained action followed by cleanup therefore share one semantic effect,
while their source layouts remain separate content-addressed witnesses.  The
46 direct/stateful renderer capabilities refer to 44 typed semantic scopes;
no atomic contract is scoped by a renderer name.

### How a CPython rule becomes a proof

The proof pipeline separates facts extracted from CPython from semantic facts
that require review:

```text
CPython source
  -> RuleIR                  macro members, guards, exits, calls, stack/cache
  -> MacroEffectIR           whole-macro stack/cache composition
  -> ProofEffectIR           typed G/F/Gen/D/ActionDomain and stateful effects
  -> proof obligations       only the obligations required by those effects
  -> GoalDirectedProof       selected schema + concrete obligations
  -> CapabilityBridgePlan    group any selected lower-effect conjunction
  -> semantic binding        source evidence + contracts + reviewed Rocq lemmas
  -> generated Rocq + kernel check
```

For a positive specialization, the common logical shape is:

```text
conditional-dispatch-refinement
|-- guard-sufficiency
|   `-- selected action-domain/installer obligations
|-- fast-generic-agreement
|   `-- selected action/stack/cache/counter/frame/exception/selector obligations
`-- effect-free-deopt
    `-- no observable un-restored effect before the failing guard
```

`EffectIR` is not itself a proof.  It determines the concrete guard `G`, fast
transition `F`, relevant generic path `Gen`, deoptimization transition `D`, and
the lower obligations required for this rule.  Generated code fills a
pre-proved Rocq schema with source-derived facts and reviewed semantic lemmas.
Every selected obligation must be discharged; a missing predicate meaning,
helper/state contract, generic-model lemma, or renderer/model bridge leaves the
plan `open` or `unsupported` rather than inserting an admitted proof.

The bridge step has no CALL/cache/iterator combination table.  Known lower
obligations are parameters of one conjunction bridge, are grouped under
`guard-sufficiency`, `fast-generic-agreement`, or `effect-free-deopt`, and are
then assembled by `CPythonEffectBridges`.  The exact selected roles are emitted
as stage-indexed Rocq lists (`GuardStage`, `FastStage`, or `DeoptStage`), and a
dependent `StageEvidence` value contains one kernel-checked proof node for each
list entry.  A cache obligation cannot be moved into the guard bundle, and a
required evidence node cannot be deleted, without a Rocq type error.  The
bridge-plan hashes additionally bind those kernel-visible lists back to the
canonical EffectIR goal, so adding, removing, or changing a role also fails
source/report validation.

This typed witness records which lower roles contributed to each middle-stage
proof; it does not replace the substantive family/model lemma used to prove
that stage.  Cache, counter, frame, exception, selector, action, and stack
meaning is still established by the corresponding reviewed semantic model and
its generated source binding.

The shared top-level Rocq theorem performs a case split on `G`: a guard hit
uses guarded fast/generic refinement, and a guard miss uses deoptimization
preservation.  Intermediate model lemmas do the substantive work of turning
helper, stack, cache, call, iterator, exception, and selector facts into those
three premises.  A new opcode composed only of known atoms reuses these lemmas
automatically.  Human review is required only for genuinely new primitive
meaning (for example a native helper or predicate), a new observable effect
and Rocq state/model bridge, or source syntax that the extractor cannot yet
lower.  The active, unresolved work is tracked in [`TODO.md`](TODO.md).

### Proof-gated C source suggestions

The same evidence can drive bounded C-source repair.  A verification-failure
witness is classified against the extracted rule, candidate guards are drawn
from the existing source guard catalog, and only a candidate with matching
Rocq kernel evidence is materialized.  Guard weakening uses the finite
`GuardIR` lattice and a common CEGIS search; only maximal safe candidates from
a complete frontier become patches.  An `open` candidate is never treated as
safe.

The current CPython 3.15.0b4 run regenerated the 91-rule inventory with the
current extractor, reproduced 89 refinements and two failure regions, ran 205
guard-lattice searches, and emitted a proof-bound bundle containing two
counterexample repairs and 21 maximal safe relaxations.  The review artifacts
are in
[`current_guard_source_suggestions`](tools/cpython_specialize/generated/evaluation/current_guard_source_suggestions/README.md).
The two repairs insert `_CHECK_RECURSION_REMAINING` before Python frame entry in
`CALL_EX_PY` and `CALL_KW_BOUND_METHOD`.  Relaxations include exact-to-subtype,
compactness removal, selector-conjunct deletion, and the one-frame recursion
threshold change `<= 1` to `<= 0`.

No patch is automatically applied.  Each manifest remains
`materialized-not-runtime-validated`, requires runtime evaluation, and is not
marked upstream-ready.  A frozen report whose source-rule/IR binding predates
the current extractor fails closed and must be regenerated before it can emit
new C patches.

The same pipeline was audited against three independent source revisions.
CPython 3.14 commit `8ece4da730f21e7fb1bf1f14fb0c66ba7f7cec9d`
completed 84/84 extraction, unique typed matching, and Rocq kernel checks (83
refinements plus one refutation). CPython 3.15 commit
`10c48a93598883bc8882909f9d5f56f99f9d2c38` completed 91/91 (89
refinements plus two refutations). CPython 3.16 commit
`cd98657f0a8767e44c1db40dadedb5e278f7bdac` completed 91/91 (89
refinements plus two refutations). These results establish reuse across those
revisions, while new helper meanings, observable stateful effects, or Rocq
state spaces remain explicit human-reviewed extension points.

For a new native helper, a human still supplies a versioned semantic contract:
the exact source binding, operation and value domain, guard/assertion and stack
requirements, plus its Rocq meaning and generic-agreement witness. Stateful
CALL/cache/iterator/control behavior similarly needs reviewed atomic meanings,
an observation model, and Rocq soundness lemmas when it introduces genuinely
new semantics. Extracted generic-path evidence binds the source route to these
lemmas; it does not synthesize the Rocq family/model meaning itself. The system
does not guess those meanings from C names. A new
source spelling or composition made only from known atoms inside an existing
renderer capability is assembled automatically; it does not require a new
opcode/family profile.

The covered slice currently includes pure binary operations, exact-sequence
unpacking, exact-value truthiness and comparison, direct and hybrid subscripting,
`LOAD_GLOBAL`, the four direct-cache `LOAD_ATTR` variants, callable
`LOAD_ATTR_PROPERTY`/`LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN` frame entry, and five
method/nondescriptor `LOAD_ATTR` cache profiles, and two class/metaclass
`LOAD_ATTR` descriptor-cache profiles, plus the three `STORE_ATTR` slot,
managed-inline, and materialized-dict-hint mutation profiles.  The
covered call slice additionally includes direct/bound-method and exact/general
Python-function frame entry, positional general non-Python vectorcall, Python
and non-Python keyword calls, non-Python `CALL_FUNCTION_EX`, and exact
`PyCFunction` FASTCALL with and without keywords, the four exact method-
descriptor calling conventions, exact builtin `type`/`str`/`tuple` one-argument
calls, and the fixed-purpose `CALL_BUILTIN_O`/`CALL_LEN` paths, plus the
two structurally detected missing-recursion-guard failure regions in
`CALL_KW_BOUND_METHOD` and `CALL_EX_PY`. The covered control slice also
includes both backward-jump variants, both RESUME maintenance variants, and
all three ordered `SEND` routes. Both ordered `GET_ITER` marker routes and all
five tagged/NULL-marker `FOR_ITER` dispatch routes are structural templates as
well. Both exact-string unicode-add routes are structural too; the in-place
route is observed through the installer-certified following `STORE_FAST`.
The descriptor-driven `BINARY_OP_EXTEND` route is also structural, with its
approved 40-row descriptor table bound by a semantic digest.
`TO_BOOL_ALWAYS_TRUE` is structural as well: the template joins the three
truth-slot exclusions, validated nonzero type-version write, two-word cache
read, runtime version guard, `True` replacement, and recursive invalidation
evidence while retaining the version-stability premise as an explicit hybrid
contract. Both `LOAD_SUPER_ATTR` variants are structural too. Their template
joins compiler lowering, installer selection, generic and specialized runtime
paths, and descriptor behavior; the METHOD variant is compared at the
compiler-certified following `CALL`/`CALL_KW` boundary because its immediate
raw stack shape can legitimately differ. The remaining fixed-purpose CALL
routes are structural as well: builtin-class, isinstance, and list-append
preserve result, heap, external-call, and periodic observations, while cached
alloc/init verifies the type-version producer/consumer path through object
allocation, Python `__init__` frame entry, and the cleanup shim. The
attribute templates join execution rules to cache-construction and recursive
type/function-version invalidation evidence.  Their generic and specialized
models retain descriptor calls, Python-call arguments, and user-code effects.

```sh
make check-cpython-template-inventory \
  CPYTHON_ROOT=/path/to/cpython-3.15.0b4
```

The machine-readable result is written to
`tools/cpython_specialize/generated/CPython315TemplateInventory.json`.  Use
`make check-cpython-template-prover` for the strict report containing only the
rules selected by a unique structural template match.  Both commands compile
the generated Rocq modules and the corresponding CRIS contextual-refinement
targets.  Every run embeds a deterministic `RunManifest` binding the CPython,
template, contract, proof-profile, CRIS, Rocq, and Python identities.  Each
kernel-accepted positive or negative plan records SHA-256 hashes for its
generated Rocq source and accepted `.vo` artifact.  Positive plans additionally
bind the full NSIR, source rule, guards, macro parts, fast action, contracts,
source evidence, observation profile, and normalized refinement theorem to a
versioned evidence bundle.  Negative plans bind the witness theorem, explicit
state predicate, differing observations, and `bug_classification: false` in a
separate bundle.  An independent fail-closed validator recomputes these bindings
from the generated source and rejects impossible status combinations, semantic
drift, `proved` without kernel acceptance, or a failure-region result without a
validated negative witness.

Standalone manifests are written to
`CPython315TemplateRunManifest.json` and
`CPython315TemplateInventoryRunManifest.json`. Each report also embeds a
deterministic ten-component TCB inventory covering the CPython analyzer, custom
verifier, template and contract registries, selected contracts, proof profile,
observation boundary, CRIS framework, Rocq kernel, and Python runtime. Standalone
copies are stored in `CPython315TemplateTCB.json` and
`CPython315TemplateInventoryTCB.json`. Replay a report from source through the
kernel-checked `.vo` artifacts with:

```sh
make replay-cpython-template-inventory \
  CPYTHON_ROOT=/path/to/cpython-3.15.0b4
```

### Generality and template-independent effect pilot

The historical generality work added manifest-bound frozen-mode, typed-effect,
meta-template, cache-contract, and minimality artifacts. Recompute their internal bindings and
kernel artifact hashes with:

```sh
make check-cpython-todo3-artifacts \
  CPYTHON_ROOT=/path/to/cpython-3.15.0b4
```

The pre-refactor analysis counted 38 instantiated family templates, including
11 singletons, and 51 provenance-free normalized contract bundles. Those
counts are retained as historical minimality measurements, not as production
proof-selection units. The current production grammar has three semantic
productions; its 49 renderer terminals only route an already selected and
atomically bound transition to a concrete Rocq model. Four family-neutral Rocq
meta-templates remain useful historical composition measurements, but they do
not select the current `GoalDirectedProof`.

The sealed typed-effect solver has no CALL/LOAD opcode identities, known
negative-template ID, fixed recursion witness, or known-failure table. From
source-derived effects it analyzes three CALL and seventeen LOAD rules. It
reconstructs 61 SAT/UNSAT results, including 39/39 concrete abstract-state
witnesses for modeled LOAD guard deletions and the two missing frame-entry
safety failures, and kernel-checks 65 original/repair certificates. These are
finite typed-effect models bound to source operands and cache fields; they are
not executions of concrete CPython heap objects.

For the thirteen `LOAD_ATTR` rules, cache correctness is reduced to a minimal
installer invariant containing version snapshot, location provenance, layout
validity, and consumed descriptor classification. The pinned GIL-sequential
sources bind 27 relevant functions and all 34 writes to the observed
type/key-version, inline-layout, value-location, and name-to-index fields.
Shared-key append is classified as preserving existing indices; same-name
writes revalidate the location, while deletion, layout replacement, and type
mutation make a location/layout/version guard fail. Source-installed
`INSTANCE_VALUE` and `SLOT` inputs no longer accept a caller-provided
`type_version_layout_contract`; two derivation theorems and nine mutation
classes are kernel-linked in the 24-theorem cache certificate. Cached-result
agreement with generic attribute lookup remains a separate trusted action
contract, and free-threaded memory ordering remains explicitly excluded.

The generated reports are:

- `CPython315TemplateGenerality.{json,md}`
- `CPython315MetaTemplates.{json,md}`
- `effect_pilot/CPython315Effect*.json`
- `CPython315LoadAttrCacheContracts.{json,md}`
- `CPython315TemplateMinimality.{json,md}`

The post-development RQ3/held-out experiments are intentionally not rerun by
these targets and support no new transfer or false-acceptance claim.

### Common atomic-contract catalog

Stateful, direct, and SourceEffect primitive meanings now come from one
content-addressed `AtomicContractCatalog` in
`tools/cpython_specialize/reviewed_atomic_catalog.json`.  Stateful and direct
atoms share entries inside typed semantic capability scopes; source call patterns,
non-call effects, and def-use classifications are entries in the same object.
The production proof-plan and Rocq APIs accept one `atomic_contract_catalog`
argument and expose no stateful/direct leaf-contract collection.  Family
modules retain only source-layout/model renderer capabilities.  Missing,
duplicate, or identity-drifted entries fail closed.
