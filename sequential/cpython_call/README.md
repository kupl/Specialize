# CPython Python-call specialization

This directory contains a shared end-to-end CALL-family proof for CPython
3.15.0b4: `CALL_{PY,BOUND_METHOD}_{EXACT_ARGS,GENERAL}` and
`CALL_NON_PY_GENERAL`, plus `CALL_BUILTIN_FAST` and
`CALL_BUILTIN_FAST_WITH_KEYWORDS`, and all four
`CALL_METHOD_DESCRIPTOR_{FAST,FAST_WITH_KEYWORDS,NOARGS,O}` rules, plus the
single-argument builtin-class rules `CALL_TYPE_1`, `CALL_STR_1`, and
`CALL_TUPLE_1`, and the fixed-purpose `CALL_BUILTIN_O` and `CALL_LEN`
rules. The directory also contains the keyword-call cluster:
`CALL_KW_PY` and `CALL_KW_NON_PY` are proved, while
`CALL_KW_BOUND_METHOD` is recorded as a verification-failure region at the
recursion-limit boundary. The `CALL_FUNCTION_EX` cluster proves
`CALL_EX_NON_PY_GENERAL` and records a separate source-linked failure region
for `CALL_EX_PY` at zero remaining recursion budget.
The fixed-purpose cluster `CALL_BUILTIN_CLASS`, `CALL_ISINSTANCE`, and
`CALL_LIST_APPEND` is also proved through a separate indexed semantics and
CRIS wrapper. `CALL_ALLOC_AND_ENTER_INIT` has a separate completion-level
model and CRIS proof spanning allocation, Python `__init__` frame entry, and
the cleanup shim.

`CallPyExactArgs.v` models the variable-width call stack, generic Python
function vectorcall, the PEP 523/function-version/exact-arity/stack-space/
recursion guards, exact-bound-method expansion, unchecked exact frame push,
general argument/default binding, Python exception outcomes, frame transfer,
and deoptimization. It proves
guard sufficiency, guarded refinement, deopt preservation, and conditional
dispatch refinement. A separate counterexample demonstrates that the runtime
guards alone are insufficient when a function's vectorcall implementation no
longer matches the default Python-function path.

The source-construction extractor joins four CPython inputs:

- `_Py_Specialize_Call`'s exact-Python-function and exact-bound-method
  dispatcher edges;
- `specialize_py_call`'s default-vectorcall, SIMPLE_FUNCTION, valid-version,
  exact-arity selector, cache write, and installation ordering;
- `_PyCallCache`'s physical `counter`/`func_version` layout;
- all four expanded Python-call execution macros, the expanded non-Python
  macro, and all seven function-version invalidation mutators;
- all four direct `CALL_NON_PY_GENERAL` installation routes through class,
  method-descriptor, C-function, and dispatcher fallbacks.
- `specialize_c_call`'s `METH_FASTCALL` and
  `METH_FASTCALL | METH_KEYWORDS` switch arms, joined to both expanded
  builtin execution macros.
- `specialize_method_descriptor`'s `METH_FASTCALL`,
  `METH_FASTCALL | METH_KEYWORDS`, `METH_NOARGS`, and `METH_O` switch arms,
  joined to their receiver-type, arity, recursion, direct-call, stack-pop,
  and periodic-exception execution paths.
- `specialize_class_call`'s immutable-type and exact-one-argument selector
  paths for `type`, `str`, and `tuple`, joined to the callable/null runtime
  guards and their direct helper actions.
- `specialize_c_call`'s dominating non-NULL function and one-argument checks,
  its `METH_O` arm, and the positive/negative `len` selector paths, joined to
  the expanded `CALL_LEN` and `CALL_BUILTIN_O` execution macros.

CALL has a variable-width `args[oparg]` stack segment. Consequently the
proof IR records authoritative symbolic physical offsets: the callable is at
`oparg + 1`, `self_or_null` is at `oparg`, and the exact-arity guard reads
both. Code generation rejects a source rule whose expressions drift back to
fixed logical slot numbers.

The generated source certificate exposes an `InstalledInput`. Reachability is
made explicit through `RuntimeWorld`, so the runtime cache contract applies
to every function the specialized instruction can actually observe without
requiring an impossible universal claim about arbitrary Rocq records. The
remaining trusted hybrid boundary is named explicitly: matching valid
function versions preserve default vectorcall, and frame transfer has the
same eventual result as generic vectorcall.

