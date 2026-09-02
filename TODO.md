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
- one source-shaped guard-selected `LOAD_ATTR` result capability shared by
  `INSTANCE_VALUE`, `SLOT`, `WITH_HINT`, and five method/nondescriptor cache
  profiles: it selects exact generic statement spans under the ordinary,
  method-descriptor, or nondata-descriptor guard, independently lowers fast
  and generic actions to Clight, and derives result/new-reference,
  retained-self versus consumed-owner routing, and macro stack agreement.
  Descriptor/version, borrowed lifetime, and profile-specific layout routing
  remain explicit context frontiers. Mutating an unselected complementary
  branch preserves the semantic receipt; mutating the selected provider fails
  closed. Physical owner-close/refcount order remains outside the observation
  profile rather than being hidden in the generated trace;
- one typed guard-selected branch residualization API shared by SEND and both
  Python/non-Python CALL routes, with explicit and terminal-complement
  direction/prefix policies, generic instruction-selector evaluation, def-use
  closure, exact source spans, selected call edges, and unselected-branch
  independence;
- common predicate semantics across guards, installers, and action assertions,
  plus a content-addressed direct-condition catalog for reviewed typed member
  comparisons such as `_tp_iteritem` nullness;
- kernel-checked positive and negative artifacts with fail-closed binding;
- proof-gated C suggestions for counterexample repair and maximal GuardIR/CEGIS
  relaxation, with source re-extraction and kernel-artifact binding;
- CompCert/Clight derivation of compact add/subtract/multiply helper contracts
  and their guard-selected generic branches, with the human helper catalog
  empty and the operation recovered independently from both C expressions;
- a compact relational Rocq renderer that consumes those checked C
  descriptors directly, retains fast NULL as a source-bound non-raising
  fallback, dispatches it to the selected generic path, and imports neither a
  handwritten compact helper denotation nor the legacy pure-binary model;
- a compact resource-abstracted runtime bridge with distinct direct-generic
  and after-fallback-generic Clight executions: generic NULL/`MemoryError` is
  observable, every return is projected directly, and a common Rocq lemma
  proves fast dispatch refines the guard-selected generic value-or-resource-
  error outcome set without a caller-provided allocator-coupling premise;
- a content-bound boxer normalization profile over both complete boxer bodies,
  the medium and large branches, small/medium range macros, freelist pop, and
  long-tag writes; both boxer controls are internal Clight definitions and the
  evidence ledger now exposes only their five stateful lower runtime atoms;
- a source-verified tagged-stackref observation quotient: the configured
  64-bit GIL `Borrow`, `StealMortal`, `Steal`, `IsNull`, and
  `AsPyObjectBorrow` definitions are content-bound, and a common Rocq theorem
  proves that ownership tags erase to the same object-pointer-or-NULL
  observation without a helper-specific premise;
- a split input/output observation profile: helper inputs execute the release
  one-digit `_PyLong_CompactValue` Clight body, returned values use a separate
  two-digit observer, and the receipt content-binds CPython's configured
  digit/tag/ABI sources and kernel-proves the result bound;
- automatic medium-object writer contracts: generated layout and identifier
  receipts bind the actual Clight function, and a common theorem proves its
  tag/digit stores establish the compact-`PyLong` memory representation; the
  generated State contains no fast or generic medium-writer premise;
- automatic guard-reachable two-digit large-result contracts: the large writer
  and `_PyLong_FromLarge` control are internal Clight functions, their
  tag/digit stores and allocation/write/return path are kernel-proved, and the
  generated State contains no human large-provider premise;
- automatic small-int provider contracts: the normalized table-address
  function is internal Clight, its result contract is kernel-proved, the
  actual `get_small_int` expression and complete `-5..1024` initializer are
  source-bound, and generated State has no fast/generic small-provider field;
- a relation-only CompCert bridge for CPython 3.14 exact-int arithmetic: fast
  and guarded-generic wrappers call the same opaque C leaf with the same
  operands, and Rocq proves equal return/trace/final-memory/outcome without a
  handwritten leaf meaning; the certificate fixes standard
  `Clight.function_entry2`, its generated program globalenv, and all three
  wrapper/leaf symbol bindings;
- a relation-only CompCert bridge for CPython 3.16 direct exact-float
  add/subtract/multiply: fast and guard-selected generic source expressions
  independently recover the `ob_fval` reads, C operator, and opaque
  `PyFloat_FromDouble` call; normalized wrappers compile to identical Clight
  functions, and Rocq proves equal trace/final-memory/outcome sets with an
  empty human helper catalog;
- a resource-abstracted CompCert bridge for CPython 3.14 consuming exact-float
  add/subtract/multiply: the fast and guard-selected generic payload
  computations compile to identical Clight functions, the complete
  `_PyFloat_FromDouble_ConsumeInputs`/cleanup/freelist/no-memory source
  boundary is content-bound, and the generated specialization observes only
  the float payload or `MemoryError` with the unwound error stack; the helper
  catalog is empty and outside-guard generic behavior remains opaque;
- a relation-only CompCert bridge for CPython 3.14 and 3.16
  `BINARY_OP_ADD_UNICODE`: exact-string guards, both installed selectors,
  numeric/sequence dispatch, Unicode slot tables, the fast action, macro
  postlude, and shared `PyUnicode_Concat` leaf are content-bound; identical
  Clight wrappers compose with either the 3.14 consuming/error-unwind or the
  3.16 retained-input/cleanup realization after both normalize to the same
  observable `2 -> 1` effect. Both close conditional refinement with an empty
  helper catalog and opaque outside-guard generic behavior;
- an observation-quotiented CompCert bridge for
  `BINARY_OP_INPLACE_ADD_UNICODE`: the append and guard-selected concat routes
  are independently source-lowered, their length/overflow and explicit
  segment layouts plus the configured conversion lane/advance kernel are
  separately checked against canonical Clight functions, and the final theorem
  consumes all three execution relations. Allocation choice
  is existential per outcome rather than stored in `State`; each outcome is
  constrained by an execution of the exact source-compiled allocator
  classifier returning the same code consumed by the action. Classifier and
  action final temporaries plus allocator-private classifier state are
  existentially erased, while action trace, memory, Python exception,
  publication, stack, and control observations remain. The helper catalog is
  empty and outside-guard generic behavior stays opaque;
- a relation-only CompCert bridge for CPython 3.16 `TO_BOOL_INT`: the
  installer exact-type branch, runtime exact-compact guard, selected
  `PyObject_IsTrue -> PyLong_Type.tp_as_number.nb_bool -> long_bool` route,
  fast uop, cleanup, and shared `_PyLong_IsZero` leaf are content-bound;
  identical unary Clight wrappers plus the false/true `1 -> 1` postlude close
  conditional refinement with an empty helper catalog and opaque
  outside-guard generic behavior;
- a relation-only CompCert bridge for CPython 3.16 `TO_BOOL_NONE`: the
  runtime singleton guard, installer branch, specialized instruction,
  `Py_IsNone` predicate, and selected direct-false branch of
  `PyObject_IsTrue` are content-bound; identical constant-false Clight actions
  plus the unary `1 -> 1` postlude close conditional refinement while all
  other generic truth branches remain opaque;
- one name-independent `GuardedUnaryObservationIR` and one common CompCert
  builder for `TO_BOOL_BOOL`, `TO_BOOL_INT`, `TO_BOOL_LIST`, `TO_BOOL_NONE`,
  `TO_BOOL_STR`, and `TO_BOOL_ALWAYS_TRUE`: fast and guard-selected generic
  source slices lower to
  constant, opaque-predicate, exact-domain projection, natural-measure, or
  singleton/measure capabilities; list size follows the configured `ob_size`
  reader, while string emptiness binds the singleton macros, static empty
  initialization, length reader/layout, and two canonicalization witnesses;
  the packed string observer preserves separate fast/generic/error bits and
  Rocq proves their agreement under the explicit valid-state relation; the
  active CLI uses no per-opcode truth builder, reviewed action-agreement
  frontier, or handwritten truth helper contract; always-true's mutable
  type-version stability requirement is represented separately as a stateful
  context frontier; all twelve CPython 3.14/3.16 generated top-level proofs
  kernel-check;
- a guard-selected stateful CompCert bridge for Python-frame `CALL` version
  caches: source extraction joins the unchanged installed version, the live
  equality guard, constructor-before-UNSET writes, and every later
  clear-dominated mutation of installer-observed function fields. The generic
  proof slice contains only `_DO_CALL`'s true Python-frame branch through
  `DISPATCH_INLINED`; the later vectorcall fallback is neither parsed as a
  contract nor content-bound. Renaming that unselected call leaves the
  semantic, interprocedural, and content receipts unchanged, while removing
  `_PyFunction_ClearVersion` before a `vectorcall` mutation fails closed.
  CompCert/Rocq proves the cache lifecycle and the generated top theorem uses
  that theorem directly. The current direct and bound-method exact-arity
  routes now additionally extract a variant-indexed frame-transfer IR spanning installer classification,
  fast/generic frame providers, positional-local initialization, common frame
  initialization, checked stack allocation, inline dispatch, and recursion
  entry. The bound route adds content-bound fast/generic method-expansion
  atoms for `im_func` and `im_self`. A second Clight certificate proves
  equality of the observable frame transition, so
  `CALL_{PY,BOUND_METHOD}_EXACT_ARGS` have no reviewed frame/helper contract;
  `args[j] -> args[j + 1]` and `im_func -> im_self` mutations fail closed.
  General-arity direct/bound routes use a second IR that proves fast and
  selected-generic calls share `_PyEvalFramePushAndInit` and all normalized
  inputs. Its opaque-provider Clight relation preserves success, allocation or
  argument-binding exception, trace, temporaries and final memory without a
  handwritten frame contract. Both current explicit-input and CPython 3.14
  implicit-stack exact/general variants kernel-check. The Rocq input no
  longer carries `installed_cache_history` or an unrelated frame memory. A
  typed reachable cache value contains the generated quotient's concrete
  CompCert memory and checked loads; common `exec_stmt` lemmas construct it
  from the installer and clear-before-mutation bodies and identify its guard
  with heap-load equality. An adequacy correspondence from arbitrary raw
  CPython struct heaps to that generated quotient is still open.
  Relation-valued outcomes themselves now
  use a membership-query CRIS bridge and close rule-local `ctx_refines`
  without propositional extensionality;
