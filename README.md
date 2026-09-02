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
generalization. Generic/helper agreement for most families, some
cache-location stability facts, allocation, and free-threaded behavior remain
trusted or profile-excluded as recorded in each plan and assumption ledger.
Narrowed CompCert slices now replace handwritten helper meanings on the
covered paths. For compact helpers, both the fast body and the generic branch
reachable under the
guard are compiled to Clight and compared through a shared payload
observation.  For CPython 3.14's exact-integer wrappers, the fast and
guard-selected generic paths are proved to call the same opaque C leaf with
the same operands.  The latter proof assigns no mathematical or Python-level
meaning to that leaf. For CPython 3.16's direct exact-float rules, the fast C
expression and the exact-float generic method are independently normalized to
two Clight functions. Rocq proves those functions structurally identical and
therefore proves equality of their complete Clight execution-observation sets.
`PyFloat_FromDouble` remains an opaque shared C leaf; no handwritten float
helper meaning or `Z.add`/`Z.sub`/`Z.mul` model is consumed. CPython 3.14's
consuming exact-float rules use a fourth, resource-abstracted mode: the two
payload computations compile to identical Clight functions and the final
observation retains the float payload or `MemoryError`, stack arity, and
control while erasing allocation address, freelist state, refcount order, and
the already-unwound error stack. Its helper catalog is also empty. A fifth
mode covers `BINARY_OP_ADD_UNICODE`: under the exact-string guards, both
installed selectors and the fast action reach the same opaque
`PyUnicode_Concat` C leaf. Identical Clight wrappers are composed with a
source-selected postlude: CPython 3.14 uses a consuming action plus error
unwinding, while CPython 3.16 retains the inputs and runs two cleanup uops.
The bridge now also extracts the executed `TARGET(BINARY_OP_ADD_UNICODE)`,
`TARGET(BINARY_OP)`, and selected generated error-label blocks from
`Python/generated_cases.c.h`. A content-addressed
`GeneratedTier1BinaryPostludeIR` records the result slot, success stack delta,
cleanup realization, and error transfer. The same IR now covers 3.14
exact-int shared-leaf actions, 3.16 direct-float actions, 3.14 consuming-float
and consuming-membership actions, and exact Unicode. It distinguishes
target-local closes from a consuming helper call instead of pretending both
generated C shapes are the same. The generated Rocq file materializes the IR
as a typed receipt, proves
its profile checker by computation, and uses the receipt-bound postlude in the
final refinement rather than choosing a postlude from an opcode name.
Both normalize to the same observable `2 -> 1` result/exception boundary, so
no handwritten string meaning is consumed and the rest of generic
`BINARY_OP` remains opaque. A sixth mode covers
`BINARY_OP_INPLACE_ADD_UNICODE`, where raw C-state equality is deliberately
not the theorem: the fast path reaches `PyUnicode_Append`, which may resize
the left object, while the guard-selected generic path reaches
`PyUnicode_Concat`, which normally allocates a distinct object. The source
lowerer follows both helper bodies and their selected resize/copy operations
independently to one observation after the installer-certified following
`STORE_FAST`. That quotient retains the logical Unicode segments
`left ++ right`, target-local publication, the successful stack delta and
instruction advance, `OverflowError`, and resource-abstracted `MemoryError`.
It erases result address, resize-versus-copy choice, refcount order, and the
already-failing edge's stack/local payload. Allocation success versus
`MemoryError` is an existential choice of each observable outcome, not a
field of the initial Python state. The two compiled observations use the same
choice, while their Clight final temporary environments are existentially
erased; private projection temporaries therefore cannot make two otherwise
equal Python observations unequal. Trace, final CompCert memory, and control
outcome remain observable. The compiled fast quotient keeps
an append-only `append_strategy` early-return branch, whereas the selected
generic quotient has no such branch. Overflow comparison and result-length
operators are extracted independently from both raw helper bodies into typed
IR instead of being declared equal by the Python matcher. CompCert compiles
those two functions plus a canonical observation function. Rocq proves the
fast function equivalent to canonical under the source-derived Boolean
strategy binding and the generic function equal to canonical. Changing the
result expression or overflow comparison in either helper still produces
valid C/Clight but makes its canonical certificate fail. The resulting
fast--generic relation is consumed by the generated conditional-refinement
theorem. Explicit `_PyUnicode_FastCopyCharacters` calls are handled the same
way: destination offset, source offset, and count for the left/right segments
are extracted into independent `UnicodeSegmentProjectionIR` records. Separate
fast, generic, and canonical layout functions are compiled to Clight. The
final `Outcome` is the conjunction of the result/control execution and this
layout execution, so the layout witness is consumed by refinement rather than
stored as unused metadata. Changing the in-place append, allocating append,
or concat right-copy destination from `left_len` to zero reaches Clight and is
rejected by Rocq. The lowerer also content-binds the configured
`_PyUnicode_CONVERT_BYTES` definition instead of merely searching
`_copy_characters` for read/write tokens. Its unrolled lane map, source and
destination advances, tail increments, widening-kind cases, and same-kind
`memcpy` offsets/count form `UnicodeCopyKernelIR`. A source-derived and a
canonical copy-kernel observer compile to Clight; their execution relation is
the third conjunct of the final `Outcome`. The compiler now also emits the six
typed Unicode character-cell cases (`1→1`, `2→2`, `4→4`, `1→2`, `1→4`, and
`2→4`) as real pointer-dereference C functions. One common Rocq theorem turns
CompCert's actual `Mem.load`, C `sem_cast`, and `Mem.store` judgments into a
Clight execution; the generated certificate instantiates it for all six
cases. The runtime-selected cell trace, final memory, and control outcome are
the fourth `Outcome` conjunct, and `State` carries the corresponding pointer
bindings and load/store witnesses, so this memory execution is not a detached
or vacuous certificate. For each widening pair (`1→2`, `1→4`, and `2→4`),
the compiler additionally emits one complete four-assignment unrolled
iteration directly from the extracted `lane_map`. These functions take only
the `to` and `from` base pointers and use the source C form
`to[destination] = from[source]`; Clight therefore exposes each address as an
actual pointer `Oadd`. A second common Rocq lemma proves the indexed cell from
CompCert `sem_binary_operation` and composes four such executions over
successive memories. The scalar pointer-add result is closed by computation
(`reflexivity`), so `State` supplies only the two base bindings and the actual
loads/stores at the computed offsets—not separate lane pointers or pointer-
arithmetic contracts.
The selected four-lane trace, final memory, and outcome are the fifth
`Outcome` conjunct, backed by a source-derived execution precondition in
`State`. Rewiring one unrolled lane therefore remains valid C/Clight but now
changes an actual pointer read in the four-lane function and fails its memory
certificate; changing a typed cell store (for example, to `*from + 1`) also
fails in Rocq.
The compiler now crosses the next boundary as well. It extracts the configured
64-bit, GIL-enabled `PyObject`, `PyASCIIObject`,
`PyCompactUnicodeObject`, and `PyUnicodeObject` layout from
`Include/object.h`, `Include/cpython/unicodeobject.h`, and `pyconfig.h`.
It emits object-level copy functions that load the `compact` and `ascii` bit
fields, select either the address after `PyASCIIObject`, the address after
`PyCompactUnicodeObject`, or `data.any`, and only then execute the four
indexed character copies. Source-derived and canonical object functions are
compiled to Clight, and their trace, memory, and outcome are the sixth
`Outcome` conjunct. `State` binds the actual source and destination object
pointers. A changed bit-field width or `data.any` route therefore fails the
source lowerer, while a changed lane reaches Clight and fails the object-level
relation. No semantic contract for `PyUnicode_DATA` is supplied.
Finally, the source-derived `unroll_factor`, lane map, pointer advances, and
tail advances generate the complete widening conversion: `from_start` and
`to_start` are applied to the derived buffers, one `while` copies groups of
four, and a second `while` copies the remaining zero to three characters.
CompCert compares this complete source/canonical loop for arbitrary
`how_many`; its trace, memory, and outcome are the seventh `Outcome` conjunct.
The generated execution precondition contains an inductive trace whose
unrolled step carries four actual `Mem.load`/`Mem.store` pairs and whose tail
step carries one, together with the Clight condition and pointer-advance
evaluations. A common Rocq lemma turns that trace into the actual two-`while`
`exec_stmt`; the final `State` requires this low-level trace, not an assumed
whole-loop execution. Thus no separately trusted loop or tail helper contract
is introduced.
The same-kind branch is now compiled at the same object boundary. It loads
both `state.kind` fields and both `PyUnicode_DATA` routes, retains the
`from_kind == to_kind` selector, and invokes the actual variable-length
`memcpy` with the three factor pairs extracted from `_copy_characters`.
CompCert retains this as an `EF_external "memcpy"` call. Its complete
trace, final memory, and statement outcome form the eighth `Outcome` conjunct,
so no handwritten `memcpy` result contract is used. Replacing the source
destination offset with `to_kind * from_start` remains valid C/Clight but
breaks the generated Rocq identity/execution certificate.
The memory effect of the library call itself remains at CompCert's declared
`external_call` boundary (`external_functions_sem`); the claim is that no
additional Python/Unicode denotation for `memcpy` is supplied by this tool.
No `PyUnicode_Append` or `PyUnicode_Concat` helper contract is selected, and
generic behavior outside the exact-string/local-alias guard stays opaque.
The recognized object projection is now checked against the configured
CPython build as well. A generated C probe includes the real `Python.h` and is
compiled with `CC` from CPython's `Makefile`; compile-time assertions check
all retained `sizeof` and `offsetof` facts, while an executed mask test checks
endianness and every retained `PyASCIIObject.state` bit field. The receipt is
content-bound to the headers, build configuration, compiler executable,
probe source, executable, and `UnicodeDataLayoutIR`. Independently, the
generated Clight certificate proves the same six composite sizes, twelve
field offsets, and five bit-field positions by reduction over
`Ctypes.prog_comp_env`. Both the executed host receipt and this closed Rocq
layout theorem are part of `fast_path_precondition`, rather than detached
report metadata. A wrong host offset fails C compilation, and a changed
Clight layout fails the Rocq certificate. The supported profile remains the
recognized 64-bit, little-endian, GIL-enabled, non-`Py_TRACE_REFS` build;
other profiles fail closed until a corresponding layout profile is added.
The generated proofs now consume non-vacuous `Mem.load`/`Mem.store` premises
for every selected object-layout branch. The remaining raw-heap boundary is
to derive those premises and the generated classifier's concrete execution
from one complete CPython heap-state invariant. A separate whole-runtime
adequacy theorem may additionally verify libc allocation behavior, but that
behavior is not a premise of guarded fast/generic observational refinement.
`UnicodeResizeAllocatorIR` derives the allocator control split from the
configured bodies rather than from allocator names: it checks both Unicode
resize NULL branches, their `PyErr_NoMemory` transfers and success updates,
the `_PyObject.realloc(_PyObject.ctx, ...)` dispatch, the configured
`_PyObject_Realloc` provider, pymalloc's same-block and
allocate/`memcpy`/free routes, `PyMem_RawRealloc`'s mutable raw callback,
the default `_PyMem_RawRealloc -> realloc` leaf, zero-size normalization, and
both OBJ/RAW `PyMem_SetAllocator` routes. The common `Scall (Some result)`
bridge retains an actual CompCert allocator return in the temporary
environment. The generated Clight projection calls the source-bound callback,
classifies a valid non-NULL result as `UnicodeResourceSuccess` and NULL as
`UnicodeResourceMemoryError`, and proves both executions with that bridge.
For the relational claim, source extraction fixes one exact external function,
argument vector, initial memory, trace, return value, and final-memory witness.
The fast and selected-generic relations reuse that same actual
`external_call`/classifier execution predicate; they do not interpret or run
the allocator independently. Consequently `State` contains no realloc prefix
capability, old-prefix load, or helper denotation, and the final
`execute_functions` relation requires only that shared callback call plus
execution of the exact source-compiled classifier returning the outcome code
consumed by the action. The old
unconstrained integer `resource_choice` and per-helper resize contract no
longer exist. A stronger `unicode_realloc_prefix_capability` remains available
only for a future, separate libc/whole-heap adequacy theorem; it is not
consumed by conditional refinement. Classifier environment, temporaries,
callback trace, returned address, and allocator-private final memory are
existentially erased by the declared resource quotient.
It is not an allocator-coupling premise between fast and generic runs. Length
arithmetic, explicit top-level copy layout, configured lane/advance shape,
single-cell and one-unrolled-iteration byte-memory execution, object-level
`PyUnicode_DATA` control/pointer derivation, complete widening loop/tail
execution, same-kind `memcpy` external-call execution, configured-host versus
Clight object-layout adequacy, private Clight temporaries, and an assumed
Unicode helper denotation are no longer part of that boundary.