The four Python-call backends normalize to the same logical
function/self/argument view. General calls use an outcome-bearing trusted
contract for `_PyEvalFramePushAndInit`, so argument-binding failure is
preserved as a Python exception.

`CallNonPyGeneral.v` separately models generic instrumentation-aware
vectorcall, the raw specialized vectorcall, their call/exception outcomes,
and `_CHECK_PERIODIC_AT_END`. The generated certificate records both physical
`oparg + 1` guard offsets, both Python-exception effects, and the four source
installation routes. With monitoring inactive, raw and generic vectorcall
outcome equivalence remains an explicit hybrid contract because arbitrary
extension code is outside structural extraction. A counterexample proves
that the runtime type guards alone cannot establish this contract.

`CallBuiltinFast.v` is a parameterized semantics for both builtin calling
conventions. The extractor checks the exact-`PyCFunction` and flags guards,
symbolic `oparg + 1` callable offsets, `_Py_BuiltinCallFast*_StackRef` helper,
argument pops, direct-call Python exception, and final periodic exception.
The helper-versus-generic-vectorcall equivalence is an explicit imaginary
specification. A Rocq counterexample shows why the extracted runtime guards
cannot replace that semantic contract.

`CallMethodDescriptor.v` parameterizes the four exact-method-descriptor
calling conventions. The extractor checks exact `PyMethodDescr_Type`, C
method flags, nonempty/precise arity, exact receiver type, the recursion guard
for `NOARGS` and `O`, direct-helper failure, and the final periodic exception.
The proof-template pipeline selects those four variants structurally through
`call.exact-method-descriptor.v1`; opcode and uop spellings are provenance, not
semantic dispatch keys.
Direct method-descriptor helper equivalence to generic vectorcall remains an
explicit imaginary specification; a Rocq counterexample demonstrates that
the runtime guards alone do not establish it.

`CallOneArg.v` parameterizes `type(x)`, `str(x)`, and `tuple(x)`. The source
certificate is indexed by the selected builtin class and carries the
installation fact `oparg = 1`; the execution macros themselves only assert
this fact and their runtime guards do not establish it. A concrete Rocq
counterexample accepts `oparg = 0` under the runtime guard, proving that the
installation evidence is indispensable. Direct builtin behavior remains an
explicit imaginary specification; the initial model excludes periodic/signal
failure for `type`, whose macro omits `_CHECK_PERIODIC_AT_END`.
The template pipeline selects all three through
`call.exact-builtin-class-one-arg.v1` without opcode-name dispatch.

`CallFixedPurpose.v` models the variable-width `METH_O` trampoline and the
fixed three-slot `len(x)` path. The generated source certificate connects the
runtime guards to `specialize_c_call`'s dominating function-pointer and arity
checks. Concrete counterexamples show that the `CALL_BUILTIN_O` runtime guard
does not recheck the non-NULL C function pointer and that the `CALL_LEN`
runtime guard does not imply installed `oparg = 1`; both facts must therefore
come from installation provenance. Direct-call and length/boxing behavior
remain explicit imaginary specifications, with allocation and pending-signal
failure excluded in the initial profile.
The two execution shapes are selected by the structural
`call.fixed-purpose-native-one-arg.v1` template.

`CallKw.v` gives keyword calls a dedicated state and outcome semantics, so
the keyword-name list is preserved rather than erased into a positional-call
abstraction. It proves guard sufficiency, guarded refinement, deoptimization
preservation, and conditional dispatch refinement for the Python and
non-Python rules. `CallKwCRISProof.v` lifts exactly those two validated rules
to `CallKwCRISProof.call_kw_validated_ctx_refines`.

For `CALL_KW_BOUND_METHOD`, the extracted runtime guard can hold with a zero
remaining recursion budget. Generic keyword-call frame entry then raises
`RecursionError` through `_Py_EnterRecursivePy`, whereas the specialized
expanded `_PUSH_FRAME` path decrements the budget without the corresponding
check. `CallKw.v` contains both the concrete counterexample/refutation and a
safe-region refinement theorem under a positive-budget premise. The generated
`CallKwConstructionExtracted.v` certificate connects that distinction to the
pinned C source. This result identifies where the chosen refinement claim
fails; it does not assert that CPython has a bug.