- a guard-selected exact-C-function `CALL` bridge for
  `CALL_BUILTIN_FAST`, `CALL_BUILTIN_FAST_WITH_KEYWORDS`, and
  `CALL_BUILTIN_O`: generic construction binds
  neither all of `_DO_CALL` nor an opcode-name path. It retains the false
  Python-frame and false monitoring predicates, follows structural call edges
  to the type-vectorcall selector and flags-selected C wrapper, and extracts
  the native entry point, self, argument vector, positional arity, and keyword
  names. CompCert/Rocq proves this opaque payload agrees with the fast action.
  A second certificate proves the shared periodic suffix's return/error code,
  trace, temporaries, final memory, and statement outcome. The old reviewed
  direct-helper/vectorcall equality contract is removed. Current and CPython
  3.14 both kernel-check through the same builder. For `CALL_BUILTIN_O`, an
  action-local guard prefix in 3.14 and separate guard macro members in 3.16
  normalize to the same MacroEffectIR only after source ordering proves that
  every specialization guard precedes the native action. Thus source witness
  identities remain version-specific while the semantic identity and proof
  schema are shared. The two real generic-only
  observable conditions are now extracted from the recursion-entry/restore
  and function-result-validation providers, normalized to typed
  preconditions, and content-addressed in the proof plan. Generated Clight
  residual observers now prove equality of the admissible recursion/result
  observation quotient, so all five selected requirements are derived and no
  helper/vectorcall contract is selected. The two preconditions still remain
  theorem-domain conditions—the certificate does not prove them from the
  type/flags guard—and the Rocq model proves that those guards alone admit a
  recursion-exhaustion counterexample;
- a guard-selected non-Python `CALL` bridge for the current retained-stackref
  dialect: generic construction records both the Python-inline and
  `INSTRUMENTED_CALL` predicates as false and content-binds only the selected
  vectorcall fallthrough. Removing exactly the false instrumentation block
  makes `_Py_VectorCallInstrumentation_StackRefSteal` normalize to the complete
  `_Py_VectorCall_StackRefSteal` body. CompCert checks optional-self argument
  shift, the shared opaque helper call, result/exception, the common periodic
  suffix, trace, temporaries, memory and statement outcome. The final Rocq
  theorem selects one derived contract, zero reviewed contracts, and no helper
  catalog entry;
- a guard-selected builtin-class `CALL` bridge: the direct class helper and
  generic non-Python/non-instrumented vectorcall chain are independently
  content-bound to the selected `tp_vectorcall` payload. CompCert checks the
  observable call and common periodic transition without a handwritten
  whole-action meaning. A selected callback mutation fails closed, while a
  mutation confined to the excluded Python-frame body leaves the receipt
  valid. Callback-slot/result adequacy and out-of-profile runtime behavior are
  retained as two explicit state frontiers;
- a guard-selected stateful CompCert bridge for current CPython's
  `GET_ITER_SELF` and `GET_ITER_VIRTUAL`: ordered installer evidence supplies
  either negative-virtual/positive-self facts or the first positive virtual
  fact, and each runtime guard supplies the current slot check. Extraction
  retains only `_PyEval_GetIter`'s matching early return. The normalized
  observation is unchanged iterable, NULL-or-tagged-zero marker kind, and no
  error. Fast and generic Clight bodies are deliberately distinct and retain
  opaque unselected branches; common constant-false/constant-true execution
  lemmas prove their relation. Each generated top-level
  `conditional-dispatch-refinement` consumes that theorem directly with an
  empty helper catalog and without either trusted macro contract or the legacy
  handwritten generic-agreement lemma. SELF retains one explicit
  installed/current type-slot frontier because its runtime guard omits the
  negative virtual-slot test; VIRTUAL's positive runtime slot guard discharges
  branch selection with zero reviewed contracts. A name-independent inline
  `EXIT_IF` repair materializer now derives the containing uop from the source,
  inserts the missing `_tp_iteritem != NULL` rejection in memory, re-extracts
  the complete RuleIR, checks that no other rule component changed, and binds
  the new direct guard meaning by semantic ID and hash. The repaired SELF
  source then kernel-checks through the same CompCert/Rocq path with frontier
  zero and zero human semantic contracts; the live unpatched CPython checkout
  remains frontier one;
- the same guard-selected iterator capability now covers
  `FOR_ITER_TUPLE`. The extractor obtains the exact type object from the
  runtime guard, follows its initializer's `_tp_iteritem` binding to the
  provider body, and checks the length, item, reference-count, and index
  transitions without a helper-name denotation. CompCert proves the normalized
  fast and selected-generic yield/exhaustion, stack item/index, control delta,
  error, trace, and memory observations equal. This removes the trusted macro
  and direct-step/generic-agreement contracts; one producer/type-slot protocol
  frontier remains explicit;
- `FOR_ITER_LIST` now follows the same exact-sequence proof path for the
  configured GIL build. A configured-preprocessor receipt disambiguates the
  duplicate `list_get_item_ref` definitions, binds the selected body to its
  raw source arm, and validates the bounds/read/new-reference shape. This
  removes the trusted LIST macro and direct-step agreement while retaining the
  producer/type-slot frontier. The free-threaded atomic/retry arm deliberately
  fails closed until that concurrency observation is modeled;
- `FOR_ITER_RANGE` now follows the exact guard-selected type initializer's
  `tp_iternext` entry to the configured range provider. Source normalization
  checks the `start/step/len` update and common `PyLong_FromLong` call, while a
  content-bound control receipt follows every boxing NULL arm through
  `PyErr_NoMemory`, the last-resort MemoryError path, the concrete
  `current_exception` write, and `_PyErr_Occurred`. CompCert then proves the
  selected state/yield/exhaustion/error observation equal without a boxed-int
  denotation. The direct-step and allocation-success contracts are gone; one
  producer/type-slot frontier remains. Free-threaded ownership semantics remain
  outside this sequential profile;
- `FOR_ITER_VIRTUAL` now uses that same source-shaped capability. Its marker
  guard selects the tagged-index generic route, and fast/generic Clight bodies
  execute one shared opaque `_tp_iteritem` transition under the observable
  yield/exhaustion/error quotient. The trusted uop contract is gone; source
  receipts for the runtime guard and generic-specialized relation fail closed
  under deletion or drift. One producer/type-slot stability frontier remains;
- generated-target cleanup normalization for all twelve guarded-unary source
  shapes: concrete `CLOSE`, `XCLOSE`, and `CLOSE_SPECIALIZED` call symbols are
  extracted from `generated_cases.c.h`; one content-addressed profile checks
  the configured ownership test, close bodies, singleton tags, refcount
  dispatch, exact deallocators, and type slots; eventful routes compile the
  action followed by the same opaque cleanup transition on both sides, while
  exact-bool/None guards plus the valid-stackref invariant residualize the
  generic close to a no-op. For current non-NULL `XCLOSE` versus `CLOSE`, a
  source-helper CompCert certificate now proves the exact configured release
  helper functions are structurally identical in Clight. Exact byte-range
  receipts for the selected generated `XCLOSE(value);` and `CLOSE(value);`
  statements are compiled in the same translation unit, and a common Rocq
  call-context theorem proves their complete call-bearing wrapper executions
  observationally equivalent without a handwritten refcount/deallocator
  meaning. Current `TO_BOOL_LIST` also embeds the exact helper translation unit
  in the combined action and compiles `_CRISStackRefClose` as an internal
  canonical CLOSE wrapper, so that route no longer has a synthetic cleanup
  atom. One guard-selected exact-cleanup capability now covers both the current
  exact-string and exact-compact-int specialized routes. It binds the exact
  generated fast/generic cleanup statements, both StackRef and mortal decref
  paths, `_Py_Dealloc`, the selected exact/generic destructors and type
  initializer, and the selected opaque leaf or allocator transition. Generated
  fast and generic Clight bodies are deliberately distinct: generic retains a
  constant-true selected branch plus an unselected branch. CompCert/Rocq proves
  AST disequality, selected-branch projection, and the common
  ownership/refcount-zero/ref-tracer/destructor observation from the same C
  state without a helper meaning. The final generated theorem starts this
  cleanup from the action observation's final memory and composes it through a
  common sequential lemma. It deliberately leaves the different fast/generic
  frame-publication context as a separate typed frame-observer
  noninterference obligation; neither the shared-leaf nor mutable-callback atom
  becomes an arbitrary residual proposition. Generalizing this compiled
  cleanup composition to the other
  term/source shapes and proving those callback/frame policies remains open;
  mutation
  tests reject a changed close primitive and CompCert/Rocq check representative
  3.14/current paths;