The shared
guarded-unary truth mode now has the analogous
`GeneratedTier1UnaryPostludeIR`. It content-binds the actual fast and generic
`TARGET` blocks, the selected generated action/error block, the guard's
pre-action transfer to `TO_BOOL`, result-slot realization, cleanup site, and
net `1 -> 1` stack delta. A typed Rocq receipt accepts the three logical
result shapes—preserved canonical input, current-slot replacement, or
pop/push—and four concrete memory realizations. The fourth is CPython 3.14's
true-selected `stack_pointer -= 1; stack_pointer += 1` round trip before a
current-slot store. Mutation tests reject changed stores, conditional-control
scope, cleanup, deopt targets, and generic error labels. This common path
covers all six `TO_BOOL_BOOL/INT/LIST/NONE/STR/ALWAYS_TRUE` rules in both the
CPython 3.14 and current generated-C shapes.
The receipt's concrete cleanup call symbols are now lowered through one
source-bound `GeneratedUnaryCleanupNormalizationProfile`. It recognizes four
reusable equations: the same `PyStackRef_CLOSE` on both paths, non-NULL
`XCLOSE` versus `CLOSE`, exact-type `CLOSE_SPECIALIZED` versus the selected
ordinary deallocator route, and a guard-selected tagged immortal for which
the generic close is a no-op under the configured valid-stackref invariant.
The configured stackref/refcount/deallocator C
bodies and, where needed, `PyLong_Type`/`PyUnicode_Type` slots are content
bound. Eventful cases compile the action followed by the same opaque
`_CRISStackRefClose` transition in both Clight wrappers. Thus CompCert now
compares cleanup traces and final memory together with the action result;
`BOOL` and `NONE` instead residualize both sides to zero cleanup events under
their guard. For the current non-NULL `XCLOSE`/`CLOSE` equation and CPython
3.14's equal-`CLOSE` equation, a source-helper certificate copies the exact
configured `PyStackRef_RefcountOnObject`, `PyStackRef_CLOSE`, and, when
selected, `PyStackRef_XCLOSE` bodies together with the exact fast/generic
cleanup call statements from `generated_cases.c.h`, then applies the release
`NDEBUG` configuration. Generated cases may call the same helper through
different local names (`tmp` versus `value`); the bridge records both exact
spans and alpha-normalizes only this unobservable local binder before Clight
translation. CompCert proves that both helper symbols resolve to the same
internal function and that the actual call-bearing wrappers have equivalent
executions in the concrete generated global environment. Thus every trace,
final memory, temporary environment, and outcome is preserved without a
refcount or deallocator contract. The constant and natural-measure combined
action slices in both audited revisions now embed those exact helper bodies
and define `_CRISStackRefClose` as an internal canonical CLOSE wrapper rather
than an unconstrained external event. The fast-to-canonical theorem therefore
closes these routes end to end. For current exact specialized deallocation,
one shape-driven `GuardSelectedCleanupClightEvidence` capability covers both
strings and compact integers. It binds the exact generated fast/generic
cleanup statements, both StackRef close bodies, both mortal-decref bodies,
`_Py_Dealloc`, the selected exact/generic destructors, and the structurally
selected type initializer. The exact-string guard selects the
`unicode_dealloc` leaf from `PyUnicode_Type.tp_dealloc`; the exact-compact-int
guard selects the same small-int immortalization or freelist transition
reached by `PyLong_Type.tp_dealloc`, with the allocator callback retained as
an opaque effect. The generated fast Clight body executes that selected effect
directly, whereas the generic body retains an explicit `if (1)` selected
branch and a syntactically distinct unselected branch. Rocq first proves that
the two bodies are not identical, then uses CompCert's statement semantics to
prove that the constant-true generic branch has exactly the fast trace, final
memory, temporaries, and outcome. The same projection is lifted through the
complete ownership/refcount-zero/ref-tracer cleanup context without a Unicode,
integer-deallocation, freelist, or allocator helper meaning. The generated
opcode proof sequences this cleanup
execution from the action observation's final CompCert memory; the certificate
is not merely imported as detached metadata. Configured preprocessor products
remain content-addressed inside the CompCert evidence identity, but are not
misclassified as files under the CPython source root when the independent fact
provenance ledger reopens source spans. This theorem still does not erase the
distinct frame-publication relation below.
Result placement is handled the same way. A
`GeneratedUnaryStackCommitNormalizationProfile` reads the receipt rather than
the opcode name and accepts exactly four source-derived memory forms:
preserve, current-slot overwrite, conditional balanced overwrite, and
pop/push. The action wrappers still emit one `_CRISStackCommitBool` event
after cleanup, but that event is no longer justified only by profile metadata.
A companion C slice uses `void **stack_pointer` and retains real eight-byte
pointer-cell arithmetic, the top-cell `Sassign`, and the final top-cell load.
The cell value is the source-verified `PyStackRef_AsPyObjectBorrow`
observation: the object pointer is retained and only the ownership tag is
erased. A separate `selected_true` integer drives revision-specific balanced
pointer motion. CompCert translates both bodies to Clight, and Rocq binds each
generated body to a common executable memory AST. The kernel permits different
internal final memories, but proves that both executions return the same
observed object pointer from `stack_pointer[-1]` and restore the stack-pointer
temporary to its initial address. For truth operations this pointer denotes
the common canonical Boolean result. Input preservation uses the explicit
guard-selected equality between the initial top observation and result.
The profile also
records, per canonical term, why the generated generic `error` edge is
unreachable under the guard-scoped observation precondition; unrelated
truthiness error behavior is not parsed. The remaining stack trust boundary
is the source-to-slice adequacy from actual tagged `_PyStackRef` cells to this
source-bound observer quotient and the cleanup/refcount memory effects. Frame
publication for paths that use Set/Get or Set/Validate/Invalidate is
discharged separately below. The configured 64-bit
carrier, constructors, tag mask, null test, and observer are content-bound;
pointer round trips, top-cell stores, loads, and pointer restoration in the
observed cell model are inside the CompCert proof rather than erased.
Generated-target receipt schema 6 also extracts the cleanup-time frame
protocol: 3.14 `Set/CLOSE/Get`, current
`Set/Validate/CLOSE/Invalidate`, no explicit publication, or no observable
cleanup. It records whether cleanup sees the input popped or a canonical
Boolean result still live. `GeneratedSourceBinding` records exact byte offsets,
not merely line ranges, so the publication prefix is reconstructed from the
selected `generated_cases.c.h` bytes. In particular, Rocq distinguishes the
actual Clight spelling of `stack_pointer += -1` (`Oadd` with a negated operand)
from an unproved rewrite to `Osub`.

The frame helpers are no longer justified by a manually assigned meaning.
Their exact C body spans are copied into a typed projection under the
content-bound release configuration (`NDEBUG`, no `Py_DEBUG`) and compiled by
CompCert. The certificate checks the complete static-inline call path:
Clight `Scall`, concrete global-environment lookup, argument binding, the
`frame->stackpointer` store (or the release-build validity no-op), memory
transition, and return. A second certificate compiles those exact helper bodies
in the same translation unit as the exact generated fast and guard-selected
generic prefix ranges. The prefix bodies retain their real setter and optional
`StackPointerValidate` `Scall`s; Rocq resolves the callees in that concrete
global environment and composes their executions with pointer adjustment and
return. There is no macro replacement or unproved call-to-inline step.
CompCert and Rocq still permit different internal stores; they prove equality
only at the declared cleanup-visible prefix. The canonical Boolean source
receipt and root-removal quotient close the extra-root case. No frame-helper
contract is provided by a person.
Current specialized cleanup paths that do not publish the frame pointer now
carry a `CleanupReentrancyFrontierProfile`. Starting from the destructor named
by the generated macro receipt, it expands source-local calls, derives positive
atomic conjuncts from the guard helper's return body, and removes branches
contradicted by those facts. Every remaining macro, indirect callback,
observable atomic boundary, or unresolved call is content-addressed as an
explicit obligation. A nonempty frontier is represented in generated Rocq as
`cleanup_frontier_runtime_precondition`; it is no longer silently accepted as
non-reentrant because of a destructor name. When a CompCert toolchain is
available, macros written directly in the selected destructor are expanded by
the actual `clightgen -E` host-preprocessor pipeline. The receipt binds the
CompCert and host-preprocessor executables, compatibility defines, complete
preprocessed translation unit, the configured `Makefile:OPT` flags (including
`NDEBUG`), parsed expansion bodies, and their SourceEffect regions. Reachable
inline functions from the defining header are taken from the same preprocessed
translation unit, so inactive `Py_DEBUG`, free-threaded, and statistics paths
do not re-enter the call graph. Calls lexically nested in a reviewed
`assert(...)` are elided only when that receipt also proves `NDEBUG`; this
removes the debug-only `_PY_IS_SMALL_INT` frontier without trusting its name.
Guard-reachable non-root C functions in other files are likewise grouped by
source file, run through the configured `clightgen -E` pipeline, and projected
back into the SourceEffect index. A separate receipt binds each complete input
file, complete preprocessed translation unit, selected original definitions,
and the pre- and post-configuration region hashes. Selection is function
granular: definitions absent from the configured output are recorded as
configured out, while the active functions alone replace the original file in
the effect index. This also disambiguates mutually exclusive source variants,
such as `Python/gc.c` versus `Python/gc_free_threading.c`, without choosing by
filename. Thus the projection does not parse the rest of a large
generic/runtime translation unit into the proof.
For exact strings, relational traversal stops at the structurally selected
`unicode_dealloc` leaf rather than expanding its unrelated runtime call graph.
For exact compact integers, configured preprocessing follows the selected
freelist path and cuts only at the mutable allocator callback. Both routes
produce the same generic cleanup capability and a CompCert execution theorem.
The final observation is a sequential product: action/postlude observation,
typed publication-callback observation, and concrete cleanup Clight
observation. Cleanup starts from `observed_memory action_observation`, so
trace, final temporaries, final memory, and outcome are compared after the
actual action-to-cleanup transition. The frontier remains open for the
different question that same-state C equality cannot establish: fast cleanup
is unpublished while generic cleanup has published the popped stack prefix,
so an arbitrary cleanup callback could distinguish their intermediate frame
states. That frame-noninterference requirement stays explicit instead of
being inferred from a leaf or allocator name. It is rendered with the same typed
`generated_cleanup_callback_observer` and
`generated_cleanup_callback_noninterference` capability used for mutable
allocator callbacks; no arbitrary residual `Prop` remains for this sole atom.
Direct-call argument bindings are propagated as well: a function-pointer
parameter such as `dofree` is followed to `PyObject_Free` when the selected
caller passes that unique function, rather than becoming an opaque callback
solely because its local name changed.
Thus `_Py_FREELIST_FREE` is replaced by the
source-visible `_PyFreeList_Free -> _PyFreeList_Push -> PyObject_Free` route
rather than by a handwritten helper meaning. The configured exact-type guard
also selects `PyLong_Type` structurally. The extractor follows the active
feature predicate to its flags field, retains the complete designated
`tp_flags` initializer expression, and puts an arbitrary slot-calling RHS
behind the same C `&&`. CompCert/Rocq proves that this configured LHS returns
zero with an empty trace, so the `tp_is_gc` callback is unreachable without a
type-name or slot-name contract. The certificate is imported and referenced
by the final generated proof. For the current exact-int cleanup route this
leaves exactly one frontier atom: the indirect allocator callback in
`Objects/obmalloc.c`. That atom is no longer an undifferentiated unknown call.
A source-derived mutable-callback receipt connects the parsed
`record.free(record.ctx, payload)` invocation to the selector-controlled
whole-record write, its externally linked forwarding wrapper, the carrier
macro, and the aggregate layout containing both fields. The extraction is
shape-driven: mutation tests use unrelated record, field, selector, setter,
and wrapper names. Because the wrapper can replace the complete callback and
context, the receipt deliberately emits the typed obligation
`cleanup-mutable-callback-noninterference:<hash>` instead of claiming safety.
The common Rocq model represents an arbitrary callback observer over
unpublished versus published frame state. It proves constant/private
observers noninterfering and proves a publication-observing callback is a
counterexample to unconditional noninterference. Accordingly the generated
`State` now requires a typed callback observer plus its noninterference proof;
it no longer hides this boundary behind an arbitrary proposition. The final
macro observation contains the Python Boolean, callback observation, and
concrete cleanup execution. Fast cleanup supplies the observer with the
unpublished state, generic cleanup supplies the published state, and guarded
refinement uses the noninterference theorem before the common
`action_postlude_cleanup_observation_bind_congruence` lemma composes cleanup.
Remaining work is a concrete CPython callback policy when unconditional
deployment is desired and configured root/source-to-Clight adequacy for the
selected function slices.