`CallPurpose.v` models the three fixed-purpose calls against generic
instrumentation-aware vectorcall. The outcome observes both machine state and
heap contents, which makes the successful `list.append` mutation part of the
refinement claim. The generated source certificate connects
`specialize_class_call`, `specialize_c_call`, and
`specialize_method_descriptor` installation paths to the corresponding
runtime guards. Direct helper behavior remains an explicit hybrid contract.
The structural prover selects these variants through
`call.fixed-purpose-observable-completion.v1`, without opcode-name dispatch.

`CallAllocInit.v` models cached class allocation and initialization against
generic `type_call`. Its construction evidence joins the
`specialize_class_call` installer, type-versioned init-cache writer/reader,
PEP 523/recursion/stack-space guards, GenericAlloc, the Python `__init__`
frame, and `EXIT_INIT_CHECK`. The automatic route is
`call.cached-init-frame-entry.v1`; cache, frame, cleanup, guard, and effect
drift is rejected before Rocq generation.

Unlike generic `CALL`, the `CALL_ISINSTANCE` and `CALL_LIST_APPEND` macros do
not end with `_CHECK_PERIODIC_AT_END`. The initial project scope excludes
signal handling, so their certified inputs require periodic quiescence. Rocq
also compiles a concrete counterexample when this premise is removed. We call
that set of states a verification-failure region: it describes where the
stated theorem fails, without treating it as automatic CPython bug triage.

`CallEx.v` models the top-first `[kwargs; callargs; NULL; callable]` stack,
logical argument sequence, exact-tuple conversion and its no-pop exception,
Python/external call observations, periodic failure, and recursion entry.
The construction extractor checks the installer, one-word cache, exact macro
order, generic `DISPATCH_INLINED(new_frame)` route, `start_frame`, and
`_Py_EnterRecursivePy`. It proves `CALL_EX_NON_PY_GENERAL` and compiles the
`CALL_EX_PY` zero-budget witness. The latter is a refinement-failure region,
not an automatic claim about a CPython bug; refinement is separately proved
when the recursion budget is positive.

The structure-driven template pipeline now treats these results as two
different claim kinds. `CALL_KW_PY`, `CALL_KW_NON_PY`, and
`CALL_EX_NON_PY_GENERAL` instantiate positive keyword-frame, raw-vectorcall,
and direct extended-call refinement templates. Positional
`CALL_NON_PY_GENERAL` and exact-`PyCFunction`
`CALL_BUILTIN_FAST{,_WITH_KEYWORDS}` use separate structural vectorcall and
calling-convention templates. `CALL_KW_BOUND_METHOD` and
`CALL_EX_PY` instantiate a
negative missing-recursion-guard template whose generated, rule-specific
adapter imports the source construction certificate and exposes the witness
predicate and both observations. The CLI can promote the latter only through
the separate failure-region transition after Rocq accepts the witness `.vo`;
a failed positive proof is never reclassified as a negative result. The
negative adapter is independently parsed against a canonical evidence bundle;
the report records separate SHA-256 values for that bundle and the normalized
theorem statement.

The same fail-closed binding now applies to every positive generated CALL
theorem.  Before kernel promotion, an independent validator recomputes the
full-NSIR and source-rule identities, guard and macro-part sets, fast action,
construction evidence, trusted-contract/profile bundle, and normalized
contextual-refinement statement from the generated Rocq source.  A stale
source revision, altered action, missing contract, or changed theorem remains
an open failed plan even if some unrelated `.vo` still compiles.

`CallCRISProof.v` lifts all sixteen generated dispatch equalities together to
`CallCRISProof.python_call_ctx_refines`; the older exact-argument theorem names
remain compatibility aliases.

Run the reproducible source-drift and proof gate with:

```sh
make check-cpython-call CPYTHON_ROOT=/path/to/cpython
```

Run the keyword-call source, report, and proof gate with:

```sh
make check-cpython-call-kw CPYTHON_ROOT=/path/to/cpython
```

Run the `CALL_FUNCTION_EX` source, failure-region report, and proof gate with:

```sh
make check-cpython-call-ex CPYTHON_ROOT=/path/to/cpython
```

Run the fixed-purpose-call source, report, and proof gate with:

```sh
make check-cpython-call-purpose CPYTHON_ROOT=/path/to/cpython
```
