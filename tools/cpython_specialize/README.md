# CPython specialization extraction for CRIS

This package is a versioned front end from CPython's bytecode-definition DSL
to proof-oriented specialization IR and Rocq artifacts. It imports CPython's
own `Tools/cases_generator/analyzer.py`; it does not maintain a second parser
for `Python/bytecodes.c`.

## Pipeline

```text
Python/bytecodes.c
  -> CPython cases_generator analysis
  -> specialization IR v9 (JSON, including inline-cache operands,
     symbolic physical offsets for variable-width stack slots, and typed
     fast-action assertion preconditions)
Python/specialize.c + Include/internal/pycore_code.h
  -> cache-construction IR + physical-layout join
Python/specialize.c + Objects/typeobject.c + Python/bytecodes.c
  -> TO_BOOL_ALWAYS_TRUE validation/version construction certificate
Python/specialize.c + Include/internal/pycore_code.h + Python/bytecodes.c
  -> versioned-property certificate (slot + dictionary hint cache joins)
Python/specialize.c + specializing bytecodes.c stores
  -> installation-site IR + interprocedural target resolution
  -> typed installation-invariant certificates
Python/specialize.c::_Py_Specialize_UnpackSequence
  -> exact-type/arity installation certificate
Python/specialize.c::_Py_Specialize_StoreAttr + _PyAttrCache layout
  -> STORE_ATTR_{SLOT,INSTANCE_VALUE,WITH_HINT}
     descriptor-routing/cache-join certificates
Python/specialize.c + Objects/typeobject.c + Objects/funcobject.c
  + Python/bytecodes.c
  -> BINARY_OP_SUBSCR_GETITEM per-type cache construction/invalidation/frame
     certificate
Python/specialize.c + Include/internal/pycore_code.h + Objects/funcobject.c
  + Python/bytecodes.c
  -> CALL Python/bound-method/non-Python/builtin/method-descriptor shared
     dispatcher/cache/guard/invalidation/frame/direct-call certificate
Python/specialize.c + Python/bytecodes.c + Python/ceval.c
  -> CALL_KW Python/non-Python proof certificates and a bound-method
     verification-refutation certificate at the recursion-limit boundary
Python/specialize.c + Python/bytecodes.c + Python/codegen.c
  -> SEND_GEN/SEND_VIRTUAL/SEND_ASYNC_GEN ordered installer, generic-dispatch,
     and tagged/NULL marker-protocol certificate
Python/specialize.c + Python/bytecodes.c
  -> STORE_SUBSCR_LIST_INT/STORE_SUBSCR_DICT installer, generic
     PyObject_SetItem, guard, mutation, and exception-path certificate
Python/specialize.c + Include/internal/pycore_code.h + Python/bytecodes.c
  -> LOAD_GLOBAL_MODULE/LOAD_GLOBAL_BUILTIN path-sensitive version/index
     cache-construction and ordered-lookup certificate
Python/specialize.c + Python/bytecodes.c + Objects/{abstract,dictobject,setobject}.c
  -> CONTAINS_OP_DICT/CONTAINS_OP_SET ordered selector, generic sequence
     protocol, native slot/helper join, and exception/inversion certificate
Python/specialize.c + Python/{bytecodes,ceval}.c
  + Objects/{abstract,unicodeobject}.c
  -> BINARY_OP_{,INPLACE_}ADD_UNICODE exact-type/dispatch/slot/helper join;
     the in-place proof composes the installer-certified following STORE_FAST
compact BINARY_OP fast helper + guard-selected generic branch
  -> verbatim C slices -> CompCert Clight ASTs
  -> kernel-checked result-or-NULL observation contracts
  -> fast NULL classified from the macro as non-raising generic fallback
  -> operation agreement recovered from the two C operators, not helper names
exact-int BINARY_OP fast wrapper + guard-selected generic method
  -> two guard uops + installer cases + selector providers + 8 route spans
  -> content-bound guarded-route receipt; outside-guard generic opaque
  -> verbatim wrapper statements -> one CompCert Clight AST
  -> same operands + same opaque C leaf
  -> kernel-checked return/trace/final-memory/outcome equivalence
  -> source-bound fast/generic cleanup+error normalization
  -> concrete success/NULL-error observation with kernel-checked stack arity
mapping-slot binary action + guard-selected generic mapping branch
  -> runtime slot equality + installer slot initializer + selected call edges
  -> fast and generic wrappers call the same opaque binary C leaf
  -> helper body and outside-guard generic branches remain opaque
  -> Clight return/trace/temporaries/final-memory/outcome equivalence
  -> generated retained two-pop/one-result postlude composed in Rocq
direct exact-float BINARY_OP fast action + guard-selected float method
  -> independently extracted ob_fval reads, C operator, and opaque boxer call
  -> source-normalized common success/no-pop-error/two-pop observation
  -> two normalized wrappers -> one CompCert Clight program
  -> kernel-checked function identity and execution-observation equivalence
  -> no Python meaning assigned to PyFloat_FromDouble
consuming exact-float BINARY_OP fast helper + guard-selected float method
  -> independently extracted ob_fval reads and C operator
  -> two payload wrappers -> one CompCert Clight program
  -> resource quotient: payload or MemoryError, successful stack 2 -> 1
  -> helper/cleanup/freelist/no-memory source atoms content-bound
  -> no meaning assigned to _PyFloat_FromDouble_ConsumeInputs
exact-unicode BINARY_OP_ADD_UNICODE action + guard-selected binary dispatch
  -> exact-string guards + NB_ADD/NB_INPLACE_ADD installer/selectors/slot route
  -> fast and selected generic wrappers both call opaque PyUnicode_Concat
  -> one CompCert Clight program + kernel-checked identical execution relation
  -> source-selected 3.14 consuming or 3.16 retained-input postlude
  -> both normalize to the same result/exception observation; stack 2 -> 1
  -> no string-concatenation helper meaning; outside-guard generic opaque
exact-unicode BINARY_OP_INPLACE_ADD_UNICODE + following STORE_FAST
  -> fast PyUnicode_Append and guard-selected PyUnicode_Concat lowered
     independently through their resize/copy source effects
  -> logical left++right, local publication, stack/control, OverflowError,
     and resource-abstracted MemoryError retained in one observation quotient
  -> allocation address, resize-vs-copy choice, refcount order, and failing-
     edge stack/local payload erased by the declared observation model
  -> source-derived ResourceOutcome has exactly success/MemoryError; generated
     Clight calls the external realloc callback and proves NULL/non-NULL
     classification into the same outcome code used by the final quotient
  -> execute_functions requires an execution of that exact compiled
     classifier for the chosen outcome; its environment/temporaries/trace/
     returned address/private final memory are existentially erased
  -> no unconstrained integer resource choice is stored in State; allocator
     trace/address/private memory and final Clight temporaries are erased
  -> fast quotient retains append_strategy branch; generic quotient does not
  -> helper-specific result/overflow operators independently extracted
  -> fast and generic each checked against canonical Clight observation
  -> explicit left/right copy offsets/counts independently extracted
  -> layout Clight relation conjoined with result/control execution in Outcome
  -> configured conversion macro lane/advance/tail and memcpy arguments
     extracted as UnicodeCopyKernelIR and checked against canonical Clight;
     copy-kernel execution is a third Outcome conjunct
  -> six typed character-cell C functions compile actual pointer
     load/C-cast/store execution for every 1/2/4-byte kind pair
  -> one common CompCert lemma is instantiated automatically; the selected
     cell trace/final memory/outcome is a fourth Outcome conjunct with concrete
     State load/store witnesses
  -> widening pairs additionally compile one full four-assignment iteration
     from lane_map using only source/destination base pointers and C array
     indexing; four real pointer-Oadd/load/cast/store cells are chained through
     successive CompCert memories and observed as a fifth Outcome conjunct;
     pointer Oadd is computed automatically rather than supplied as a contract
  -> the configured 64-bit/GIL-enabled PyObject, Unicode state bit fields,
     PyASCIIObject/PyCompactUnicodeObject/PyUnicodeObject, and all three
     PyUnicode_DATA branches are extracted from headers and pyconfig.h
  -> object-level four-lane C starts from from_object/to_object, loads
     compact/ascii or data.any, derives both buffers, and performs the indexed
     copy; its Clight trace/memory/outcome is a sixth Outcome conjunct
  -> a complete object-level widening C projection retains from_start,
     to_start, how_many, the four-lane while, pointer advances, and residual
     tail while; generated inductive traces carry every actual load/store and
     pointer advance and derive the complete Clight exec_stmt; its
     trace/memory/outcome is a seventh Outcome conjunct
  -> the same-kind object path loads both kinds/data routes, retains the
     equality selector, and calls variable-length memcpy with source-extracted
     offset/count factors; CompCert's external-call trace/memory/outcome is an
     eighth Outcome conjunct and no handwritten memcpy contract is selected;
     platform memcpy behavior remains CompCert's external_functions_sem boundary
  -> a generated Python.h probe compiled by CPython's configured CC checks
     all retained sizes/offsets and executes endian/bit-field mask checks;
     Rocq independently computes the same facts from prog_comp_env, and both
     witnesses are consumed by the fast-path precondition
  -> final conditional refinement kernel-checked with no handwritten Unicode
     helper contract; arithmetic, top-level copy, and cell-store mutations
     fail in Rocq
  -> remaining raw-heap work: add profiles beyond the current recognized
     64-bit little-endian build, derive the consumed route/iteration memory
     premises plus the allocator call witness from a whole CPython heap
     invariant; verify libc realloc behavior only in a separate whole-runtime
     adequacy theorem, not as a refinement premise
  -> UnicodeResizeAllocatorIR already source-checks compact/noncompact NULL
     and success control, mutable _PyObject.realloc dispatch, configured
     pymalloc same-block and allocate+memcpy+free routes, PyMem_RawRealloc's
     mutable raw dispatch, and the default _PyMem_RawRealloc -> realloc leaf;
     a common Rocq Scall(Some result) lemma plus the generated classifier
     retains and classifies the actual callback result; source binding fixes
     one exact external-call execution witness, including arguments, trace,
     result, and final memory, and both guarded paths reuse that predicate;
     the final relational theorem has no prefix-capability State field and no
     per-Unicode-helper resize contract
  -> unrelated generic BINARY_OP branches remain opaque
exact-C-function native CALL action (`CALL_BUILTIN_FAST`,
`CALL_BUILTIN_FAST_WITH_KEYWORDS`, or `CALL_BUILTIN_O`) + guard-selected
generic vectorcall
  -> false Python-frame/monitoring predicates; unselected bodies excluded
  -> structural call-edge search to type-vectorcall selector and flags arm
  -> native-entry/self/arguments/arity/keyword-names observable payload IR
  -> recursion entry/restore and result validation become typed, source-bound
     theorem-domain preconditions (eleven total source slices)
  -> CompCert payload and shared-periodic execution certificates
  -> no handwritten direct-helper/vectorcall equality contract
  -> explicit generic-only conditions; the type/flags guard is not claimed
     to imply recursion success
ordinary non-Python CALL fast action + guard-selected generic vectorcall
  -> false Python-frame and instrumentation predicates; other routes excluded
  -> erase exactly generic helper's false call_instrumentation block
  -> require the residual helper core to equal the complete direct helper core
  -> compile optional-self shift + shared opaque core + result/error + periodic
  -> distinct Clight bodies related by the common constant-false-branch lemma
  -> one CompCert-derived contract; no fast-uop/helper/hybrid contract
fixed-purpose builtin-class CALL + guard-selected generic type vectorcall
  -> false Python-frame and instrumentation predicates; other routes excluded
  -> direct helper and generic dispatch independently reach tp_vectorcall
  -> bind PyType_Type.tp_vectorcall_offset as the selected layout witness
  -> compile optional-self shift + opaque callback + result/error + periodic
  -> one CompCert-derived transition; two explicit context frontiers retained
  -> selected callback mutations fail; unselected frame body is independent
exact-int TO_BOOL_INT action + guard-selected PyObject_IsTrue route
  -> installer exact-type branch + runtime exact-compact guard
  -> PyLong_Type.nb_bool/long_bool and fast uop reach opaque _PyLong_IsZero
  -> identical unary wrappers -> one CompCert Clight program
  -> false/true postlude with kernel-checked stack shape 1 -> 1
  -> no integer-truth helper meaning; outside-guard generic opaque
None-singleton TO_BOOL_NONE action + guard-selected PyObject_IsTrue branch
  -> runtime/installer singleton checks select direct return 0
  -> identical constant-false actions -> one CompCert Clight program
  -> shared false/true postlude with kernel-checked stack shape 1 -> 1
  -> number/mapping/sequence truth branches remain opaque
exact-bool TO_BOOL_BOOL action + guard-selected PyObject_IsTrue branches
  -> fast identity and generic True/False singleton cases independently lower
     to one exact-domain Boolean-projection term
  -> the same GuardedUnaryObservationIR and CompCert builder used by INT/NONE
  -> no opcode-specific truth builder or handwritten action contract
exact-list TO_BOOL_LIST action + guard-selected mapping-length route
  -> both routes expose the configured PyList_GET_SIZE/ob_size cell
  -> Clight checks the common read; Rocq relates it to a logical nat
  -> nonzero fast truth agrees with positive generic truth/error handling
  -> no list-size helper contract; outside-guard generic opaque
exact-string TO_BOOL_STR action + guard-selected mapping-length route
  -> source binds _Py_STR(empty), its zero-length initialization,
     PyUnicode_GET_LENGTH/length layout, and canonicalization witnesses
  -> Clight observer packs fast truth, generic truth, and negative error bits
  -> explicit valid-state relation restricts the packed code to 0 or 3
  -> Rocq proves the two bit projections agree; no string helper contract
ordered GET_ITER_{SELF,VIRTUAL} action + selected _PyEval_GetIter branch
  -> installer contributes virtual=false/self=true or virtual=true; runtime
     guard contributes the corresponding current slot check
  -> only the selected early-return path is retained; unrelated iterator
     paths stay opaque
  -> visible C observation is unchanged iterable + marker kind + no error
  -> fast and generic Clight bodies remain distinct through constant branches
  -> common constant-branch lemmas prove execution agreement
  -> final conditional-dispatch proof consumes the CompCert relation directly;
     no trusted macro contract or handwritten generic-agreement lemma
  -> SELF retains installed/current negative-slot correspondence as a frontier
  -> VIRTUAL's positive runtime slot guard needs no reviewed frontier
  -> for SELF, an in-memory inline EXIT_IF repair adds the missing negative
     virtual-slot guard, re-extracts the RuleIR, and closes that frontier
  -> repaired SELF is accepted only with the exact two-guard CompCert receipt,
     zero human semantic contracts, and both kernel artifacts
exact-tuple FOR_ITER action + tagged-marker generic branch
  -> exact type is extracted from the runtime guard
  -> the type initializer supplies `_tp_iteritem`; its target name is not a
     semantic lookup key
  -> provider length/item/INCREF/index operations and the direct macro are
     content-bound as one selected source relation
  -> distinct fast/generic Clight bodies preserve yielded/exhausted outcome,
     item/index, control delta, error, trace, and memory
  -> macro and direct-step agreement contracts disappear; the independent
     marker-producer/type-slot frontier remains
all guarded-unary cleanup realizations
  -> generated TARGET receipt extracts concrete CLOSE/XCLOSE/CLOSE_SPECIALIZED
  -> configured stackref/refcount/deallocator definitions are content-bound
  -> same-close, nonnull-xclose, exact-specialized, or immortal-noop equation
  -> eventful action wrappers both call one opaque _CRISStackRefClose atom
  -> CompCert compares the action result, trace, final memory, and outcome
  -> BOOL/NONE guards residualize generic close to zero events
  -> direct destructor macros go through configured clightgen -E receipts
  -> expanded macro bodies re-enter SourceEffect call-graph extraction
  -> preserve/overwrite/conditional-overwrite/pop-push memory forms are kept
  -> a distinct fast/generic observed-object-pointer C slice goes to Clight
  -> Rocq proves equal observed top pointers and restored stack pointers
  -> action wrappers call _CRISStackCommitBool after cleanup; stack remains 1 -> 1
  -> selected generic error is classified only under the guard precondition
  -> proof-pattern clustering (guard/stack/exit/semantic boundary)
  -> opcode semantic backend + explicit residual trusted contracts
  -> guard/refinement/deopt proof-obligation report
  -> generated Rocq guard/fast/deopt rule
  -> CRIS implementation/specification modules
  -> CRIS ctx_refines theorem
```