For `TO_BOOL_INT`, the installer
exact-type branch, runtime
exact-compact guard, and selected
`PyObject_IsTrue -> PyLong_Type.tp_as_number.nb_bool -> long_bool` route are
content-bound to the same opaque `_PyLong_IsZero` leaf called by the fast
uop. Two identical unary Clight wrappers are composed with the extracted
Boolean-result and `1 -> 1` stack postlude. Thus this proof needs neither a
handwritten `_PyLong_IsZero` meaning nor the generic truthiness behavior
outside the guard. The same mode covers `TO_BOOL_NONE`: the runtime singleton
guard and installer select the direct `v == Py_None -> return 0` branch of
`PyObject_IsTrue`, while all other truth branches remain opaque. Identical
constant-false Clight actions compose with the same unary Boolean/`1 -> 1`
postlude, again with an empty helper catalog. It also covers `TO_BOOL_BOOL`.
A name-independent
`GuardedUnaryObservationIR` independently lowers the fast and guard-selected
generic source slices to one of five Boolean term shapes: a constant, an
opaque predicate (possibly negated), an exact-domain Boolean projection, a
nonnegative natural-measure test, or a singleton-versus-measure test.
`TO_BOOL_BOOL`, `TO_BOOL_INT`, `TO_BOOL_LIST`, `TO_BOOL_NONE`, and
`TO_BOOL_STR` all use the same typed IR, CompCert builder, and Rocq relational
schema. `TO_BOOL_ALWAYS_TRUE` is the sixth rule: it reuses the constant term
shape, derives the fast/generic `true` action agreement from source and
Clight, and keeps the independently required type-version stability fact as
an explicit context frontier rather than a helper contract. `LIST` follows
`PyList_GET_SIZE` to the configured `Py_ssize_t`
`ob_size` cell and records the valid-state relation between that cell and a
logical natural number. `STR` content-binds the `_Py_STR(empty)` singleton,
its zero-length static initialization, `PyUnicode_GET_LENGTH` and the
`PyASCIIObject.length` cell, plus the zero-size constructor and zero-length
result-normalizer witnesses. A checked C observer packs the fast singleton
predicate, generic positive-length predicate, and negative-length error bit;
the generated state explicitly restricts valid observations to packed code
`0` or `3`. The whole-runtime representation relation is therefore visible as
a model precondition rather than hidden in a helper contract. The active path
contains no opcode-specific truth builder and consumes no handwritten truth
helper contract. The same grammar and builder kernel-check all six truth
rules in both the pinned CPython 3.16 checkout and the CPython 3.14 checkout,
including 3.14's equivalent `if/else` action spelling. The current
certificates do not yet prove every source-to-postlude normalization adequate
to the complete generated macro C; those residual boundaries are explicit in
`TODO.md`.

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
automatically.  Human review is required only for a primitive outside an
existing verified C/runtime boundary, a new observable effect and Rocq
state/model bridge, or source syntax that the extractor cannot yet lower.  A
new helper whose body belongs to a supported Clight fragment does not need a
handwritten helper-specific contract. For the exact-int slice, the connection
between the specialization guard and selected generic route is generated from
a content-bound receipt over both guard uops, the installer cases, the selector
table, and all eight route spans; no per-instance route premise is accepted.
Formally proving this source-to-route lowering from the complete C dispatch
remains a shared front-end trust boundary. The active, unresolved work is
tracked in [`TODO.md`](TODO.md).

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

For compact integer add/subtract/multiply, no handwritten helper contract or
helper-name-to-operation table is consumed by the CompCert proof path.  The
helper spelling only locates the called C function.  The operation is
independently recovered from the fast C expression and from the exact generic
branch selected by `_PyLong_BothAreCompact`; disagreement fails closed.  The
two source fragments are compiled by `clightgen`, and Rocq proves that their
non-NULL returned C values represent the same mathematical payload. The fast
helper's NULL result is not mislabeled as a Python exception: the source-bound
macro receipt classifies it as a non-raising fallback and the generated Rocq
semantics executes the selected generic branch in that case.

CPython 3.14's `_PyLong_{Add,Subtract,Multiply}` wrappers permit a stronger and
simpler proof.  Under the exact-integer dispatch route, the fast wrapper and
`long_{add,sub,mul}_method` both call the same `long_{add,sub,mul}` C leaf with
the same object pointers.  The leaf remains opaque.  A common Clight theorem
proves equality of the wrapper execution relation—return value, trace, final
temporary environment, final CompCert memory, and statement outcome—without
ever introducing `Z.add`, `Z.sub`, `Z.mul`, or a handwritten `_PyLong_*`
contract.  The generic path outside the specialization guard also remains
opaque and is not inspected.
The shared-leaf path also ignores the extractor's legacy
`helper -> operation` annotation: the annotation may be absent, and the rule
is rebound to the label recovered from installer/generic-path evidence before
EffectIR construction. Its certificate now fixes `Clight.function_entry2` and
the `Clight.globalenv` constructed from the generated wrapper program, and
kernel-checks the fast-wrapper, selected-generic-wrapper, and external shared-
leaf bindings. The generated specialization can no longer substitute a
caller-chosen execution relation or global environment.

Current CPython's retained-stack `BINARY_OP_SUBSCR_DICT` uses the same
principle without assigning any Python meaning to `_PyDict_Subscript`. The
source extractor joins the runtime mapping-slot equality guard, the installed
`PyDict_Type.mp_subscript` slot, and only the guard-reachable
`PyObject_GetItem` mapping branch. It then compiles two wrappers that call the
same opaque binary C leaf with the same operands. Rocq proves equality of the
Clight return, trace, temporary environment, final memory, and outcome, and
composes that result with the byte-exact generated two-pop/one-result
postlude. The `_PyDict_Subscript` body and every generic branch outside the
slot guard are deliberately not parsed into a helper contract. CPython
3.14 still fails closed, but no longer merely because its action consumes the
inputs: that source uses `PyDict_GetItemRef` on the fast path while the
guard-selected generic mapping slot reaches `dict_subscript`. The common
consuming postlude is available, but a source-derived relation between those
distinct C routes (including missing-key/`KeyError` behavior) has not yet been
proved.

Current `BINARY_OP_SUBSCR_LIST_SLICE` is now handled by the same
family-neutral capability, but with a source-present one-wrapper route. The
exact-list and exact-slice guards select only the reachable
`PyObject_GetItem -> PyList_Type.mp_subscript -> list_subscript` branch. Source
evidence for `PySlice_Check`, `_PyIndex_Check`, and `PySlice_Type` proves that
this branch bypasses the index case and reaches `list_slice_subscript`; the
fast `_PyList_SliceSubscript` wrapper reaches that same opaque leaf with the
same operands. CompCert/Rocq proves the two selected C routes observationally
equal and composes the result with the generated retained-input `2 -> 1`
postlude. The leaf body and every generic branch outside the guard remain
opaque, so no handwritten list-slice helper or whole-transition meaning is
consumed.

Current `BINARY_OP_SUBSCR_TUPLE_INT` uses a distinct-body indexed-sequence
capability rather than pretending that the two paths call a common helper.
Its exact-tuple, exact-compact-int, nonnegative-index, and in-bounds guards
select only the generic `PyObject_GetItem -> tuple_subscript ->
_PyNumber_Index -> PyNumber_AsSsize_t -> PyLong_AsSsize_t -> tuple_item ->
Py_NewRef` route. The fast `PyTuple_GET_ITEM`/`PyStackRef_FromPyObjectNew`
body and that selected generic body are independently lowered to the same
indexed tuple cell plus logical new-reference observation. CompCert/Rocq then
composes that relation with the generated success-only retained-input
postlude. Generic branches outside the guard remain opaque, and the proof
uses neither a handwritten tuple helper contract nor a reviewed whole-opcode
transition. This is a source-bound observation projection, not yet an
adequacy theorem for every raw interpreter heap detail.

`BINARY_OP_SUBSCR_LIST_INT` is now selected by that same indexed-sequence
capability from a different source profile, not from an opcode whitelist. Its
exact-list/exact-compact-int guards expose the signed `_PyLong_CompactValue`
index and the Python negative-index adjustment on both paths. The fast
`PyList_GET_ITEM` route and the guard-selected generic `PyObject_GetItem ->
list_subscript -> list_item -> list_get_item_ref` route are independently
normalized to the same list cell plus logical new-reference observation. The
configured CPython build is preprocessed to select and content-bind the live
sequential `list_get_item_ref` provider; a free-threaded atomic/retry provider
or a changed negative-wrap/dataflow shape fails closed. The proof consumes no
handwritten list-index helper or reviewed whole-opcode transition and leaves
generic branches outside the guard opaque.

`BINARY_OP_SUBSCR_USTR_INT` now selects a third indexed-sequence profile. Its
exact-Unicode, exact-compact-int, nonnegative-index, in-bounds, and explicit
ASCII-codepoint guards restrict the generic route to `PyObject_GetItem ->
unicode_subscript -> unicode_getitem -> unicode_char -> get_latin1_char`.
Source evidence binds both Unicode readers, the one/two/four-byte layouts,
`LATIN1 -> _Py_LATIN1_CHR`, the 128-entry ASCII singleton array, and the
borrowed stack-reference construction. The fast `PyUnicode_READ_CHAR` route
and the selected generic `PyUnicode_READ` route are independently normalized
to the same immortal ASCII singleton plus borrow observation and the same
success-only retained-input postlude. No handwritten Unicode-index helper or
reviewed whole-opcode transition is selected, and generic branches outside
the runtime guard remain opaque.