- production fact provenance now separates CPython checkout spans from
  configured preprocessor artifacts. The latter remain content-addressed by
  the CompCert evidence rather than being reopened under a fictitious
  `__cris_generated__` path. Strict CPython 3.14.6+ and current 3.16.0a0
  audits each close all six selected binary rules and all five selected
  truthiness rules with zero reviewed contracts (eleven derived contracts per
  revision);
- receipt-driven result placement for the same twelve guarded-unary shapes:
  preserve, current-slot overwrite, CPython 3.14's conditional balanced
  pointer round trip plus overwrite, and pop/push generate distinct
  `void **stack_pointer` C bodies over the source-verified
  `PyStackRef_AsPyObjectBorrow` projection. The configured 64-bit carrier,
  constructors, tag mask, null test, and observer are content-bound. CompCert
  retains eight-byte pointer arithmetic, real top-cell `Sassign`,
  `Mem.storev`/`Mem.loadv`, and final load. Generated Rocq binds the exact
  Clight bodies to one four-form memory grammar, and a common kernel theorem
  permits different internal final memories while proving the same observed
  object pointer and restored stack pointer. The main action
  wrappers retain one `_CRISStackCommitBool` event after cleanup, now backed
  by this execution theorem. The profile also records the
  canonical-term precondition that makes the selected generic `error` edge
  unreachable, so unrelated `PyObject_IsTrue` error paths stay opaque;
- generated-target frame/cleanup context extraction: receipt schema 6
  distinguishes 3.14 `Set/CLOSE/Get`, current
  `Set/Validate/CLOSE/Invalidate`, no explicit publication, and no observable
  cleanup, while recording whether the published live prefix excludes the
  input or contains the canonical Boolean result. Exact-byte-offset receipts
  reconstruct only the selected generated prefix. A source-bound frame-helper
  projection copies both CPython header variants' actual function bodies under
  the configured release defines. CompCert/Rocq proves the static-inline
  `Scall`, global function lookup, parameter binding,
  `frame->stackpointer` store or validity no-op, memory transition, and return.
  The prefix certificate puts the byte-exact helper bodies and the selected
  generated ranges in one translation unit, retains the actual
  `stack_pointer += -1` Clight form and the real setter/validate `Scall`s, and
  proves the distinct fast/generic prefix executions by concrete globalenv
  resolution. No macro substitution or separate call-to-inline assumption
  remains. The resulting theorem proves equality only of the cleanup-visible
  prefix and consumes no human frame-helper contract. The canonical Boolean
  receipt closes the
  extra-immortal-root case. Specialized nonpublishing cleanup now
  produces a guard-residualized, content-addressed SourceEffect frontier and
  generated Rocq exposes its atoms as an explicit runtime precondition;
- automatic guard-selected exact-type feature elimination for nonpublishing
  cleanup: the configured guard, feature predicate, complete aggregate flags
  initializer, and short-circuit slot-call shape generate a C slice with an
  arbitrary RHS; CompCert/Rocq proves the selected flags make the LHS false
  with an empty trace, the final module imports the certificate, and current
  `TO_BOOL_INT` removes `tp_is_gc` without a handwritten type/slot contract.
  Its cleanup frontier now contains only the allocator-owned indirect callback
  in `Objects/obmalloc.c`;
- source-derived mutable callback-boundary evidence: the remaining indirect
  cleanup call is connected to its context field, carrier macro,
  selector-controlled whole-record setter, externally linked forwarding
  wrapper, and aggregate layout. Arbitrary-name mutation tests confirm that
  the extraction is structural. Generated Rocq records the receipt and uses
  `cleanup-mutable-callback-noninterference:<hash>` for this atom instead of
  the generic frontier label;
- typed Rocq callback-policy boundary: the common model quantifies over a
  callback observer of unpublished versus published frame state, proves
  private/constant observers noninterfering, and proves a frame-observing
  callback is a counterexample to unconditional equality. Generated `State`
  requires the observer and its noninterference proof rather than an arbitrary
  frontier proposition, and the final module references the counterexample.
  The final observation pairs the Python truth result with the callback value;
  fast/unpublished and generic/published callback equality now consumes the
  noninterference theorem directly;
- source-evidence rebinding for exact-int shared leaves, so the legacy
  `helper -> operation` annotation may be absent and contributes no proof fact;
- a guard-selected CompCert bridge for `STORE_SUBSCR_DICT`: the runtime
  mapping-slot guard selects only `PyObject_SetItem`,
  `_PyDict_StoreSubscript`, and `PyDict_SetItem`'s non-deletion dictionary
  branch, which reaches the same
  opaque `_PyDict_SetItem_Take2` leaf as the fast route. A generated-target
  receipt proves both success and error consume three inputs and produce no
  output. This removes the reviewed mutation whole transition without opening
  the dictionary leaf or parsing outside-guard generic branches. Reference
  ownership/finalizer behavior and the excluded runtime profile remain two
  explicit context frontiers;
- a second profile of the same store-subscript capability for
  `STORE_SUBSCR_LIST_INT`: exact-list/compact-index guards select only the
  reachable `PyObject_SetItem -> list_ass_subscript ->
  list_ass_item_lock_held` route. Source evidence checks signed compact-index
  conversion, negative-index adjustment, bounds, object identity, and the
  shared `ob_item[index]` cell. It also proves that all four generated fast
  deopts precede mutation and binds the distinct fast success-only and generic
  success/error postludes. This replaces both the reviewed list-mutation whole
  transition and its direct-cell-versus-generic-assignment agreement frontier
  with one CompCert-derived observation; reference-count/finalizer and
  excluded-runtime-profile behavior remain explicit frontiers;
- a source-shaped opaque-binary-call capability for current
  `BINARY_OP_SUBSCR_DICT`: the runtime mapping-slot equality guard, installer
  slot, fast call, selected `PyObject_GetItem` mapping branch, and generated
  retained-input postlude are content-bound. Fast and generic Clight wrappers
  call the same `_PyDict_Subscript` leaf with the same operands, so the final
  conditional refinement uses one derived contract and no reviewed dictionary
  helper or whole-transition meaning. The leaf body and generic behavior
  outside the guard remain opaque. CPython 3.14 is deliberately rejected for
  a stronger reason than its now-supported consuming postlude: its fast route
  calls `PyDict_GetItemRef`, whereas the selected generic mapping slot reaches
  `dict_subscript`. A source-derived observation theorem for those distinct C
  routes, including missing-key/`KeyError` behavior, is still required;
- the same opaque-binary capability for current
  `BINARY_OP_SUBSCR_LIST_SLICE`: exact-list/exact-slice guards select only the
  `PyObject_GetItem -> PyList_Type.mp_subscript -> list_subscript` route;
  source bindings for `PySlice_Check`, `_PyIndex_Check`, and `PySlice_Type`
  prove that the selected branch and the fast `_PyList_SliceSubscript`
  forwarding wrapper both reach the same opaque `list_slice_subscript` leaf
  with identical operands. The generated retained-input postlude then closes
  the top kernel theorem with one derived contract and no reviewed list-slice
  helper or whole-transition meaning. Removing the slice-index/type evidence
  or mutating the forwarding wrapper fails closed;
- a distinct-body indexed-sequence capability for current
  `BINARY_OP_SUBSCR_TUPLE_INT`: the exact-tuple, exact-compact-int,
  nonnegative-index, and in-bounds guards select only the generic
  `PyObject_GetItem -> tuple_subscript -> _PyNumber_Index ->
  PyNumber_AsSsize_t -> PyLong_AsSsize_t -> tuple_item -> Py_NewRef` route.
  The fast `PyTuple_GET_ITEM`/`PyStackRef_FromPyObjectNew` body and that
  selected generic route are independently normalized to the same indexed
  tuple cell plus logical new-reference observation. CompCert/Rocq composes
  that relation with a source-bound success-only retained-input postlude; it
  does not invent a common helper leaf, parse outside-guard generic branches,
  or consume a tuple helper/whole-transition contract. Guard, source-route,
  generated-postlude, and RuleIR mutations all fail closed;
- the same indexed-sequence capability for current
  `BINARY_OP_SUBSCR_LIST_INT`, selected from a signed-index source profile
  rather than an opcode table: exact-list/exact-compact-int guards bind the
  `_PyLong_CompactValue` conversion and negative-index length adjustment on
  both paths. The fast `PyList_GET_ITEM` route and selected generic
  `PyObject_GetItem -> list_subscript -> list_item -> list_get_item_ref`
  route normalize to the same indexed list cell plus logical new reference.
  The configured build is preprocessed to bind the live sequential
  `list_get_item_ref` provider; a free-threaded atomic/retry implementation,
  changed negative-wrap dataflow, missing provider binding, or macro mutation
  fails closed. The top proof uses one derived contract and no reviewed list
  helper or whole transition;