The IR preserves source version and commit, opcode/family identity, expanded
uops and stack effects, every `EXIT_IF`/`DEOPT_IF`, structured
`ERROR_IF`/`ERROR_NO_POP` runtime effects, proof-profile classification, the
direct fast-uop body, optional semantic helper, and deopt target.
Allocation-failure and free-threaded exits are retained even when the current
proof profile excludes them.

For compact-integer fast actions, explicit `assert(...)` calls are extracted
as typed `ActionPrecondition` facts. Local object aliases are traced back to
logical and physical stack offsets; the compact-integer template then proves
that the extracted runtime guard implies those source-derived facts. Unknown,
deleted, added, or structurally changed assertions fail closed instead of
silently reusing the old guard-sufficiency proof. Predicate-to-model lowering
is still an explicit trusted mapping, and assertions do not describe implicit
helper preconditions that are absent from the source.

The installation extractor inventories all 78 installation sites in the
pinned revision. It resolves direct opcode constants, local assignments,
ternary expressions, and opcode parameters propagated through helper calls.
The two `JUMP_BACKWARD` variants are installed by an atomic opcode store in
`bytecodes.c`; the remaining targets come from 77 `specialize()` calls in
`specialize.c`. Together these paths cover all 91 specialization family
members with no unresolved target. Registered Rocq backends additionally
validate the expected selector function, branch condition, and switch case.
Installation IR v2 retains per-target assignment provenance, including the
origin line, positive or negative `if` branch facts, ternary-arm polarity, and
active switch cases. This prevents a dataflow-resolved target such as
`COMPARE_OP_STR` from losing the source fact that only `Py_EQ` and `Py_NE`
reach its assignment.

For the legacy exact-integer and exact-float schemas, the fast action's
semantic operation (`add`, `multiply`, or `subtract`) is annotated from the
reviewed helper boundary or direct C expression.  The CompCert compact-integer
path does not trust that annotation: it independently recovers the operator
from the called helper body and the guard-selected generic C branch, rebinds
EffectIR to that result, and rejects disagreement before code generation.
The exact-int shared-leaf path needs no operation denotation at all. Its
operation label identifies the selected ABI slot only; Rocq proves the two C
wrappers equivalent while the common leaf remains opaque. The extractor's
legacy helper-operation annotation may be absent; installer/generic-path
evidence rebinds it before EffectIR construction. The certificate fixes
`Clight.function_entry2` and the generated program's concrete global
environment and checks the fast-wrapper, selected-generic-wrapper, and shared-
leaf symbol bindings; these are not renderer parameters.

For `LOAD_ATTR_PROPERTY` and `LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN`, the
cache-construction extractor uses CPython's own C lexer to find the descriptor
case, successful-path checks, cache writes, and final `specialize()` call in
`Python/specialize.c`. It independently extracts `_PyLoadMethodCache` layout
from `pycore_code.h`, then joins each write to the cache operand consumed by
the expanded bytecode uops using physical offset and size. The checked-in
`CPython315LoadAttrCacheConstruction.json` report is the drift gate for this
cross-file link.

The remaining hybrid premise is tracked separately. The invalidation
extractor inspects `Objects/typeobject.c` and `Objects/funcobject.c`, checking
recursive subclass invalidation, clearing `tp_version_tag` to zero, guarded
lookup-version returns, function-version clearing, and all seven relevant
function mutators. Its generated Rocq module names the residual semantic
assumption precisely as type-version stability; descriptor case selection and
cache provenance are derived from extracted source structure.

Extraction and proof generation are deliberately separate. To extract JSON
for a specialization before a Rocq backend exists, omit `--rocq-out`:

```sh
python -m tools.cpython_specialize.cli \
  --cpython-root /path/to/cpython \
  --opcode LOAD_ATTR_INSTANCE_VALUE \
  --json-out /tmp/rule.json
```

Supplying `--rocq-out` selects a checked semantic backend. A backend refuses
to generate code if the extracted family, guard shape, action uop, or trusted
boundary differs from what it understands. Checked-in artifacts are verified
with `--check`, which turns CPython source drift into a build failure.

## Supported proof backends