`BINARY_OP_SUBSCR_STR_INT` now selects the same family-neutral capability
through a compact-ASCII reader dialect. Its extracted guards establish the
exact Unicode container, compact-ASCII object invariant, exact compact
nonnegative integer index, bounds, and the one-byte `c < 128` result. The fast
route reads `PyUnicode_1BYTE_DATA(str)[index]`; only the guard-reachable generic
route is followed through `unicode_getitem -> PyUnicode_READ -> unicode_char
-> get_latin1_char`. Source evidence binds `PyUnicode_IS_COMPACT_ASCII`, the
one-byte layout, the generic Unicode reader, the Latin-1 selector, the ASCII
singleton array, and the borrowed stack-reference construction. Both paths
therefore normalize to the same immortal ASCII singleton borrow and the same
success-only retained-input postlude. No helper or reviewed whole-opcode
transition is selected, and all generic behavior outside the guard remains
opaque.

The same family-neutral opaque-binary core now covers current and held-out
CPython 3.14 `CONTAINS_OP_DICT`/`CONTAINS_OP_SET`. The extractor uses the
exact-container guard to select only the reachable `PySequence_Contains` slot
route, follows at most one source-present forwarding wrapper, and proves that
the fast and selected-generic wrappers reach one common leaf with the same
operands. The leaf is source-derived rather than version-named: current dict
routes join at `dict_contains`, 3.14 dict routes join directly at
`PyDict_Contains`, and both set routes join at `_PySet_Contains`. The generated
postlude IR then selects either the retained action plus two cleanup pops or
the 3.14 action-consuming form. For the latter it content-binds that both input
closes and `stack_pointer -= 2` occur before the interpreter error edge. Rocq
normalizes both dialects to canonical Boolean/negative-error/`2 -> 1` stack
observations. The selected leaf body, iterator fallback, and every generic
branch outside the guard remain opaque; no handwritten membership helper or
whole-transition contract is introduced.

One source-shaped store-subscript capability now covers both mutating
specializations. For `STORE_SUBSCR_DICT`, the runtime mapping-slot guard
restricts the generic route to `PyObject_SetItem`, then
`_PyDict_StoreSubscript`, then `PyDict_SetItem`; the non-deletion,
actual-dictionary branch reaches the same opaque `_PyDict_SetItem_Take2` leaf
as the fast action. Source evidence also checks the generic `Py_NewRef`
identity projection and the generated fast/generic `3 -> 0` success/error
stack suffix.

For `STORE_SUBSCR_LIST_INT`, exact-list and compact-integer guards select only
`PyObject_SetItem -> list_ass_subscript -> list_ass_item_lock_held`. The
extractor checks the same signed compact-index conversion, negative-index
length adjustment, bounds condition, object identity, and `ob_item[index]`
cell on both sides. The generated fast target has four deopt edges, all before
the atomic cell store; its success-only steal/close suffix and the generic
success/error close-three suffix are recorded independently. Both profiles
compile to the same canonical selected-cell mutation observation. Thus neither
rule needs a reviewed whole-mutation transition; for LIST this also removes
the former direct-cell-versus-generic-assignment agreement frontier. Generic
behavior outside the guard remains opaque. Reference-count/finalizer behavior
and the excluded runtime profile remain two explicit context frontiers per
rule.

For direct exact-float add/subtract/multiply, the source receipt binds both
`PyFloat_CheckExact` guards, both installer selectors, every selected generic
dispatch/slot/method span, `CONVERT_TO_DOUBLE`, the `PyFloatObject.ob_fval`
layout/read, the C operator in each path, the `PyFloat_FromDouble` ABI/body,
and the fast/generic two-pop postludes. Only the `float_add`, `float_sub`, or
`float_mul` method reachable under the guard is normalized; unrelated generic
cases remain opaque. The generated specialization proof is relation-valued,
observes success or no-pop NULL/error plus stack arity, fixes
`Clight.function_entry2` and the generated global environment, and closes the
same `conditional-dispatch-refinement` schema without a helper contract.

CPython 3.14 instead calls `_PyFloat_FromDouble_ConsumeInputs`, which releases
the exact-float inputs as part of boxing, whereas the selected generic method
boxes before releasing them. The consuming bridge independently extracts the
same two `ob_fval` reads and C operator from both guard-reachable paths and
compiles their payload computations to identical Clight functions. A common
Rocq observation quotient then permits either that payload or `MemoryError`,
fixes the successful `2 -> 1` stack arity, and erases pointer reuse, freelist
state, refcount order, and the transient operand stack after frame unwind. The
receipt content-binds the helper, exact deallocator, specialized close,
freelist, allocator-error, and generic consuming postlude sources, but the
compiled-C adequacy theorem for that full normalization remains open.

What remains shared and reviewed is the observation boundary, not a
helper-specific Python implementation. The generated State no longer accepts
either a caller-chosen representation relation or a manual decoder contract.
Instead, inputs execute a Clight translation of the release one-digit
`_PyLong_CompactValue` core, while returned values are read by a separate
signed-`stwodigits` observer that may inspect a second configured 30-bit digit.
Thus the stronger output observer never replaces source helper code. The
source receipt content-binds both roles, the tag/digit-count layout, the
configured digit type and shift, and the GIL-enabled 64-bit object ABI. Rocq
fixes all three release-decoder instances and the standalone output observer,
proves the observer read-only, and proves that add/subtract/multiply of two
compact payloads fit in two digits. The certificate fixes
`Clight.function_entry2`, constructs each concrete `Clight.globalenv`, and
binds all decoder/observer symbols to their internal Clight functions. The
complete control flow of `medium_from_stwodigits`,
`_PyLong_FromSTwoDigits`, the medium boxer, and the guard-reachable two-digit
large writer/boxer is now normalized into internal C functions and compiled
into the actual fast and generic Clight programs; the certificate proves that
their symbols resolve to those internal definitions. Small-int lookup is also
internal Clight and its table-index return is proved. Tagged `_PyStackRef`
normalization is now discharged once by a source-verified typed quotient:
Rocq retains the concrete CompCert object pointer and the ownership tag
separately, while Python observation erases only that tag. The receipt checks
the configured 64-bit GIL definitions of `Borrow`, `StealMortal`, `Steal`,
`IsNull`, and `AsPyObjectBorrow`. The remaining shared atoms are lower-level
and stateful: freelist pop, allocation, object-header
initialization, two-digit `long_alloc`, and no-memory error installation. The
large-result writer and `_PyLong_FromLarge` control are internal Clight
functions rather than semantic atoms. For the
selected GIL-enabled 64-bit build, the receipt also
binds `PyObject_HEAD` and `struct _object`; kernel theorems check a 16-byte
header, 16-byte `long_value` offset, and 32-byte compact `PyLongObject` in both
generated programs. Eight additional kernel theorems now bind the three external
runtime declarations used by the fast program and the five used by the generic
program to their exact symbols, argument types, return types, and CompCert
external-call signatures in the actual global environments. The fast
helper's opportunistic allocation miss is covered as fallback, and if the
selected generic boxer then returns `NULL + PyErr`, that Python error is
preserved. The generated state contains fast, direct-generic, and
after-fallback-generic Clight execution witnesses. Direct generic shares the
fast initial C memory, while fallback generic starts in the fast execution's
final memory. Common kernel lemmas derive their observations and action
contracts rather than accepting those conclusions as fields. Execution
witnesses are required only under `guard = true`; outside-guard generic states
remain opaque. Each actual C return is bound to its Clight outcome and
projected deterministically to NULL or decoded payload. The fast, medium, and
generic internal boxer contracts are proved from their canonical Clight
bodies. The medium-object
writer is no longer a State premise: generated ABI/layout receipts identify
its fields, and a common Clight theorem proves that its actual tag and digit
stores establish the shared compact-`PyLong` memory representation. Common
kernel lemmas compose that theorem with the Clight-derived small-table provider
and two-digit large writer/boxer through allocation
and control flow; pointer-to-
`uintptr_t` projection is proved directly from Clight cast evaluation. They
then derive function lookup, argument evaluation, the actual
`eval_funcall`, result casts, and destination-temporary updates. No
helper-specific result contract remains in generated State. The small provider
is now an internal Clight function: a kernel theorem proves its normalized
table-index address computation, while the source receipt checks the actual
`get_small_int` body and the complete `-5..1024` initializer. The generated
proof consumes the common tagged-stackref normalization theorem and leaves no
stackref or allocator-coupling premise in `State`. The selected observation
profile treats external allocation failure as CompCert-style resource
nondeterminism while continuing to observe Python values, `MemoryError`, stack
shape, and control flow. A common Rocq lemma proves that every concrete
specialized dispatch result belongs to the value-or-resource-error outcomes
admitted by the guard-selected generic C contract. Thus the production theorem
is resource-abstracted contextual refinement, not equality between two
independently quantified allocator runs. The source receipt automatically
checks that both boxers use the same small-int provider,
`ints` freelist, allocation size, object initialization, and payload writes,
records their distinct NULL/error effects, and content-binds the small/medium
range constants and long-tag construction used by the normalized Clight code.
It also binds `PyObject_Malloc`, `PyMem_SetAllocator`, and
`set_allocator_unlocked`. This matters because `PYMEM_DOMAIN_OBJ` dispatches
through a replaceable mutable callback: a legal callback can return `NULL` on
the fast attempt and a pointer on the retry. Rocq now proves
`compact_transient_allocation_failure_counterexample`, showing that all three
individual value-or-fallback contracts can hold while strict per-run dispatch
equality fails. The report records the resource-abstraction policy that closes
the production proof and separately lists strict three-run equality as an
optional strengthening requiring allocator stability or a CPython C change.
It never invents that stronger allocator theorem.
Common canonical Clight classifier functions fix `-5`, `1025`, the compact
mask/bound, casts, and comparisons; four certificate theorems prove that the
fast and generic classifier ASTs have exactly those shapes. Consequently the
Rocq state cannot supply alternate small/medium predicates.
The evidence report lists the exact remaining atoms instead of treating either
boxer as one opaque helper. Other native helpers
need a handwritten contract only until their C shape and runtime atoms are
covered by a similar source-to-Clight bridge. Stateful
CALL/cache/iterator/control behavior likewise needs reviewed atomic meanings,
an observation model, and Rocq soundness lemmas when it introduces genuinely
new semantics. A new source spelling or composition made only from known
atoms inside an existing capability is assembled automatically; it does not
require a new opcode/family profile.

### CompCert-derived observation contracts

Use a CompCert 3.17/Rocq-compatible switch to derive the default integer
certificates:

```sh
python3 -m tools.cpython_specialize.compcert_bridge_cli \
  --cpython-root /path/to/cpython \
  --output /tmp/cpython-compcert \
  --clightgen /path/to/clightgen \
  --coqc /path/to/coqc
```

The same synthesis is integrated into the ordinary inventory command. For
example, this proves all six arithmetic rules and records their CompCert
contracts as derived evidence rather than reviewed assumptions:

```sh
python3 -m tools.cpython_specialize.templates.cli \
  --cpython-root /path/to/cpython \
  --all-pure-binary \
  --proof-plan-out /tmp/cpython-compcert-plans.json \
  --report-out /tmp/cpython-compcert-report.json \
  --rocq-root "$PWD" \
  --compcert-evidence-out "$PWD/tools/cpython_specialize/compcert/inventory" \
  --compcert-clightgen /path/to/clightgen \
  --compcert-coqc /path/to/coqc \
  --require-compcert-for-supported \
  --require-compcert-for-helper-actions \
  --skip-compact-long-c-verification \
  --preserve-canonical-auxiliaries
```