- the same indexed-sequence capability for current
  `BINARY_OP_SUBSCR_USTR_INT`, selected from an explicit ASCII-result source
  profile: exact-Unicode/exact-compact-int/nonnegative/bounds/ASCII guards
  restrict the generic route to `unicode_subscript -> unicode_getitem ->
  unicode_char -> get_latin1_char`. The receipt binds both Unicode readers,
  all one/two/four-byte storage layouts, `LATIN1 -> _Py_LATIN1_CHR`, the
  singleton root and 128-entry ASCII array, and borrowed stack-reference
  construction. Fast and selected-generic routes normalize to one immortal
  ASCII singleton borrow plus the success-only retained-input postlude. The
  top proof uses one derived contract, no reviewed helper/whole transition,
  and no generic semantic frontier; reader, guard, or singleton-evidence
  mutation fails closed;
- the same indexed-sequence capability for current
  `BINARY_OP_SUBSCR_STR_INT`, selected from a compact-ASCII reader profile:
  the exact-string/compact-ASCII/exact-compact-int/nonnegative/bounds guards
  restrict the generic route to `unicode_getitem -> PyUnicode_READ ->
  unicode_char -> get_latin1_char`, while the fast route reads
  `PyUnicode_1BYTE_DATA(str)[index]`. The receipt binds the compact-ASCII
  predicate, both reader layouts, the Latin-1 singleton selector, and borrowed
  stack-reference construction. Both routes normalize to the same immortal
  ASCII singleton borrow and success-only retained postlude. The top proof
  uses one derived contract, no reviewed helper/whole transition, and no
  generic semantic frontier; changing the indexed expression or removing the
  compact-ASCII source binding fails closed;
- the same family-neutral opaque-binary core for current `CONTAINS_OP_DICT`
  and `CONTAINS_OP_SET`, now including held-out CPython 3.14: exact-container
  guards select only the reachable `PySequence_Contains` slot route, at most
  one source-present forwarding wrapper is followed, and fast/generic wrappers
  are proved to reach one source-derived common opaque leaf with identical
  operands. Generated postlude IR selects either retained action plus two pops
  or the 3.14 action-consuming dialect; the latter proves both closes and the
  two-entry stack pop precede the error edge. No membership helper or
  whole-transition meaning is reviewed; the selected leaf body and
  outside-guard routes remain opaque. Both dialects reach the top kernel, and
  an order-mutated generated target fails closed;
- a guard-selected normalized-comparison capability for all three current
  retained-input rules, `COMPARE_OP_INT`, `COMPARE_OP_FLOAT`, and
  `COMPARE_OP_STR`: exact-type guards, opcode-only installation and `oparg`
  preservation, the compiler selector/mask facts, each fast action, and only
  the reachable exact-type rich-comparison branch are content-bound. Integer
  source follows compact `long_compare`; float source follows only
  `float_richcompare`'s float/float arm; string source proves that the fast and
  generic routes use the same content-bound `unicode_eq` leaf and projects the
  installed `Py_EQ`/`Py_NE` choice to one negation bit. The selected routes
  lower to canonical Boolean C observations, and the final CompCert/Rocq
  theorems consume one derived transition each with no helper or whole-uop
  contract. The generic `PyObject_RichCompare` C-stack check remains a
  separate reviewed resource precondition; selector, action, generic operator,
  installation, error-edge, and top-receipt mutations fail closed. The string
  proof intentionally does not assign a denotation to `memcmp`: equality is a
  shared, source-bound opaque leaf on identical operands. Held-out CPython
  3.14's consuming comparison dialects are deliberately not assigned the
  retained-input meaning;
- source-bound normalization of the exact-int fast and generic cleanup/error
  realizations to one canonical `2 -> 1` observable postlude; generated Rocq
  states no longer accept an arbitrary observation relation or a fast/generic
  postlude-agreement premise, and kernel lemmas enforce deterministic
  success/NULL-error observations and their stack arities;
- a content-bound exact-int guarded-route receipt over both runtime guards,
  installer selectors, `_PyEval_BinaryOps` providers, and all eight selected
  generic route spans; generated Rocq states no longer accept a per-instance
  `guarded_generic_route` premise and keep only outside-guard behavior opaque;
- ordinary inventory integration for source-shaped CompCert capabilities:
  the normal template CLI discovers a supported rule, extracts only its
  guard-reachable generic slice, builds the content-addressed Clight evidence,
  compiles the top theorem in the compatible CompCert/Rocq switch, and binds
  the resulting `.vo` dependency hashes into the ProofPlan. TCB schema v2
  separates reviewed contracts from CompCert-derived evidence contracts;
  cross-version batches for arithmetic (six rules), truthiness (six rules),
  and plain Unicode add report no reviewed action/helper contract, except for
  `TO_BOOL_ALWAYS_TRUE`'s independently visible type-version context frontier;
  the optional helper-coverage gate rejects any selected RuleIR action with an
  extracted C helper unless it receives CompCert-derived evidence, so new
  helper shapes fail closed instead of silently adding a reviewed contract;
- the current helper-bearing fast-action inventory is fully classified by
  source-shaped CompCert capabilities: 7/7 actions in the audited CPython
  3.14 tree and 4/4 in the current tree. The next guarded-unary adequacy gap is
  therefore macro-level frame spill/restore plus cleanup interaction, not an
  unclassified action helper;
- source-specific isolated construction staging for descriptor-driven binary
  dispatch: the CompCert bundle carries the construction module generated
  from the same checkout as its row certificates. CPython 3.14 therefore
  kernel-checks 14/14 descriptor rows and current 3.16 kernel-checks 41/41;
  neither run can accidentally reuse the other revision's `descriptor_count`;
- whole-inventory kernel audits for CPython 3.14, 3.15, and 3.16.

The latest audited inventories are 84/84 for CPython 3.14 and 91/91 for both
CPython 3.15 and 3.16. These are revision-specific receipts, not a claim that
arbitrary future CPython semantics require no review.