| Specialization | Fast-path boundary | CRIS result |
| --- | --- | --- |
| `BINARY_OP_ADD_INT` | fast helper and guard-selected generic compact branch compiled to Clight; helper contract derived without the human helper catalog; fast NULL dispatches as non-raising fallback; generic boxer OOM relation remains explicit | `AddIntCRISProof.add_int_ctx_refines` |
| `BINARY_OP_MULTIPLY_INT` | fast helper and guard-selected generic compact branch compiled to Clight; helper contract derived without the human helper catalog; fast NULL dispatches as non-raising fallback; generic boxer OOM relation remains explicit | `MultiplyIntCRISProof.multiply_int_ctx_refines` |
| `BINARY_OP_SUBTRACT_INT` | fast helper and guard-selected generic compact branch compiled to Clight; helper contract derived without the human helper catalog; fast NULL dispatches as non-raising fallback; generic boxer OOM relation remains explicit | `SubtractIntCRISProof.subtract_int_ctx_refines` |
| `BINARY_OP_{ADD,MULTIPLY,SUBTRACT}_FLOAT` | CPython 3.16 direct actions compile with the guard-reachable generic methods to identical Clight actions; CPython 3.14 consuming actions compile the identical payloads and use an explicit value-or-`MemoryError` resource quotient. Neither mode consumes a handwritten float helper meaning | `FloatBinaryCRISProof.float_binary_ctx_refines` |
| `BINARY_OP_ADD_UNICODE` | exact-string installer/selector/slot route and fast action are content-bound to the same opaque `PyUnicode_Concat` leaf; identical Clight wrappers plus the source-selected 3.14 consuming or 3.16 retained-input postlude close the proof with no handwritten string meaning | `BinaryOpAddUnicodeExtracted.extracted_conditional_contextual_refinement` |
| `BINARY_OP_INPLACE_ADD_UNICODE` | `PyUnicode_Append` and the guard-selected `PyUnicode_Concat` route are independently source-lowered to a post-`STORE_FAST` quotient. Result/overflow, explicit copy layouts, configured conversion-lane/advance kernel, typed cells, one base-pointer-indexed widening iteration, object-level `PyUnicode_DATA`, the complete unrolled-loop/residual-tail execution, and the object-level same-kind external `memcpy` remain separate typed observations. A configured-host `Python.h` probe and a closed Clight composite-layout theorem jointly establish the retained ABI facts. CompCert/Rocq checks the observations against canonical forms while proving the fast-only append strategy invisible. Resource choice is existential per outcome and final Clight temporaries are erased. No handwritten Unicode helper, data-layout, loop, tail, or `memcpy` contract is selected | `BinaryOpInplaceAddUnicodeExtracted.extracted_conditional_contextual_refinement` |
| `BINARY_OP_SUBSCR_STR_INT` | a compact-ASCII indexed-sequence profile binds exact-string/compact-int/nonnegative/bounds guards, `PyUnicode_IS_COMPACT_ASCII`, the fast `PyUnicode_1BYTE_DATA` read, and only the selected generic `unicode_getitem -> PyUnicode_READ -> get_latin1_char` route; both normalize to the same immortal ASCII singleton borrow and retained postlude, without a helper or whole-transition contract | `BinaryOpSubscrStrIntExtracted.extracted_conditional_contextual_refinement` |
| `BINARY_OP_SUBSCR_DICT` | the runtime mapping-slot guard and installer select only `PyObject_GetItem`'s mapping branch; fast and generic wrappers call the same opaque `_PyDict_Subscript` leaf, and CompCert/Rocq composes their identical execution observation with the generated retained-input postlude. No dictionary helper meaning or outside-guard generic path is parsed | `BinaryOpSubscrDictExtracted.extracted_conditional_contextual_refinement` |
| `BINARY_OP_SUBSCR_LIST_SLICE` | exact-list/exact-slice guards select `PyObject_GetItem -> PyList_Type.mp_subscript -> list_subscript`; source-bound slice/index predicates prove that branch and the fast `_PyList_SliceSubscript` wrapper reach the same opaque `list_slice_subscript` leaf, and the generated retained-input postlude closes the observable refinement without a helper or whole-transition contract | `BinaryOpSubscrListSliceExtracted.extracted_conditional_contextual_refinement` |
| `BINARY_OP_SUBSCR_TUPLE_INT` | exact-tuple, exact-compact-int, nonnegative, and in-bounds guards select only the tuple branch; the distinct fast `PyTuple_GET_ITEM` and generic `tuple_item` bodies independently normalize to one indexed cell plus logical new-reference observation, then a source-bound success-only retained postlude closes the proof without a tuple helper or whole-transition contract | `BinaryOpSubscrTupleIntExtracted.extracted_conditional_contextual_refinement` |
| `BINARY_OP_SUBSCR_LIST_INT` | a signed-index indexed-sequence source profile binds exact-list/compact-int guards, both negative-index length adjustments, the fast `PyList_GET_ITEM` cell read, and the configured sequential `list_get_item_ref` provider selected by the generic list route; both paths normalize to one indexed cell plus logical new reference and a success-only retained postlude, with no list helper or whole-transition contract | `BinaryOpSubscrListIntExtracted.extracted_conditional_contextual_refinement` |
| `BINARY_OP_SUBSCR_USTR_INT` | exact-Unicode/exact-compact-int/nonnegative/bounds/ASCII-result guards select the Unicode index branch; source-bound fast and generic readers, one/two/four-byte layouts, Latin-1 selector, ASCII singleton array, and borrowed stack-reference construction normalize both routes to one immortal ASCII singleton borrow plus a success-only retained postlude, without a Unicode-index helper or whole-transition contract | `BinaryOpSubscrUstrIntExtracted.extracted_conditional_contextual_refinement` |
| `BINARY_OP_SUBSCR_GETITEM` | exact Python-function/SIMPLE_FUNCTION/arity-two installation, per-type pointer/version writes and reads, type/MRO and function invalidation evidence, plus explicit cache-stability/frame-call contracts | `SubscriptCRISProof.subscript_ctx_refines` |
| `CALL_{PY,BOUND_METHOD}_{EXACT_ARGS,GENERAL}` | direct-function/bound-method dispatcher, method expansion, default-vectorcall/arity selector, `_PyCallCache` version join, symbolic `oparg` stack offsets, all function invalidators, and outcome-bearing frame/vectorcall equivalence | `CallCRISProof.python_call_ctx_refines` |
| `CALL_NON_PY_GENERAL` | all four installation fallbacks and both runtime exclusions select only ordinary CALL's non-Python route; after erasing the source-bound false instrumentation block, the two vectorcall helper cores normalize identically. CompCert checks optional-self argument shift, result/exception, shared periodic suffix, trace, temporaries, memory and outcome; the generated top theorem uses one derived contract and no helper/hybrid contract | `CallNonPyGeneralExtracted.extracted_conditional_contextual_refinement` |
| `CALL_BUILTIN_FAST`, `CALL_BUILTIN_FAST_WITH_KEYWORDS`, `CALL_BUILTIN_O` | `specialize_c_call` calling-convention arms, exact-C-function/flags guards, symbolic callable offsets, native payload, observable residual conditions, and periodic effects are lowered from the full fast macro plus only the guard-selected generic route; CompCert/Rocq derives all five selected requirements with no direct-call/vectorcall helper contract | generated `*Extracted.extracted_conditional_contextual_refinement` (same structural backend for all three variants) |
| `CALL_METHOD_DESCRIPTOR_{FAST,FAST_WITH_KEYWORDS,NOARGS,O}` | `specialize_method_descriptor` flag arms, exact descriptor and receiver-type guards, symbolic callable/self offsets, arity and optional recursion guards, direct-helper and periodic exception effects, plus explicit direct-call/vectorcall equivalence | `CallCRISProof.python_call_ctx_refines` |
| `CALL_{TYPE,STR,TUPLE}_1` | `specialize_class_call` immutable-class and exact-one-argument paths joined to callable/null runtime guards; the indexed source certificate supplies the otherwise absent `oparg = 1` invariant | `CallCRISProof.python_call_ctx_refines` |
| `CALL_KW_{PY,NON_PY}` | keyword-name-preserving call semantics joined to the extracted keyword-call guards; Python frame transfer includes the generic recursion check and non-Python calls retain the generic/direct-call contract | `CallKwCRISProof.call_kw_validated_ctx_refines` |
| `CALL_BUILTIN_CLASS` | class/vectorcall guards select only generic `PyObject_Vectorcall`'s non-Python, non-instrumented route; the direct helper and selector chain independently reach the type object's `tp_vectorcall`, and CompCert checks the observable call/periodic transition. Callback result coherence and out-of-profile runtime details remain explicit frontiers | `CallBuiltinClassExtracted.extracted_conditional_contextual_refinement` |
| `CALL_ISINSTANCE` | null-marker, cached-callable, exact-two-argument, non-Python-frame, and non-instrumented guards select only the C-function vectorcall route. The builtin wrapper and fast action independently reach the same opaque `PyObject_IsInstance` leaf and Boolean-singleton projection; CompCert checks result/error, trace, temporaries, memory, and outcome without a handwritten whole transition. C-stack success, periodic quiescence, and broader runtime details remain explicit frontiers | `CallIsInstanceExtracted.extracted_conditional_contextual_refinement` |
| `CALL_LIST_APPEND` | cached-descriptor/non-null/exact-list/lock guards select only the generic method-descriptor-O route. The wrapper and fast action reach the same `_PyList_AppendTakeRef` leaf with the same list/argument; its size/item or resize mutation, error, and `None` projection are source-bound. CompCert proves equal projected list-heap/result/exception observations without a handwritten uop or heap-agreement contract; C-stack, periodic-quiescence, and broader runtime details remain explicit frontiers | `CallListAppendExtracted.extracted_conditional_contextual_refinement` |
| `JUMP_BACKWARD_NO_JIT` | installer-selected tier-1 periodic-check/backward-target route; independent fast/generic Clight observations remove the whole-transition contract while retaining one verifier/decoder frontier | `JumpBackwardNoJitCompCertExtracted.extracted_conditional_contextual_refinement` |
| `RESUME_CHECK` | untraced tier-1 installer route and all three runtime deopt guards select the zero-stack silent-continuation observation; CompCert removes the uop whole-transition contract while two raw-source adequacy facts remain context frontiers | `ResumeCheckCompCertExtracted.extracted_conditional_contextual_refinement` |
| `JUMP_BACKWARD_JIT`, `RESUME_CHECK_JIT` | selector provenance and expanded macro order are retained behind explicit tier-2 whole-transition contracts; these shapes are rejected by the tier-1 source-shaped capability | `ControlFlowCRISProof.control_flow_ctx_refines` |
| `UNPACK_SEQUENCE_{TUPLE,LIST,TWO_TUPLE}` | one source-shaped sequence-unpack capability binds the exact tuple/list guard, dynamic or fixed-two arity, direct-storage versus exact-iterator route, reverse output layout, logical new-reference ownership, input close, and generated tier-1 stack placement. Both selected paths lower to the same whole-loop C observation and CompCert/Rocq closes the refinement without a handwritten tuple/list item or whole-transition contract. Allocation failure and the free-threaded list atomic/retry route remain explicit profile exclusions | generated `UnpackSequence*CompCertExtracted.extracted_conditional_contextual_refinement` |
| `LOAD_ATTR_INSTANCE_VALUE` | distinct fast and guard-selected generic selected-cell C slices compiled to Clight; result/new-reference/conditional-stack agreement is derived, while descriptor/version and inline-layout routing remain context frontiers | generated `LoadAttrRuleCRISProof__artifact_*.extracted_conditional_contextual_refinement` |
| `LOAD_ATTR_SLOT` | the same common selected-cell capability with `OBJECT_SLOT`/`DUNDER_CLASS` construction evidence; raw slot layout and descriptor/version facts remain context frontiers | generated `LoadAttrRuleCRISProof__artifact_*.extracted_conditional_contextual_refinement` |
| `LOAD_ATTR_WITH_HINT` | the same capability with materialized-dict construction and runtime hint revalidation; managed-dict routing and descriptor/version facts remain context frontiers | generated `LoadAttrRuleCRISProof__artifact_*.extracted_conditional_contextual_refinement` |
| `LOAD_ATTR_MODULE` | the common source-shaped LOAD_ATTR capability follows only the guard-selected `_PyObject_GetAttrStackRef -> _Py_module_getattro_impl -> _PyObject_GenericGetAttrWithDict` route. CompCert derives selected `PyDict_GetItemRef` cell identity, logical new reference, owner cleanup, and the conditional-NULL macro suffix. The old whole-transition contract is gone; module-getattro/dictionary keys-version/index adequacy remains one explicit context frontier | `LoadAttrModuleExtracted.extracted_conditional_contextual_refinement` |
| `LOAD_ATTR_{METHOD,NONDESCRIPTOR}_{WITH_VALUES,NO_DICT}` and `LOAD_ATTR_METHOD_LAZY_DICT` | one source-shaped capability follows only the selected method-descriptor or nondata-descriptor generic branch. CompCert derives descriptor identity, logical new-reference, retained-self versus consumed-owner stack routing, trace/memory/outcome, and the `1 -> 2` or `1 -> 1` macro shape; descriptor/version, borrowed lifetime, and optional dict-layout facts remain context frontiers | generated `LoadAttr*Extracted.extracted_conditional_contextual_refinement` |
| `LOAD_ATTR_CLASS{,_WITH_METACLASS_CHECK}` | the common source-shaped LOAD_ATTR capability binds the direct or macro-contained `_LOAD_ATTR_CLASS` action and follows only `_LOAD_ATTR -> _PyObject_GetAttrStackRef -> _Py_type_getattro_stackref` under the guard. The class-dictionary lookup—not the earlier metaclass lookup—is source-bound. CompCert derives descriptor identity, logical new reference, owner close, and the conditional-NULL tail, removing both whole-transition contracts; descriptor classification/version invalidation and borrowed lifetime remain three frontiers per rule | generated `LoadAttrClass*Extracted.extracted_conditional_contextual_refinement` |
| `LOAD_ATTR_{PROPERTY,GETATTRIBUTE_OVERRIDDEN}` | extracted cache writes/reads plus descriptor-analysis and version-invalidation contract | `LoadAttrCallableCRISProof.load_attr_callable_ctx_refines` |
| `LOAD_SUPER_ATTR_{ATTR,METHOD}` | compiler `__class__` exclusion, global-super/arity and low-bit lowering, installer dataflow, generic vectorcall/getattr, direct super lookup/descriptor behavior, and exact runtime guards; METHOD is observed at the certified following `CALL/CALL_KW` boundary | `LoadSuperAttrCRISProof.load_super_attr_ctx_refines` |
| `LOAD_GLOBAL_{MODULE,BUILTIN}` | one source-shaped capability follows only the installed route through `_LOAD_GLOBAL -> _PyEval_LoadGlobalStackRef -> _PyDict_LoadGlobalStackRef`; the selected dictionary cell, logical new reference, success result, and conditional-NULL macro suffix are CompCert-derived while all other generic branches stay opaque. Whole-transition and generic-lookup contracts are removed; watched-version invalidation and cached name/index provenance remain two context frontiers per rule | generated `LoadGlobal*CompCertExtracted.extracted_conditional_contextual_refinement` |
| `CONTAINS_OP_{DICT,SET}` | ordered exact-container installation paths joined to `PySequence_Contains`, native `sq_contains` slots, direct helpers, `ERROR_NO_POP`, and membership inversion | `ContainsOpCRISProof.contains_op_ctx_refines` |
| `STORE_SUBSCR_DICT` | the mapping-slot guard selects only `PyObject_SetItem -> _PyDict_StoreSubscript -> PyDict_SetItem`'s non-deletion dictionary branch; both routes reach the same opaque `_PyDict_SetItem_Take2` leaf, while a generated-target receipt proves the common `3 -> 0` success/error suffix. The reviewed whole transition is removed; reference-count/finalizer and excluded-runtime-profile frontiers remain explicit | `STORE_SUBSCR_DICTCompCertExtracted.extracted_conditional_contextual_refinement` |
| `STORE_SUBSCR_LIST_INT` | exact-list/compact-index guards select only `PyObject_SetItem -> list_ass_subscript -> list_ass_item_lock_held`; source evidence equates the signed/negative-adjusted index and `ob_item[index]` cell, proves all four fast deopts precede mutation, and binds the distinct fast success-only and generic success/error postludes. The same store-subscript capability removes both the reviewed whole transition and action-agreement frontier while retaining reference-count/finalizer and runtime-profile frontiers | `STORE_SUBSCR_LIST_INTCompCertExtracted.extracted_conditional_contextual_refinement` |
| `STORE_ATTR_{SLOT,INSTANCE_VALUE}` | the installer/runtime guards select only the generic object-member or valid unmaterialized-inline route. Exact source statements through `PyObject_SetAttr` and the selected descriptor/inline leaf normalize both fast and generic paths to the same selected-cell write, the same profile-specific insertion-order event, and the same `2 -> 0` macro suffix. CompCert/Rocq removes the reviewed whole transition; descriptor/version routing, cache-to-cell layout/event adequacy, and refcount/free-threading effects remain three explicit frontiers | generated `StoreAttr*Extracted.extracted_conditional_contextual_refinement` |
| `STORE_ATTR_WITH_HINT` | the source-selected CompCert capability deliberately rejects this route: the fast action emits the dictionary `MODIFIED` notification unconditionally, while generic `insertdict` emits it only when `old_value != value`. Because that event is observable in the current model, the existing proof retains one reviewed whole-transition meaning plus its three context frontiers rather than claiming false C equality | `StoreAttrCRISProof.store_attr_ctx_refines` |
| `COMPARE_OP_{INT,FLOAT,STR}` | exact-type guards, installer branch facts, opcode-only installation, selector/mask encoding, each fast route, and only the exact type's reachable generic branch are content-bound. Integer and float routes normalize their six C comparisons; the string route proves both sides use the same source-bound `unicode_eq` leaf and projects installed `==`/`!=` to a negation bit. Each pair is checked through CompCert/Rocq with no helper or whole-uop contract. The generic `PyObject_RichCompare` C-stack check remains one explicit reviewed resource frontier per rule | generated `CompareOp*Extracted.extracted_conditional_contextual_refinement` |
| `TO_BOOL_BOOL` | fast identity and the selected `Py_True`/`Py_False` generic cases lower to the shared exact-domain Boolean-projection term; the common guarded-unary CompCert builder closes the `1 -> 1` refinement with no helper contract | `ToBoolBoolExtracted.extracted_conditional_contextual_refinement` |
| `TO_BOOL_INT` | exact-int installer and exact-compact runtime guard select the `PyLong_Type.nb_bool -> long_bool -> _PyLong_IsZero` route; the common guarded-unary builder compiles identical predicate observations without a handwritten integer-truth meaning | `ToBoolIntExtracted.extracted_conditional_contextual_refinement` |
| `TO_BOOL_NONE` | singleton installer/runtime guards select only `PyObject_IsTrue`'s direct false branch; the common guarded-unary builder compiles the constant-false observation while unrelated generic truth branches remain opaque | `ToBoolNoneExtracted.extracted_conditional_contextual_refinement` |
| `TO_BOOL_LIST` | common guarded-unary builder follows `PyList_GET_SIZE` to the configured `ob_size` cell; Clight checks the read and Rocq proves nonzero/positive truth agreement under the explicit natural-measure state relation | `ToBoolListExtracted.extracted_conditional_contextual_refinement` |
| `TO_BOOL_STR` | common guarded-unary builder content-binds the empty singleton, Unicode length route, and canonicalization witnesses; a Clight packed observer proves the truth projections, while a separate CompCert certificate proves the syntactically distinct guard-selected StackRef/refcount/exact-destructor paths execution-equivalent from the same C state. Frame-publication noninterference remains explicit | `ToBoolStrExtracted.extracted_conditional_contextual_refinement` |
| `TO_BOOL_ALWAYS_TRUE` | full fast macro and guard-selected generic `return 1` lower to the common constant-true observation and are checked through Clight with no helper contract; construction evidence retains type-version stability as a separate explicit context frontier | `ToBoolAlwaysTrueExtracted.extracted_conditional_contextual_refinement` |
| `GET_ITER_SELF` | ordered installer facts and the runtime self guard select only `_PyEval_GetIter`'s unchanged-iterable/NULL-marker branch; deliberately distinct fast/generic Clight bodies prove the stack/error observation and feed the shared conditional-dispatch theorem. Unpatched source exposes the omitted negative virtual-slot recheck as one frontier; the content-bound in-memory C repair adds it, re-extracts the rule, and kernel-checks with frontier zero and no human semantic contract | `GetIterSelfExtracted.extracted_conditional_contextual_refinement` |
| `GET_ITER_VIRTUAL` | the first positive installer selector and runtime virtual-slot guard select only `_PyEval_GetIter`'s unchanged-iterable/tagged-zero branch; the same distinct-body CompCert capability proves the selected observation while other iterator routes stay opaque. The runtime guard itself discharges selector stability, so the selected proof has zero reviewed contracts | `GetIterVirtualExtracted.extracted_conditional_contextual_refinement` |
| `FOR_ITER_LIST` | configured preprocessing selects one of the duplicate `list_get_item_ref` definitions and binds it back to its raw source arm. The current GIL bounds/read/new-reference route and selected generic slot route lower to one observable sequence step. The trusted macro and direct-step agreement are removed; one producer/type-slot frontier remains. Free-threaded atomic/retry semantics fail closed | `ForIterListExtracted.extracted_conditional_contextual_refinement` |
| `FOR_ITER_TUPLE` | the exact-type guard selects `PyTuple_Type`; the extractor follows its `_tp_iteritem` initializer binding to the concrete provider and validates length/item/INCREF/index behavior. Distinct fast and selected-generic Clight bodies prove equal yield/exhaustion, item/index, control, error, trace, and memory observations. The trusted macro and direct-step agreement are removed; one producer/type-slot frontier remains | `ForIterTupleExtracted.extracted_conditional_contextual_refinement` |
| `FOR_ITER_RANGE` | the exact-type guard selects a type initializer and its `tp_iternext` provider structurally. Configured preprocessing validates the range state update and common `PyLong_FromLong` call; a content-bound NULL/error control receipt follows boxing failure to `current_exception`. Clight proves equal yielded value, updated state, exhaustion/error, control, trace, and memory without an integer-boxing denotation. The direct-step and allocation-success frontiers are removed; one producer/type-slot frontier remains | `ForIterRangeExtracted.extracted_conditional_contextual_refinement` |
| `FOR_ITER_GEN` | the source-shaped builder follows the selected generator `tp_iternext`, entry-frame, recursion-balance, and continuation/exit spans, but the audited current macro reaches `_PUSH_FRAME` without `_CHECK_RECURSION_REMAINING`, so the unmodified source fails closed. The repair synthesizer inserts that guard before `_FOR_ITER_GEN_FRAME`, re-extracts a content-addressed RuleIR, and uses the same source override through construction, selected generic evidence, CompCert, and the final Rocq kernel proof. The repaired receipt uses no helper/macro semantic contract and retains only producer/type-slot stability | `ForIterGenExtracted.extracted_conditional_contextual_refinement` (repaired source only) |
| `FOR_ITER_VIRTUAL` | the non-NULL marker guard selects the tagged-index generic route. Fast and selected-generic Clight bodies invoke one shared opaque `_tp_iteritem` transition and prove equal yielded/exhausted/error, item/index, control, trace, and memory observations. The trusted uop contract is removed; one producer/type-slot frontier remains | `ForIterVirtualExtracted.extracted_conditional_contextual_refinement` |

The common iterator certificate deliberately treats unresolved external calls
relationally. Its Rocq axiom audit therefore includes CompCert's
`external_functions_sem` and `inline_assembly_sem` model parameters alongside
standard logic axioms. These are recorded CompCert TCB entries; they are not
counted as helper meanings derived from CPython C.

Build the CompCert-derived observation evidence with a CompCert 3.17 and
Rocq-compatible toolchain:

```sh
python3 -m tools.cpython_specialize.compcert_bridge_cli \
  --cpython-root /path/to/cpython \
  --output /tmp/cpython-compcert \
  --clightgen /path/to/clightgen \
  --coqc /path/to/coqc
```