Use `--all-truthiness` for the five exact-value truth rules and explicit
`--opcode TO_BOOL_ALWAYS_TRUE` or `--opcode BINARY_OP_ADD_UNICODE` for the two
additional supported shapes. Capability selection is driven by extracted
source shape, not an opcode-name builder table. The generated TCB inventory
separates `selected_trusted_contract_count` from
`selected_derived_contract_count`; the latter contains content-bound CompCert
evidence contracts. `--require-compcert-for-supported` makes a supported shape
fail rather than silently fall back to a reviewed action/helper contract.
`--require-compcert-for-helper-actions` is the stronger helper-coverage gate:
every selected RuleIR action with an extracted C helper must receive derived
CompCert evidence, including a newly encountered helper for which no source
capability exists yet. Both requirement flags are recorded in the run
manifest's `command_profile`.

The current strict audit was replayed against CPython 3.14.6+ and 3.16.0a0.
For each revision, all six selected binary rules and all five selected
truthiness rules kernel-check; their combined TCB accounting is eleven derived
contracts and zero reviewed action/helper contracts. This is a statement about
these source-shaped capabilities, not every CALL, iterator, or control-flow
semantic domain.

Current retained-input `COMPARE_OP_INT`, `COMPARE_OP_FLOAT`, and
`COMPARE_OP_STR` are also source-derived at the action boundary. The extractor
content-binds their exact-type guards, the opcode-only installation (which
preserves `oparg`), the selector facts, each fast expression, and only the exact
type's generic branch: compact
`PyLong_Type.tp_richcompare -> long_richcompare -> long_compare` for integers,
the float/float branch of `PyFloat_Type.tp_richcompare -> float_richcompare`,
or `PyUnicode_Type.tp_richcompare -> PyUnicode_RichCompare` for strings. The
numeric routes normalize all six C comparisons. The string route uses the
installer's `Py_EQ`/`Py_NE` invariant and proves that fast and generic paths
apply the same content-bound `unicode_eq` leaf to the same operands before an
optional negation; it does not invent a semantic contract for `memcmp`. Each
pair lowers to one canonical Boolean observation and CompCert/Rocq proves its
result/trace/memory/outcome relation; no helper or whole-uop meaning is
imported. The generic route's
`PyObject_RichCompare` C-stack recursion check is observable, so its success is
retained as one explicit resource precondition per rule rather than erased.
CPython 3.14's consuming comparison dialects are deliberately rejected
until their own source/postlude normalization is proved.

Exact tuple/list unpacking now follows the same guard-selected principle.
One source-shaped capability covers `UNPACK_SEQUENCE_TUPLE`,
`UNPACK_SEQUENCE_LIST`, and `UNPACK_SEQUENCE_TWO_TUPLE`: it derives the
container and arity profile, follows only the exact-type branch reachable in
`_PyEval_UnpackIterableStackRef`, and binds iterator/storage reads, reverse
output order, logical ownership, input close, and the generated tier-1 stack
placement. Fast and selected-generic paths are compiled to an identical
whole-loop observation, while generic behavior outside the guard stays opaque.
Consequently these rules no longer require handwritten tuple/list item or
whole-transition meanings. Allocation failure and the free-threaded list
atomic/retry path remain explicit profile exclusions rather than unproved
behavior hidden behind the CompCert certificate.
The same three-rule audit kernel-checks on held-out CPython 3.14 with three
derived and zero trusted requirements. That source contains two preprocessor
implementations of `_PyStackRef_FromPyObjectSteal`; extraction validates and
content-binds both logical-steal shapes instead of assuming one textual
definition.

The current 3.16 checkout at
`87b120fdb58afd8f7cb79daa87122334e295b70c` was also replayed in
`--all-discovered --require-compcert-for-supported` mode. The extractor found
all 91 specialization members. Seventy-five source-shaped rules produced
CompCert providers and all 75 generated certificates kernel-check; all 110
registered evidence providers pass, and 38 rule plans use only source-derived
contracts. Thirty-seven CompCert-backed plans retain explicit context
frontiers: the earlier six iterator/truth plans, `CALL_LEN`,
`CALL_TYPE_1`, `CALL_BUILTIN_CLASS`, `CALL_ISINSTANCE`, `CALL_LIST_APPEND`,
`CALL_KW_NON_PY`, `CALL_EX_NON_PY_GENERAL`,
`CONTAINS_OP_DICT`, `CONTAINS_OP_SET`, both
`STORE_SUBSCR_{DICT,LIST_INT}` rules, and all three
`COMPARE_OP_{INT,FLOAT,STR}` rules, plus `LOAD_ATTR_INSTANCE_VALUE`,
`LOAD_ATTR_SLOT`, `LOAD_ATTR_WITH_HINT`, and the five
method/nondescriptor cache profiles, `LOAD_ATTR_MODULE`, both
`LOAD_ATTR_CLASS` variants, both
`LOAD_GLOBAL_{MODULE,BUILTIN}` rules, plus `STORE_ATTR_SLOT` and
`STORE_ATTR_INSTANCE_VALUE`, `JUMP_BACKWARD_NO_JIT`, and `RESUME_CHECK`.
Across the complete run,
90 rules match a unique schema and one is an unsupported pattern; 89 top
proofs close, `FOR_ITER_GEN` remains an open obligation, and `SEND_GEN` is not
run. The TCB partition is 246 selected requirements: 120 derived and 126
reviewed, of which 15 are whole-transition meanings and 111 are state
frontiers; no reviewed helper or miscellaneous requirement is selected. This
is not a 75/91 global proof-rate claim: 52 rule plans still consume reviewed
contracts. All four actions for which RuleIR directly
extracts a C helper are in the fully source-derived set, so the current
helper-coverage residue is 0/4. The strict command exits nonzero, as intended,
because `FOR_ITER_GEN` and `SEND_GEN` are rejected rather than weakened: their
specialized `_PUSH_FRAME` decrements `py_recursion_remaining` without the
guard executed by the generic
`DISPATCH_INLINED -> start_frame -> _Py_EnterRecursivePy` route.
The run receipt records `tracked_dirty = true`: this working tree contains the
two independent `CALL_KW_BOUND_METHOD`/`CALL_EX_PY` recursion-guard fixes and
their regenerated/test files. Therefore these counts describe the exact
content-addressed source after-image, not a pristine checkout of that commit.
The authoritative TCB inventory is
`10bfc1b25d63716461c562cec058124fd4703f83ad956816396ceb4c42071402`
and is bound to run
`2f145866ae5ed667dfcc02e53066b80f7ae21823c161188d861e6a1bb1d1bf1a`.
For `STORE_ATTR_SLOT` and `STORE_ATTR_INSTANCE_VALUE`, the new provider
follows only the generic mutation route selected by the installer and runtime
guard. It normalizes the fast and generic member/inline leaves to the same
selected-cell write, the same profile-specific insertion-order event, and the
same `2 -> 0` macro suffix. This replaces two reviewed whole-transition
meanings while retaining three explicit frontiers per rule for
descriptor/version routing, cache-to-cell layout and event adequacy, and
refcount/free-threading behavior. `STORE_ATTR_WITH_HINT` deliberately remains
reviewed: its fast path emits the dictionary `MODIFIED` notification
unconditionally, whereas generic `insertdict` emits it only when
`old_value != value`. Since that event is observable in the current model,
equating those paths would be false rather than merely unproved.
For `LOAD_GLOBAL_MODULE` and `LOAD_GLOBAL_BUILTIN`, the source-shaped provider
follows only the route selected by the extracted guard through `_LOAD_GLOBAL`,
`_PyEval_LoadGlobalStackRef`, and `_PyDict_LoadGlobalStackRef`. It normalizes
the selected dictionary cell, logical new reference, success result, and
conditional-NULL macro suffix. Generic behavior outside that guard remains
opaque. This removes both reviewed whole-transition meanings and the former
generic-lookup frontier; two explicit context frontiers per rule remain for
watched keys-version invalidation and cached name/index provenance. The
generated generic transition is independent of the fast transition rather
than being defined by calling it.
`LOAD_ATTR_MODULE` now reuses the same source-shaped LOAD_ATTR capability as
the other selected-cell profiles. It follows only
`_LOAD_ATTR -> _PyObject_GetAttrStackRef -> _Py_module_getattro_impl ->
_PyObject_GenericGetAttrWithDict` under the installer/runtime guard and
normalizes the selected `PyDict_GetItemRef` result, new-reference event, owner
cleanup, and conditional-NULL stack suffix. Its reviewed whole transition is
replaced by CompCert evidence; one context frontier remains for module
`getattro`/dictionary keys-version/index invalidation. This extension adds no
opcode whitelist or new proof schema.
`LOAD_ATTR_CLASS` and `LOAD_ATTR_CLASS_WITH_METACLASS_CHECK` now use that same
source-shaped LOAD_ATTR capability. The selected generic slice follows only
`_LOAD_ATTR -> _PyObject_GetAttrStackRef -> _Py_type_getattro_stackref`, and
content-binds the class-dictionary
`_PyType_LookupStackRefAndVersion(type, name, &attribute_ref.ref)` call rather
than the earlier metaclass lookup. The installed action is `_LOAD_ATTR_CLASS`
whether it is the direct uop or a member of the metaclass-check macro.
CompCert derives the cached descriptor/new-reference result, owner close, and
conditional-NULL stack suffix, replacing both reviewed whole transitions.
Three frontiers per rule remain explicit: metaclass descriptor classification
and recursive version invalidation, class descriptor classification and
recursive version invalidation, and borrowed class-descriptor lifetime under
MRO invalidation. Generic class-lookup branches outside the guard remain
opaque.
`JUMP_BACKWARD_NO_JIT` now follows the same selected-route discipline. The
control-flow construction evidence identifies the tier-1 periodic-check then
backward-target path, and the generic extractor follows only the installer-
selected non-JIT redispatch route. Independent fast and generic C bodies expose
the periodic exception event or `current_offset - oparg` target, and CompCert
proves equality of their trace, temporary environment, memory, and control
outcome. This replaces `trusted:macro:JUMP_BACKWARD_NO_JIT`; the verifier/
decoder fact `oparg <= current instruction offset` remains one explicit context
frontier. JIT behavior stays outside this capability rather than being erased.
`RESUME_CHECK` now uses the same source-shaped control-transfer capability.
The extractor binds the untraced tier-1 installer branch and all three runtime
deopt guards, then follows only the guard-selected RESUME maintenance route.
Independent fast and generic Clight functions expose the zero-stack,
observationally silent continuation; CompCert proves equality of trace,
temporaries, memory, and outcome and replaces `trusted:uop:_RESUME_CHECK`.
Two raw-source-to-quotient adequacy facts remain explicit context frontiers:
matching eval-breaker/instrumentation/TLBC checks must make omitted generic
maintenance silent, and the Emscripten clock/free-threaded bytecode effects
are represented only by their extracted guards. `RESUME_CHECK_JIT` remains
outside this tier-1 capability.
For both rejected rules, the same counter/frame dataflow repair now synthesizes
an immutable `bytecodes.c` after-image and threads it through extraction,
installation/construction evidence, the guard-selected generic slice,
CompCert, and the final Rocq theorem. Both repaired after-images kernel-check
without a helper or whole-macro contract; the as-audited source remains
correctly rejected. `FOR_ITER_GEN` retains one producer/type-slot invariant,
while `SEND_GEN` retains its independent marker-protocol and type-slot
invariants. For `SEND_GEN`, both sides of the retained relation are typed
EffectIR receipts. The fast receipt selects its observable frame effects,
while the generic receipt selects only the guard-true generator branch
(`Python/bytecodes.c:1672-1689` in this checkout). Later virtual and iterator
branches are not part of that receipt. The final JSON records a recomputable
content root and per-effect source binding for each side. The production
repair API also requests only `SEND_GEN` construction, so an unsupported
helper in a later generic SEND branch cannot block this selected proof.
This selection is now the common SourceEffectIR
`GuardSelectedBranchQuery`/`GuardSelectedBranchSlice` operation: direction,
required/forbidden semantic capabilities, prefix policy, def-use closure,
exact source spans, and selected call edges are computed without an opcode or
helper-name matcher. SEND uses its contiguous macro-prefix policy; Python-frame
CALL uses the pre-branch condition-evaluation policy below.