The current CPython 3.16 checkout at
`87b120fdb58afd8f7cb79daa87122334e295b70c` still discovers all 91 rules. A
strict source-shaped CompCert replay produced 75 CompCert providers and all 75
kernel-check; all 110 registered evidence providers pass. Thirty-eight plans
use only source-derived contracts, while thirty-seven retain
explicit context frontiers—the earlier six iterator/truth plans, `CALL_LEN`,
`CALL_TYPE_1`, `CALL_BUILTIN_CLASS`, `CALL_ISINSTANCE`, `CALL_LIST_APPEND`,
`CALL_KW_NON_PY`, `CALL_EX_NON_PY_GENERAL`,
`CONTAINS_OP_DICT`, `CONTAINS_OP_SET`, both
`STORE_SUBSCR_{DICT,LIST_INT}` rules, and all three
`COMPARE_OP_{INT,FLOAT,STR}` rules, plus `LOAD_ATTR_INSTANCE_VALUE`,
`LOAD_ATTR_SLOT`, `LOAD_ATTR_WITH_HINT`, and the five method/nondescriptor
cache profiles, plus `STORE_ATTR_SLOT` and `STORE_ATTR_INSTANCE_VALUE`,
`LOAD_ATTR_MODULE`, both `LOAD_ATTR_CLASS` variants, both
`LOAD_GLOBAL_{MODULE,BUILTIN}` rules,
`JUMP_BACKWARD_NO_JIT`, and `RESUME_CHECK`.
The complete run has
90 unique matches, one unsupported
pattern, 89 closed top proofs, one open obligation, and one not-run rule. Its
246 selected requirements comprise 120 derived contracts, 15 reviewed
whole-transition meanings, and 111 reviewed state frontiers; no reviewed
helper or miscellaneous contract is selected. Therefore 52 rule plans still
consume reviewed semantics, even though all four directly extracted
helper-bearing actions are among the fully source-derived plans. `CALL_LEN`
was already in the baseline. The three exact builtin one-argument calls account
for the new delta: they remove three reviewed whole transitions and two
reviewed frontiers, add nine source-derived requirements, and leave only
`CALL_TYPE_1`'s generic-periodic-quiescence frontier.
The two membership rules remove two reviewed whole transitions and the set
helper-internal frontier, add two derived action requirements, and retain only
their explicit context frontiers.
The list-slice route removes one additional reviewed whole transition and
replaces it with one source-derived same-leaf requirement; it adds no context
frontier and leaves the total selected-requirement count unchanged.
The tuple-int route removes one more reviewed whole transition and replaces it
with one source-derived distinct-body indexed-cell requirement; it likewise
adds no context frontier and leaves the total selected-requirement count
unchanged.
The list-int route removes one further reviewed whole transition and replaces
it with one source-derived signed-index/negative-wrap indexed-cell
requirement. It also adds no context frontier and leaves the total selected
requirement count unchanged.
The USTR-int route removes one further reviewed whole transition and replaces
it with one source-derived Unicode-codepoint/ASCII-singleton-borrow
requirement. It adds no context frontier and leaves the total selected
requirement count unchanged.
The STR-int route removes one further reviewed whole transition and replaces
it with one source-derived compact-ASCII one-byte/Unicode-reader
indexed-singleton requirement. It adds no context frontier and leaves the
total selected requirement count unchanged.
The three retained comparison routes remove three reviewed whole transitions,
add three CompCert-derived normalized-comparison requirements, and add three
explicit generic C-stack resource frontiers. They therefore increase the
selected-requirement total by three without changing the number of plans that
still consume reviewed context.
The three exact-sequence unpack routes remove three reviewed whole transitions
and replace them with three CompCert-derived whole-loop observation
requirements. Their exact tuple/list guards select only the reachable generic
iterator/storage branches; dynamic or fixed-two arity, reverse output layout,
logical new-reference ownership, input close, and generated stack placement
are source-bound. They add no reviewed context frontier. Allocation failure
and the free-threaded list atomic/retry path remain explicit profile
exclusions rather than trusted transition meanings.
The dictionary item-store route removes one reviewed whole transition and its
duplicated action-agreement frontier, replaces them with one CompCert-derived
same-leaf/`3 -> 0` observation, and retains reference-count/finalizer plus
runtime-profile frontiers. It therefore reduces the selected TCB by one while
leaving the number of plans that consume reviewed context unchanged.
The list-append route removes its reviewed whole transition and separate
heap/exception agreement frontier, replaces both with one source-derived
guard-selected method-descriptor/list-heap observation, and adds one explicit
generic C-stack-success frontier. It therefore reduces the selected TCB by one
and the reviewed TCB by two while retaining periodic-quiescence and broader
runtime-profile frontiers.
The three direct-cache `LOAD_ATTR` routes remove three reviewed whole
transitions and replace them with three CompCert-derived selected-cell
observations. Their six descriptor/version and layout/routing frontiers remain
reviewed, so the total selected-requirement count and the number of plans that
consume reviewed context stay unchanged.
The five method/nondescriptor `LOAD_ATTR` routes remove five more reviewed
whole transitions and replace them with five CompCert-derived
descriptor-result/owner-routing observations. Their thirteen descriptor,
borrowed-lifetime, and optional dictionary-layout frontiers remain reviewed,
so this delta also leaves the total requirement count and reviewed-plan count
unchanged.
The object-slot and managed-inline `STORE_ATTR` routes remove two reviewed
whole transitions and replace them with two CompCert-derived selected-cell,
event, and `2 -> 0` stack observations. Each retains three explicit
descriptor/version, layout/event-adequacy, and refcount/free-threading
frontiers, so the total requirement count and reviewed-plan count are
unchanged. `STORE_ATTR_WITH_HINT` remains one of the reviewed whole
transitions because its fast path unconditionally emits the dictionary
`MODIFIED` notification while generic `insertdict` emits it only when
`old_value != value`; the current observation model makes that a real
counterexample, not a missing proof tactic.
The two `LOAD_GLOBAL` routes now remove two reviewed whole transitions and
their former generic-lookup frontiers. One common source-shaped capability
follows only `_LOAD_GLOBAL -> _PyEval_LoadGlobalStackRef ->
_PyDict_LoadGlobalStackRef` under the extracted guard and derives the selected
dictionary cell, logical new reference, success, and conditional-NULL macro
suffix. The watched keys-version and cached name/index adequacy claims remain
two explicit frontiers per rule; all generic branches outside the guard remain
opaque, and the generated generic transition is independent of the fast one.
`LOAD_ATTR_MODULE` now removes one more reviewed whole transition through the
existing LOAD_ATTR source-shaped capability. Only the guard-selected module
`getattro`/generic-dictionary route is followed, and CompCert derives selected
cell identity, new-reference behavior, owner cleanup, and the conditional-NULL
stack suffix. One module-getattro/dictionary version-index adequacy frontier
remains. This is a new construction profile in the common capability, not a
new opcode whitelist or proof schema.
`LOAD_ATTR_CLASS` and `LOAD_ATTR_CLASS_WITH_METACLASS_CHECK` now remove two
more reviewed whole transitions through the same LOAD_ATTR capability. The
generic source slice selects only the class-provider route and distinguishes
the class-dictionary `_PyType_LookupStackRefAndVersion(type, ...)` call from
the earlier metaclass lookup. The direct or macro-contained
`_LOAD_ATTR_CLASS` action and selected generic path independently lower to the
same descriptor/new-reference, owner-close, and conditional-NULL observation.
Three frontiers per rule remain for metaclass descriptor classification and
recursive invalidation, class descriptor classification and recursive
invalidation, and borrowed descriptor lifetime under MRO invalidation.
`JUMP_BACKWARD_NO_JIT` now removes one more reviewed whole transition. A
source-shaped control-transfer capability validates the tier-1
periodic-check/backward-target macro, follows only the installer-selected
non-JIT generic redispatch, and compiles independent fast/generic C bodies to
the same periodic-exception or `current_offset - oparg` observation. The
verifier/decoder guarantee `oparg <= current instruction offset` remains one
reviewed frontier. The capability explicitly rejects JIT-bearing shapes.
`RESUME_CHECK` now removes one more reviewed whole transition through the same
source-shaped control-transfer capability. Extraction binds the untraced
tier-1 installer branch, all three runtime deopt guards, and only the reachable
RESUME maintenance route. Independent fast/generic Clight bodies establish the
zero-stack silent-continuation observation. Two context frontiers deliberately
remain: adequacy of the omitted generic eval-breaker/instrumentation/TLBC
maintenance, and adequacy of representing Emscripten/free-threaded mutations
only through their extracted guards. `RESUME_CHECK_JIT` remains rejected by
the tier-1 profile.
The three exact-sequence unpack plans also kernel-check on held-out CPython 3.14
with three derived and zero trusted requirements. Its duplicate preprocessor
stackref providers are now validated as logical ownership variants and all
bound into the evidence, so no version-specific UNPACK TODO remains for that
difference.
`FOR_ITER_GEN` and `SEND_GEN` fail closed because their specialized
`_PUSH_FRAME` decrements `py_recursion_remaining` without the guard that the
generic `DISPATCH_INLINED -> start_frame -> _Py_EnterRecursivePy` route
performs. This replay is a CompCert-capability audit, not a replacement for
the earlier whole-inventory kernel receipts. Its source receipt records a
dirty working tree containing the independent
`CALL_KW_BOUND_METHOD`/`CALL_EX_PY` recursion fixes and regenerated/test files;
the numbers are for that exact content-addressed after-image, not pristine
commit `87b120f`.

The remaining completion blockers for source-derived observable refinement
are therefore concrete:

1. Replace the 15 reviewed whole-transition meanings and, where the desired
   observation permits it, the 111 reviewed state frontiers with source-to-
   Clight/runtime adequacy theorems. A source hash or renamed contract does not
   count as progress on this boundary.
2. Keep the unmodified `FOR_ITER_GEN` and `SEND_GEN` paths rejected until the
   missing recursion guards are fixed and runtime A/B-tested, or until CPython
   changes their semantics. The proved immutable after-images are repair
   candidates, not evidence about the unmodified source.
3. Extend the common selected-route lowerer when a genuinely new observable
   effect or C source form appears. Do not parse or assign semantics to
   generic branches that the extracted guard cannot reach.
4. Prove the remaining raw-CPython-to-generated-quotient adequacy obligations
   for concrete heap layouts, callbacks, and external calls. CompCert checks
   the generated source-bound slices; it does not by itself prove the custom
   source projection adequate to every execution of the whole interpreter.
5. Extend the opaque-binary-call lowering to other mapping/sequence slot paths
   only when source evidence proves the same selected leaf, operands, error
   behavior, and observation. Do not generalize from the opcode name or
   silently reuse either the retained or consuming postlude.
6. Add separate source/postlude normalization for CPython 3.14's consuming
   exact-int, exact-float, and exact-string comparison shapes before claiming
   them. Do not reuse a current retained-input receipt merely because the
   opcode name is shared across revisions.

The former provider-dependency blocker is closed for the current capability
set. `CALL_LEN` and the exact one-argument routes still retain their exact
relations inside typed Rocq records. In addition, every supported CompCert
capability now declares its semantic theorem terminals and the compiler checks
a local declaration path from the public dispatch refinement to each one
before running the final kernel check. Successful builds emit
`CompCertReceiptDependency.json`; unknown capabilities and disconnected
receipts fail closed. This covers all 75 current providers without an opcode
table. A newly introduced semantic capability must define its terminal policy
as part of the new proof domain, rather than silently inheriting an unrelated
one.

The generic counter/frame repair path now closes both mismatches on immutable
source after-images. `FOR_ITER_GEN` and `SEND_GEN` use the same opcode-table-
free dataflow proposal, re-extraction, source override, CompCert relation, and
final Rocq schema. The `SEND_GEN` receipt no longer names one historical
`_PUSH_FRAME` spelling: typed stack/exception-link/offset/frame/counter effects
select the retained fast observation. Its generic receipt is likewise
restricted to the guard-true generator branch and selects typed stack push,
heap-safety, stack synchronization, exception links, return offset, caller
link, and checked dispatch. Later generic SEND branches are opaque. Both
profile roots are recomputed from their per-effect hashes by the standalone
receipt validator. The repair pipeline passes a singleton selected-target set
to SEND construction, removing the former family-wide generic-profile
dependency. Both final artifacts use zero helper or whole-macro
semantic contracts. Runtime A/B validation of the actual CPython C patches
remains open, and their independent state frontiers remain explicit.

## Intentional human extension boundary

These are required inputs for genuinely new semantics, not bugs to hide with
name matching or a new opcode-specific template:

1. A primitive helper or predicate outside a supported C/runtime boundary
   needs a reviewed semantic contract: source binding, domain,
   result/exception/state meaning, Rocq interpretation, and agreement with the
   relevant generic operation. A primitive inside one of the current
   source-to-Clight observation boundaries needs no helper-specific contract;
   shared opaque leaves or reviewed lower runtime atoms remain explicit.