The default run covers add, subtract, and multiply and intentionally calls the
normal proof generator with `helper_contracts=()`. Source shape selects
compact decode/operate/box agreement, exact-int same-opaque-leaf agreement,
direct exact-float identical-action agreement, or consuming exact-float
payload agreement under the explicit resource quotient. An explicit
`--rule BINARY_OP_ADD_UNICODE` selects the fifth exact-unicode identical-action
mode; `--rule TO_BOOL_BOOL`, `--rule TO_BOOL_INT`, `--rule TO_BOOL_NONE`,
`--rule TO_BOOL_LIST`, `--rule TO_BOOL_STR`, and
`--rule TO_BOOL_ALWAYS_TRUE` all select the same typed guarded-unary
observation mode. They reuse five term shapes; always-true shares the constant
shape while carrying its type-version stability premise in a separate context
frontier. CPython 3.14's `if/else` Boolean assignments and CPython 3.16's
conditional expressions lower to the same term grammar.
A missing Clight theorem, an added axiom outside the CompCert allowlist, a
changed source hash, an operator mismatch where an operator is required, or a
changed common atom fails closed. For exact-int wrappers, changing either the
fast `ERROR_IF`/specialized-close sequence or generic
`ERROR_NO_POP`/`DECREF_INPUTS` sequence also fails closed before rendering.
Changing an exact-int guard, installer exact-type dominator, installed `NB_*`
case, or `_PyEval_BinaryOps` provider likewise invalidates the guarded-route
receipt. The generated State contains no caller-supplied generic-route,
postlude relation, or postlude-agreement field; only generic behavior outside
the verified guard region remains opaque. The generated CRIS term consumes the typed
Clight record, so the relation theorem is a kernel-visible dependency rather
than loose report metadata.

Run the complete checked-in pipeline with:

```sh
make check-cpython-specializations CPYTHON_ROOT=/path/to/cpython
```

For the pinned reproducibility gate, `CPYTHON_ROOT` must be an unmodified
checkout of CPython 3.15.0b4 at commit
`0a6fa6274a6c0ab38758302e85e1625920dbd2ad`.  The preflight rejects a version
or commit mismatch and tracked source modifications before extraction starts.
It prefers the repository-local `_opam/bin/rocq` and otherwise uses `rocq`
from `PATH`.

```sh
make -f ci/cpython.mk check-cpython-environment \
  CPYTHON_ROOT=/path/to/clean/cpython-3.15.0b4

make -f ci/cpython.mk check-cpython-ci \
  CPYTHON_ROOT=/path/to/clean/cpython-3.15.0b4
```

`check-cpython-ci` runs the complete Python regression suite, a fresh pinned
extraction/template/kernel inventory (`91` unique matches, `89` refinement
proofs, and `2` kernel-checked failure witnesses), a portable strict
guard-analysis replay,
and the content-addressed RQ1/RQ2 research-report check. The checked-in
schema-11 guard runtime artifacts contain the original machine's absolute
Python path; portable replay normalizes only that path while requiring the
runtime observations and every other report and Rocq binding to agree. CI
builds that runtime from the exact pinned checkout before starting the gate.
The 21
patched-interpreter A/B rebuilds are intentionally kept as a separate
expensive research job; this gate validates their immutable manifests,
patches, observations, and hashes rather than rebuilding all interpreters.

The repository also contains the exact two-line source repair proved for the
two recursion-guard failures. Apply
`ci/patches/cpython-3.15.0b4-recursion-guards.patch` to the pinned checkout,
run `make regen-cases` followed by a full CPython build, and then run:

```sh
make -f ci/cpython.mk check-cpython-repaired-ci \
  CPYTHON_ROOT=/path/to/repaired/cpython-3.15.0b4
```

This repaired-source gate first requires `Python/bytecodes.c` to differ from
the pinned commit by exactly that patch. It then requires `91` unique matches,
`91` Rocq-kernel-accepted positive proofs, and a runtime A/B check showing that
both the generic and warmed specialized paths raise `RecursionError` without
entering the callee. The fresh proof run snapshots and restores generated
artifacts, so a successful check leaves the CRIS-examples worktree unchanged.

The extractor emits four obligations for every family member: guard
sufficiency, guarded fast-path refinement, deopt preservation, and the final
conditional dispatch refinement. The last theorem is opcode-independent and
is proved once in `sequential/cpython_common/Specialization.v`. The checked-in
obligation report makes the remaining semantic-backend gap explicit instead
of conflating successful extraction with a completed proof.

Proof status is reported as `proved`, `refuted`, or `open`. A `refuted` rule
means that the stated contextual-refinement obligation fails in the current
model and observation boundary, with a compiled Rocq witness. It is a
verification-failure region, not a classification of the CPython source as a
bug. In the pinned revision `CALL_KW_BOUND_METHOD` is refuted when the
remaining recursion budget is zero: the generic inlined-frame entry reports
`RecursionError`, while the specialized `_PUSH_FRAME` path has no matching
check. The same model separately proves refinement under the positive
recursion-budget premise.

The two recursion-boundary regions have a concrete runtime probe. Build the
pinned interpreter, then run:

```sh
/path/to/cpython-3.15.0b4/python \
  tools/cpython_specialize/repro_recursion_failures.py
```

The probe starts independent control and warmed worker processes, verifies the
adaptive opcode names with `dis`, requires exactly one target bytecode offset
per worker, and records the return/`RecursionError` result and whether the
callee body ran. The offset check matters because exception-handler lowering
can clone one apparent source call into independently specialized bytecode
sites. Exit status zero means that both runtime
differences were reproduced; status one means that the run was valid but at
least one difference was not observed; status two means that the interpreter
was not the pinned CPython release. This runtime probe is corroborating
evidence and is not part of the Rocq trust base.

`CPython315Patterns.json` clusters the complete extracted population using a
content-addressed, proof-relevant signature: specialization family, guard
predicates and stack offsets, normalized stack effects, exit classes, and the
helper/direct-uop/macro semantic boundary. Concrete helpers and contracts stay
attached to each member. This currently identifies the three exact-integer
binary operations and the three exact-float binary operations as reusable,
implemented templates. Regenerate or drift-check the report with
`make generate-cpython-patterns` or `make check-cpython-patterns`.

## Typed-effect specialization prover

The production proof path under `tools/cpython_specialize/templates`
normalizes source IR into a family-free typed layout and `ProofEffectIR`.
Layout parsing checks uop roles, stack ownership, cache widths, cleanup,
action arity, and guard offsets without an opcode, family, helper, or renderer
table.  A three-production typed effect grammar then classifies the transition
as reviewed-helper, direct, or stateful and synthesizes `GoalDirectedProof`
from typed obligations.

The reviewed atomic catalog contains 1,185 materialized contracts factored as
27 parameterized semantic schemas plus instance arguments.  Thirty-three
macro-effect instances cover the source-observed symbolic stack transitions
and cache-read footprints. After semantic
binding, 49 compact renderer terminals route the already selected production
to Rocq: 2 helper, 11 direct, and 36 structural.  These terminals are not
extraction profiles: they contain no copied guards, action features, runtime
effects, stack/cache layouts, or proof-schema choice.  The compatibility
`match_rule` API also uses this typed grammar; the leaf matcher has no
production selection authority.

### Source-to-proof dataflow

The source and proof layers have distinct responsibilities:

```text
CPython DSL/C source
  -> SpecializationRule / RuleIR
  -> NormalizedRule + TypedLayoutIR + MacroEffectIR
  -> ProofEffectIR
       G             GuardPredicate
       F             SpecializedTransition / SemanticPrimitive
       Gen           GenericTransition / GuardDirectedGenericPath
       D             Deopt / GuardPrefix
       ActionDomain  extracted action assertions
       optional      cache, counter, frame, exception, selector effects
  -> SemanticCapability[]
  -> TypedProofObligation[]
  -> GoalDirectedProof
  -> CapabilityBridgePlan
       guard-sufficiency       <- selected guard/domain obligations
       fast-generic-agreement  <- any selected action/state obligations
       effect-free-deopt       <- selected deopt obligations
       final dispatch          <- the three middle stages
  -> stage-indexed Rocq obligation lists + dependent StageEvidence
  -> semantic contract and Rocq-model binding
  -> generated `.v`
  -> Rocq kernel
```

Guard residualization is a common `SourceEffectIR` operation, not a family
adapter. `GuardSelectedBranchQuery` describes a direction, descendant and
whole-slice atomic capabilities, forbidden capabilities, one of three typed
prefix policies, and an optional contiguous-span requirement. The resulting
`GuardSelectedBranchSlice` closes def-use producers, computes exact content
spans and selected call edges, and records the path predicate before it is
bound as evidence. A third policy handles the complementary fallthrough after
a terminal selected branch. The query contains no specialized-opcode, C
helper, provider-function, or source-line matcher. It may receive the generic
instruction join key solely to evaluate source-present
`opcode == TARGET` selectors; deletion of that selector then fails closed.
Zero or multiple semantic candidates fail closed.

Python-frame `CALL` applies this operation to the unique true branch containing
`frame-entry` and `checked-frame-dispatch`, not to the whole generic `_DO_CALL`
region. It stops before the generic vectorcall fallback. Unknown calls in that
unselected fallback therefore do not block or perturb the semantic, content,
or interprocedural receipt. `SEND_GEN` uses the same operation with the
contiguous macro-prefix policy; later virtual and iterator routes remain
opaque. Non-Python `CALL` now instantiates the same common operation with the
terminal-complement policy: it excludes the terminal frame branch and keeps
only the common prefix plus vectorcall fallthrough. The generic `CALL` join
key also makes the source-present `opcode == INSTRUMENTED_CALL` selector false
without an instrumentation-name substring matcher. These path predicates and
their exact
discontiguous source spans are part of the SourceEvidence hashes; no
whole-`_DO_CALL` binding remains in either selected construction. The CALL
version-cache bridge separately checks the installed/live
version join and all constructor or clear-dominated mutations, then compiles a
cache-lifecycle quotient with CompCert. The cache theorem is consumed by the
logical generic model's default-vectorcall test, selecting the Python-frame
branch while leaving the fallback opaque. Direct and bound-method exact routes
close their frame-transfer frontier by normalizing their distinct
checked/unchecked providers. General routes close the same frontier by proving
that fast and selected-generic source invoke one
`_PyEvalFramePushAndInit` provider with the same normalized inputs; the opaque
provider's full Clight trace, temporaries, memory and outcome include
allocation and argument-binding exceptions. Both certificates support current
explicit macro inputs and CPython 3.14's implicit generated-stack boundary.
The generated input no longer contains `installed_cache_history` or a second,
unrelated frame memory. It carries a typed source-reachable cache state with
the generated quotient's CompCert memory, blocks, offsets, and checked loads.
Common `exec_stmt`/load/store lemmas construct that state from the extracted
installer and clear-before-mutation bodies, and equate the logical version
guard with equality of the concrete version loads. The frame transition uses
the same memory. The next strengthening step is an adequacy theorem showing
that every relevant raw CPython struct-heap execution induces one of these
generated quotient states.

The positive goal schema is `proof-schema.conditional-dispatch.v1`:

```text
conditional-dispatch-refinement
|-- guard-sufficiency
|   |-- one discharge mode for each ActionDomain
|   `-- installer/guard compatibility when required
|-- fast-generic-agreement
|   `-- the selected action, stack, cache, counter, frame, exception,
|       and selector obligations
`-- effect-free-deopt
    `-- preservation of the generic observation on a guard miss
```

The obligation list is effect-directed, not family-directed.  For example,
`CacheRead` introduces cache establishment/stability obligations and
`CounterTransition` plus `FrameEntry` introduces recursion and frame-entry
obligations.  An absent effect introduces no such obligation; an obligation
that is introduced is mandatory.

`CapabilityBridgePlan` is also family-independent.  Every subset of the known
action, stack, cache, counter, frame, exception, and selector obligations is a
parameter to the single `proof-bridge.capability-conjunction.v1` schema; there
is no whitelist of complete CALL/cache/iterator combinations.  An unknown
lower obligation has no parent stage and fails closed.  The plan hash and all
bridge hashes are emitted into the Rocq certificate and independently checked
against the `GoalDirectedProof` during positive-proof validation.

The canonical plan is not only metadata.  Code generation emits its exact
lower roles as `LowerObligationKind GuardStage/FastStage/DeoptStage` lists.
`StageEvidence` is indexed by each list, so the Rocq kernel requires one proof
node per selected entry and rejects a role placed in the wrong stage.  The
hash checks bind that typed witness back to the EffectIR-derived plan; they are
an additional source/report integrity check, not a substitute for kernel type
checking.

Rocq code generation then performs four separate jobs:

1. render the extracted `G`, `F`, `Gen`, `D`, and action/state predicates;
2. discharge source-structural obligations with common predicate, stack, and
   deoptimization lemmas;
3. bind semantic gaps to reviewed helper/direct/stateful contracts and
   existing Rocq model lemmas;
4. instantiate the stage-indexed
   `CPythonEffectBridges.TypedCapabilityBridge`, discharge it to
   `CPythonSpecialization.ProofObligations`, and apply the shared conditional
   refinement theorem.

The top-level theorem only splits on the guard.  Intermediate model lemmas are
the important bridge: they use the selected lower proofs to construct guarded
fast/generic refinement and deoptimization preservation.  `EffectIR` selects
and parameterizes this work but does not infer arbitrary C meaning.  A missing
contract or bridge is reported as `open`/`unsupported`; generated production
proofs contain no admitted hole.

The intentional human extension boundary is limited to new primitive
semantics, new observable state/effect models and their Rocq soundness bridges,
and genuinely new source syntax.  Existing atoms in a new source composition
require no opcode/family adapter.  See the repository-level `TODO.md` for the
remaining work rather than the completed historical implementation plans.

```sh
make check-cpython-template-prover \
  CPYTHON_ROOT=/path/to/cpython-3.15.0b4
```

The command discovers all specialization members in the selected source,
constructs source-bound proof plans, and checks generated artifacts separately
with the Rocq kernel.  Production proof-goal synthesis does not import the
renderer registry, family modules, or the historical leaf matcher and does not
read concrete opcode/family/helper names.  Historical byte-for-byte parity is
retained only through the explicitly named `legacy_rocq_codegen.py`
development oracle. Proof plans and coverage are stored in
`CPython315TemplateProofPlans.json` and `CPython315TemplateCoverage.json` under
`tools/cpython_specialize/generated`.

The same source-shaped CompCert evidence factory is available in the ordinary
inventory command.  For example, this checks every supported arithmetic rule,
compiles the isolated top proof in the compatible CompCert/Rocq switch, and
fails instead of falling back to a reviewed action contract when a recognized
source shape cannot be certified:

```sh
python3 -m tools.cpython_specialize.templates.cli \
  --cpython-root /path/to/cpython \
  --all-pure-binary \
  --proof-plan-out /tmp/cpython-compcert-plans.json \
  --report-out /tmp/cpython-compcert-report.json \
  --rocq-root "$PWD" \
  --compcert-evidence-out "$PWD/.compcert-inventory-evidence" \
  --compcert-clightgen /path/to/clightgen \
  --compcert-coqc /path/to/coqc \
  --require-compcert-for-supported \
  --require-compcert-for-helper-actions \
  --skip-compact-long-c-verification \
  --preserve-canonical-auxiliaries
```

Use `--all-truthiness` for the guarded-unary truth slice and explicit
`--opcode TO_BOOL_ALWAYS_TRUE` or `--opcode BINARY_OP_ADD_UNICODE` for the two
additional supported source shapes.  Selection is driven by extracted typed
source capabilities, not an opcode-name builder table.  TCB schema v2 reports
reviewed assumptions as `selected_trusted_contract_count` and content-bound
source facts or CompCert certificates as `selected_derived_contract_count`.
`--require-compcert-for-helper-actions` additionally rejects every selected
RuleIR action with an extracted C helper unless that action received such a
derived certificate.  A newly discovered helper therefore becomes an open
obligation instead of silently reusing or adding a reviewed helper contract;
the strict requirement is retained in the run manifest's `command_profile`.
Strict replays on CPython 3.14.6+ and current 3.16.0a0 each kernel-check the
six binary and five exact-value truth rules with eleven derived contracts and
zero reviewed action/helper contracts.

