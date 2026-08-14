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

For reviewed pure-binary helpers, the extraction adapter is now synthesized
before the legacy leaf matcher. A human supplies a versioned helper semantic
contract: the exact C helper binding, semantic operation and value domain,
expected guards/assertions and stack protocol, plus the Rocq helper and generic-
agreement witnesses. The system then lowers the extracted rule to name-erased
`ProofEffectIR`, builds typed `AdapterEffectIR`, checks guard, action, cleanup,
exit and deopt compatibility, creates the proof obligations, renders the Rocq
instance, and submits it to the kernel. It never infers semantics from a helper
name. Missing contracts remain open; a known contract whose source effects have
drifted is rejected without falling back to a leaf adapter.

The pinned inventory currently uses automatically synthesized extraction
adapters for 49 rules. Three are the reviewed pure-helper paths
`BINARY_OP_{ADD,MULTIPLY,SUBTRACT}_INT`; the other 46 are all 25 CALL rules and
21 cache/construction-backed rules (attribute/global/store caches, hybrid
getitem, descriptor extension, and always-true type-version caching). A
synthetic renamed family/helper test has no matching leaf template and still
kernel-checks from the supplied helper contract, demonstrating that
opcode/family spelling is not the selection key.

CALL/cache synthesis consumes a content-addressed `StructuralAdapterContract`.
Selection uses the extracted construction kind, generic operation,
installation invariant, producer/consumer protocol, stability protocol, and
execution protocol. The selected human-reviewed semantic profile is then used
as a fail-closed source-shape validator and Rocq model binding; the production
pipeline does not search the legacy leaf matcher. Known protocol or source
drift is rejected rather than falling back. This automates adapter selection,
Effect-IR construction, binding, rendering, and kernel submission—not the
invention of CPython frame/cache semantics. Those semantic profiles and their
Rocq soundness models remain explicit TCB inputs.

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

TODO3 adds manifest-bound generality, frozen-mode, typed-effect, meta-template,
cache-contract, and minimality artifacts. Recompute their internal bindings and
kernel artifact hashes with:

```sh
make check-cpython-todo3-artifacts \
  CPYTHON_ROOT=/path/to/cpython-3.15.0b4
```

The current inventory has 38 instantiated family templates, including 11
singletons, and 51 provenance-free normalized contract bundles. Contract IDs
are split into exact provenance identities and reusable semantic schema
identities. Four family-neutral Rocq meta-templates cover 37 registered
templates and 68 inventory rules; all 66 positive instances in that covered
slice kernel-link the selected shared lifting theorem. The two remaining
covered instances are negative witnesses, so they do not consume a positive
lifting theorem.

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
