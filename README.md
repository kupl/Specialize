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

The current pinned research baseline is CPython 3.15.0b4.  The structure-driven
pipeline automatically discovers all 91 specialization family members and
uniquely matches all 91 rules without falling back to opcode-name proof
dispatch. Rocq accepts positive refinement proofs for 89 of those rules and
negative refinement witnesses for two explicit failure regions; no rule in
the pinned revision remains unsupported.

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