The common opaque-binary capability also covers current and held-out CPython
3.14 `CONTAINS_OP_DICT`/`CONTAINS_OP_SET`. Under the extracted exact-container
guard, it follows only the selected `PySequence_Contains` slot route and at
most one forwarding wrapper, joins that route to the fast path's common opaque
leaf with identical operands, and composes the Clight call agreement with the
source-selected postlude. Current source uses a retained action plus two pops;
3.14 closes and removes both inputs inside the action before its error edge.
`GeneratedTier1BinaryPostludeIR` normalizes both to the same Boolean/error and
successful `2 -> 1` observation while retaining their different failure-time
input consumption. It does not interpret the leaf body, iterator fallback, or
generic behavior outside the guard.

Current `BINARY_OP_SUBSCR_LIST_SLICE` uses the same capability's
one-forwarding-wrapper profile. The extractor binds the exact-list and
exact-slice guards, `PyList_Type` mapping slot, `list_subscript`,
`PySlice_Check`, `_PyIndex_Check`, and the `PySlice_Type` layout to prove that
only the slice branch is reachable. Both selected wrappers then call the
opaque `list_slice_subscript` leaf with identical operands. Its body and all
outside-guard generic branches remain unparsed.

Current `BINARY_OP_SUBSCR_TUPLE_INT` deliberately uses a distinct-body
indexed-sequence capability because its paths do not share a leaf call. The
source receipt binds the exact tuple/compact-int/nonnegative/bounds guards,
compact-long conversion, tuple layout and indexed cell, `Py_NewRef` and
`PyStackRef_FromPyObjectNew`, plus the generated success-only retained-input
postlude. Fast `PyTuple_GET_ITEM` and the selected generic
`PyObject_GetItem -> tuple_subscript -> _PyNumber_Index ->
PyNumber_AsSsize_t -> PyLong_AsSsize_t -> tuple_item -> Py_NewRef` route are
independently normalized to the same observation. Branches unreachable under
the guard stay opaque. This proves the source-bound quotient used by the
specialization theorem; raw whole-interpreter heap adequacy remains a
separate boundary.

Current `BINARY_OP_SUBSCR_LIST_INT` selects the same capability from a
signed-index profile. Source evidence binds `_PyLong_CompactValue` and the
negative-index length adjustment in both the fast macro and the selected
generic `list_subscript` route. The fast `PyList_GET_ITEM` cell read and the
generic `list_item -> list_get_item_ref` route are normalized to the same
indexed list cell plus logical new-reference observation. The CPython source
is preprocessed with the active build configuration so the sequential
`list_get_item_ref` provider is selected and content-bound; the free-threaded
atomic/retry form is not silently assigned the sequential meaning. Outside-
guard branches remain opaque, and the proof consumes neither a handwritten
list-index helper nor a reviewed whole transition.

Current `BINARY_OP_SUBSCR_USTR_INT` selects the same capability from an
explicit ASCII-result profile. Its runtime guards prove an exact Unicode
container, an exact compact nonnegative integer index, an in-bounds character,
and `c < 128`. The source receipt follows only the selected generic
`unicode_subscript -> unicode_getitem -> unicode_char -> get_latin1_char`
branch and binds both Unicode readers, all three storage widths,
`LATIN1 -> _Py_LATIN1_CHR`, the singleton root and 128-entry ASCII array, and
the borrowed stack-reference implementation. Fast and generic routes are
normalized to the same immortal ASCII singleton borrow plus the generated
success-only retained-input postlude. Outside-guard branches stay opaque.

Current `BINARY_OP_SUBSCR_STR_INT` selects a second Unicode reader dialect of
the same capability. Its compact-ASCII guard is source-bound to
`PyUnicode_IS_COMPACT_ASCII`; together with the compact nonnegative index and
bounds checks it justifies the fast `PyUnicode_1BYTE_DATA(str)[index]` read and
the resulting `c < 128` assertion. Only the exact-Unicode generic branch is
followed through `unicode_getitem -> PyUnicode_READ -> unicode_char ->
get_latin1_char`. The two distinct readers normalize to the same immortal
ASCII singleton borrow and retained-input postlude. The capability consumes
no helper or reviewed whole transition, keeps every outside-guard branch
opaque, and rejects an offset-mutated read or a missing compact-ASCII binding.

Current retained-input `COMPARE_OP_INT`, `COMPARE_OP_FLOAT`, and
`COMPARE_OP_STR` use a third family-neutral binary capability. It content-binds
each exact-type guard, opcode-only installation and preservation of `oparg`,
the selector facts, each fast action, and only the exact type's branch that the
guard can reach. The integer route follows compact `long_compare`; the float
route follows only `float_richcompare`'s float/float arm and checks every
selector's C operator. The string route binds `_PyUnicode_Equal`,
`PyUnicode_RichCompare`, and the shared `unicode_eq` source leaf, then projects
the installed `Py_EQ`/`Py_NE` invariant to a negation bit. It proves the
relation without assigning a handwritten meaning to `memcmp`: both sides must
call the same content-bound leaf with the same operands. Each selected pair is
independently normalized to one canonical Boolean C observation and then
composed with a generated mixed postlude (retained fast result, consuming
generic result). The top theorem uses one CompCert-derived transition and no
helper/whole-uop contract. The generic `PyObject_RichCompare` C-stack check
remains a real resource precondition in generated `State`; it is not
documentation-only metadata. CPython 3.14's consuming comparison shapes remain
fail-closed pending separate source-bound normalizations.

The three exact-sequence unpacking rules now use one family-neutral,
source-shaped CompCert capability rather than direct tuple/list item meanings.
For each rule, extraction follows the exact-container guard and the selected
generic route through `_PyEval_UnpackIterableStackRef`, `PyObject_GetIter`, the
configured iterator slots, and the concrete tuple/list storage reader. It also
binds the complete fast macro and generated tier-1 target sufficiently to
recover dynamic versus fixed-two arity, reverse output order, stack-pointer
placement, logical new-reference ownership, and input close. The two paths are
independently lowered to one canonical whole-loop C observation; the generated
Rocq theorem uses the CompCert execution agreement only under the extracted
guard and keeps the generic behavior outside that guard opaque. The capability
fails closed if those source shapes drift. Allocation failure and the
free-threaded list atomic/retry implementation are not silently erased: they
remain explicit runtime-profile exclusions pending their own observation
model.
The same capability kernel-checks all three rules on held-out CPython 3.14
with three derived and zero trusted requirements. Its two preprocessor
implementations of `_PyStackRef_FromPyObjectSteal` are both checked for the
same logical-steal shape and content-bound; the extractor does not select one
by function name alone.

The latest strict observable audit of current CPython 3.16 discovers 91 rules
and creates 75 `compcert-evidence:*` providers; all 75 provider certificates
kernel-check, and all 110 registered evidence providers pass. Thirty-eight
rule plans use only source-derived requirements. Thirty-seven CompCert-backed
plans retain explicit context frontiers: six
iterator/truth plans plus `CALL_LEN`, `CALL_TYPE_1`, `CALL_BUILTIN_CLASS`,
`CALL_ISINSTANCE`, `CALL_LIST_APPEND`, `CALL_KW_NON_PY`,
`CALL_EX_NON_PY_GENERAL`, `CONTAINS_OP_DICT`, and
`CONTAINS_OP_SET`, both `STORE_SUBSCR_{DICT,LIST_INT}` rules, plus all three
`COMPARE_OP_{INT,FLOAT,STR}` rules, plus `LOAD_ATTR_INSTANCE_VALUE`,
`LOAD_ATTR_SLOT`, `LOAD_ATTR_WITH_HINT`, and the five method/nondescriptor
cache profiles, `LOAD_ATTR_MODULE`, both `LOAD_ATTR_CLASS` variants, both
`LOAD_GLOBAL_{MODULE,BUILTIN}` rules, `STORE_ATTR_SLOT`,
`STORE_ATTR_INSTANCE_VALUE`, `JUMP_BACKWARD_NO_JIT`, and `RESUME_CHECK`.
The complete TCB contains 246 selected requirements: 120 derived, 15 reviewed
whole-transition meanings,
and 111 reviewed state
frontiers, with zero reviewed helper or
miscellaneous requirements. Ninety rules select a unique schema and 89 final
proofs close.
`FOR_ITER_GEN` remains open and `SEND_GEN` remains unsupported because the
audited source lacks the recursion guard before `_PUSH_FRAME`; this expected
fail-closed result makes the strict command return nonzero. The bound inventory
and run IDs are respectively
`10bfc1b25d63716461c562cec058124fd4703f83ad956816396ceb4c42071402`
and `2f145866ae5ed667dfcc02e53066b80f7ae21823c161188d861e6a1bb1d1bf1a`.

The new provider is `JUMP_BACKWARD_NO_JIT`. Control-flow construction
evidence selects the tier-1 periodic-check/backward-target source shape, and
the generic slice follows only the installer-selected non-JIT redispatch
route. Independent fast and generic C bodies expose the periodic exception or
`current_offset - oparg` target; CompCert relates their full Clight
trace/temporaries/memory/outcome observation. This removes
`trusted:macro:JUMP_BACKWARD_NO_JIT` while retaining the verifier/decoder fact
`oparg <= current instruction offset` as one reviewed context frontier. The
capability rejects JIT-bearing shapes rather than assigning them the tier-1
meaning.

`RESUME_CHECK` is the second control-transfer provider. Its construction
evidence binds the untraced tier-1 installer branch, the Emscripten clock,
eval-breaker/version, and TLBC deopt guards, and only the reachable generic
RESUME maintenance route. The independent fast and generic Clight functions
both denote the zero-stack silent continuation, so the kernel-checked relation
replaces `trusted:uop:_RESUME_CHECK`. Two context frontiers remain explicit:
the matching generic maintenance checks must be observationally silent, and
the free-threaded bytecode replacement/Emscripten mutation effects are
represented only by their extracted guards. `RESUME_CHECK_JIT` fails the
tier-1 profile rather than inheriting this proof.

`LOAD_ATTR_CLASS` and `LOAD_ATTR_CLASS_WITH_METACLASS_CHECK` are the next two
profiles promoted through the existing LOAD_ATTR capability. Their
construction evidence selects immutable- or versioned-metaclass installation,
while the generic extractor follows only the class-provider branch and binds
the exact class-dictionary `_PyType_LookupStackRefAndVersion(type, ...)`
statement. The fast action is `_LOAD_ATTR_CLASS` in both cases, directly or as
a macro member. Independent fast/generic Clight observations remove the two
whole-transition contracts. Three context frontiers remain per rule for
metaclass descriptor classification/version invalidation, class descriptor
classification/version invalidation, and borrowed descriptor lifetime under
MRO invalidation.

Independent full-inventory audits also exercise source drift across revisions.
CPython 3.14 commit `8ece4da730f21e7fb1bf1f14fb0c66ba7f7cec9d`
completed 84/84 extractions, unique typed matches, and kernel checks (83
refinements and one refutation). CPython 3.15 commit
`10c48a93598883bc8882909f9d5f56f99f9d2c38` completed 91/91 of each
(89 refinements and two refutations). CPython 3.16 commit
`cd98657f0a8767e44c1db40dadedb5e278f7bdac` completed 91/91 of each
(89 refinements and two refutations). These are revision-specific audit
receipts, not a claim that arbitrary future CPython semantics need no new
reviewed contract or Rocq model.

The extracted generic path contributes content-addressed source-route and
dispatch evidence. Most families still use reviewed family/model lemmas for
its Rocq interpretation. Compact integer add/subtract/multiply are one
exception: the extractor embeds only the `_PyLong_BothAreCompact` true branch
verbatim, `clightgen` translates it, and the kernel checks its observation
contract. CPython 3.14 exact-int arithmetic is a second exception: fast and
generic wrappers are compiled together and related through their same opaque C
leaf. CPython 3.16 direct exact-float arithmetic is a third exception. The
bridge independently extracts the `ob_fval` reads, C operator, and opaque
`PyFloat_FromDouble` call from the fast uop and only the guard-reachable
`float_add`/`float_sub`/`float_mul` method. The two normalized wrappers compile
to kernel-proved identical Clight functions.