2. A new observable effect needs an EffectIR meaning, observation boundary,
   atomic contract, Rocq state transition, and a soundness/bridge lemma that
   lifts its lower obligations into guarded fast/generic refinement or deopt
   preservation.
3. A genuinely new CPython DSL/C source form needs a source lowering rule. An
   unknown spelling or assertion remains unresolved and fails closed.

A new opcode that only recombines known atoms inside an existing semantic
capability should require none of these additions.

## P0 — Reduce the semantic trust boundary

- [ ] Prove the adequacy of exact-int arithmetic, direct exact-float,
      plain and in-place exact-Unicode, consuming exact-float, and
      guarded-unary truth postlude normalization from generated C.
      The kernel proof now uses a deterministic concrete success/NULL-error
      observation and a common relational bind; source-bound normalization
      removes both the arbitrary postlude and its agreement premise.
      What remains is a compiled-C theorem that the recognized
      `_PyStackRef` conversion, `ERROR_IF`/`ERROR_NO_POP`, and whole-macro
      stack transition implement that canonical observation.
      The exact-int, direct-float, consuming-float, and exact-Unicode binary
      slices no longer rely only on the `bytecodes.c` macro shape:
      `GeneratedTier1BinaryPostludeIR` content-binds each generated fast and
      generic `TARGET`, its action body, and selected error label. It records
      target-local cleanup separately from a consuming-helper cleanup.
      Generated Rocq checks one typed cleanup/error/store/delta receipt and
      uses the receipt-bound postlude in every final binary theorem. What
      remains for these slices is a CompCert adequacy theorem for the concrete
      `_PyStackRef` operations, consuming-helper implementation, and
      interpreter error-unwind machinery, not another opcode-specific
      postlude choice.
      `BINARY_OP_INPLACE_ADD_UNICODE` no longer consumes the former three
      reviewed construction/helper contracts. Its source lowerer independently
      checks `PyUnicode_Append`, `PyUnicode_Concat`, selected resize/copy
      support, exact-string/local-alias guards, selector providers, and the
      generated fast/generic/`STORE_FAST` targets. The compiled quotient
      functions are no longer identical: fast retains the append-only
      strategy branch and generic does not. Their result-length and overflow
      operators are independently extracted into typed IR and checked against
      a third canonical Clight function. Mutating either raw helper's result
      or overflow operator reaches Clight and then fails the Rocq certificate.
      Explicit left/right copy destination, source offset, and count now form
      independent segment projection IR. Fast/generic/canonical layout
      functions are CompCert-checked and their execution is conjoined into the
      final Outcome; mutations of all three right-copy sites fail in Rocq.
      `_PyUnicode_CONVERT_BYTES` is now content-bound rather than token-checked;
      its unrolled lane map, pointer advances, tail copy, widening cases, and
      same-kind memcpy arguments form typed `UnicodeCopyKernelIR`. The
      source/canonical Clight execution relation is a third conjunct of the
      final Outcome, and a lane permutation fails in Rocq. The six typed
      character-cell cases now compile real pointer loads, C casts, and stores;
      a common CompCert theorem is automatically instantiated for every kind
      pair, and the selected cell trace/memory/outcome is a fourth final
      Outcome conjunct. The three widening pairs also compile one actual
      four-assignment iteration directly from `lane_map`; a common composition
      theorem chains four indexed cell executions, including CompCert pointer
      `Oadd`, and its trace/memory/outcome is a fifth final conjunct. The C
      projection now takes only one source and one destination base pointer;
      the pointer-add result is proved by computation, so the generated State
      assumes neither eight unrelated lane pointers nor separate pointer-
      arithmetic contracts. Both a `*from + 1`
      cell mutation and a valid-C lane rewiring fail in Rocq. The configured
      64-bit/GIL-enabled `PyObject` and Unicode layouts plus all three
      `_PyUnicode_DATA` branches are now extracted from headers and
      `pyconfig.h`, rendered as bit-field/nested-struct C, and compiled to
      Clight. Object-level four-lane functions derive their buffers from
      `to_object`/`from_object`; their trace/memory/outcome is a sixth final
      conjunct. Header layout mutations fail closed and this path uses no
      `PyUnicode_DATA` semantic contract. The complete source-derived
      widening conversion now retains `from_start`/`to_start`/`how_many`, the
      unrolled `while`, pointer advances, and residual tail `while`; its
      trace/memory/outcome is a seventh final conjunct. This removes the
      separate loop-induction/tail-contract gap: the generated precondition
      records four actual load/store pairs per unrolled iteration and one per
      tail iteration, and a common theorem derives the complete two-while
      Clight execution. The source-selected
      same-kind branch now starts from the same object pointers, loads both
      kind/data routes, retains `from_kind == to_kind`, and executes the
      actual variable-length `memcpy`. CompCert records the external binding
      as `EF_external "memcpy"`, and the call trace/final memory/outcome is an
      eighth final conjunct. A valid-C destination-factor mutation fails the
      Rocq certificate, without any handwritten `memcpy` contract. The
      platform call behavior itself remains CompCert's
      `external_functions_sem` boundary. What
      was the configured-profile ABI gap is now closed automatically: a
      generated `Python.h` probe compiled by CPython's configured `CC` checks
      six sizes and twelve offsets at compile time and executes endianness
      plus five bit-field-mask checks. A separate closed Rocq theorem computes
      the same facts from the generated Clight composite environment. The
      final fast-path precondition consumes both receipts. Unsupported object
      profiles still fail closed and may be added as new data-layout profiles.
      The generated proof already consumes non-vacuous route and iteration
      memory facts. What remains is to derive them and the classifier's
      concrete callback execution from one complete CPython heap
      invariant/allocator execution.
      Resource outcome and Clight final temporaries are existentially hidden
      by the generated observation relation;
      do not reintroduce either an allocator-coupling state premise or an
      opcode-specific Unicode helper contract to close that gap.
      `UnicodeResizeAllocatorIR` now narrows this item automatically from the
      configured C bodies: compact/noncompact NULL and `PyErr_NoMemory`
      control, success updates, mutable `_PyObject.realloc` dispatch, the
      configured `_PyObject_Realloc` provider, and pymalloc's same-block plus
      allocate/`memcpy`/free routes are content-bound and mutation-tested.
      `PyMem_RawRealloc`'s mutable raw dispatch, oversize NULL path, and the
      default `_PyMem_RawRealloc` zero-to-one plus platform `realloc` leaf are
      now content-bound and mutation-tested as well. Guarded refinement fixes
      one exact callback execution witness, including function, arguments,
      initial memory, trace, result, and final memory, and reuses it on both
      sides. The generated State therefore carries no prefix capability or
      old-prefix load, and `execute_functions` consumes only the exact callback
      and classifier execution. Remaining: derive the callback plus route and
      iteration premises from the whole CPython heap invariant. If the project
      later claims whole-runtime Python adequacy rather than relational
      refinement, verify the optional generic realloc-prefix predicate against
      each selected libc/runtime model as a separate TCB task.
      Guarded unary truth now has the parallel
      `GeneratedTier1UnaryPostludeIR`: all six supported `TO_BOOL_*` targets
      in the CPython 3.14/current source shapes content-bind their generated
      result realization, cleanup site, pre-action deopt to `TO_BOOL`, and
      selected generic `error` edge. The final Rocq postlude is receipt-bound
      and its typed checker is kernel-computed. Its concrete generated cleanup
      calls now also feed a content-bound normalization profile. Eventful
      cases put one common opaque close transition after the action in both
      Clight wrappers; exact-bool and None guards plus the valid-stackref
      invariant prove the generic close is a tagged-immortal no-op. What
      remains for cleanup is a direct compiled-C adequacy
      theorem from the complete `_PyStackRef`/refcount/deallocator bodies to
      that normalized runtime atom. The current non-NULL `XCLOSE`/`CLOSE` and
      CPython 3.14 equal-`CLOSE` equations are now CompCert-derived from their
      byte-exact configured bodies. The selected generated call statements
      are also byte-bound and compiled; differing source-local argument names
      are recorded and alpha-normalized before translation. Rocq proves the
      complete wrapper bodies equivalent by concrete global-symbol
      resolution. Constant and natural-measure lowering in both audited
      revisions now puts the exact helper bodies in the combined action
      translation unit and makes `_CRISStackRefClose` an internal canonical
      CLOSE wrapper. The current exact-string and exact-compact-int specialized
      routes separately compile guard-residualized ownership/refcount-zero/
      ref-tracer/destructor pairs. Their receipts bind both generated call
      statements and every selector/wrapper body needed to reach the common
      opaque leaf or allocator transition; Rocq proves same-initial-state
      execution agreement. The final generated theorem now connects both
      pairs to the main action's final memory. Remaining cleanup work is to
      generalize that construction across other term/source shapes and to
      prove or explicitly instantiate callback noninterference for different
      fast/generic frame-publication states. Result placement now
      has a separate
      C/Clight memory slice for all four concrete realizations. Its fast and
      generic bodies are intentionally distinct, their exact Clight bodies are
      kernel-bound, and Rocq proves equal observed object pointer plus restored
      pointers
      while allowing different internal final memories.
      The
      selected generic `error` edge is unreachable under the term-specific
      observation precondition, so complete unrelated truth-error unwinding is
      outside this theorem. What remains for unary truth is adequacy from the
      actual tagged `_PyStackRef` cells to the source-bound `void **` observer
      quotient, plus callback/frame noninterference at cleanup boundaries not
      closed by the same-state refcount/deallocator certificate.
      Publishing frame-helper paths are discharged from exact generated byte
      ranges through actual static-inline call semantics; the remaining
      frame-specific issue for nonpublishing specialized cleanup is the
      callback policy, not action-to-cleanup composition. The configured tagged-word
      API is content-bound, and eight-byte pointer arithmetic, the observed
      stack-cell store/load, and pointer restoration are already checked—not
      equality of internal final memories, not another truth-opcode postlude
      table, and not another handwritten helper contract.
      Frame publication itself is now source-extracted, lowered to an addressed
      field cell, and kernel-related while allowing different final memories.
      Its selected setter/validity helper bodies, same-translation-unit
      globalenv bindings, and actual call semantics are CompCert-derived; the
      generated prefix is no longer proved through a macro-inlined surrogate.
      The canonical Boolean source binding and Rocq quotient discharge the
      extra-root comparison for list/always-true shapes. The remaining work at
      this boundary is narrower and machine-readable. Direct macros in the
      selected destructor are now expanded by a content-addressed
      `clightgen -E` receipt. Configured `NDEBUG` and reachable inline
      definitions in the same header are included; for example
      `_Py_FREELIST_FREE` exposes `_PyFreeList_Free -> _PyFreeList_Push`.
      Guard-reachable non-root functions are now preprocessed per source file;
      their complete input/preprocessed hashes and pre/post SourceEffect region
      hashes are recorded without importing unrelated functions. Definitions
      absent from the configured output are recorded as configured out; this
      selects the active GIL/free-threaded implementation without a filename
      rule. Direct-call
      argument bindings resolve `dofree` to the supplied `PyObject_Free` and
      continue into `Objects/obmalloc.c`. Nested assertion calls are elided only
      when the receipt proves `NDEBUG`. The exact-type feature/slot pattern is
      now discharged by a generated Clight certificate over the configured
      flags initializer and an arbitrary short-circuit RHS; `tp_is_gc` is no
      longer a frontier atom. Remaining work is configured projection of the
      root translation unit, broader path-sensitive macro expansion and
      cross-call fact propagation beyond that proved pattern, an actual Clight
      adequacy certificate for the selected source-function projection, a
      runtime model or policy for allocator-owned callbacks, and a connection
      from generic published-prefix safety to those same frontier observations.
      The existing compact allocation-failure quotient cannot discharge this
      callback by itself: configured source reaches
      `_PyObject.free(_PyObject.ctx, ptr)`, while
      `PyMem_SetAllocator(PYMEM_DOMAIN_OBJ, ...)` can replace the complete
      callback/context record. The new typed callback-boundary receipt proves
      this mutation route exists, so source alone does not establish
      frame-publication noninterference. The generated Rocq proof now requires
      an explicit noninterference policy and carries a kernel-checked
      publication-observing counterexample. Remaining work is to derive a
      concrete CPython deployment policy if unconditional use is desired, and
      to connect that policy to selected-source adequacy and generic
      published-prefix safety; do not silently erase the call as
      allocator-private state.
      Until those atoms are discharged, current exact-int/exact-string paths
      retain `cleanup_frontier_runtime_precondition` in their generated Rocq
      state.
      For CPython 3.14 Unicode add this includes the equivalence between the
      fast action's eager exact-string closes and the generic path's
      `ERROR_NO_POP` plus interpreter error-unwind cleanup.
      For CPython 3.14 consuming float, the payload relation and
      value-or-`MemoryError` observation are kernel-checked and every relevant
      source atom is content-bound, but a compiled-C theorem must still show
      that `_PyFloat_FromDouble_ConsumeInputs`, exact-float deallocation,
      freelist/allocation behavior, and frame-unwinding cleanup implement that
      observation quotient.