Python-frame `CALL` now has guard-selected CompCert
certificates for both its function-version cache lifecycle and the current
direct/bound-method exact-arity frame transitions. Its generic source receipt stops at the true
frame-dispatch branch, so an unknown or changed vectorcall fallback outside
that guard does not enter the proof. For `CALL_PY_EXACT_ARGS`, source analysis
follows the installer parameter classifier, exact-arity/stack/recursion
guards, unchecked and checked frame providers, positional-local
initialization, common frame initialization, inline dispatch, and recursion
entry. It normalizes only the observable callable/arguments, stack
consumption, frame linkage, return offset, recursion, exception/outcome,
trace, temporaries, and memory into two distinct Clight functions. The
generated Rocq theorem consumes the cache and frame certificates with zero
reviewed frame/helper contract; changing `localsplus[j] = args[j]` fails
closed. `CALL_BOUND_METHOD_EXACT_ARGS` additionally content-binds the
specialized and generic `PyMethod_Type` expansions and proves that both select
the same `im_func` callable and `im_self` receiver; changing the generic
`im_func` read to `im_self` fails closed. General-arity direct and bound calls
now use a separate source-derived certificate: extraction proves that the fast
path and the selected `_DO_CALL` branch invoke the same
`_PyEvalFramePushAndInit` provider with the same normalized callable, optional
receiver and argument array. The provider remains opaque, so its allocation,
argument/default binding and Python-exception behavior are preserved through
the complete Clight trace, temporary environment, final memory and outcome
rather than restated as a handwritten helper contract. Both current explicit
macro inputs and CPython 3.14's implicit generated-stack boundary kernel-check
for direct and bound exact/general routes. Mutating only one provider argument
fails closed. The generated `State` no longer accepts an
`installed_cache_history` proposition or an independent frame-execution
memory. Instead it contains a typed source-reachable cache value with the
actual CompCert memory, object blocks, offsets, range facts, and four checked
`Mem.load` facts. Shared `exec_stmt` theorems prove that the source-derived
installer and clear-before-mutation Clight bodies construct the installed and
invalidated states, respectively; another theorem identifies the logical
version guard exactly with equality of the concrete heap version loads. Frame
execution starts from that same memory. A stronger adequacy theorem from every
relevant raw CPython struct-heap execution to this generated C quotient remains
future work. The
relation-valued Clight result is kernel-checked pointwise as
`forall observation, <->` and is now lifted to CRIS without predicate
extensionality. The generated rule-local interface exports a membership query
over `State * CObservation`; it terminates exactly when the queried
observation belongs to the corresponding execution relation. The pointwise
Clight theorem therefore proves the query simulation directly, and
`main_adequacy` closes `relation_rule_local_ctx_refines :
Specialized.t ⊑ Generic.t`.
Non-Python `CALL` evidence applies the complementary residualization. It
now uses the common SourceEffectIR terminal-complement policy: it locates the
same terminal Python-frame branch, records its condition as a false path
predicate, and binds only the common prefix plus the following vectorcall
path. The generic instruction join key is `CALL`, so the source-present
`opcode == INSTRUMENTED_CALL` selector is automatically recorded as false:
CPython
3.14's explicit monitoring body is excluded, while newer sources retain the
same selector at the consuming-helper call site. Both predicates and the
exact discontiguous source spans participate in the semantic and
interprocedural evidence hashes. The construction path no longer creates a
whole-`_DO_CALL` fallback binding or performs an instrumentation-name
substring search.
For current `CALL_NON_PY_GENERAL`, this selected slice now continues through
CompCert instead of stopping at reviewed vectorcall and periodic contracts.
The fast helper is `_Py_VectorCall_StackRefSteal`; generic `CALL` uses
`_Py_VectorCallInstrumentation_StackRefSteal` with the content-bound
`opcode == INSTRUMENTED_CALL` selector false. The extractor removes exactly
that false instrumentation block and requires the remaining normalized C body
to be byte-for-byte identical to the direct helper after comment/whitespace
erasure. A generated Clight program retains the optional-self argument shift,
the common opaque vectorcall core, result/exception observation, and the
shared `_CHECK_PERIODIC_AT_END` suffix. Its generic body keeps every unselected
route behind an explicit constant-false branch. Rocq proves equality of trace,
temporary environment, final memory (including result/error fields), and
statement outcome, and the top conditional-dispatch theorem consumes that
relation directly. The previous fast-uop plus two hybrid requirements collapse
to one CompCert-derived contract and zero human helper contracts. The older
consuming-stackref source dialect remains a separate extension target.
`CALL_BUILTIN_CLASS` now uses the same selected-route discipline without
pretending that its direct helper and generic helper have identical source
bodies. The fast slice follows `_Py_CallBuiltinClass_StackRef` to the type
object's `tp_vectorcall` field. Under the extracted class/vectorcall guards,
the generic slice records the Python-frame and instrumented-call selectors as
false, then follows only `PyObject_Vectorcall`,
`_PyObject_VectorcallTstate`, and `_PyVectorcall_FunctionInline` to the same
selected callback payload. `PyType_Type.tp_vectorcall_offset` is
content-bound as the layout witness; the unrelated Python-frame body is not in
the receipt and may change without invalidating this proof. CompCert checks
the optional-self shift, result/error state, common periodic suffix, trace,
temporaries, final memory, and statement outcome. The former reviewed
direct-helper/generic-vectorcall whole agreement is replaced by evidence
`94ecd598f09e6dd95fca35eaebb053744a2c90027a4f4787f3f71965e31bbb48`.
The type-slot-to-callback adequacy/result-coherence condition and runtime
details outside the current quiescent sequential profile remain two explicit
frontiers; the callback's Python denotation is neither invented nor needed.
`CALL_ISINSTANCE` now follows the same guard-selected discipline through a
longer generic route. The fast slice calls `PyObject_IsInstance` directly and
projects its negative/false/true outcomes to error/`False`/`True`. Under the
null-marker, cached-callable-identity, exact-two-argument, non-Python-frame,
and non-instrumented guards, the generic slice follows only
`PyObject_Vectorcall -> _PyObject_VectorcallTstate ->`
`_PyVectorcall_FunctionInline -> cfunction_vectorcall_FASTCALL ->`
`builtin_isinstance -> builtin_isinstance_impl`. Source extraction proves
that this wrapper calls the same `PyObject_IsInstance` leaf and applies the
same Boolean-singleton projection. Other generic `CALL` branches remain
opaque. CompCert checks result/error, trace, temporaries, final memory, and
statement outcome; evidence
`f1e36d1e8dda9a8e7ca592f3983abb5d2ca0b340c3a8ba1a11619c85633c19f1`
therefore replaces the former reviewed whole-transition contract without
assigning a handwritten Python meaning to `PyObject_IsInstance`. Three
context frontiers remain explicit: generic C-stack entry succeeds, there is
no pending periodic exception at this asymmetric suffix, and refcounting,
allocation failure, free-threaded contention, tracing, and signals stay
outside the current quiescent profile.
`CALL_LIST_APPEND` now uses the same guard-selected construction without
equating all of raw CPython memory. The cached-descriptor, non-null receiver,
exact-list, and successful-lock guards select only the generic
`PyObject_Vectorcall -> method_vectorcall_O -> list_append ->`
`list_append_impl` route. The generic wrapper and fast action independently
reach `_PyList_AppendTakeRef` with the same list and argument; source evidence
also binds its inline size/item update, resize fallback, error result, and the
common `None` projection. CompCert then proves equal result/error, trace,
temporaries, statement outcome, and projected list-heap memory. Evidence
`024eb83f720dace535e60368d129c1cbe53633d1f89bcdd8f4272a15be5a34fb`
replaces both `trusted:uop:_CALL_LIST_APPEND` and the separate reviewed
heap/exception agreement. Generic C-stack success, periodic quiescence, and
the broader refcount/allocation/free-threaded/tracing/signal profile remain
three explicit frontiers. Mutation tests reject changes to either the shared
leaf call or its heap-update shape, while changes confined to the
guard-unreachable Python-frame body do not invalidate the proof.
`CALL_KW_NON_PY` is now treated as another guard-selected relation rather than
as a trusted whole call. The extracted non-Python-call guards residualize the
method-expansion selector, the Python-frame inline selector, and the
instrumented-call selector to their false arms. Only the resulting generic
keyword-vectorcall tail and its two concrete helpers are source-bound; the
unreachable frame body is outside the dependency receipt. After erasing that
proved-false instrumentation branch, fast and generic execute the same
`_Py_VectorCall_StackRefSteal` body with the same shifted argument vector,
positional count, and `kwnames`. CompCert proves equality of result, exception,
trace, projected memory, temporaries, and statement outcome. Evidence
`880708d9bfeb8dec816d6c5fdc5cd2338be24df519a61f752abb0bddd189c134`
replaces the reviewed whole transition and the former instrumentation
agreement frontier. Exact verifier-supplied `kwnames` and the wider
refcount/allocation/free-threaded/tracing/JIT/signal/C-stack profile remain two
explicit frontiers. A selected-tail mutation fails closed, while a mutation in
the guard-unreachable `_PyEvalFramePushAndInit` body leaves the receipt valid.
`CALL_EX_NON_PY_GENERAL` now uses the same guard-directed principle for
`CALL_FUNCTION_EX`. `_CHECK_IS_NOT_PY_CALLABLE_EX` makes the default
Python-function inline arm unreachable, and the ordinary opcode makes the
instrumentation arm unreachable. The source receipt therefore binds the
shared `_MAKE_CALLARGS_A_TUPLE`, only the second (non-instrumented,
non-inline) `PyObject_Call` tail of `_DO_CALL_FUNCTION_EX`, common stack-ref
cleanup, and the common periodic suffix; neither unreachable body is assigned
a semantic contract. CompCert evidence
`3e460376c447bea48a7ecaaaf81b575927232c412bff75bb09f0f09dfd3ca871`
replaces the reviewed whole macro plus the tuple-sequence and generic-call
agreement frontiers. The bytecode-verifier premise that the reserved slot is
NULL and kwargs is NULL or an exact dict remains one explicit context
frontier. Mutating the selected `PyObject_Call` fails closed, while mutations
inside either unreachable generic arm leave the receipt valid.
Exact-C-function native-call specialization, including `CALL_BUILTIN_FAST`,
`CALL_BUILTIN_FAST_WITH_KEYWORDS`, and `CALL_BUILTIN_O`, uses a narrower
source-derived certificate. The
extractor follows only the generic route selected by the exact-C-function
guard: the Python-frame and instrumented-call branches are recorded as false
path predicates, so their bodies are excluded. It then follows reviewed local
call edges to the type-vectorcall selector, resolves the constructor arm
selected by the extracted calling-convention flags, and obtains the same native
entry point, `self`, argument vector, positional arity, and keyword-name
payload as the fast action. A generated Clight quotient and Rocq certificate
prove equality of that opaque native payload without assigning a Python
meaning to the extension function. A separate certificate verifies that the
specialized macro and selected generic `CALL` macro end in the same periodic
uop and proves equal return/error code, trace, temporaries, final memory, and
statement outcome. This works for current
`_CHECK_PERIODIC_AT_END` and 3.14's Emscripten/QSBR/atomic-eval-breaker guarded
`_CHECK_PERIODIC` without an opcode/uop dispatch table. The generated generic
definition remains generic vectorcall—never the fast result under the
guard—and the rule-local CRIS theorem reaches the periodic certificate through
its true dispatch branch. The former single reviewed
"direct-helper-versus-vectorcall" contract is gone. The extractor now follows
the recursion-entry, recursion-restore, and result-validation providers too,
giving eleven content-bound source slices. It normalizes their C expressions
to two typed theorem-domain conditions: recursion entry succeeds while the
source-selected restore contributes no observable effect, and the native
result satisfies CPython's result/error coherence condition. These are
source-derived preconditions, not handwritten helper
meanings and not claims that the runtime type/flags guard implies them. A
closed Rocq counterexample shows why the recursion condition is necessary when
generic recursion entry would fail. The payload certificate also compiles two
typed residual observers, for recursion/restore and native-result/error
coherence, and proves their fast/selected-generic Clight executions equal on
this admissible domain. Thus the conditions themselves remain explicit—the
runtime guard does not prove them—but the observation quotient used once they
hold is kernel-checked rather than supplied as a handwritten contract. With
CompCert evidence enabled, all five exact-C-function CALL proof requirements
are classified as source-derived (five derived, zero selected trusted
contracts) while the theorem remains explicitly conditional on these two
observable conditions.