CPython 3.14 consuming exact-float arithmetic is a fourth slice. The bridge
extracts the same guard-reachable payload calculations but does not pretend
that `_PyFloat_FromDouble_ConsumeInputs` and the generic box-then-release order
have identical raw memory executions. Instead, the kernel relates the
identical payload functions through a fixed observation containing the payload
or `MemoryError` and successful `2 -> 1` stack arity. Allocation addresses,
freelist state, refcount order, and the transient error stack after frame
unwind are hidden. The relevant helper, cleanup, freelist, no-memory, guards,
installer, and selected generic route are content-bound; compiling and proving
the full source-to-quotient normalization remains an explicit adequacy TODO.
The fifth exact-unicode slice content-binds the exact-string guards, both
installed selectors, `_PyEval_BinaryOps`, number/sequence slot dispatch,
`PyUnicode_Type`'s slot tables, and the shared `PyUnicode_Concat` leaf. Fast
and selected-generic wrappers compile to the same Clight function.  Source
shape selects CPython 3.14's consuming fast postlude or CPython 3.16's
retained-input cleanup postlude; both normalize to the same returned-pointer
or null/error observation and successful `2 -> 1` stack arity. The extractor
also binds the generated fast/generic `TARGET` blocks and their `error` or
`pop_2_error` labels in `GeneratedTier1BinaryPostludeIR`. The same extractor
and typed Rocq receipt are used by 3.14 exact-int shared-leaf, 3.16
direct-float, and 3.14 consuming-float proofs. A consuming helper is recorded
as a distinct cleanup realization with zero target-local close calls. Rocq
checks the cleanup/error/store/delta receipt by computation and embeds it in
the observable postlude used by each refinement theorem. No character-
sequence meaning is assigned to the Unicode leaf. This is stronger than a
`bytecodes.c`-only shape receipt, but a direct CompCert adequacy theorem for
the full `_PyStackRef`, consuming-helper, and interpreter-unwind
implementation remains open.
The guarded-unary truth slice content-binds the installer/runtime
guards and selected `PyLong_Type.nb_bool -> long_bool` route to the same
opaque `_PyLong_IsZero` leaf as the fast uop, then proves identical unary
Clight execution and the false/true `1 -> 1` postlude. The same typed grammar
binds the `None` direct-false route and the exact-bool True/False projection;
all three use one common CompCert builder without materializing unrelated
truth slots. `GeneratedTier1UnaryPostludeIR` additionally reads the actual
`Python/generated_cases.c.h` fast/generic targets for all six supported truth
rules. It content-binds guard-to-`TO_BOOL` deopt order, result realization,
cleanup placement, the generic `error` edge, and the net `1 -> 1` transition.
The renderer materializes these fields as a typed
`generated_unary_postlude_receipt`, proves its checker by computation, and
wraps each constant, predicate, natural-measure, or singleton-measure
postlude with that receipt. CPython 3.14's action-local/branch-local cleanup
and the current separated `_POP_TOP*` form are accepted as distinct source
realizations of the same observation; unknown or mixed forms fail closed.
`GeneratedUnaryCleanupNormalizationProfile` additionally binds the actual
generated cleanup call symbols and the configured release-mode tagged
stackref implementation. It normalizes equal closes, non-NULL `XCLOSE`, and
exact-type specialized closes to one opaque runtime transition included in
both compiled Clight wrappers. Exact-bool and None guards plus the configured
valid-stackref invariant establish a tagged immortal input, so the selected
generic close is residualized to a no-op. Drift in the close primitive,
ownership test, singleton tags,
deallocator dispatch, exact deallocator, or type slot fails closed. For routes
without one of the concrete certificates below, compiling the complete
observable refcount/deallocator path and proving the source-to-runtime-atom
normalization remains an adequacy task; the cleanup event is never silently
erased from the action certificate.
For the configured non-NULL `XCLOSE`/`CLOSE` and equal-`CLOSE` routes, the
implementation goes further: it byte-binds both generated call statements,
alpha-normalizes only differing source-local argument binders, compiles them
with the exact release helper bodies, and proves the full call-bearing wrapper
executions equivalent in the concrete CompCert global environment. Constant
and natural-measure actions in the current and CPython 3.14 source shapes also
embed this helper translation unit in the main action and use an internal
canonical CLOSE function instead of the synthetic cleanup event. The concrete
trace/memory behavior therefore participates in final action identity. Other
term/source shapes and deallocator routes still use the more abstract
normalization and remain the generalization boundary.
The current exact-string route has an additional guard-selected certificate.
It content-binds the generated `CLOSE_SPECIALIZED`/`CLOSE` statements, both
StackRef helpers, both mortal-decref helpers, `_Py_Dealloc`, the exact Unicode
wrapper, `PyUnicode_Type.tp_dealloc`, and the selected `unicode_dealloc` leaf.
The fast Clight body calls the selected effect directly, while the generic
body retains a constant-true selected branch and a distinct unselected branch.
Rocq proves that the ASTs differ, proves the generic branch projects to the
fast execution, and lifts that relation through the common ownership test,
observable refcount decrement, zero branch, and ref-tracer event. The resulting
same-state execution theorem is imported into the generated `TO_BOOL_STR`
proof. No Unicode cleanup helper meaning is assigned. Because the actual
specialized target does not publish
the frame while generic `TO_BOOL` does, the independent callback/frame
noninterference frontier remains explicit; same-state cleanup equality alone
does not discharge that intermediate-state obligation. The remaining atom is
lowered to the common typed frame-observer/noninterference capability rather
than an unconstrained proposition.
Configured preprocessor products used by the compact-int route stay in the
content-addressed CompCert receipt. They are deliberately excluded from the
CPython-root source-span ledger, which reopens only real checkout files; the
production proof-plan validator therefore checks both provenance classes
without treating a generated artifact as a missing CPython file.
`GeneratedUnaryStackCommitNormalizationProfile` performs the parallel
receipt-driven lowering for result placement. Preserved input, current-slot
overwrite, CPython 3.14's true-selected balanced pointer round trip followed
by overwrite, and pop/push produce a companion pair of C functions that
retain the fast realization and generic pop/push. The slice uses
`void **stack_pointer`, `void *result`, and a separate integer
`selected_true`. The pointer cells are the source-verified
`PyStackRef_AsPyObjectBorrow` projection of `_PyStackRef`: they retain the
object pointer, erase only the ownership tag, and inherit the configured
64-bit/eight-byte width. CompCert keeps their pointer arithmetic, top-cell
`Sassign`, `Mem.storev`/`Mem.loadv`, and final load. Generated certificate
lemmas bind the exact Clight bodies to the common four-form memory AST. Rocq
allows the two internal final memories to differ but proves that both bodies
return the same observed object pointer and restore the stack-pointer
temporary. For these truth paths that pointer is the canonical Boolean result.
The main
action wrappers emit one `_CRISStackCommitBool` call after cleanup; the
companion execution theorem now justifies this observation quotient. It also
ties each canonical term to the precondition that excludes the selected
generic `error` edge: direct constants/projections and C `_Bool` predicates
have no error channel, while measure-backed terms use their nonnegative or
valid-packed representation relation. This avoids parsing unrelated generic
truthiness errors. The remaining adequacy boundary is the connection from
actual tagged `_PyStackRef` cells to the source-bound `void **` observer
quotient, plus cleanup/refcount memory effects. Nonpublishing specialized
cleanup is now represented by a guard-residualized SourceEffect call frontier
rather than one undifferentiated assumption.
The source profile already content-binds the configured carrier, constructors,
tag mask, null test, and observer. The eight-byte pointer round trip, observed
stack write/load, and pointer restoration are kernel-checked in CompCert
memory.
The generated receipt additionally classifies the frame publication enclosing
cleanup. It distinguishes 3.14 `Set/CLOSE/Get`, current
`Set/Validate/CLOSE/Invalidate`, specialized cleanup with no explicit
publication, and cleanup residualized to no event. The receipt also records
the cleanup-visible live prefix: popped input or a live canonical Boolean
result. The exact helper bodies are content-bound, and their field-store effect
is lowered to an addressed `frame->stackpointer` cell. A generated `void ***`
C slice retains the actual fast/generic publication values; its common Rocq
theorem allows different final memories and proves only equality of the
normalized live-prefix pointer. The canonical Boolean source receipt closes
the extra-root case. For specialized cleanup with no publication, the selected
destructor is followed through source-local calls. Guard helper conjuncts prune
unreachable branches, and the resulting content-addressed
macro/indirect/observable-call frontier has status
`open-source-effect-frontier`. Generated Rocq exposes those exact atoms through
`cleanup_frontier_runtime_precondition`; no helper spelling discharges them.
The exact-string traversal recognizes that the exact wrapper and the
guard-selected type slot reach the same `unicode_dealloc` leaf. It cuts the
deep runtime expansion there and imports the same-state CompCert certificate
above, while retaining the distinct frame-publication noninterference
obligation rather than treating a common callee name as contextual safety.
This sole atom uses the same typed observer and kernel-checked
frame-observing counterexample as the allocator callback boundary, leaving no
anonymous residual frontier premise.
Configured preprocessing is not limited to a macro's defining header:
guard-reachable non-root functions are selected per source file and projected
back into the SourceEffect index, with complete source/preprocessed hashes and
pre/post region hashes in the receipt. Configured-out definitions are retained
as evidence, which resolves mutually exclusive GIL/free-threaded source
providers without a filename choice. Direct-call argument propagation also
resolves a local function-pointer parameter to the unique function passed by
the selected caller; the compact-int cleanup therefore continues from
`dofree` into `PyObject_Free`. This projection is currently source evidence,
not yet a Clight semantic theorem for all of those selected function bodies.
One formerly open indirect call is now discharged automatically. The
configured guard identifies the exact runtime type; the active feature
predicate identifies its flags field and tested bit; and SourceEffectIR keeps
the complete designated flags initializer. A generated C probe retains an
arbitrary slot-calling RHS behind `&&`. CompCert/Rocq proves the configured LHS
is zero, returns with `E0`, and never executes that RHS. The imported
certificate removes `tp_is_gc` from the cleanup frontier without assigning
meaning from `PyLong_Type`, `_PyType_HasFeature`, or `tp_is_gc` spellings. The
current exact-int frontier consequently contains only the allocator-owned
indirect callback in `Objects/obmalloc.c`. A second source-derived receipt
classifies that atom structurally. It links the record-field call and context
projection to a selector case that copies a caller-provided whole record, an
externally linked wrapper that forwards those parameters, the carrier macro,
and the aggregate declaration containing both fields. It does not erase the
atom: the generated obligation becomes
`cleanup-mutable-callback-noninterference:<hash>`, and Rocq metadata binds the
frontier atom, receipt, record-layout hash, status, and obligation. The common
Rocq model treats the callback as an arbitrary observer of unpublished versus
published frame state. A private/constant observer satisfies the generated
noninterference predicate, while a frame-observing callback is a
kernel-checked counterexample. Generated `State` records therefore require a
typed observer and a proof of that predicate instead of an unconstrained
`cleanup_frontier_runtime_precondition : Prop` field.
The generated macro observation pairs the Python truth result with an optional
callback observation. The specialized route evaluates that observer at the
unpublished frame state, the selected generic route evaluates it at the
published frame state, and the refinement proof consumes the typed
noninterference theorem to equate the two values.
The generic side separately retains the published-prefix-safety obligation.
Across all covered slices, generic behavior outside the specialization guard is
not parsed into the proof.

Mutation tests cover opcode/uop alpha-renaming, weakened exact-type guards,
helper/operation disagreement, missing contracts, malformed typed layouts,
and unresolved semantic atoms. Missing or changed evidence never falls back
to an opcode-name backend: it remains rejected, unsupported, or open.

This prototype does not yet prove arbitrary C helper bodies. Compact-long
arithmetic, exact-int same-leaf wrappers, CPython 3.16 direct exact-float
actions, CPython 3.14 resource-abstracted consuming exact-float actions, and
exact-unicode same-leaf actions are the first source-to-Clight vertical
slices. The
helper name locates a definition but contributes no arithmetic meaning. The
fast body and guard-selected generic branch each reveal their own C operator;
the bridge requires them to agree, checks the active 30-bit digit and signed
64-bit `stwodigits` representation, and compiles the exact fragments with
CompCert. Generated Rocq theorems prove their Clight big-step non-NULL payload
or NULL observations, and the generated relational CRIS proof is instantiated
with an empty human helper catalog. A fast NULL is consumed as a non-raising
fallback to the selected generic path, rather than collapsed into an
allocation exception. The content-addressed receipt also binds the source
definitions of `medium_value`, `medium_from_stwodigits`, and
`_PyLong_FromSTwoDigits`. Inputs use a compiled copy of the release one-digit
`_PyLong_CompactValue` core. A separate signed-`stwodigits` observer reads a
second 30-bit digit only for returned values, so no stronger decoder is
substituted into the helper C body. The output payload relation is fixed by
that observer rather than by a caller-chosen relation or manual decoder atom.
The tag layout, digit-count shift, configured digit width, ABI inputs, and the
two distinct roles are content-bound. Rocq fixes each Clight function, proves
the output observer memory-pure, and proves the two-digit bound for every
supported binary operation under the compact guard. The generated State can
no longer select either
`function_entry` or `genv`. The selected GIL-enabled 64-bit object header,
`long_value` offset, and compact-long size are source-bound and kernel-checked.
Both complete boxer controls, the one-digit writer, and the guard-reachable
two-digit writer/large-boxer path are now normalized into internal C
definitions in the generated programs. Their
source profile additionally binds small/medium range constants, freelist
selection, and long-tag writes. Four kernel shape theorems identify the fast
and generic small/medium classifiers with common canonical Clight functions,
so the Rocq State cannot replace their predicates. The small-int provider is
also internal: its table-index address computation is proved from Clight and
the actual provider body plus `-5..1024` initializer are content-bound. The
explicit shared frontier is therefore the lower `_PyStackRef` pointer/null projection, freelist,
allocator, object initialization, two-digit `long_alloc`, and error-indicator
semantics. Eight kernel theorems bind the three fast and five generic external
declarations to their exact symbols and ABIs in the actual generated
global environments; they are no longer only strings in the evidence ledger.
The compact theorem retains direct generic and after-fallback generic
executions. Direct generic shares fast's initial C memory, and fallback generic
starts from fast's actual final C memory. Common kernel lemmas derive all three
result observations and action contracts from the concrete Clight executions;
callers no longer provide those conclusions or per-run model bindings. Each
actual `Values.val` return is bound to its `exec_stmt` outcome and mechanically projected by
`compact_result_observation`: NULL is fallback/error and a non-NULL value is
read through the compiled decoder. The former broad functional-model adequacy
record has been removed. The State exposes no small-provider contract; the
small provider, both medium writers, and the two-digit large writer are derived from
their actual Clight tag/digit stores, the large boxer is derived from its
Clight allocation/write/return control, and pointer projection is
proved directly from Clight cast evaluation inside the normalized model.
CPython's tagged `_PyStackRef` is discharged by a source-verified typed
quotient: the CompCert pointer and ownership bit are retained separately and a
common Rocq theorem erases only the non-observable tag.
Canonical Clight body theorems derive the concrete internal boxer functions'
`eval_funcall` result contracts, and common kernel lemmas combine those results
with proved global-environment bindings to derive function lookup, argument
evaluation, result casts, and destination-temporary updates for the actual
named/direct call sites. The resource-abstracted observation policy uses
`compact_binary_resource_abstracted_dispatch_contract` to prove inclusion in
the selected generic value-or-`MemoryError` outcomes; no allocator-coupling
premise remains in State. Execution witnesses are required only when the
extracted guard is true, leaving outside-guard generic behavior opaque. The
compact primitive receipt covers only the guard's true C block, so unrelated
false-branch edits are not proof inputs. The receipt content-binds both boxer
bodies and every source definition used by their normalized control and checks
their shared success path plus distinct failure effects. The evidence receipt
lists five stateful lower runtime atoms; they are external resource effects,
not helper-specific semantic premises. The already-compiled internal boxer
bodies are no longer an assumed boundary.
The evidence also content-binds `PyObject_Malloc`, `PyMem_SetAllocator`, and
`set_allocator_unlocked`. Since the object allocator is a replaceable mutable
callback, strict resource-observing equality is not unconditional: the common
Rocq module proves a transient-failure counterexample in which the fast attempt
fails but the post-deopt retry succeeds. The report therefore requires an
the explicit resource policy for the production refinement theorem and lists
strict three-run equality separately as an optional C-fix/failure-stability
strengthening.
The exact-int relation does not need those
arithmetic/representation meanings, but its exact-type guard to
`CHECK_BINOP`/number-slot route is still a source-bound common bridge. The
compiled wrapper has also not yet been composed with the uop's cleanup and
error path. Arbitrary-size large-integer algorithms outside the independently
proved two-digit guard bound, and other helper bodies, remain explicit
contracts or future C-verification obligations. The `LOAD_ATTR` case
also shows why guard syntax alone is insufficient: type-version/cache
invariants must connect the optimized memory read to generic lookup that may
otherwise execute descriptors or user code. The prototype models the
`specialize_dict_access_inline` cache writes and derives `cache_sound` from an
explicit contract covering descriptor analysis, inline layout, and recursive
type-version invalidation.

## Next automation boundary