- [ ] Prove the exact-type route receipt adequate to complete compiled C. The
      receipt now checks both guard bodies, installer cases, selector-table
      providers, and every selected `CHECK_BINOP`/number-slot route span, and
      no per-instance route premise remains. What is still not kernel-proved is
      the shared source-to-route lowering from the full dispatch machinery.
- [ ] Discharge guarded-unary representation relations from a complete runtime
      invariant proof. `TO_BOOL_LIST` and `TO_BOOL_STR` now have
      content-addressed source profiles, checked Clight observers, common Rocq
      postlude lemmas, and 3.14/3.16 top-level proofs with no helper contract.
      The generated `State` still explicitly requires that a list size read is
      a logical natural number and that the packed string observer returns
      `0` or `3`. For strings the receipt binds the zero-length singleton
      initialization, `PyUnicode_New` zero-size branch, and zero-length result
      normalizer, but does not claim those two witnesses exhaust every Unicode
      constructor or mutation path. Prove these representation relations from
      the full CPython object invariant, or state and verify that invariant in
      a reusable runtime model; do not hide it in a helper-name contract.
- [ ] Discharge `TO_BOOL_ALWAYS_TRUE`'s remaining type-version context
      frontier from the complete validation/invalidation protocol. Its fast
      macro and guard-selected generic `return 1` action already lower to one
      constant-true term and are checked through Clight with no helper
      contract. What remains is to prove that matching valid cache/type tags
      preserve the validated absence of `nb_bool`, `mp_length`, and
      `sq_length`; keep that stateful claim distinct from action agreement.
- [ ] Generalize representation-profile synthesis beyond the currently
      recognized direct measure cell and singleton-versus-measure source
      shapes. Infer new observers from checked C/dataflow and generate the
      matching typed representation obligation; do not add opcode/family
      whitelists or accept an unchecked agreement premise.
- [ ] Strengthen the compact-long proof to strict allocator-callback-state
      equality, if that stronger observation profile is desired. Input/output
      readers, classifiers, the medium and two-digit large writers, the
      guard-reachable large boxer, both top-level boxer controls, symbol
      resolution, calls, casts, and result-temp updates are already derived
      from internal Clight bodies. The generated State has no helper-specific,
      medium-writer, small-provider, large-provider, or stackref-normalization
      contract. The production resource-abstracted profile has no remaining
      runtime proof premise: `compact_binary_resource_abstracted_dispatch_contract`
      derives the dispatch contract from the fast and fallback-generic Clight
      contracts. The optional strict profile would require
      `three-run-runtime-observation-coupling`, but this is not an
      unconditional theorem of current CPython: the receipt
      verifies that `PyObject_Malloc` dispatches through the mutable
      `PyMemAllocatorEx` callback installed by
      `PyMem_SetAllocator(PYMEM_DOMAIN_OBJ, ...)`. Rocq proves the concrete
      transient-failure counterexample (fast allocation fails, fallback retry
      succeeds, direct generic fails). The production proof now implements
      option (b): external resource exhaustion is permitted nondeterminism,
      while values, Python exceptions, stack shape, and control remain
      observable. To claim strict callback-state equality, implement a C fix
      that distinguishes range deopt from allocation failure, or establish an
      explicit allocator-stability precondition. Do not assume arbitrary
      callbacks are stable.
      Tagged `_PyStackRef` has been discharged with the typed quotient because
      stock CompCert represents a pointer as `Vptr` and cannot directly
      evaluate `pointer | Py_TAG_REFCNT`; the receipt fails closed if the
      configured constructors or observer cease to implement that quotient.
      Arbitrary-size large integers remain outside the independently proved
      two-digit guard bound and require a separately scoped extension.