The fixed-purpose `CALL_LEN` route applies the same guard-selected principle
without treating `len` or its C helpers as primitive Python semantics. Source
extraction follows `callable_cache.len` through the builtin method table,
module initialization, and the cache write to `builtin_len`; it checks that
the specialized `PyObject_Length` wrapper directly aliases `PyObject_Size`.
The fast action and the selected generic provider must both test the same
negative length and feed that exact value to the same `PyLong_FromSsize_t`
boxer with the corresponding NULL exit. The generated C slice invokes opaque
length and boxing externals independently on the two sides, and CompCert/Rocq
proves equality only of their argument, result/error, trace, and memory
observations. The generic Rocq definition therefore remains independently
modeled rather than being defined as the fast action when the guard holds.
The generated fast-stage theorem returns a
`FixedLenSourceCheckedRefinement`: the exact Clight call agreement, the exact
residual agreement, and the Outcome refinement are fields of one proof
object. The public refinement is projected from that object, so the two
CompCert receipts cannot disappear as unused premises.
This removes `trusted:uop:_CALL_LEN`; callable-cache provider adequacy in a raw
CPython heap and generic periodic quiescence remain two named context
frontiers. The current source and a held-out CPython 3.14 consuming-stackref
form have the same semantic IR, distinct content bindings, and both
kernel-check through the final specialization theorem.

The exact builtin one-argument routes now use the same construction without
assigning a Python denotation to `Py_TYPE`, `PyObject_Str`, or
`PySequence_Tuple`. The extractor joins the immutable exact-type installer
branch and callable/null guards to the selected type object's `tp_vectorcall`
initializer, then follows only that guard-reachable provider. `CALL_TYPE_1`
is a direct argument-zero projection, `CALL_STR_1` is a direct opaque unary
provider, and `CALL_TUPLE_1` reaches the opaque provider through the exact
type constructor. CompCert sees two independent C functions that call the
same opaque observation on argument zero, plus the source-normalized
result/error residual; the generic Rocq transition remains independently
modeled. `OneArgSourceCheckedRefinement` likewise retains the exact Clight
action relation, the exact residual relation, and the parametric Outcome
refinement in one kernel object; `extracted_refinement` is obtained only by
destructing it. STR and TUPLE therefore use three source-derived requirements
and no reviewed contract. TYPE uses the same three receipts but retains
generic-only periodic quiescence as one explicit context frontier. Current
CPython and the held-out 3.14 consuming form have identical name-erased
semantic hashes, distinct source-binding hashes, and all six final theorems
kernel-check. An interactive Coqtail replay reaches EOF with no open, shelved,
or given-up goals. `Print Assumptions` exposes the expected CompCert execution
semantics but no handwritten one-argument helper/runtime axiom, confirming
that the receipts remain on the top theorem's dependency path.

This dependency condition is now enforced uniformly for every supported
CompCert capability, not only by the two CALL-specific records. Before the
final `coqc` invocation, the receipt validator starts at
`extracted_dispatch_matches_generic` (or the conditional-refinement theorem),
follows local Rocq theorem/definition references, and requires a path to each
capability-selected `(Clight certificate module, semantic theorem)` terminal.
The policy is keyed by source-shape capability rather than opcode name:
iterator and non-Python CALL use their projection theorem, frame CALL also
requires reachable cache lifecycle/heap receipts, payload CALL requires
native, residual, and periodic relations, and unary cleanup adds its selected
cleanup relation only when that effect exists. Unknown capabilities, missing
imports, local shadowing, and receipts that occur only in comments or strings
fail closed. A successful kernel build writes
`CompCertReceiptDependency.json`, content-binding the exact declaration path,
top source, and top `.vo`. The current 75 CompCert-backed rules all pass this
audit; a certificate `.vo` merely placed beside an independent top theorem no
longer qualifies as a successful provider.

`CALL_BUILTIN_O` also checks that this semantic construction survives a source
layout change. In CPython 3.14.6 its guard is embedded at the start of the
action uop (`inline-action-prefix`); in the audited 3.16 source the callable
and recursion guards are separate macro members
(`separate-prefix-members`). The lowerer canonicalizes either layout only
after source ordering proves the protocol
`guard-evaluation-prefix-before-native-action`. The two runs consequently have
different source-witness hashes but the same MacroEffectIR semantic hash
`7beda75681d710d9033016e9371e85bb354292d6553903fc12cda5dfe6ac31ee`.
Both strict per-rule runs select `call.exact-cfunction-fastcall.v1`, derive all
five requirements, and kernel-check the final Rocq theorem with zero reviewed
contracts. This does not translate all of generic `CALL`: only the
guard-selected vectorcall route and its observable residual conditions enter
the CompCert quotient; all unselected generic branches remain opaque.

The four exact method-descriptor variants now use the same selected-route
principle without pretending that a method descriptor is an exact C
function. Source extraction follows `specialize_method_descriptor`, the
selected flags arm, exact descriptor/receiver types, receiver shift, native
entry projection, recursion/result validation, and the common periodic
suffix. CompCert then proves six requirements: native payload, periodic
effect, the assembled fast transition, descriptor validation, recursion, and
result/error coherence. All four current routes and a held-out CPython 3.14
consuming-stack route kernel-check with `helper_contracts=()` and zero selected
reviewed contracts. Exact-C-function and exact-method-descriptor receipts use
distinct capability-scoped contract IDs, so their different validation
domains cannot be accidentally aliased. As above, only the generic route
reachable under the extracted guard is translated; unrelated `CALL` branches
remain outside the proof slice.

`GET_ITER_SELF` and
`GET_ITER_VIRTUAL` have additional selected-route CompCert certificates.
SELF still has an independent type-slot stability frontier; VIRTUAL's runtime
guard rechecks the positive virtual slot and therefore needs no reviewed
contract for branch selection. Neither iterator result is counted in the
binary/truth audit above.

For SELF, the prover also synthesizes the exact missing runtime check as an
in-memory C repair:

```c
EXIT_IF(tp->_tp_iteritem != NULL);
EXIT_IF(tp->tp_iter != PyObject_SelfIter);
```

The insertion point is derived from the existing anchor guard and parsed uop,
not an opcode-to-patch table. The tool re-extracts the patched RuleIR, requires
all noninserted rule components to remain byte/content equivalent, validates
the new successful-path meaning (`_tp_iteritem == NULL`) through a common
typed condition catalog, and rebuilds the selected generic Clight receipt.
That repaired route kernel-checks with a zero semantic frontier and zero human
semantic contracts. This is a certified patch candidate: the configured live
CPython checkout is left untouched and therefore still reports SELF's original
one-item installed/current slot frontier.

The same selected-route capability now handles `FOR_ITER_LIST` and
`FOR_ITER_TUPLE`. For LIST, the source has two `list_get_item_ref` definitions
under mutually exclusive `Py_GIL_DISABLED` arms. The prover runs the host
preprocessor selected by `clightgen` with the configured CPython flags, binds
the live body back to one raw source span through its line markers, and accepts
the current sequential bounds/read/new-reference shape. The Makefile flags,
whole source unit, preprocessed translation, preprocessor executable, and
selected provider body are content-bound. The free-threaded atomic/retry shape
fails closed because it needs a different observation model.

For TUPLE, the prover reads the
exact type object from the extracted runtime guard, locates that type's C
initializer, follows the `_tp_iteritem` field to its concrete provider, and
validates the provider's length check, item read, reference-count transition,
and index update. The fast direct tuple path and the guard-selected generic
slot path are lowered to distinct Clight bodies over the observable yielded or
exhausted result, next index/item, bytecode control delta, error bit, trace, and
memory. The reference-count operation remains an opaque external transition
called identically on both sides, so no denotation for it is assumed. This
replaces both `trusted:macro:FOR_ITER_TUPLE` and the handwritten direct-step
agreement; the producer/type-slot protocol frontier remains explicit.

For configured GIL LIST, the analogous proof replaces
`trusted:macro:FOR_ITER_LIST` and the handwritten list direct-step agreement;
the same producer/type-slot frontier remains. Raw free-threaded-only guards
remain in RuleIR provenance, while the configured preprocessing receipt proves
that their source arm is inactive in this proof profile.

`FOR_ITER_RANGE` now follows the exact-type guard through the selected
`PyTypeObject` initializer's commented `tp_iternext` slot to its concrete
provider; neither the opcode name nor `rangeiter_next` is a selection key. The
configured GIL body must expose the same `start`, `step`, and `len` update and
the same `PyLong_FromLong(value)` call as the specialized macro. A second
content-bound source receipt follows every boxing NULL arm through
`PyErr_NoMemory`, the last-resort MemoryError path,
`_PyErr_SetRaisedException`, and `_PyErr_Occurred`. The normalized fast and
selected-generic Clight bodies therefore compare yielded value, updated range
state, exhaustion/error, bytecode control, trace, and memory without assigning
any mathematical denotation to the boxed integer. This removes both the
handwritten range-step agreement and the former “allocation succeeds”
assumption; only the producer/type-slot stability frontier remains. The
free-threaded unique-reference route is still outside the sequential profile.

`FOR_ITER_VIRTUAL` uses the same typed selected-route capability without a
tuple-specific proof branch. The extracted non-NULL marker guard selects the
tagged-index generic route; the fast uop and selected generic branch both call
the current `_tp_iteritem` slot. The slot transition is kept opaque, while
CompCert proves equality of the call trace, final memory, yielded/exhausted/
error outcome, next item/index, and bytecode-control delta. This removes
`trusted:uop:_FOR_ITER_VIRTUAL`; one producer/type-slot stability frontier
remains because the runtime macro does not recheck the installed slot.

The CompCert kernel audit is explicit about its own boundary. In addition to
standard classical/extensionality axioms, `Print Assumptions` for the common
selected-branch theorem reports CompCert's `external_functions_sem` and
`inline_assembly_sem` parameters. They are the CompCert model's external-call
and inline-assembly semantics, not Python helper contracts, and are retained
in the TCB inventory rather than being reported as automatically proved C
behavior.