The bytecode-side extraction is complete for all 91 family members in the
pinned CPython revision: 89 are proved, two have compiled
verification-failure regions, and none remain open.
Cache construction and execution guards are mechanically joined
for `LOAD_ATTR_PROPERTY` and `LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN`; a shared
Rocq backend proves both rules and one CRIS theorem lifts them to contextual
refinement. Per-target dataflow provenance now drives a typed Rocq certificate
for `COMPARE_OP_STR`: the extracted false branch of
`cmp != Py_EQ && cmp != Py_NE` is normalized and proved sufficient for the
selector invariant consumed by the CRIS interface. `TO_BOOL_ALWAYS_TRUE` now
extends that approach across three source files: its validator, locked version
assignment, cache write, execution guard, and recursive invalidation sites are
joined into a typed generated certificate. The common guarded-unary IR
separately lowers the full fast macro and the guard-selected generic final
`return 1` to the same constant-true term; CompCert checks that action
agreement without a helper contract. The structure matcher selects
`truthiness.type-version-always-true.v1` from normalized guard/cache/stack/action
and construction protocols without consulting the opcode or uop spellings.
The residual claim that matching valid tags preserve the validated truth-slot
property remains an explicit stateful context frontier, not an action-
agreement premise. The versioned-property schema now also joins
`LOAD_ATTR_SLOT`'s two producers and `LOAD_ATTR_WITH_HINT`'s dataflow-resolved
producer to `_PyAttrCache` execution reads. Both are proved through CRIS.
The same cross-file scheme now covers three `STORE_ATTR` backends. For
`STORE_ATTR_SLOT`, the extractor joins the `OBJECT_SLOT` decision and cache
writes to the type-version/lock guards and raw slot write. For
`STORE_ATTR_INSTANCE_VALUE` and `STORE_ATTR_WITH_HINT`, it follows the
dataflow-resolved installation target back to the dispatcher's `ABSENT` case,
records the managed-inline or materialized-dictionary routing edges, and joins
the helper's version/index writes to every bytecode cache read. The inline
backend additionally certifies that `_LOCK_OBJECT`'s syntactic `value` operand
is owner stack offset zero after macro composition. Generated inputs retain
only the semantic descriptor/layout/version/name-stability contracts that
source structure cannot establish by itself. A concrete Rocq counterexample
shows why runtime guards alone cannot replace that hybrid boundary.
For `LOAD_ATTR_WITH_HINT`, the extractor also recovers guards hidden behind
enclosing C `if` blocks whose DSL macro argument is merely `true`; only the two
GIL-disabled ownership/incref retry paths are excluded. `LOAD_ATTR_MODULE`
extends the same source-shaped capability to dictionary keys versions. Its
generic extractor follows only the installer/runtime-guard-selected module
route through `_PyObject_GetAttrStackRef`, `_Py_module_getattro_impl`, and
`_PyObject_GenericGetAttrWithDict`; it does not interpret the other generic
attribute branches. The selected `PyDict_GetItemRef` cell, new-reference
event, owner cleanup, and conditional-NULL stack suffix are compiled into the
same CompCert observation as the fast path. One reviewed frontier remains for
module-getattro and cache-to-dictionary version/index adequacy. The
method/nondescriptor extractor
now follows all five paths through `specialize_attr_loadclassattr`, including
negative `else if` edges, joins the `keys_version`/`dict_offset` union and
borrowed `descr` pointer to execution reads, and generates one indexed Rocq
certificate consumed by five opcode backends. The class extractor additionally
distinguishes the immutable-metaclass path from the mutable-metaclass path,
where cache offset 1 holds the metaclass version and union offset 3 holds the
class version. Both are joined to their distinct execution guards. Together
with the callable LOAD_ATTR proof, all specialized LOAD_ATTR family members in
the pinned revision now have semantic backends. The complete specialized
`UNPACK_SEQUENCE` family is also proved: list locking and arity checks are
extracted from execution uops, while a dedicated installation certificate
derives that `UNPACK_SEQUENCE_TWO_TUPLE` can only be installed for operand 2.
The six direct `BINARY_OP_SUBSCR` rules are proved through one indexed
semantics. Their backends reject drift in the
complete macro and guard schemas, model dictionary/list-slice Python
exceptions, and retain the negative compact-ASCII installation provenance
that distinguishes `USTR_INT` from `STR_INT`. `BINARY_OP_SUBSCR_GETITEM` now
extends the same CRIS theorem with the first per-type specialization-cache
proof: extraction joins descriptor selection, pointer/version construction,
execution reads, type/MRO cache clearing, recursive subclass invalidation,
function-version invalidation, stack-space guards, and frame transfer. A Rocq
counterexample proves that the runtime version guards alone cannot replace
cache provenance. Its schema-2 source certificate structurally checks branch
containment rather than searching source strings: rejection returns,
success-guarded cache writes, lock ordering, free-threaded preprocessor
context, and heap-type-guarded clears all have negative mutation tests. The
first CALL-family schema now performs the same join for all four direct and
bound-method Python-call rules, including exact `PyMethod_Type` expansion into
`im_func` and non-NULL `im_self`. For the direct and bound-method exact-arity
variants on the current source, a source-derived frame IR follows the installer parameter classifier,
exact-arity/stack/recursion guards, `_PyFrame_PushUnchecked`,
`_PyEvalFramePushAndInit`, `initialize_locals`, the common frame initializer,
checked stack allocation, `DISPATCH_INLINED`, and recursive entry. It projects
only callable/self/ordered arguments, caller-stack consumption, frame base and
previous/current links, return offset, recursion, exception/outcome, trace,
temporaries, and memory. CompCert checks distinct fast and selected-generic
Clight functions, and the resulting proof plan contains cache-lifecycle plus
frame-transition derived contracts with no reviewed exact-frame contract.
The bound variant additionally binds and normalizes both the specialized and
generic method-expansion bodies. Changing the positional copy from `args[j]`
to `args[j + 1]`, or the generic bound callable from `im_func` to `im_self`,
is rejected even though all helper names remain unchanged. The general rules
now extract a separate shared-provider IR. It proves that fast and
selected-generic paths pass the same callable, optional receiver, ordered
argument base/count, locals and caller to `_PyEvalFramePushAndInit`. The
provider remains opaque, and its complete Clight execution set retains
`ERROR_NO_POP`, allocation or argument-binding exceptions, trace, temporaries
and final memory. Consequently these rules no longer use the reviewed
outcome-bearing hybrid frame contract. This work also forced the general IR to
distinguish logical slot ordinals from physical offsets such as `oparg + 1`,
and fixed exit classification so NULL-sentinel guards are not silently
discarded as allocation failures. `CALL_NON_PY_GENERAL` now extends this
schema across all four source installation fallbacks. Its generic source
binding records the Python-inline and instrumentation selectors as false, so
no other `_DO_CALL` branch is semantically bound or compiled to Clight. The
source index may still retain unknown effects from those branches as
fail-closed provenance. The current direct and
instrumentation-capable vectorcall helper bodies become identical after
removing exactly that false instrumentation block. A distinct-body CompCert
certificate checks optional-self argument shift, the common opaque helper
call, raw-vectorcall failure, the shared `_CHECK_PERIODIC_AT_END` failure,
trace, temporaries, final memory and outcome. The generated top theorem
consumes this certificate directly: both former frontier contracts and the
trusted fast-uop contract are replaced by one CompCert-derived requirement.
The older consuming-stackref source dialect is still fail-closed pending its
corresponding normalization profile.
The exact and general Python-frame CALL top theorems expose pointwise equality
of Clight execution-observation membership. Their generated CRIS bridge does
not return the relation as a Coq function. Instead it exports a
`State * CObservation -> unit` membership query guarded by `guarantee`.
The pointwise `iff` theorem directly simulates these queries, and the common
CRIS adequacy lemma closes rule-local `ctx_refines` without adding
propositional extensionality.
`CALL_BUILTIN_FAST`, `CALL_BUILTIN_FAST_WITH_KEYWORDS`, and
`CALL_BUILTIN_O` now reuse that variable-width representation and one
parameterized Rocq semantics. Their
source join checks the three relevant `specialize_c_call` calling-convention
arms, exact-C-function
guards, `oparg + 1` physical offsets, direct helpers, stack pops, and both
Python-exception effects. For the exact-C-function route, eleven content-bound
source slices also identify recursion entry/restore and result validation.
Their two typed conditions remain explicit theorem-domain premises, while a
generated CompCert certificate proves equality of the admissible residual
observation quotient. The strict current-source plan therefore selects five
derived contracts and zero trusted contracts without claiming that the
type/flags guard establishes recursion success. For `CALL_BUILTIN_O`, CPython
3.14's action-local guard prefix and current CPython's separate guard members
lower to the same MacroEffectIR only after source ordering establishes
`guard-evaluation-prefix-before-native-action`; their source-witness hashes
remain different. Both revisions therefore use
`call.exact-cfunction-fastcall.v1` without a version/opcode layout case. All
four method-descriptor
rules now extend that
join through `specialize_method_descriptor`: the extractor certifies the four
flag selector arms, exact descriptor and receiver types, physical
`oparg + 1`/`oparg` stack positions, arity, the `NOARGS`/`O` recursion guards,
direct-call failures, stack pops, and periodic exceptions. One name-independent
`call.exact-method-descriptor.v1` structural template selects all four calling
conventions and instantiates the parameterized Rocq semantics. The same four
routes now continue through the common guard-selected native-payload CompCert
builder. It independently extracts descriptor validation, receiver shift,
native entry/payload, recursion/result conditions, and the periodic suffix;
the final Rocq proof selects six derived requirements and no reviewed/helper
contract. A held-out CPython 3.14 consuming `FAST` route uses the same builder.
Exact-C-function and exact-method-descriptor evidence receive distinct
capability-scoped contract IDs because their generic validation domains are
different. The three single-argument
builtin-class rules now join `specialize_class_call`'s immutable-class and
`nargs == 1 && oparg == 1` selectors to their execution macros. Their indexed
source certificate makes the installed arity available to guard sufficiency;
a Rocq counterexample proves that the runtime callable/null guards alone do
not imply it. The three variants now share the name-independent
`call.exact-builtin-class-one-arg.v1` template. Their observable extractor now
continues through the exact type's `tp_vectorcall` initializer and selects
only the guard-reachable provider. TYPE proves the common argument-zero type
projection, STR proves the common opaque unary call, and TUPLE proves the same
opaque unary call through the exact-type constructor. The generated Clight
pair assigns no Python meaning to any provider name; it proves only selected
result/error/stack observation agreement, while the Rocq generic transition
is independent of the specialized transition. The generated
`OneArgSourceCheckedRefinement` stores both exact Clight agreement proofs and
the Outcome refinement; the public refinement is obtained only by destructing
that record. STR and TUPLE consume three derived requirements and no reviewed
contract. TYPE consumes those receipts plus one named
generic-periodic-quiescence frontier. Current CPython and a held-out 3.14
consuming form have the same semantic hashes, different source bindings, and
all final `.vo` files pass. `CALL_LEN` retains the
fixed-purpose one-argument route through `specialize_c_call`'s dominating
function-pointer/arity checks and the positive `len` selector path. Its
indexed Rocq certificate makes those installation facts available to runtime
guard sufficiency; a counterexample shows that installed `oparg = 1` does not
follow from the execution guard alone. Its guard-selected observable IR also
follows the cached callable through `_PyBuiltin_Init`'s method table and
`pycore_init_builtins` cache write to `builtin_len`. The fast
`PyObject_Length` wrapper is checked as a direct `PyObject_Size` alias, and
both fast and selected-generic routes must pass the same nonnegative length to
the same `PyLong_FromSsize_t` boxer with matching negative/NULL exits. A
generated Clight quotient keeps the length provider and boxer opaque and
proves only this common call/dataflow observation; it assigns no Python
meaning based on either function name. A `FixedLenSourceCheckedRefinement`
keeps the exact action and residual Clight proofs in the same kernel object as
the Outcome refinement. The final Rocq theorem projects from that object,
keeps the generic transition independent of the fast transition, and no
longer selects `trusted:uop:_CALL_LEN`. Raw-runtime
adequacy of the cached `len` provider and quiescence of the generic periodic
suffix remain two explicit context frontiers. Current CPython and held-out
3.14's consuming-stackref form produce the same semantic IR but distinct
source-binding hashes and both reach the final kernel theorem.

All CompCert-backed renderers now pass a common top-receipt dependency gate.
The gate derives the required semantic terminals from the selected capability
(never from the opcode spelling), walks the local declaration graph backward
from the public dispatch-refinement theorem, and checks that every required
Clight theorem is reached from its imported certificate module. It strips
comments and strings before scanning and rejects local theorem shadowing.
After the same isolated Rocq switch accepts the top theorem, the compiler
writes `CompCertReceiptDependency.json` with the capability, root theorem,
per-receipt declaration paths, source/kernel hashes, and a recomputable
dependency digest. The current inventory covers all 75 CompCert providers;
new capabilities have no fallback policy and therefore fail closed until
their observable semantic terminals are defined.

`CALL_BUILTIN_O` instead uses the
exact-C-function construction above, because its complete macro-level effects
are semantically the same as the FASTCALL variants even though guard placement
differs across revisions. Both templates remain fail-closed under opcode/uop
renaming and source/effect mutations. The
shared CRIS theorem now covers sixteen CALL specializations. The iterator
cluster now begins with end-to-end proofs for `GET_ITER_SELF` and
`GET_ITER_VIRTUAL`: source extraction joins the ordered installer, execution
guards, and `_PyEval_GetIter`'s ordered generic branches. In particular, the
SELF certificate preserves the negative virtual-branch fact that its runtime
guard omits. All five `FOR_ITER_*` rules are structurally selected by the same
typed construction. Four produce positive selected-route CompCert
certificates on the unmodified source. `FOR_ITER_GEN` instead fails closed
there because its source macro lacks `_CHECK_RECURSION_REMAINING` before frame
transfer. The repair synthesizer emits the corresponding C guard insertion;
the exact after-image now receives a positive CompCert/final-Rocq receipt with
zero helper/macro contracts and one producer/type-slot invariant. Their source
construction joins the ordered installer, expanded bytecode macros,
`_PyForIter_VirtualIteratorNext`, and `_PyEval_GetIter`'s tagged-marker
producer. The logical semantics distinguishes yield, normal exhaustion,
exception, and deopt; counterexamples show that exact range type and the
virtual non-NULL marker guard do not by themselves establish the required
marker/type-slot protocol. The name-independent
`iterator.get-iter-ordered-marker.v1` and
`iterator.for-iter-tagged-dispatch.v1` templates select these seven rules from
installer fallthroughs, marker structure, typed guards, action effects, and
control exits rather than opcode/uop spelling. All three `SEND_*` rules are
now end-to-end as
well. Their source certificate preserves the installer's negative
generator/coroutine and `_tp_iteritem` fallthroughs, the ordered generic
`_SEND` branches, GET_ITER's tagged marker, and the compiler await path's
explicit `PUSH_NULL`. The logical semantics distinguishes yield,
return/jump, exception, and deopt. In particular, a counterexample proves that
`SEND_ASYNC_GEN`'s exact-type runtime guard alone cannot replace the
NULL-marker protocol; with source-derived protocol evidence, the CRIS
refinement closes. The unmodified `SEND_GEN` source also fails closed on its
missing recursion guard. Its common counter/frame repair now re-extracts an
immutable after-image and obtains a positive CompCert/final-Rocq receipt with
no whole-macro/helper contract. The fast source binding is typed by observable
stack, exception-link, return-offset, frame-link, recursion, and stack/IP
effects rather than a fixed `SYNC_SP` spelling. The generic source binding is
separately residualized to the selected generator branch and typed by stack
push/heap-safety, synchronization, exception links, return offset, caller
link, and checked dispatch; later `_SEND` branches remain opaque. Both ordered
effect lists and recomputable profile roots are persisted in the repair
receipt. The repair API supplies `selected_targets=(SEND_GEN,)`, so
construction itself no longer requires sibling generic SEND routes to be
recognized. The generic selection is produced by the common typed
`GuardSelectedBranchQuery`; changing an unselected SEND or CALL fallback does
not change the selected hashes, while deleting a selected exception/frame
effect fails closed. Marker/type-slot invariants and runtime A/B patch
validation remain explicit. Both `STORE_SUBSCR_*` rules now use the same
source-shaped store capability with different selected-route profiles.
Dictionary storage joins at the common opaque `_PyDict_SetItem_Take2` leaf.
List storage independently normalizes the fast atomic cell replacement and
the guard-selected sequential generic cell replacement to the same
signed-indexed `ob_item` mutation. Each removes its reviewed whole-transition
meaning while retaining the two explicit reference-count/finalizer and
runtime-profile frontiers.