- [ ] Reduce manually reviewed generic family/model lemmas by verifying more
      guard-directed generic paths against C semantics. Compact binary true
      branches, exact-int same-leaf wrappers, direct/consuming exact-float
      paths, plain exact-unicode add, and exact-int truthiness are covered;
      exact-bool and singleton-None truthiness are also covered. Exact-list
      and exact-string action/generic observations are Clight-covered, but
      their complete runtime representation invariants remain reviewed logical
      premises. Both ordered `GET_ITER` selected unchanged-iterable/marker/no-
      error transitions are now Clight-covered and their top theorems no longer
      consume the manual generic-agreement lemma. VIRTUAL closes with zero
      reviewed contracts; SELF still exposes the negative virtual-slot
      precedence premise that its runtime guard omits. Exact/general Python
      frame CALL is now covered for current and 3.14 implicit-stack source
      forms. Exact-C-function CALL now closes its shared native payload and
      periodic suffix without a handwritten helper/vectorcall equality. Its
      remaining generic-only recursion and result-validation observations are
      now typed source-derived theorem-domain preconditions, and their
      admissible residual quotient is CompCert/Rocq kernel-checked rather than
      reviewed. Because the runtime type/flags guard does not imply recursion
      success, unconditional closure still requires either a certified C
      recursion guard repair or an intentionally restricted observation domain.
      All four exact method-descriptor calling conventions now reuse the same
      selected-route builder: current source and a held-out 3.14 consuming
      route kernel-check native payload, descriptor validation, recursion,
      result/error coherence, and periodic effects with no helper contract or
      selected reviewed contract. Their contract IDs are capability-scoped
      separately from exact C functions so the receiver/descriptor validation
      domain cannot be aliased away.
      Prove source-to-quotient adequacy from the raw CPython recursion/result
      executions to these normalized residual observers. Extend the same typed
      selected-route construction to the older consuming-stackref non-Python
      CALL dialect and control paths that still use reviewed Rocq
      interpretations after source-route extraction. `CALL_LEN` now follows
      the installed `callable_cache.len` identity through the builtin method
      table and module initialization into the guard-selected `builtin_len`
      route. It derives the shared `PyObject_Length -> PyObject_Size`, negative
      error branch, and `PyLong_FromSsize_t` boxing dataflow from C and
      kernel-checks the fast/selected-generic observation without
      `trusted:uop:_CALL_LEN`. The remaining callable-cache provider adequacy
      and generic-periodic quiescence assumptions are reported as two explicit
      state frontiers rather than hidden in a fixed-purpose helper contract.
      Its exact action and residual Clight relations now remain fields of
      `FixedLenSourceCheckedRefinement`, and the public refinement is projected
      from that checked object rather than accepting unused receipt premises.
      `CALL_TYPE_1`, `CALL_STR_1`, and `CALL_TUPLE_1` are now complete under
      this selected-route boundary. The extractor follows only the installed
      `type_vectorcall`, `unicode_vectorcall`, or `tuple_vectorcall` branch;
      keeps the provider opaque; and derives the shared argument-zero action,
      result/error residual, and stack transition. Current and held-out 3.14
      final theorems kernel-check. Their generated
      `OneArgSourceCheckedRefinement` likewise retains both exact Clight
      relations on the top theorem's dependency path. TYPE deliberately
      retains one periodic quiescence frontier. `CALL_BUILTIN_CLASS` now also
      follows only the guard-reachable generic route: its direct
      `_Py_CallBuiltinClass_StackRef` path and generic
      `PyObject_Vectorcall -> _PyObject_VectorcallTstate ->`
      `_PyVectorcall_FunctionInline` selector are content-bound to the same
      `tp_vectorcall` payload, and the final Clight relation replaces the
      former reviewed whole-action agreement. The unrelated Python-frame body
      is mutation-independent. Metatype-slot adequacy/result coherence and
      runtime behavior outside the quiescent sequential profile remain two
      explicit frontiers. `CALL_ISINSTANCE` now uses that same typed route:
      the exact-two-argument cached-builtin guard selects only the non-Python,
      non-instrumented C-function vectorcall branch, and source extraction
      follows its clinic wrapper to the same opaque `PyObject_IsInstance` leaf
      and Boolean-singleton projection as the fast action. CompCert evidence
      `f1e36d1e8dda9a8e7ca592f3983abb5d2ca0b340c3a8ba1a11619c85633c19f1`
      replaces the former reviewed whole transition. The generic-only C-stack
      success condition, pending-periodic-exception quiescence, and broader
      refcount/allocation/free-threaded/tracing/signal behavior remain three
      explicit frontiers rather than being erased. `CALL_LIST_APPEND` now uses
      the same typed selected-route construction. Its cached-descriptor,
      non-null receiver, exact-list, and lock-success guards select only the
      generic method-descriptor-O route; source extraction follows that route
      through `list_append_impl` to the same `_PyList_AppendTakeRef` leaf as
      the fast action and binds the list size/item or resize mutation, error,
      and `None` projection. CompCert evidence
      `024eb83f720dace535e60368d129c1cbe53633d1f89bcdd8f4272a15be5a34fb`
      replaces both the reviewed uop meaning and heap/exception agreement.
      The quotient observes projected list-heap memory, while generic C-stack
      success, pending-periodic quiescence, and broader runtime behavior remain
      explicit frontiers. Mutation tests reject shared-leaf or heap-shape drift
      and accept changes confined to the guard-unreachable Python-frame body.
      `CALL_KW_NON_PY` now has the corresponding guard-selected CompCert
      provider. Its non-Python guards residualize method expansion,
      Python-frame inline entry, and instrumentation to false, so only the
      selected keyword-vectorcall tail is parsed. The direct and generic
      helpers normalize to the same `_Py_VectorCall_StackRefSteal` call with
      identical argument shift and `kwnames`; evidence
      `880708d9bfeb8dec816d6c5fdc5cd2338be24df519a61f752abb0bddd189c134`
      replaces one reviewed whole transition and one instrumentation frontier.
      Exact verifier-supplied keyword metadata and the broader runtime profile
      remain two explicit frontiers. Selected-tail drift fails closed, whereas
      an unreachable `_PyEvalFramePushAndInit` mutation does not affect the
      receipt.
      `CALL_EX_NON_PY_GENERAL` now has the analogous `CALL_FUNCTION_EX`
      provider. Its non-Python guard and ordinary opcode residualize the
      generic Python-inline and instrumentation arms to false. The receipt
      binds shared tuple normalization, only the selected second
      `PyObject_Call`, common cleanup, and the shared periodic suffix. Evidence
      `3e460376c447bea48a7ecaaaf81b575927232c412bff75bb09f0f09dfd3ca871`
      replaces the reviewed whole macro and both tuple/generic-call agreement
      frontiers. The verifier-supplied NULL reserved slot and
      NULL-or-exact-dict kwargs premise remains one context frontier. Selected
      tail drift fails closed; mutations in either unreachable generic arm do
      not affect the receipt.
      The
      `FOR_ITER_GEN` selected-route builder already follows generator entry,
      recursion balance, and continuation, but the unmodified audited source
      lacks `_CHECK_RECURSION_REMAINING` before `_PUSH_FRAME`; keep its
      CompCert path fail-closed. The synthesized repair is now re-extracted
      from a content-addressed source override and has a positive CompCert plus
      final Rocq kernel receipt with no helper/macro semantic contract. Apply
      the exact patch to a disposable CPython build and add/run the focused
      recursion regression test before marking the repair upstream-ready; do
      not erase the remaining producer/type-slot stability invariant.
      Current `SEND_GEN` has the same counter-dataflow mismatch. Its diagnostic
      and proposed insertion are derived without an opcode repair table. The
      exact source-after image now passes the selected generic CompCert proof
      and final Rocq kernel theorem with no `trusted:macro:SEND_GEN` contract;
      typed observable EffectIR replaces the former fast and generic
      `SYNC_SP`-sequence checks. The generic proof receipt contains only the
      guard-selected generator branch; its later virtual/iterator branches do
      not contribute to the semantic hash. Per-effect hashes and their
      recomputable profile root are persisted in the final receipt. The
      selected-target construction regression now permits an unknown helper
      in an unselected generic branch.
      Apply the patch to a disposable CPython build and run a focused recursion
      runtime A/B test before treating the candidate as upstream-ready; keep
      the marker/type-slot state invariants explicit.
      Python-frame CALL version/cache lifecycle itself is now Clight-covered;
      the generated quotient's installer/clear executions construct a
      concrete-memory reachable state, and its logical guard is tied to the
      actual version loads. Prove the remaining raw-runtime adequacy theorem:
      every corresponding CPython struct-heap execution must induce that
      generated quotient.
      The common CompCert relation still depends on CompCert's explicit
      `external_functions_sem` and `inline_assembly_sem` parameters. Keep
      these visible in the TCB, and replace them only where a concrete
      external-call model is needed for a stronger-than-relational claim.
      `CPythonGetIter.self_precedence_guard_refinement` now kernel-checks the
      exact SELF repair condition: reject `_tp_iteritem != NULL` before the
      existing `tp_iter == PyObject_SelfIter` guard. It also rejects the
      existing both-slots counterexample. The repair is now materialized as a
      content-bound one-line C diff, re-extracted without an opcode repair
      table, and accepted only after the zero-frontier CompCert proof and the
      logical Rocq theorem are both kernel-bound. Remaining work is to apply
      the certified candidate to a disposable CPython build, run runtime A/B
      tests, and generalize the same source-derived repair/certification loop
      to other guard forms rather than publishing this candidate directly.
- [ ] Add an explicit review workflow for changed contracts across CPython
      revisions: classify source-only drift, known-atom recomposition, changed
      primitive meaning, and changed observation boundary; require reapproval
      only for the latter two.

Completion requires a smaller assumption ledger. Merely renaming a trusted
contract, adding a source hash, or moving it into another catalog is not a
reduction.

## P0 — Extend observable state and deoptimization models

- [ ] Add an optional strict-resource C repair and re-verification mode. It
      should synthesize a source patch that distinguishes the fast boxer's
      range miss from allocation failure, re-extract the patched macro/helper,
      and require a kernel-checked strict theorem before publishing the patch.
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
- [ ] Add a content-addressed cache for generated CompCert certificate `.vo`
      files, keyed by the generated source, toolchain, load path, and complete
      dependency closure. The CRIS closure cache already works, but the
      Unicode in-place post-store certificate still dominates a clean
      91-rule CompCert replay.
- [ ] Publish golden proof-plan/assumption-set regression data and explicit
      compile-failure/timeout injection results for the final paper artifact.
- [ ] Provide a reproducible container or equivalent locked opam/CPython/CRIS
      environment and a CI recipe that performs source extraction, binding
      validation, kernel checking, and report replay.
- [ ] Add the CompCert 3.17/Rocq-compatible switch and both binary
      source-to-Clight modes to that locked CI recipe; the ordinary project
      switch does not currently provide CompCert.

## Non-goals unless the paper scope changes

- Inferring arbitrary C semantics from helper names.
- Treating a trusted contract as if Rocq had verified its C implementation.
- Proving free-threaded behavior from the GIL-sequential profile.
- Claiming unseen-version generalization from the 3.14/3.15/3.16 audits alone.
- Verifying trace fusion, loop transformation, or other non-conditional
  optimizations with the current single-dispatch proof schema.