Pass, for example, `--rule BINARY_OP_ADD_FLOAT` to build either a CPython 3.16
direct exact-float certificate or, when the extracted action calls
`_PyFloat_FromDouble_ConsumeInputs`, the CPython 3.14 consuming certificate.
Pass `--rule BINARY_OP_ADD_UNICODE` to build the exact-string identical-action
certificate without a Unicode helper contract. Source shape selects either
the 3.14 consuming postlude or the 3.16 retained-input postlude. The evidence
receipt additionally binds the corresponding generated Tier-1 fast/generic
targets and error labels; changing the generated result slot, stack delta,
cleanup placement, or error transfer fails closed.
Pass `--rule BINARY_OP_INPLACE_ADD_UNICODE` to build the post-`STORE_FAST`
observation quotient. The receipt binds both helper bodies and selected
resize/copy support, the exact-string and local-alias guards, the installer
selector cases, only the guard-reachable generic route, and the three executed
generated targets. Its generated C functions are intentionally different:
only the fast function retains the append strategy branch. The helper-specific
overflow and result-length expressions are extracted separately, then each is
checked against a third canonical Clight observation; Python does not assert
their arithmetic equality. The command kernel-compiles the generated top theorem in
the same isolated Rocq switch as its CompCert certificate and reports the
resulting `.vo` and assumption ledger.
Pass `--rule TO_BOOL_INT` to build the exact-integer truthiness certificate
without a `_PyLong_IsZero` helper contract.
Pass `--rule TO_BOOL_NONE` to build the guard-selected singleton-false
certificate without parsing unrelated truthiness branches.
Pass `--rule TO_BOOL_BOOL` to derive the exact-bool identity/projection
certificate from the same guarded-unary observation grammar.
Pass `--rule TO_BOOL_LIST` to derive the nonnegative-size observation from
the configured list `ob_size` reader, or `--rule TO_BOOL_STR` to derive the
packed singleton/length observation and its content-bound representation
profile. Neither path consumes a handwritten helper contract.
Pass `--rule TO_BOOL_ALWAYS_TRUE` to derive the constant-true fast/selected-
generic action agreement from the full macro and selected `return 1` branch.
That certificate has no helper contract; it reports the type-version
stability condition separately as a stateful context frontier.
Pass `--opcode GET_ITER_SELF` or `--opcode GET_ITER_VIRTUAL` on a CPython
revision that contains those specializations (the audited current 3.16 tree)
to derive the stateful iterator certificates. For SELF the extractor joins
the installer's ordered `_tp_iteritem == NULL` then
`tp_iter == PyObject_SelfIter` facts, the runtime self guard, and only the
matching early return of `_PyEval_GetIter`; for VIRTUAL it selects the first
`_tp_iteritem != NULL` branch. The visible result is the unchanged iterable,
NULL or tagged-zero marker kind, and no-error observation. Each generated
generic Clight body deliberately retains its unselected iterator routes behind
constant branch projections, so its AST differs from the fast body. Rocq
proves the branch projection and the top-level conditional-dispatch theorem
consumes that CompCert execution relation directly; it uses neither the legacy
handwritten `source_generic_branch_order_sound` lemma nor either trusted macro
contract. SELF separately reports the installed/current type-slot
correspondence that its runtime guard does not recheck. VIRTUAL has no such
reviewed frontier: `_GUARD_ITER_VIRTUAL` directly establishes the first
generic branch's positive `_tp_iteritem` test.
For each rule the command emits content-addressed C slices, generated Clight
ASTs, a kernel-checked observation certificate, and the CRIS instance produced
with `helper_contracts=()`. The source shape chooses a typed proof mode:
compact decode/operate/box agreement, exact-int same-opaque-leaf execution
agreement, direct exact-float identical-Clight-action agreement, or consuming
exact-float payload agreement under the resource observation quotient, plus
exact-unicode identical-action agreement, or the shared guarded-unary truth
agreement used by bool, int, list, `None`, string, and the validated
always-true route.
Only the generic path reachable under the extracted guard is embedded; the
remaining generic behavior stays opaque. For exact-int arithmetic wrappers,
the receipt additionally binds the two runtime guards, both normal/in-place
installer selectors, their `_PyEval_BinaryOps` providers, and every selected
number-slot route span. The generated Rocq model uses that slice only when the
guard is true and leaves only outside-guard generic behavior opaque. Both
common proof modules can be checked independently with:

```sh
make compcert-binary-observations \
  COMPCERT_COQC=/path/to/compatible/coqc
```

This is not yet a compiled-C proof of the entire bytecode macro. For compact
integer rules, the generated relational model consumes the checked fast and
generic Clight descriptors directly; it does not import `BinaryOpAddInt.v`,
`PureBinaryTemplate.v`, a `Z.add`/`Z.sub`/`Z.mul` helper denotation, or the
legacy handwritten compact helper contract. It observes a fast result as
either a represented value or a non-raising fallback. The generated State can
choose neither CompCert's function-entry relation nor a global environment;
both come from the checked Clight programs. The fallback is composed
with the guard-selected generic path before comparison. Generic behavior
outside the guard remains opaque. For compact integer paths, the primitive
receipt itself covers only the `_PyLong_BothAreCompact` true block; edits to
the unreachable false branch do not invalidate it. The generated State no
longer accepts a `boxing_runtime_coupling`, action-contract, or per-run
model-binding field.
Instead it accepts the three concrete Clight executions, binds their actual
return values to the corresponding Clight outcomes, and computes each
represented-value-or-NULL observation. The canonical Clight boxer proofs
derive both internal result contracts from the Clight-proved small-table provider,
the automatically proved medium and large writers, the internal large boxer,
and the kernel-proved pointer projection; common lifting theorems carry them
through the real call expression
to the action contracts and final dispatch relation. None of these premises is
a helper-specific arithmetic contract. The decoder is linked to each helper
call's concrete Clight program. The common
`compact_binary_resource_abstracted_dispatch_contract` theorem removes the
former three-return coupling premise under the declared external-resource
nondeterminism policy. Strict callback-state equality remains a separately
reported strengthening. Tagged `_PyStackRef` is normalized by the common
source-verified typed quotient. The large-result tag/digit meaning and boxer
control are obtained from Clight and are not human-provided contracts.

The exact-int bridge closes the action-level fast/generic relation and the
generated Rocq proof now composes that relation with a concrete common
postlude. Its only observations are `ExactIntBinarySuccess(result)` and
`ExactIntBinaryNullError`; kernel-checked lemmas fix their stack shapes to
two consumed inputs and respectively one or zero normal outputs. This preserves
result/null-error control and stack shape while abstracting from
allocator-private addresses, specialization counters, and refcount-update
order. The extractor accepts
the two revision-specific source realizations only when their complete
token-normalized bodies, exact-type guards, and canonical `2 -> 1`
`MacroEffectIR` normalize to the same postlude profile; the generated State no
longer contains either an arbitrary postlude relation or a caller-supplied
fast/generic postlude-agreement field.
For the consuming exact-float mode, the report records
`python-float-value-or-memory-error-with-unwound-error-stack.v1` and rejects
any generated proof that weakens its postlude marker. Proving the adequacy of
these postludes and the consuming helper/cleanup quotient from complete
generated C is tracked in `TODO.md`. All four binary modes and the common
guarded-unary truth mode now have typed, content-bound receipts for the
generated `TARGET` suffix. Guarded-unary cleanup is additionally present in
the compiled Clight observation through a source-derived shared cleanup
event. Generated result placement is likewise present as a common stack-commit
event, backed by a companion distinct fast/generic C slice and a kernel proof
that preserve/overwrite/conditional-overwrite/pop-push return the same
observed object pointer and restore the stack pointer. The
generic error edge is classified as unreachable on the selected truth route
rather than forcing a proof of every `PyObject_IsTrue` error path. The
remaining stronger adequacy work is to connect the complete CPython tagged
`_PyStackRef`/deallocator implementation and nonpublishing cleanup frontier to
the source-bound `void **` observer quotient and cleanup atom. The selected
frame setter/validity calls and publication prefix are already compiled and
kernel-checked. Concrete eight-byte pointer arithmetic and observed stack-cell
writes are already checked in CompCert memory. The binary modes
still require the
corresponding cleanup composition and reachable interpreter error-unwind
treatment.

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
`PyCFunction` FASTCALL with and without keywords, exact-C-function
`CALL_BUILTIN_O`, the four exact method-
descriptor calling conventions, exact builtin `type`/`str`/`tuple` one-argument
calls, and the fixed-purpose `CALL_LEN` path, plus the
two structurally detected missing-recursion-guard failure regions in
`CALL_KW_BOUND_METHOD` and `CALL_EX_PY`. The covered control slice also
includes both backward-jump variants, both RESUME maintenance variants, and
all three ordered `SEND` routes as structural templates. On the current source,
`SEND_GEN` is deliberately rejected by the stricter CompCert route because it
reaches `_PUSH_FRAME` without `_CHECK_RECURSION_REMAINING`; the source-derived
counter-dataflow repair proposal inserts that guard before `_SEND_GEN_FRAME`,
re-extracts the content-addressed after-image, and now closes the selected
CompCert/final-Rocq observation without `trusted:macro:SEND_GEN`. The source
receipts select typed stack, exception-link, return-offset, frame, recursion,
and dispatch effects on the fast side and the guard-selected generic side.
They are therefore independent of whether CPython spells stack
synchronization as `SYNC_SP` or as `SAVE_STACK`/`RELOAD_STACK`. Mutating a
later unselected generic branch leaves the generic receipt unchanged, while
deleting a selected exception-link write fails closed. The final receipt
recomputes both effect-profile roots from the bound effect hashes. A focused
patched-CPython runtime A/B test remains required before proposing the C
repair upstream. Both ordered
`GET_ITER` marker routes and all five tagged/NULL-marker `FOR_ITER` dispatch
routes are structural templates as well. Four have positive selected-route
CompCert certificates on the unmodified source; `FOR_ITER_GEN` is deliberately
rejected for the same missing recursion guard. Its
source-derived repair candidate inserts the missing guard, re-extracts RuleIR
from a content-addressed `bytecodes.c` after-image, and threads that same
after-image through installation, SourceEffect, the guard-selected generator
provider path, CompCert, and the final Rocq theorem. That repaired source has a
positive kernel receipt with no helper/macro semantic contract; one independent
iterator-producer/type-slot stability invariant remains. The unmodified source
is still not reported as proved. Both exact-string unicode-add routes are
structural too; the in-place
route is observed through the installer-certified following `STORE_FAST`.
The descriptor-driven `BINARY_OP_EXTEND` route is also structural, with its
approved descriptor table bound by a semantic digest. The isolated top-level
artifact now stages the construction generated from the selected checkout:
the held-out 3.14 proof binds 14/14 rows and current 3.16 binds 41/41, so one
revision's static `descriptor_count` cannot leak into the other proof.
`TO_BOOL_ALWAYS_TRUE` is structural as well: the common guarded-unary
CompCert path now derives agreement between its full fast macro and the
guard-selected generic `return 1` action with an empty helper catalog. Its
construction evidence still joins the three truth-slot exclusions, validated
nonzero type-version write, two-word cache read, runtime version guard, and
recursive invalidation evidence, while retaining only the version-stability
premise as an explicit stateful context frontier. Both `LOAD_SUPER_ATTR`
variants are structural too. Their template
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
classes are kernel-linked in the 24-theorem cache certificate. For
`INSTANCE_VALUE`, `SLOT`, `WITH_HINT`, the five method/nondescriptor cache
profiles, `MODULE`, and both class-descriptor profiles, the cached-result/
new-reference/owner-routing and macro stack observation is now derived from
distinct fast and guard-selected generic C slices compiled to Clight. Generic
branches outside the extracted ordinary, method-descriptor, nondata-
descriptor, module-dictionary, or class-dictionary guard remain opaque, and
mutations in those unselected branches do not change the semantic receipt.
The eleven old whole-transition contracts are therefore gone. Descriptor
classification, version invalidation, borrowed-descriptor lifetime, and
profile-specific layout/routing remain explicit context frontiers. Physical
owner-close order is not encoded as a trace event because reference counting/
finalizers are outside this observation profile; owner consumption is
represented by the macro input/output shape, while retained `self` identity
remains observable. The two callable `PROPERTY` and
`GETATTRIBUTE_OVERRIDDEN` profiles still retain their reviewed action
agreements, and free-threaded memory ordering remains explicitly excluded.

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