`STORE_ATTR_SLOT` and `STORE_ATTR_INSTANCE_VALUE` now share a source-shaped
selected-cell capability. It follows only the guard-reachable generic route
through `PyObject_SetAttr`, generic attribute dispatch, and the selected
member or inline-values leaf. The normalized Clight pair observes the same
cell write, the inline profile's old-null insertion-order event, final memory,
trace, return outcome, and the common `2 -> 0` macro suffix. This replaces two
reviewed whole-transition meanings while retaining three explicit frontiers
per rule for descriptor/version routing, cache-to-cell layout/event adequacy,
and refcount/free-threading behavior. `STORE_ATTR_WITH_HINT` remains outside
that capability: its fast path notifies dictionary watchers unconditionally,
whereas generic `insertdict` notifies only when `old_value != value`. The
current observation model therefore rejects a CompCert equality receipt for
that route instead of erasing the event difference.

The complete content-addressed repair proof is available as one command:

```sh
python3 -m tools.cpython_specialize.frame_transfer_repair_cli \
  --cpython-root /path/to/cpython \
  --opcode SEND_GEN \
  --project-root /path/to/CRIS-examples \
  --output-dir /tmp/send-gen-repair \
  --clightgen /path/to/clightgen \
  --coqc /path/to/coqc
```

The output contains the exact C patch and after-image, the CompCert/Clight
certificate, the final Rocq `.vo`, and a JSON receipt listing the remaining
state invariants, the fast and selected-generic EffectIR content roots and
source bindings, and the assumption audit.
Their source certificate joins installer provenance to generic
`PyObject_SetItem`, exact-list lock/bounds/direct replacement, and dict helper
error propagation. The outcome model preserves alias-visible mutation and
Python exceptions. The name-independent
`mutation.store-subscr-direct.v1` template selects list and dict routes from
installer facts, guard/action/effect structure, and trusted mutation
boundaries; opcode/uop spelling is provenance only. It also documents why the `ADD_INT` subclass
counterexample does not transfer to list indexing: `_PyNumber_Index` directly
accepts `PyLong_Check` values. Both `CONTAINS_OP_*` rules now share the
name-independent `membership.exact-container-direct.v1` template. Its source
join preserves the ordered exact dict/set installer, generic
`PySequence_Contains` slot-or-iterator dispatch, native helper/slot sharing,
`ERROR_NO_POP`, boolean inversion, and input cleanup. Subclass guards,
protocol/helper changes, exception reclassification, and inversion removal
all fail closed; opcode/uop alpha-renaming preserves the proof route. Both
unicode-add rules now share the name-independent
`binary.unicode-add-exact.v1` template. It distinguishes plain concat's
one-instruction value observation from in-place append's installer-certified
two-instruction `STORE_FAST` observation, and binds exact-string guards,
numeric/sequence protocol dispatch, exception cleanup, helper behavior, and
alias-visible local mutation. Guard, helper, error, store-alias, and
observation-boundary mutations fail closed; opcode/uop alpha-renaming keeps
the same proof route. Both `LOAD_GLOBAL_*` rules are also end-to-end. Their
construction certificate distinguishes repeated cache writes by installation
target, retains the negative module-miss edge for the builtin path, and joins
every version/index word to its execution read. The observable action
certificate then follows only the guard-reachable `_LOAD_GLOBAL ->
_PyEval_LoadGlobalStackRef -> _PyDict_LoadGlobalStackRef` route and normalizes
the selected dictionary cell, new reference, success result, and
conditional-NULL suffix. The generic path outside that guard is opaque, and
the generated generic transition does not call the fast transition. A Rocq
counterexample records why equal numeric versions without name/index
provenance are insufficient, so watched-version and name/index adequacy remain
two explicit context frontiers rather than being hidden in a whole-transition
contract. `CALL_EX_NON_PY_GENERAL` is now
proved end-to-end. `CALL_EX_PY` has a source-linked, compiled
verification-failure region at zero remaining recursion budget and a separate
positive-budget safe-region theorem. `BINARY_OP_EXTEND` now uses the
name-independent `binary.descriptor-table-dispatch.v1` template. Its dedicated
source certificate structures the 40-row descriptor table, freezes the
approved row semantics by SHA-256, follows ordered oparg/guard-or-exact-type
selection into `external_cache/4`, and joins the runtime guard, indirect action,
`ERROR_NO_POP`, result claims, and operand cleanup to generic
`_PyEval_BinaryOps`. Row/action remapping, digest, cache, guard, result-claim,
effect, and contract mutations fail closed. The descriptor-helper completion
correspondence remains an explicit trusted hybrid contract rather than a claim
that all helper C bodies were proved. `CALL_ALLOC_AND_ENTER_INIT` now uses the
name-independent `call.cached-init-frame-entry.v1` template. Its evidence joins
the `specialize_class_call` route, type-versioned init-cache writer/reader,
GenericAlloc, Python `__init__` frame construction, recursion/stack-space
guards, and `EXIT_INIT_CHECK` cleanup shim. Cache, frame, cleanup, guard,
effect, and source-contract mutations fail closed.

Both `LOAD_SUPER_ATTR_*` rules are now end-to-end. Their source certificate
crosses the compiler/runtime boundary: it extracts the compiler's global
`super`, zero-or-two-argument, `__class__` exclusion, low-bit encoding, and
METHOD-to-`CALL` adjacency; follows the installer's `load_method` ternary;
and joins the generic vectorcall/getattr route to the exact-super/type guards,
`_PySuper_Lookup`, descriptor protocol, and exception exits. Rocq includes a
counterexample proving that the runtime guards alone are unsound for
`super(...).__class__`. It also proves that METHOD raw stacks may differ while
the compiler-certified call context refines. The remaining supercheck/MRO and
descriptor implementation details are listed as explicit trusted contracts.
They are also part of the name-independent template pipeline through
`load-super-attr.compiler-certified-context.v1`: ATTR is observed after one
instruction, while METHOD is observed after the certified following
`CALL`/`CALL_KW`. Opcode/uop alpha-renaming preserves the route; mutations to
the compiler selector, guard, action, stack/effect protocol, contextual
boundary, or construction evidence are rejected before proof generation.
The keyword-call cluster now adds proved backends for `CALL_KW_PY` and
`CALL_KW_NON_PY`, preserving the keyword-name list in the logical state and
observations. Its construction extractor also follows the generic inlined
frame entry through `_Py_EnterRecursivePy` and checks that
`CALL_KW_BOUND_METHOD`'s expanded `_PUSH_FRAME` path lacks the corresponding
recursion guard. A generated, compiled Rocq certificate records the resulting
zero-budget counterexample as `refuted`; this is deliberately kept separate
from CPython bug triage. The obligation, coverage, and pattern reports retain
that status rather than hiding the rule among either proved or open cases.
For `CALL_KW_NON_PY`, the source-derived provider uses the execution guards to
residualize method expansion, Python-frame inline entry, and instrumentation
to false. It binds only the selected generic keyword-vectorcall tail, the raw
and instrumentation-aware vectorcall helpers, and the specialized periodic
suffix. The proved-false instrumentation branch normalizes both paths to the
same `_Py_VectorCall_StackRefSteal` call with the same argument shift and
`kwnames`; the Clight theorem observes result, exception, trace, projected
memory, temporaries, and statement outcome. Evidence
`880708d9bfeb8dec816d6c5fdc5cd2338be24df519a61f752abb0bddd189c134`
therefore removes the reviewed whole-call and instrumentation-agreement
requirements. Exact verifier-supplied keyword metadata and the broader runtime
profile remain two named frontiers. Mutation tests reject changes in the
selected tail but accept changes confined to the unreachable Python-frame
body.

The fixed-purpose call cluster adds proved backends for `CALL_BUILTIN_CLASS`,
`CALL_ISINSTANCE`, and `CALL_LIST_APPEND`. Its source certificate joins each
installer branch to the expanded specialized macro and generic instrumented
`CALL`. The observation includes heap contents, so list mutation cannot be
erased by the abstraction. `CALL_ISINSTANCE` and `CALL_LIST_APPEND` omit the
generic final periodic check; they are therefore proved under the project's
initial signal-quiescent profile. A compiled Rocq counterexample shows that
dropping this premise creates a verification-failure region. This records the
boundary of the theorem and does not classify the CPython implementation as
a bug. For `CALL_ISINSTANCE`, the provider now follows only the guard-selected
C-function vectorcall route through the generated clinic wrapper, proves that
the wrapper and fast action call the same opaque `PyObject_IsInstance` leaf
with the same two arguments, and checks the common Boolean-singleton
projection. Its old reviewed whole transition is replaced by CompCert evidence
`f1e36d1e8dda9a8e7ca592f3983abb5d2ca0b340c3a8ba1a11619c85633c19f1`;
generic C-stack success, periodic quiescence, and broader runtime behavior
remain three named frontiers. These three rules are selected by
`call.fixed-purpose-observable-completion.v1`; opcode/uop alpha-renaming keeps
the same semantic variant and artifact route.
For `CALL_LIST_APPEND`, the cached method descriptor, non-null receiver,
exact-list, and successful-lock guards select only
`PyObject_Vectorcall -> method_vectorcall_O -> list_append ->`
`list_append_impl`. Source extraction binds both routes to the same
`_PyList_AppendTakeRef` call, the inline size/item write or resize fallback,
the error branch, and the `None` singleton projection. The generated quotient
observes projected list-heap memory rather than refcount-only raw-memory
differences. CompCert evidence
`024eb83f720dace535e60368d129c1cbe53633d1f89bcdd8f4272a15be5a34fb`
therefore removes the reviewed uop meaning and separate heap/exception
agreement. C-stack success, periodic quiescence, and broader runtime behavior
remain three named frontiers. Shared-leaf and heap-shape mutations fail closed;
the guard-unreachable Python-frame body is deliberately not parsed.

The `CALL_FUNCTION_EX` cluster joins `_Py_Specialize_CallFunctionEx`, the
single-word cache, tuple conversion, both expanded specialized macros, generic
inlined frame entry, `start_frame`, and `_Py_EnterRecursivePy`.
For `CALL_EX_NON_PY_GENERAL`, the non-Python guard residualizes the generic
instrumentation and default-Python-function inline selectors to false. The
source-derived provider binds shared tuple normalization, only the selected
external `PyObject_Call` tail, common cleanup, and the shared periodic suffix.
CompCert evidence
`3e460376c447bea48a7ecaaaf81b575927232c412bff75bb09f0f09dfd3ca871`
replaces the reviewed whole-macro, tuple-sequence, and generic-call agreement
contracts. Only the verifier-supplied NULL reserved slot and NULL-or-exact-dict
kwargs premise remains as a context frontier. A mutation of the selected
second `PyObject_Call` fails closed, whereas mutations in the instrumentation
or Python-frame bodies do not invalidate the receipt. For `CALL_EX_PY`, the
extracted guard permits
`py_recursion_remaining = 0`: generic entry observes `RecursionError`, while
the specialized `_PUSH_FRAME` expansion decrements without a matching check.
The report records this as `verification_failure_regions` with
`bug_classification: false`, alongside a positive-budget refinement theorem.

The control-flow cluster adds source-linked proofs for both backward-jump and
both resume-check variants. Its construction certificate checks the atomic
JIT/non-JIT selector, direct resume installer paths, macro expansion order,
periodic exception, all three resume deoptimization conditions, and the
shared `_JIT` initialization shape. The proof does not silently assume a JIT
implementation: an indexed `JitOracle` carries the explicit tier-2
observational-equivalence contract. It also records bytecode well-formedness
(`oparg <= ip`) as installation evidence rather than deriving it from the
unconditional runtime guard.
The four rules now share the name-independent
`control-flow.backward-transfer.v1` and
`control-flow.resume-maintenance.v1` templates. The three SEND variants share
`send.ordered-dispatch.v1`; its typed effects distinguish generator-frame
entry, tagged virtual iteration, async helper return/jump, Python exception,
and deoptimization. Opcode/UOP alpha-renaming preserves all seven matches,
while installer, guard, marker, action, or effect mutations fail closed.

## RQ3 guard-repair pilot

The frozen CPython 3.15.0b4 pilot mutates three guards, uses three
semantic-preserving controls and two non-guard adversarial controls, and then
runs detection, diagnosis, bounded candidate generation, source re-extraction,
and frozen Rocq proof-binding replay. The three target guards are recovered
exactly; LOAD_ATTR enumerates 23 guard/placement candidates and its proof gate
accepts only `_GUARD_TYPE_VERSION`. Only the three proof-bound repairs are
published as C patches. Repaired-binary runtime and performance evaluation are
deliberately not claimed. See
[`RQ3_GUARD_REPAIR_EVALUATION.md`](RQ3_GUARD_REPAIR_EVALUATION.md) and
`generated/evaluation/rq3_guard_repair/rq3-guard-repair-evaluation.json`.

The expanded RQ3 study repeats guard deletion at 24 distinct
`macro(opcode)::guard-uop` source occurrences. Its 15-site development corpus
is reported separately from a repair-grammar-frozen 9-site held-out corpus.
Detection and diagnosis succeed on all nine held-out sites; eight are recovered
exactly and pass the frozen Rocq source-rule proof binding. One recursion case
fails closed during candidate generation, for a held-out repair rate of 8/9.
The 23 proof-passed repairs, out of 328 generated candidates, are the only
published patches. See
[`RQ3_GUARD_REPAIR_EXPANDED_EVALUATION.md`](RQ3_GUARD_REPAIR_EXPANDED_EVALUATION.md)
and
`generated/evaluation/rq3_guard_repair_expanded/rq3-guard-repair-expanded-evaluation.json`.

A separately labeled post-held-out v2 follow-up enumerates all seven source-uop
boundaries for the one open recursion case. Only insertion of
`_CHECK_RECURSION_REMAINING` before `_ALLOCATE_OBJECT` matches the frozen proof
binding and exactly recovers the original source; the other six placements are
rejected. This is a development result informed by the v1 failure, not a
retroactive 9/9 held-out claim. Its report and single published patch are in
`generated/evaluation/rq3_guard_repair_v2/`.

The primary v2 generalization scope is recursion/state guard placement. Two
macros absent from every v1 repair target are detected, diagnosed, enumerated,
proof-gated, and exactly recovered (2/2), with no human intervention. The scoped
report is in `generated/evaluation/rq3_guard_repair_v2_recursion_scope/`.

An immutable broader v2.1 exploratory report is retained separately rather than
deleted. It includes five out-of-scope PEP-523 mutations that remain open due to
diagnostic-priority interference. That appendix is in
`generated/evaluation/rq3_guard_repair_v2_generalization/`; it is not part of
the primary recursion/state claim.
