# Introduction Research: Why CPython Specialization Matters

## Paper-ready introduction

Adaptive specialization is a central optimization in modern CPython, rather
than an experimental optimization used by a small set of programs. Since
Python 3.11, CPython has observed the values encountered at individual
bytecode positions and rewritten sufficiently hot generic instructions into
specialized family members. These members replace general-purpose dynamic
dispatch with guarded fast paths for operations such as attribute access,
global lookup, arithmetic, subscripting, iteration, and calls. Specialization
is intended to be semantically invisible: if its assumptions cease to hold,
execution must return to the corresponding generic behavior.

The performance evidence is substantial, although it must be stated
carefully. PEP 659 reports experimental speedups in the range of 10--60% and
states that most of the improvement comes directly from specialization, with
attribute access, global lookup, and calls as the largest contributors [1].
The official Python 3.11 performance report measures CPython 3.11 as 25%
faster than 3.10 on average over the `pyperformance` suite, with workload-level
results ranging from 10% to 60% [2]. That 25% is a release-level result, not an
isolated measurement of specialization: Python 3.11 also introduced cheaper
frames, inlined Python calls, and startup improvements. The same report gives
more local evidence for specialized operations, including improvements of up
to 10% for common binary operations, 10--25% for subscripting and subscript
stores, 20% for common calls, 10--20% for method loading, and 8% for sequence
unpacking [2]. These figures show that specialized opcodes materially improve
the hot operations of pure-Python execution, while avoiding the unsupported
claim that specialization alone accounts for the entire 3.11 speedup.

Specialization also remains an actively developed part of CPython. The number
of specialized family members fell during the 3.12 bytecode reorganization,
but then grew from 64 in Python 3.12 to 74 in 3.13, 84 in 3.14, and 91 in
3.15. The number of families grew from 15 to 18 over the same interval. Recent
changes did not merely rename existing instructions: CPython 3.15 added
specialization for `CALL_FUNCTION_EX`, `GET_ITER`, and `SEND`, broadened
`FOR_ITER` and `BINARY_OP`, changed the accepted domain of `TO_BOOL_INT`, and
reworked `LOAD_GLOBAL` for free-threaded execution [3--8]. Thus, a stable
member count does not imply stable semantics; guards, cache assumptions,
deoptimization behavior, and fast actions can change without adding a new
opcode name.

The role of specialization is also expanding beyond the tier-1 interpreter.
In 2026, the CPython developers explicitly proposed broader specialization to
improve the quality of traces available to the experimental JIT [9]. The JIT
documentation likewise describes transfers between generated executors and
the adaptive interpreter, including re-specialization after deoptimization
[10]. Specialization is therefore not a completed Python 3.11 optimization
that is being phased out. It remains the semantic boundary between generic
execution, guarded fast paths, and newer optimization tiers.

This combination of performance importance and continued semantic churn
creates a verification problem. A specialized instruction may execute far
more frequently than its generic counterpart, yet its correctness depends on
assumptions distributed across the installer, inline caches, runtime guards,
fast actions, and deoptimization paths. A missing recursion check, an overly
weak type guard, or a stale cache assumption can make a warmed program behave
differently from the same program before specialization. Consequently, the
relevant question is not merely whether specialization makes CPython faster,
but whether every evolving specialized member remains observationally
equivalent to its generic instruction on all states admitted by its guard.

## Algorithm: From CPython Source to a Proof Instance

### Overview

Our pipeline follows three source-directed transformations:

```text
CPython source
  -> discover specialized opcodes
  -> expand each opcode's execution macro
  -> RuleIR: ordered Guard | Action | Cleanup sequence
  -> EffectIR: typed semantic effects and their composition
  -> synthesized instance of the common refinement proof schema
```

For clarity, the core presentation assumes that a specialization macro has the
following form:

```text
guard* ; action ; cleanup*
```

That is, zero or more guards precede one fast action, which is followed by zero
or more cleanup operations. This fragment captures the central structure of
pure value specializations such as compact-integer arithmetic. The full
implementation additionally records cache, counter, frame, exception, and
selector effects; these extend the set of effects and generated obligations
without changing the extraction pipeline described below.

### Step 1: Discover specialized opcodes

CPython explicitly declares specialization families in `Python/bytecodes.c`.
For example:

```c
family(BINARY_OP, INLINE_CACHE_ENTRIES_BINARY_OP) = {
    BINARY_OP_MULTIPLY_INT,
    BINARY_OP_ADD_INT,
    BINARY_OP_SUBTRACT_INT,
    /* ... */
};
```

The extractor uses the AST produced by CPython's own `cases_generator` to
enumerate every non-base member of every family. The declaration supplies two
facts without semantic inference: `BINARY_OP_ADD_INT` is a specialized opcode,
and its generic fallback is `BINARY_OP`.

### Step 2: Expand the execution sequence and construct RuleIR

Each specialized opcode is defined by a macro whose right-hand side is an
ordered sequence of micro-operations. For example:

```c
macro(BINARY_OP_ADD_INT) =
    _GUARD_TOS_INT +
    _GUARD_NOS_INT +
    unused/5 +
    _BINARY_OP_ADD_INT +
    _POP_TOP_INT +
    _POP_TOP_INT;
```

The CPython parser resolves each component to its uop definition. The
extractor then records the source structure of each component:

- from a guard uop, its stack signature and `EXIT_IF` or `DEOPT_IF`
  condition;
- from the action uop, its stack signature, called helper, assertions, and
  exceptional exits;
- from a cleanup uop, the stack value it consumes and its ownership action;
- from the family declaration, the generic fallback;
- from the macro expression, the exact order of all components.

For the core fragment, the resulting RuleIR has the abstract form

```text
R = <member, family, [g1, ..., gk], a, [c1, ..., cm]>
```

where each component remains bound to its source location and source text.
For `BINARY_OP_ADD_INT`, the relevant RuleIR is conceptually:

```text
member: BINARY_OP_ADD_INT
family: BINARY_OP

guards:
  _GUARD_TOS_INT
    stack: value -> value
    exit: !_PyLong_CheckExactAndCompact(value)

  _GUARD_NOS_INT
    stack: left, unused -> left, unused
    exit: !_PyLong_CheckExactAndCompact(left)

action:
  _BINARY_OP_ADD_INT
    helper: _PyCompactLong_Add
    stack: left, right -> result, left, right
    exit: PyStackRef_IsNull(result)

cleanup:
  _POP_TOP_INT
    stack: value -> empty
  _POP_TOP_INT
    stack: value -> empty

fallback:
  BINARY_OP
```

RuleIR is deliberately syntactic. At this point the extractor has recorded
that `_PyCompactLong_Add` is called, but has not concluded that the call denotes
mathematical integer addition. Likewise, it has recorded the predicate spelling
`_PyLong_CheckExactAndCompact`, but has not inferred its logical meaning. This
separation makes the source-to-RuleIR phase auditable: it unfolds and organizes
what CPython states, without guessing native C semantics.

### Step 3: Lower RuleIR to EffectIR

The second transformation assigns typed meaning to the extracted components.
Predicate and stateful-effect atoms come from a reviewed contract environment
`Gamma`. Helper actions can come either from that environment or from a
source-to-Clight certificate. For example, the guard predicate has a shared
reviewed meaning:

```text
Gamma(_PyLong_CheckExactAndCompact) = ExactCompactInt
```

For compact binary helpers, the implementation does **not** consume a
handwritten entry such as
`Gamma(_PyCompactLong_Add) = IntegerAdd`. The helper spelling only locates the
C function called by the uop. The bridge extracts the operator from that
function body and independently extracts the operator from the generic long
branch reachable when `_PyLong_BothAreCompact` is true. Both exact source
fragments are compiled to CompCert Clight, and disagreement between the two
operators is rejected.

There is an even simpler relational case.  In CPython 3.14, the exact-integer
fast wrappers `_PyLong_Add`, `_PyLong_Subtract`, and `_PyLong_Multiply` merely
call `long_add`, `long_sub`, and `long_mul`.  Under the extracted exact-type
generic route, the corresponding number-slot methods call those same leaves
with the same operands.  Here the bridge does not ask what the leaf means in
Python or even whether it implements arithmetic.  It leaves the leaf opaque
and proves directly from Clight execution that the two wrappers have the same
return, trace, final memory, temporary environment, and control outcome. The
certificate instantiates CompCert's standard `Clight.function_entry2`, uses
the `Clight.globalenv` of the generated program, and proves that both wrappers
and the external shared leaf resolve there; neither semantic component is a
caller parameter.

CPython 3.16 direct exact-float add/subtract/multiply uses the same relational
idea without a named fast helper. From the fast uop, the extractor recovers
two `PyFloatObject.ob_fval` reads, one C `+`/`-`/`*` expression, and a call to
`PyFloat_FromDouble`. Under the two exact-float guards, `CONVERT_TO_DOUBLE` in
the selected `float_add`/`float_sub`/`float_mul` method takes its direct
`PyFloat_AS_DOUBLE` branch, exposing the same reads, operator, and call. These
facts are extracted independently; disagreement stops the proof. The two
normalized C wrappers are compiled in one unit, and the generated Rocq
certificate proves their Clight function records identical. A common theorem
then lifts that identity to equality of all big-step executions—trace,
temporary environment, final memory, return value, and control outcome. No
statement such as `PyFloat_FromDouble(x) = PythonFloat(x)` and no mathematical
`Z.add`/`Z.sub`/`Z.mul` action is introduced.

CPython 3.14 exposes a deliberately different case. Its fast action calls
`_PyFloat_FromDouble_ConsumeInputs`, which may release both exact-float inputs
before boxing, while the selected generic method boxes the result before
releasing the inputs. Raw final-memory equality is therefore neither expected
nor the Python observation of interest. The extractor still recovers the two
`ob_fval` reads and the C `+`/`-`/`*` operation independently from both paths,
and the generated payload functions are identical in Clight. The common Rocq
bridge then relates them through a fixed observation with two outcomes:

```text
FloatSuccess(payload) | MemoryError
```

It records successful stack consumption `2 -> 1` and erases allocation
address, freelist state, refcount order, and the operand stack after the error
edge unwinds the frame. The generated proof uses no meaning for
`_PyFloat_FromDouble_ConsumeInputs`; its helper catalog is empty. A
content-addressed receipt binds that helper, exact-float deallocation,
specialized close, freelist operations, `PyErr_NoMemory`, the installer, and
the selected generic route. The remaining trust boundary is narrower but
important: the current kernel theorem proves payload agreement under the
quotient, not yet the compiled-C adequacy of the complete consuming
boxer/cleanup normalization.

`BINARY_OP_ADD_UNICODE` supplies a non-arithmetic instance of the same idea.
The two exact-string guards and the installed `NB_ADD`/`NB_INPLACE_ADD`
selectors restrict generic dispatch to Unicode's sequence-concatenation slot.
Source evidence follows `_PyEval_BinaryOps`, normal/in-place number dispatch,
`PyUnicode_Type`'s number and sequence tables, and shows that both selected
generic routes reach `PyUnicode_Concat`. The fast uop calls that same C leaf.
The bridge compiles two wrappers that make the same opaque call, proves their
Clight functions identical, and composes the result with a source-selected
macro postlude. CPython 3.14's action eagerly closes both exact-string inputs;
its generic error edge retains them until `ERROR_NO_POP` reaches interpreter
unwinding. CPython 3.16 retains both inputs in the action and closes them in
two following cleanup uops. The bridge recognizes these two ownership
realizations and normalizes both to the same pointer-or-null/error observation
and successful `2 -> 1` stack arity. It never defines what Unicode
concatenation means; only the result, stack arity, exception transfer, trace,
temporary environment, and CompCert memory at the declared observation
boundary are compared. Generic behavior outside the exact-string guard is
left opaque.

The postlude choice is not inferred only from the DSL spelling. The extractor
locates the executed fast and `TARGET(BINARY_OP)` bodies in
`Python/generated_cases.c.h`, extracts their action blocks and selected
`error`/`pop_2_error` labels, and emits a content-addressed
`GeneratedTier1BinaryPostludeIR`. Its semantic projection contains only the
observable result-store offset, success stack delta, two-input cleanup
placement, and error transfer. One additional constructor distinguishes
target-local closes from a call to a separately source-verified consuming
helper. The same IR and Rocq record cover 3.14 exact-int shared-leaf, 3.16
direct-float, 3.14 consuming-float, and exact-Unicode paths. Rocq materializes
these facts as a typed receipt, proves the retained or consuming profile
checker by computation, and defines each final action-to-macro relation using
that receipt. Consequently a changed generated result slot or cleanup/error
ordering cannot silently reuse the old theorem. The receipt still relies on a
reviewed source-to-IR lowering rule; proving that the complete generated
`_PyStackRef`, consuming-helper, and interpreter-unwind C implementation
refines it is a separate adequacy obligation.

`TO_BOOL_INT` demonstrates that the same construction is not limited to
binary operations. The runtime exact-compact guard and the installer's
exact-`PyLong_Type` branch select the generic route
`PyObject_IsTrue -> PyLong_Type.tp_as_number.nb_bool -> long_bool`. Source
evidence shows that this route and the fast uop both reach
`_PyLong_IsZero`. The bridge therefore generates the two unary wrappers

```text
F(v)   = !_PyLong_IsZero(v)
Gen(v) = !_PyLong_IsZero(v)
```

and CompCert proves equality of their Clight executions without assigning a
Python meaning to `_PyLong_IsZero`. A common postlude projects the C result to
the two observable truth values, proves the `1 -> 1` stack transition, and
retains trace, temporary environment, final memory, and statement outcome.
The generated conditional-refinement theorem uses this relation only under
the extracted guard; generic truthiness outside that region remains opaque,
and the human helper-contract list is empty.

`TO_BOOL_NONE` reuses the same proof schema with an even smaller selected
generic slice. Its runtime guard establishes the `None` singleton and the
installer chooses that specialization only under `Py_IsNone(value)`. The
reachable `PyObject_IsTrue` branch returns C integer zero, and the fast
instruction constructs the false singleton. The bridge compiles identical
constant-zero action observations, then reuses the unary false/true postlude
and `1 -> 1` stack theorem. No number, mapping, or sequence truth slot is
parsed, because none is reachable under this guard.

These truth cases now share a name-independent intermediate language rather
than per-opcode leaf templates. `GuardedUnaryObservationIR` receives only the
already selected RuleIR action and guard-reachable GenericPathIR slice. It
independently normalizes each route to a typed Boolean term:

```text
constant(false | true)
opaque-predicate(body-hash, identity | negated)
guard-domain-bool-projection(exact-bool)
natural-measure-bool(exact-container)
singleton-measure-bool(exact-singleton-canonicalized-value)
```

`TO_BOOL_NONE`, `TO_BOOL_INT`, `TO_BOOL_BOOL`, `TO_BOOL_LIST`, and
`TO_BOOL_STR` instantiate these capabilities. `TO_BOOL_ALWAYS_TRUE` is a
sixth instance that reuses `constant(true)`: the fast side is the complete
replacement macro and the generic side is only the final `return 1` branch
selected by the extracted installer/runtime condition. Opcode and helper spellings
remain provenance; the term identity contains the guard domain,
source-content hashes, and, for an opaque predicate, the resolved C body
hash. Fast/generic term disagreement, source drift, or a legacy reviewed
agreement premise fails closed. One common CompCert builder compiles the
canonical observer twice, proves identical Clight function and execution
observations, and feeds a capability-selected unary postlude into the same
conditional-dispatch theorem. Thus extending the covered truth shapes does
not add a new per-family proof template.
Unlike the other constant instance, always-true also depends on the mutable
type-version protocol. The generated proof therefore separates two facts:
Clight-derived action agreement has an empty helper catalog, while “matching
valid version tags preserve the validated absence of truth slots” remains a
named stateful context frontier. The action proof does not silently assume
that cache invariant.
The same grammar also accepts CPython 3.14's branch-shaped actions, where
false and true are assigned in `if/else` blocks instead of one conditional
expression. All six 3.14 certificates pass the same common builder and
kernel check; no version-specific opcode case is used.

The measure capabilities make the representation boundary explicit. For
exact lists, source evidence follows `PyList_GET_SIZE` through the configured
`Py_SIZE` implementation to the `Py_ssize_t ob_size` cell. The generated
state relates every successful Clight read to `Z.of_nat logical_measure`, and
a common Rocq lemma proves that fast `size != 0` and generic `size > 0` agree.
For exact strings, the fast source compares against `&_Py_STR(empty)`, while
the selected generic route reads `PyUnicode_GET_LENGTH`. The bridge
content-binds the singleton macros, empty-literal zero-length initialization,
the `PyASCIIObject.length` layout/read, `PyUnicode_New`'s zero-size return, and
the zero-length result normalizer. A compiled observer returns

```text
fast_truth + 2 * generic_truth + 4 * negative_measure
```

and the generated state admits only codes `0` and `3`. Rocq separately
projects the fast and generic bits and proves their observations equal. The
complete invariant that every valid exact empty string is the canonical
singleton is still an explicit logical-state relation; it is not silently
inferred from a helper name, nor overstated as a proof of every Unicode
constructor in CPython. Source/profile mutations fail closed in both the 3.14
and 3.16 integration tests.

The exact-string case also illustrates why action agreement and contextual
cleanup agreement must be separated. Its specialized generated target calls
`PyStackRef_CLOSE_SPECIALIZED(value, _PyUnicode_ExactDealloc)`, whereas the
guard-selected generic target calls `PyStackRef_CLOSE(value)`. The extractor
content-binds those two generated statements, the two StackRef close bodies,
the specialized and ordinary mortal-decref bodies, `_Py_Dealloc`, the exact
Unicode wrapper, the `PyUnicode_Type.tp_dealloc` initializer, and the selected
`unicode_dealloc` leaf. Under the exact-string guard, it residualizes both
routes to the same ownership test, refcount decrement, zero branch,
ref-tracer event, and opaque destructor call. CompCert then proves equality of
the complete residualized Clight executions from the same initial C state.
This is a relation-only certificate: it never defines the Python meaning of
`unicode_dealloc`.

That theorem is intentionally not used to erase every cleanup obligation.
The specialized target performs the close without publishing
`frame->stackpointer`, while generic `TO_BOOL` publishes the popped live prefix
before closing. A re-entrant or frame-observing runtime callback could
therefore distinguish the intermediate states even though the residualized
cleanup functions agree from equal memories. The generated proof retains this
as a separate frame-noninterference frontier. That frontier is a typed observer
over the unpublished/published states together with a noninterference proof,
not an unconstrained proposition; the common Rocq library also exhibits a
frame-observing counterexample. This separation is the role of
the contextual layer: CompCert discharges the C-local relation automatically,
whereas CRIS composes it only under the explicitly selected observation and
intermediate-state capability.

These source-shaped builders are part of the ordinary inventory pipeline, not
separate hand-run demonstrations. On the audited CPython 3.14 and 3.16 source
trees, the inventory command discovers and kernel-checks six arithmetic
specializations, six truth specializations, and plain Unicode addition through
the same factory. Their action/helper evidence is recorded as CompCert-derived
rather than reviewed. The one remaining reviewed premise in this slice is the
stateful type-version stability frontier of `TO_BOOL_ALWAYS_TRUE`; it is
reported separately from its C-derived constant-true action agreement. This
The same mechanism now covers both selected transitions of current CPython's
`GET_ITER_SELF` and `GET_ITER_VIRTUAL`, the first stateful iterator cases.
Source analysis proves that SELF is installed only after the virtual selector
fails, whereas VIRTUAL is selected by the first positive `_tp_iteritem`
branch; each runtime guard preserves its corresponding slot condition. It
therefore extracts only the matching early return of `_PyEval_GetIter`, not
coroutine, traditional-iterator, or error branches. The normalized C
observation contains the unchanged iterable, a NULL-or-tagged-zero marker
kind, and error bit. The fast Clight body writes that observation directly;
the generic body retains all unselected routes behind residualized constant
conditions. Common constant-branch execution lemmas prove the deliberately
distinct ASTs equivalent, and each generated
`conditional-dispatch-refinement` instance uses that theorem as its
guarded-refinement proof. Consequently the CompCert paths consume neither
macro trust label nor the earlier handwritten generic-agreement lemma. SELF
retains one explicit stateful frontier because its runtime guard does not
recheck the negative `_tp_iteritem == NULL` fact learned at installation.
VIRTUAL retains no reviewed branch-selection frontier: its runtime guard
rechecks `_tp_iteritem != NULL`, exactly the condition selecting the first
generic branch.

The same evidence exposes a concrete SELF repair. From the existing
`tp_iter != PyObject_SelfIter` exit, a generic inline-guard materializer locates
the containing uop and inserts `EXIT_IF(tp->_tp_iteritem != NULL)` immediately
before it in an in-memory source variant. It then re-runs source extraction and
requires exact equality of the remaining RuleIR. A common typed condition
catalog interprets the continuing path as `_tp_iteritem == NULL` and binds that
interpretation by content hash. Recompiling the repaired fast and selected
generic slices yields a zero-frontier CompCert certificate, and the final Rocq
instance consumes no human semantic contract. The unmodified CPython checkout
is still reported with frontier one; the zero-frontier claim applies only to
the content-addressed candidate diff.

We apply the same construction to the exact-tuple iteration step. The runtime
guard supplies the exact type object; source analysis then follows that type
initializer's `_tp_iteritem` field to its provider rather than selecting a
helper by name. The provider's size test, item read, reference-count event, and
index update are checked against the direct fast macro. The normalized Clight
observation distinguishes yield from exhaustion and records the iterable,
next item/index, control delta, error bit, trace, and memory. Rocq proves the
fast body equivalent to the selected generic body while its unselected route
remains opaque. This discharges the earlier whole-macro and tuple-step
agreement contracts. A separate producer/type-slot stability frontier still
connects the current bytecode stack marker to the certified producer; the
result therefore does not overclaim full `FOR_ITER` coverage.

The same construction recognizes `FOR_ITER_GEN` and follows its selected
generator `tp_iternext`, entry-frame, recursion-balance, and continuation/exit
spans. On the audited current source it nevertheless refuses to emit a
positive certificate: the macro reaches `_PUSH_FRAME` without the extracted
`_CHECK_RECURSION_REMAINING` guard. The repair synthesizer can materialize the
guard insertion before `_FOR_ITER_GEN_FRAME`. We reparse the exact
content-addressed after-image and use it consistently for RuleIR, installation
evidence, SourceEffect construction, the selected generic generator path, and
Clight generation. CompCert and the final Rocq kernel then prove the repaired
conditional dispatch without a generator helper or whole-macro contract. The
receipt retains one orthogonal producer/type-slot stability invariant, and all
measurements for the unmodified revision retain the fail-closed result.

`SEND_GEN` exposes the same counterexample and is repaired by the same
counter/frame dataflow schema, without adding a SEND-specific patch table.
The content-addressed after-image is used by the RuleIR extractor, ordered
SEND construction, guard-selected generic branch, CompCert certificate, and
final Rocq theorem. To avoid overfitting this proof to one CPython revision,
neither source receipt requires a literal `SYNC_SP` sequence. The fast
receipt classifies and orders the observable EffectIR transitions: stack-value
publication, exception-link updates, return-offset publication, caller and
current-frame links, recursion decrement, and the subsequent stack/IP
transition. Independently, the generic receipt residualizes `_SEND` at the
guard-true generator branch and retains only stack publication/heap safety,
stack synchronization, exception linkage, return offset, caller link, and
checked dispatch. Later virtual and iterator branches are outside its
semantic slice. Consequently the current `SAVE_STACK`/`RELOAD_STACK` spelling
and the older `SYNC_SP` spelling inhabit the same semantic capability. Each
receipt is a content root over the ordered typed-effect hashes, making both an
effect deletion and a forged root fail closed. The repaired source
kernel-checks without a helper or whole-macro contract; marker/type-slot
stability and runtime validation of an applied C patch remain explicit.

This result deliberately does not claim automatic semantics for all inventory
rules: CALL, cache, the remaining iterator transitions, and other stateful
families still expose reviewed runtime/model contracts where their observable
effects cross the current compiled-C boundary.

For evaluation runs, the helper-coverage gate makes this distinction
fail-closed. Every selected RuleIR action that contains an extracted C helper
must obtain a CompCert-derived certificate. If source evolution introduces a
helper shape outside the typed evidence factory, the plan remains an open
obligation; the pipeline does not silently accept a reviewed helper contract.

The lowering is role-directed:

```text
lower_guard(g, Gamma)
  = GuardPredicate(admission condition obtained from g's failing exit)

lower_action(a, Gamma)
  = ActionDomain(a's reviewed preconditions)
    + PureAction(a's reviewed meaning or C-derived Clight certificate)
    + ActionStack(a's extracted stack signature)

lower_cleanup(c)
  = CleanupTransition(c's extracted stack signature and ownership effect)
```

An exit such as

```c
EXIT_IF(!_PyLong_CheckExactAndCompact(value));
```

states the condition under which the fast path is abandoned. The lowering
therefore negates the failing condition and obtains the fast-path admission
predicate `ExactCompactInt(value)`. The helper assignment

```c
result = _PyCompactLong_Add(left, right);
```

first identifies the called definition. In that definition the bridge
observes `medium_value(left) + medium_value(right)`; in the guard-selected
generic definition it independently observes the same `+` expression.
`clightgen` translates both fragments, and a generated Rocq certificate proves
that every non-NULL result represents the payload computed by the corresponding
C operator; a NULL result is retained as an observation. The identifier
substring `Add` is never used as evidence of addition.

Effects are then composed in macro order:

```text
E(R) = compose(
    lower_guard(g1), ..., lower_guard(gk),
    lower_action(a),
    lower_cleanup(c1), ..., lower_cleanup(cm))
```

Sequential composition eliminates intermediate stack states. In the running
example, the action temporarily retains its two inputs:

```text
(left, right) -> (result, left, right)
```

and the two cleanup uops remove them:

```text
(result, left, right) -> (result, left) -> (result).
```

The composed EffectIR therefore contains the whole-macro transition

```text
(left, right) -> result,
```

together with the guard

```text
ExactCompactInt(left) and ExactCompactInt(right),
```

the action observation, derived from the checked Clight descriptor,

```text
Value(value(left) + value(right)) | NonRaisingFallback,
```

where the fallback branch transfers to the guard-selected generic operation
`BINARY_OP`. If a predicate has no reviewed meaning,
or a helper has neither a reviewed contract nor a supported Clight
certificate, lowering produces an unresolved atom and proof generation stops.

#### When C semantics alone is sufficient

CompCert already supplies the operational semantics of C statements,
expressions, calls, floating-point operations, and memory. If both action
paths call the same opaque C leaf with the same arguments—or normalize to the
same complete Clight function—C semantics alone is enough for the
**action-level relation**. This covers the exact-int shared-leaf proof, the
CPython 3.16 direct exact-float proof, and the payload component of the CPython
3.14 consuming exact-float proof, as well as exact-unicode plain addition,
described above. None assigns a Python
meaning to its opaque leaf. The consuming case additionally needs the explicit
resource observation quotient because the surrounding cleanup and allocation
orders differ. Generic behavior outside the specialization guard is not needed
and remains opaque.

The selected generic path is not supplied as a free proof premise. A
content-addressed route receipt binds the two exact-`PyLong` guard uops, the
normal and in-place `NB_*` installer cases, the corresponding
`_PyEval_BinaryOps` entries, and the eight generic dispatch/slot/method/leaf
source spans. The generated semantics uses the checked slice when the guard is
true and retains an opaque generic outcome only outside that region. Thus the
algorithm parses neither unrelated selector cases nor the remainder of the
generic opcode. The residual trust is the correctness of this source-to-route
lowering itself, not a helper-specific or per-opcode semantic contract.

The full opcode theorem still needs an observation boundary. Raw CompCert
memory equality is not the desired theorem because two implementations may
update exact-object refcounts in a different order or allocate different
addresses while exposing the same value, stack, exception, and control-flow
result. Conversely, comparing only the returned value would hide stack or
exception bugs. The generated proof therefore uses a general relational bind:

```text
C action observation
  -- common stack/ownership/error postlude --> macro observation
```

This postlude is one reusable VM observation relation, not a handwritten
Python denotation for `_PyLong_Add`, `_PyLong_Subtract`, or every other helper.
The extractor currently recognizes the complete fast
`close-right; close-left; ERROR_IF; steal-result` realization and the generic
`ERROR_NO_POP; steal-result; DECREF_INPUTS` realization, checks the exact-type
guard and canonical `2 -> 1` macro stack effect, and content-binds both to one
postlude profile. The generated State uses one postlude relation for both
paths. That relation is not caller-defined: it maps a non-NULL Clight return to
`ExactIntBinarySuccess(result)` and a NULL return to
`ExactIntBinaryNullError`. Separate kernel lemmas make this interpretation
deterministic and fix its success/error stack arities. Callers therefore supply
neither the observation relation nor a postlude-agreement premise, and the
kernel composes the concrete relation with the checked action equivalence.
For every currently supported binary CompCert mode, the generated targets and
error labels are now directly content-bound to a typed receipt used in the
theorem. Mechanically proving the concrete `_PyStackRef`, consuming-helper,
and interpreter-unwind meaning behind that receipt from complete generated C
remains part of the trusted-boundary reduction work. Guarded-unary truth now
uses the analogous `GeneratedTier1UnaryPostludeIR` for all six supported
rules and both CPython source shapes. The receipt distinguishes input
preservation, same-slot replacement, and pop/push code generation; records
cleanup placement and the selected generic error edge; and verifies that the
fast guard transfers to `TO_BOOL` before the action. Rocq checks the receipt
by computation and embeds it in the final postlude. A second generated
receipt records the concrete cleanup call symbols. From the configured C
definitions it synthesizes one of four guard-scoped equations: equal closes,
non-NULL `XCLOSE`/`CLOSE`, exact-specialized/ordinary deallocation, or a
tagged-immortal no-op under the valid-stackref invariant. For eventful routes
the compiled fast and selected generic wrappers both execute the action and
then the same opaque cleanup
transition, so CompCert equality covers the resulting trace and memory as
well as the returned Boolean observation. Its remaining gap is the stronger
direct-compilation adequacy theorem that the complete CPython refcount and
deallocator implementation realizes this normalized transition. One reusable
part of that gap is now discharged for both the current non-NULL
`XCLOSE`/`CLOSE` route and CPython 3.14's equal-`CLOSE` route. The generator
copies the exact configured `PyStackRef_RefcountOnObject`,
`PyStackRef_CLOSE`, and, when selected, `PyStackRef_XCLOSE` function bodies,
then runs CompCert with release preprocessing and struct-passing. The receipt
also binds the exact guard-selected call statements. CPython 3.14 spells the
fast argument `tmp` while the generic path spells it `value`; the bridge
preserves both source spans and alpha-normalizes only that internal binder.
A general Rocq call-context congruence theorem proves the complete
call-bearing wrapper bodies equivalent by resolving their symbols to the same
internal CLOSE function. Consequently their complete traces, final memories,
and outcomes agree without assigning a manual meaning to
`Py_DECREF_MORTAL`. Constant and natural-measure combined actions in both
audited revisions embed this exact helper translation unit and compile
`_CRISStackRefClose` as an internal canonical CLOSE wrapper. Hence final
action equality includes the concrete decref trace and memory transition.
Other term/source shapes, exact specialized deallocation, and allocator-owned
callbacks remain separate boundaries.

Result placement is compiled rather than left solely in the logical postlude.
A receipt-driven profile distinguishes four concrete memory realizations:
preserved input, same-slot overwrite, CPython 3.14's true-selected balanced
pointer round trip followed by same-slot overwrite, and pop/push. It emits a
second C artifact whose fast and generic bodies preserve those differences,
rather than making them syntactically identical. The artifact uses
`void **stack_pointer`, `void *result`, and a separate `selected_true`
integer. Each pointer cell is the source-verified
`PyStackRef_AsPyObjectBorrow` observation of one `_PyStackRef`; it retains the
object pointer, erases only the ownership tag, and has the configured
64-bit/eight-byte width. CompCert therefore retains pointer
subtraction/addition, the top-cell `Sassign`, `Mem.storev`/`Mem.loadv`, and the
final top-cell load.
Generated Rocq body equalities bind both Clight functions to a common
four-form memory grammar. A reusable big-step theorem permits different
internal final memories but proves that both executions return the same
observed object pointer and restore their stack-pointer temporaries to the
initial address. For truth operations this pointer is the canonical Boolean
result. The input-preserving case uses the guard-selected equality between the
initial top observation and action result. The action wrappers retain one Boolean
stack-commit event after cleanup, backed by this execution theorem. The same
profile classifies the selected generic error edge as
unreachable only under the canonical term's precondition: direct Boolean terms
have no error channel, natural measures are nonnegative, and valid packed
singleton/measure observations exclude the negative case. Thus the proof does
not acquire an obligation for generic truthiness branches outside the guard.
The remaining result boundary is a source-to-slice adequacy theorem from
actual tagged `_PyStackRef` cells to this observer quotient and the
cleanup/refcount memory effects. Publishing frame-helper protocols are
discharged below. Specialized nonpublication is now decomposed into a
guard-residualized source call frontier instead of a helper-name assumption. The
configured carrier, constructors, tag mask, null test,
and observer are already content-bound. It is no longer eight-byte pointer
arithmetic, an erased observed-cell store/load step, equality of internal
final memories, source binding, or opcode-specific postlude selection.
An exhaustive scan of extracted helper-bearing fast actions finds no
unclassified helper at this boundary: all 7 actions in the audited CPython
3.14 tree and all 4 in the current tree select an existing source-shaped
CompCert capability. The nonpublishing specialized cleanup boundary is now
split into two claims: same-state C cleanup equality, which is compiled, and
frame-publication noninterference, which remains an explicit typed policy.
The extractor makes this full composition explicit. Receipt schema 6 recognizes
3.14 `Set/CLOSE/Get`, current `Set/Validate/CLOSE/Invalidate`, specialized
cleanup without explicit publication, and cleanup removed by the observation
quotient. It records the published stack offset and whether the live top is a
canonical Boolean result. Exact byte offsets reconstruct the selected
`generated_cases.c.h` prefix, including the syntactic distinction between
`stack_pointer += -1` and an extensionally equivalent subtraction. A source
profile content-binds the two frame-helper implementations and copies their
actual bodies into a typed CompCert projection under the configured release
defines. The generated certificate proves the static-inline `Scall`, concrete
global-environment resolution, parameter binding, addressed
`frame->stackpointer` store or validity no-op, memory transition, and return.
A second certificate binds the exact fast and guard-selected generic prefix
bodies while compiling the same byte-exact helper bodies in that translation
unit. The prefix Clight AST therefore retains the real setter and optional
validate `Scall`s. Rocq resolves those functions in the concrete global
environment and composes argument binding, helper execution, pointer
adjustment, and return into each prefix execution theorem. No macro-inlined
surrogate or call-to-inline assumption remains. Thus no human frame helper
meaning is used. The certificate allows final memories to differ and proves
equality only after the cleanup-visible prefix projection. A
source-bound canonical-Boolean quotient closes the extra immortal-root
comparison. For current paths that perform cleanup without
publishing the frame pointer, the generated destructor is the root of a
SourceEffect closure. Positive conjuncts recovered from the guard helper prune
contradictory branches; source-local calls are expanded; and every remaining
macro, observable atomic boundary, unresolved direct call, or indirect runtime
callback receives a semantic/content hash. The generated Rocq state contains
the resulting `cleanup_frontier_runtime_precondition`, making the remaining
nonreentrancy boundary explicit rather than treating it as a proved helper
contract. Direct macro calls in the selected destructor are additionally
passed through the configured CompCert preprocessing pipeline. A receipt binds
`clightgen`, the host preprocessor discovered from `clightgen -v`, its numeric
compatibility defines, the complete preprocessed output, and the SourceEffect
region parsed from each expansion. The configured `Makefile:OPT` definition is
content-bound and contributes `NDEBUG`; reachable inline functions from the
macro's defining header are selected from the same output. On the
compact-integer cleanup route this turns `_Py_FREELIST_FREE` into
`_PyFreeList_Free -> _PyFreeList_Push` without the inactive `Py_DEBUG`,
free-threaded, or statistics branches. Guard-reachable non-root functions in
other source files are separately preprocessed under the same configuration;
the receipt binds each complete source file, complete preprocessed translation
unit, selected original definitions, and the SourceEffect region hashes before
and after configuration. Definitions absent from the configured output are
recorded as configured out, and only active selected functions replace their
original regions. Consequently mutually exclusive source providers such as
the GIL and free-threaded `PyObject_IS_GC` definitions are resolved by the
configured preprocessor rather than by a filename rule. Unrelated functions
from `Objects/object.c` or another large translation unit do not enter the
proof. The call-graph traversal also carries
direct-call argument bindings. Consequently the local callback parameter
`dofree` is resolved to the actually supplied `PyObject_Free`, whose source
body is then selected, instead of being accepted through a callback-name
contract. A nested call is removed only when the SourceEffect tree places it
inside the reviewed `assert` contract and the configured receipt contains
`NDEBUG`. The exact-type cleanup path also demonstrates a compiled
guard-selected fact rather than a handwritten type contract. The configured
guard structurally yields the addressed exact type; the active feature
predicate yields its flags field and feature expression; and the aggregate
SourceEffect region retains the complete designated flags initializer. The
algorithm generates a C function whose arbitrary slot-calling RHS remains
behind the original `&&`. CompCert lowers that short circuit to Clight, and a
Rocq big-step certificate proves return value zero, empty trace, unchanged
memory, and no RHS call. The final specialization module imports and references
this certificate. On current `TO_BOOL_INT`, it removes the `tp_is_gc`
indirect-call frontier without interpreting any predicate, type, or slot name;
the sole remaining cleanup atom is the allocator-owned callback in
`Objects/obmalloc.c`. The extractor then derives a typed mutable-callback
boundary from source structure: one record-field invocation receives another
field as context; one selector case replaces the same carrier by copying a
caller-provided record; one externally linked wrapper forwards both inputs;
and the recovered aggregate layout contains both fields. No Python or
allocator meaning is inferred from those spellings. This evidence establishes
why unconditional noninterference is unavailable and replaces the generic
frontier label with the content-addressed obligation
`cleanup-mutable-callback-noninterference:<hash>`. The proof does not infer
noninterference from that evidence. Instead, a common Rocq model quantifies
over a callback observer of unpublished and published frame states. It proves
a constant observer noninterfering and constructs a publication-observing
counterexample. The generated specialization theorem is therefore
conditional on a typed callback observer and its noninterference proof, and
the final module references the counterexample theorem. Callback behavior is
also part of the final observation: the fast and selected generic routes pair
their Boolean result with the observer applied to the unpublished and
published frame states respectively. Their equality proof consumes the typed
noninterference lemma. For exact strings and exact compact integers, a common
guard-selected cleanup projection compiles two deliberately different Clight
bodies. The fast body executes the selected destructor effect directly; the
generic body retains a constant-true conditional whose else branch calls a
distinct unselected effect. The certificate proves both AST disequality and
semantic projection of the generic conditional to its selected branch, then
lifts that relation through the surrounding refcount and ref-tracer
statements. External leaves such as `unicode_dealloc`, the freelist transition,
and the allocator callback remain opaque, but occur at the same selected
program point on both sides. The generated `execute_cleanup_after` relation
takes its initial
memory from `observed_memory action_observation`; it does not introduce a fresh
unrelated cleanup state. The common Rocq lemma
`action_postlude_cleanup_observation_bind_congruence` composes action equality,
postlude/callback equality, and cleanup equality into the selected macro
refinement. Thus the cleanup certificate is a premise of the final theorem,
not unused metadata. Preprocessed cleanup fragments are classified as derived
CompCert artifacts: their bytes and source bindings remain in the evidence
hash, while the independent CPython fact ledger reopens only actual checkout
files. We deliberately do not expand every macro in every
newly indexed translation unit: doing so would admit unrelated runtime paths.
Root-file configuration, a concrete deployment policy when unconditional use
is desired, and a compiled adequacy theorem for the selected preprocessed
function projection remain explicit obligations.

A Python-facing projection is needed whenever the C executions are allowed to
differ while the selected observer cannot distinguish the difference. For
example, the compact
fast and generic paths may allocate distinct `PyLongObject` addresses while
both denote the same integer.  Exact C-state equality would be too strong in
that case, so the compact bridge quantifies over one reusable relation:

```text
represents : CompCert memory -> C value -> mathematical payload -> Prop
```

Each non-NULL compact Clight execution is proved to return some C pointer that
`represents` the same payload. A fast NULL is separately interpreted as the
source macro's non-raising fallback, not as a Python exception. This relation
is what “Python-visible meaning” means here; it is not a handwritten
implementation of every helper.
The generated certificates package the concrete Clight functions and their
relation theorem in typed Rocq records, making the C evidence a kernel-visible
dependency of the generated proof.
Compact helper inputs and returned values deliberately use different compiled
C readers. Inputs execute the release one-digit `_PyLong_CompactValue` core;
returned values use a standalone signed-`stwodigits` observer that may read a
second 30-bit digit. A pointer represents `n` exactly when the latter call
returns `n` without changing memory. Consequently the stronger observer never
replaces source helper behavior, and no handwritten PyLong-to-integer formula
or caller-selected decoder contract appears in the generated State. The
receipt content-binds `_PyLong_CompactValue`, `_PyLong_NON_SIZE_BITS`, the
configured `PYLONG_BITS_IN_DIGIT == 30` branch, the two reader roles, and the
object layout. Rocq fixes the release decoder in the standalone, fast, and
generic Clight programs, proves the output observer's read-only effect, and
proves every supported guarded binary result lies strictly within two
base-`2^30` digits. The certificates fix `Clight.function_entry2`, construct
each concrete `Clight.globalenv`, and prove all decoder/observer symbol
bindings. Neither relation is caller-selectable.
For the selected GIL-enabled 64-bit
configuration, the receipt binds `PyObject_HEAD` and `struct _object`, while
kernel theorems establish the 16-byte header, 16-byte `long_value` offset, and
32-byte compact-long size in both generated programs. The two boxer bodies and
their small/medium dispatch are no longer opaque atoms: source-normalized
definitions are compiled as internal functions in the fast and generic Clight
programs, and their global-environment bindings are kernel-checked. The
small-int table lookup is now an internal Clight function with a proved
address result. The certificate kernel-binds all three fast-program and five
generic-program external declarations to their exact CompCert external
signatures. The fast boxer's allocation miss deoptimizes without raising, and
the selected generic path's later NULL is projected to the Python
`MemoryError` observation. Every observation is computed from an actual
Clight return bound to its execution outcome; the former broad functional
model and caller-provided action contracts are absent. A content-bound source
profile checks the common small-int,
freelist, malloc, object-initialization, and payload-write paths, the small and
medium range constants, the long-tag construction, and the two different
failure effects. Canonical Clight classifier definitions additionally fix the
two range computations, and four reflexive kernel theorems identify both
generated programs' classifier ASTs with those definitions; classifier
predicates are no longer instance fields. Canonical Clight proofs now
establish each internal boxer result contract from the Clight-proved
small-table provider, automatically proved medium and two-digit large writers, and the
internal large boxer. Consequently `_PyLong_FromLarge` is not a human semantic
contract; its guard-reachable result meaning follows from its allocation,
stores, and return in Clight. The small provider likewise has no generated
State contract: Clight proves its table-index address result, and a fail-closed
receipt checks the actual `get_small_int` expression and all `-5..1024`
initializer entries. Pointer-to-`uintptr_t` projection is discharged from
Clight cast evaluation after normalization. The tagged `_PyStackRef` boundary
is now discharged by a typed observation quotient. Stock CompCert keeps a cast
pointer as `Vptr` and cannot directly evaluate `pointer | Py_TAG_REFCNT`, so
the quotient retains the CompCert pointer and the ownership bit separately.
The common Rocq theorem erases only the latter. A fail-closed source profile
checks the configured 64-bit GIL definitions of `Borrow`, `StealMortal`,
`Steal`, `IsNull`, and `AsPyObjectBorrow`, including the immortality/tag-bit
identity.

External allocation is modeled using an explicit resource-abstraction policy.
The selected generic meaning is the set of value-or-resource-error outcomes
admitted by its C-derived contract. The common theorem
`compact_binary_resource_abstracted_dispatch_contract` proves that every
concrete fast-plus-fallback result belongs to that set, using only the fast and
guard-reachable generic C contracts and their independently recovered
operation agreement. No three-run allocator-coupling premise appears in the
generated State. Values, `MemoryError`, stack arity, and control flow remain
observable; only the environment's choice of which allocation attempt fails
is abstracted.

The source receipt also establishes why stronger per-run equality is not
derivable unconditionally: `PyObject_Malloc` calls the mutable
`_PyObject.malloc` callback, and `PyMem_SetAllocator` can replace that callback
for `PYMEM_DOMAIN_OBJ`. A stateful callback may fail once and then succeed.
Rocq formalizes the resulting three-run counterexample: fast returns fallback,
generic after fallback returns a value, and direct generic returns the
allocation error. All individual action contracts hold, but conditional
per-run equality does not. That stronger profile therefore requires allocator
failure stability or a C fix; the generator reports it separately instead of
synthesizing the property from a function name.

The generated State now contains three concrete Clight execution witnesses.
Direct generic execution is indexed by the same initial C memory as fast
execution, while fallback generic execution is indexed by the fast execution's
final C memory. Common kernel lemmas consume those executions and derive the
three observations and action contracts; the former caller-supplied action
contracts and three run-specific model-adequacy fields have been removed.
The common tagged-stackref observation-normalization theorem is generated and
consumed automatically. Clight itself proves pointer projection. Canonical
Clight body theorems derive
the internal boxer contracts, and
kernel-checked lifting lemmas use the concrete global-environment bindings to
derive function lookup, argument evaluation, `eval_funcall`, return casts, and
destination-temporary updates for both the named and direct-expression call
forms;
there is no universally quantified abstract boxer-model adequacy record and no
per-execution boxer specification. Execution witnesses are conditional on the
extracted guard being true. Moreover, the compact generic primitive receipt
content-binds only the `_PyLong_BothAreCompact` true block, rather than the
whole `long_add`, `long_sub`, or `long_mul` function. Consequently unrelated
false-branch changes neither enter Clight nor invalidate the proof; behavior
outside the specialization domain remains opaque.

The Python-frame `CALL` proof uses the same residualization principle on a
stateful generic opcode. Source analysis first discovers `_DO_CALL` as a
component of the generic `CALL` macro. It then selects the unique true branch
whose effects include frame entry and inlined-frame dispatch, and content-binds
only the dataflow-closed lines leading to that terminal dispatch. The later
instrumented-vectorcall fallback is outside this slice. As a mutation test, we
replace that fallback call with an unknown function spelling: construction and
all selected semantic, interprocedural, and content hashes remain unchanged.
In contrast, removing the version clear that dominates a mutation of an
installer-observed function field is rejected as an unclassified mutation.

From the selected installer, guard, and invalidation effects, the bridge
constructs a small C quotient for version-cache installation, clearing, and
fast/generic equality tests. CompCert proves its lifecycle implication and the
generated specialization theorem consumes that result rather than a
handwritten cache helper contract. For direct and bound-method exact-arity
calls on the current source, extraction
then follows the installer parameter classifier, runtime exact-arity,
stack-space, recursion and PEP 523 guards, both frame providers,
`initialize_locals`, the shared frame initializer, checked stack allocation,
inline dispatch and recursive entry. These effects synthesize an observable
frame-transfer quotient containing callable/self/ordered arguments, frame
base and links, caller stack consumption, return offset, recursion,
exception/outcome, trace, temporaries and memory. CompCert proves the distinct
fast and selected-generic Clight bodies observationally equivalent. Thus
`CALL_PY_EXACT_ARGS` consumes two source-derived certificates and no reviewed
frame/helper contract; changing its positional copy to `args[j + 1]` is a
negative mutation. `CALL_BOUND_METHOD_EXACT_ARGS` uses the same certificates
after two additional source atoms establish agreement between the specialized
and generic `PyMethod_Type` expansions into `im_func` and `im_self`; mutating
the generic function-field read is rejected. General-arity routes are handled
without interpreting their substantially larger argument binder: source
extraction establishes that fast and selected-generic routes call the same
`_PyEvalFramePushAndInit` provider with the same normalized inputs, and the
Clight relation retains the provider's complete trace, temporaries, final
memory, returned frame, exception state and outcome. Thus allocation and
argument-binding failures are included automatically, with no manually stated
general-frame helper contract. The direct/bound exact and general proofs both
kernel-check for the current explicit-input macros and CPython 3.14's implicit
generated-stack boundary. This is not yet a closed theorem about all raw
CPython heaps. The former cache-history premise and independent frame memory
have been removed: the Rocq input now carries a typed cache state containing
the generated quotient's actual CompCert memory, blocks, offsets, and checked
loads. Name-independent `exec_stmt` lemmas prove that the source-derived
installer and clear-before-mutation Clight bodies construct the two reachable
states, and a range-sensitive theorem equates the logical version guard with
equality of the two heap loads. The frame relation executes in that same
memory. What remains is a lower-level adequacy theorem from every relevant raw
CPython struct-heap execution to the generated quotient. The relation-valued
top theorem is kernel-checked pointwise as
equality of execution-observation membership. The CRIS lift represents each
relation as a function from `State * CObservation` to `unit` that first
`guarantee`s membership. Thus termination of the exported function is exactly
membership in the execution set. Pointwise `iff` is sufficient to simulate
the specialized query by the generic query, after which CRIS's common
`main_adequacy` lemma yields rule-local `ctx_refines`. This avoids both
function equality and an added propositional-extensionality assumption.

The complementary non-Python construction does not bind the whole generic
`_DO_CALL` body. It selects the false edge of the discovered Python-frame
predicate and retains only its dataflow-closed prefix and vectorcall
fallthrough. Path selection is explicit evidence rather than an extractor
convention: `(condition, false)` is included in both semantic and
interprocedural hashes. Since a specialized opcode deoptimizes to `CALL`, not
`INSTRUMENTED_CALL`, the monitoring selector is residualized to false as well.
This excludes the explicit monitoring subtree in CPython 3.14 and records the
equivalent false argument at the newer instrumentation-helper call site.
Mutations to either selected predicate or the vectorcall fallthrough therefore
invalidate construction, whereas changes confined to the unselected
Python-frame or monitoring bodies do not enter the receipt.

On the current retained-stackref dialect, the prover additionally discharges
both semantic frontiers produced by this construction. It expands the direct
`_Py_VectorCall_StackRefSteal` body and the instrumentation-capable generic
helper, removes only the source-selected false `call_instrumentation` branch,
and checks that the residual normalized C bodies coincide. This establishes a
shared opaque vectorcall core without giving it a Python denotation. The
generated fast Clight body records optional-self pointer/count adjustment,
result or exception, and the final periodic observation. The generic Clight
body places all unselected routes behind a constant-false branch and executes
the same selected body. CompCert's big-step statement relation therefore
retains external trace, temporary environment, final memory and outcome while
Rocq's common false-branch lemma proves agreement. The generated
`conditional-dispatch-refinement` imports this certificate directly; its proof
plan has one source-derived CompCert requirement, no reviewed vectorcall or
periodic requirement, and an empty helper catalog. Supporting the older
consuming-stackref realization requires a second source normalization profile
but not a new proof schema.

Exact-C-function CALLs use the same selected-path principle. Starting at the
false Python-frame and false monitoring predicates, the extractor follows only
reviewed source-local or generic-call edges until it finds a dispatcher whose
callee reads type vectorcall state. This structural rule covers both CPython
3.14's direct `PyObject_Vectorcall` entry and the newer stack-reference wrapper
without a version- or helper-name case. The exact-type guard is resolved to
`PyCFunction_Type`; the excluded frame type is resolved to `PyFunction_Type`;
and the constructor switch arm selected by the extracted flags identifies the
matching native wrapper. The resulting observable IR contains the native
entry point, `self`, argument vector, positional arity, and keyword names, plus
content hashes for eleven source slices, including recursion entry/restore and
function-result validation. A generated Clight quotient treats the extension
function as opaque and proves that fast and selected-generic routes
present the same payload. Its route certificate additionally checks distinct
type globals and distinct generic/instrumented opcode values.

Independently, the extractor checks that both macros end in the same periodic
uop (`_CHECK_PERIODIC_AT_END` in the current source and `_CHECK_PERIODIC` in
3.14), recovers that uop's pre-effects and opaque provider, and CompCert proves
equal return/error code, trace, temporary environment, final memory, and
statement outcome. The top Rocq theorem consumes both certificates while its
generic definition remains independently modeled generic vectorcall. The old
single handwritten direct-helper/vectorcall agreement premise is therefore
removed. The remaining boundary is not a helper denotation: generic
vectorcall alone performs recursion entry/restore and function-result
validation. Their concrete C expressions are automatically normalized into
the typed conditions `recursion-entry-success` and
`native-result-error-coherence`; the conditions and their source-role hashes
become content-addressed proof requirements rather than reviewed contracts.
They remain explicit theorem-domain premises because the exact-C-function
type/flags guard does not imply recursion success. A second pair of generated
Clight functions projects both routes to the typed admissible residual outcome
`(native_result, error_is_set)`, and Rocq proves their execution-observation
relation equal. This certificate discharges equality of the residual quotient
under the extracted domain; it deliberately does not claim that the guard
establishes that domain. The strict current-source audit therefore reports
five derived contracts, zero selected trusted contracts, and a kernel-checked
top proof. The logical
model indexes opaque native behavior by calling convention, proves refinement
when the guard makes the fast and generic payloads coincide, and proves a
closed recursion-exhaustion counterexample when only the runtime type/flags
guards are assumed.

`CALL_LEN` demonstrates the same construction for a fixed-purpose callable
whose fast and generic source use different surface functions. The extractor
does not infer semantics from the names `PyObject_Length`, `PyObject_Size`,
`builtin_len`, or `PyLong_FromSsize_t`. It structurally follows the installed
`len` selector through the builtin method table, module initialization, and
`callable_cache.len` write; verifies that `PyObject_Length` is a direct alias
of the common size provider; and checks on both sides the same length
temporary, negative exit, boxer input, and NULL exit. The generated Clight
program retains two independent functions that call the common provider and
boxer as opaque externals. A relational certificate proves equality of the
observable return/error code, trace, temporaries, and memory, while a second
certificate covers the source-normalized recursion/result residuals. The
generic Rocq transition is not rewritten to the fast transition under the
guard. `FixedLenSourceCheckedRefinement` retains both exact Clight proofs and
the parametric Outcome refinement in one kernel object; the public refinement
is projected from that object instead of dropping the receipts as unused
premises. This replaces the reviewed whole `_CALL_LEN` transition with
source-derived evidence. Two distinct assumptions remain visible: the
source-to-runtime adequacy of the cached builtin object and quiescence of the
generic periodic suffix. Current CPython and the held-out 3.14
consuming-stackref form share a semantic IR hash but carry different
source-binding hashes, and both final theorems kernel-check.

The three exact builtin one-argument calls exercise a related case in which
the generic operation is reached through a type-selected vectorcall provider.
The extractor joins `specialize_class_call`'s immutable exact-type and
one-argument facts with the runtime callable/null guards, reads the selected
type's `tp_vectorcall` initializer, and follows only that provider. The three
source shapes normalize to a direct type projection (`CALL_TYPE_1`), a direct
opaque unary provider (`CALL_STR_1`), or an exact-type constructor followed by
the same opaque unary provider (`CALL_TUPLE_1`). Provider spellings never
receive Python denotations. The Clight quotient instead proves that fast and
selected-generic functions apply one common opaque observation to argument
zero and agree on the source-normalized result/error residual. The Rocq
generic transition is independently defined, not rewritten to the fast path.
The final fast-stage certificate is a `OneArgSourceCheckedRefinement` whose
fields retain both exact Clight relations and the parametric Outcome
refinement. The public refinement is projected from this record; the source
receipts are therefore dependencies of the top theorem rather than unused
premises. STR and TUPLE close with three source-derived requirements each;
TYPE retains only generic-periodic quiescence as a context frontier. Current
CPython and held-out 3.14 produce equal semantic hashes but different
source-binding hashes, and all six final `.vo` files pass. Coqtail replay of
the current STR artifact reaches EOF without open, shelved, or given-up goals.
Its top theorem depends on the expected CompCert execution semantics but on no
handwritten one-argument helper contract.

The implementation additionally checks receipt consumption as a separate
proof-generation invariant. A kernel-checked provider and a kernel-checked
specialization theorem are insufficient if they are independent. For each
source-shape capability, the generator declares the semantic Clight terminals
that must justify the observable refinement. A declaration-graph analysis
then starts at the public dispatch theorem and finds a path through generated
Rocq definitions and lemmas to every exact `(certificate module, theorem)`
terminal. This is intentionally capability-level: for example, iterator
specializations require the guard-selected projection theorem, whereas an
exact frame CALL requires the frame projection and the reachable cache
lifecycle/heap theorems. Generic branches unreachable under the extracted
guard create no terminal. The check rejects unknown capabilities, missing
imports, local shadowing, and textual occurrences in comments or strings,
then records the paths alongside the final kernel artifact. Consequently the
current 37-provider audit establishes not only that each Clight `.vo` exists,
but that the final observable-refinement theorem consumes its selected C
evidence.

`CALL_BUILTIN_O` provides a cross-version test of whether this construction is
semantic rather than tied to one leaf layout. In CPython 3.14.6 the relevant
guard is an action-local prefix; in the audited 3.16 source the callable and
recursion guards are separate macro members. The source lowerer first proves
that each specialization-guard exit occurs before the native action and only
then canonicalizes both layouts as a guard prefix. Consequently the source
witnesses differ, while both produce MacroEffectIR semantic hash
`7beda75681d710d9033016e9371e85bb354292d6553903fc12cda5dfe6ac31ee`,
select `call.exact-cfunction-fastcall.v1`, and kernel-check with five derived
requirements and no reviewed contract. This experiment also marks the
generic-program boundary precisely: only the vectorcall route selected under
the extracted guard and its recursion/result observation conditions are
translated to Clight. The other generic `CALL` branches are intentionally
opaque and do not affect the semantic receipt.

Exact method descriptors test whether this construction generalizes beyond
`PyCFunction_Type`. The extractor starts from
`specialize_method_descriptor`, follows the unique flags arm selected by the
guard, and records exact descriptor and receiver types, receiver position,
native `ml_meth` entry point, argument/keyword payload, descriptor-result
validation, recursion/result conditions, and the common periodic suffix. The
same observation builder covers `FAST`, `FAST_WITH_KEYWORDS`, `NOARGS`, and
`O`; it does not select a schema by any of those opcode names. Each proof has
six source-derived requirements and no helper or reviewed contract. All four
current routes and a held-out CPython 3.14 consuming `FAST` route kernel-check.
Because descriptor validation is an additional generic-side condition, its
contract IDs are capability-scoped separately from exact-C-function evidence;
sharing the lowerer does not merge their theorem domains. As with
`CALL_BUILTIN_O`, only the guard-selected generic path is compiled.

Iterator lowering demonstrates the same principle for stateful-looking
operations. For exact lists and tuples, the guard identifies the concrete
type; source analysis follows that initializer's `_tp_iteritem` field to the
provider before constructing the selected observation. LIST additionally has
duplicate provider definitions in mutually exclusive GIL/free-threaded source
arms. Configured preprocessing selects the live body, source line markers bind
it back to one raw region, and the receipt records the build flags,
preprocessor identity, source unit, and preprocessed translation. The current
sequential proof accepts the GIL bounds/read/new-reference shape and rejects
the free-threaded atomic/retry shape rather than erasing its concurrency
effects. For
`FOR_ITER_RANGE`, the exact guard likewise selects the type initializer, but
the relevant slot is `tp_iternext`. The configured provider is required to
perform the same `start/step/len` transition and `PyLong_FromLong` call as the
fast macro. Rather than assuming allocation success or assigning a Python
integer denotation to that helper, a source-derived control receipt follows
all NULL-producing boxing arms through `PyErr_NoMemory`, the last-resort
MemoryError object, the `tstate->current_exception` write, and the generic
`_PyErr_Occurred` test. The resulting Clight quotient observes the returned
object, updated range state, yield/exhaustion/error control, trace, and memory.
Thus the former range-step and allocation-success contracts disappear while
the independent producer/type-slot stability premise remains.

For
`FOR_ITER_VIRTUAL`, the provider is intentionally not assigned a Python
denotation: both the fast uop and the guard-selected generic branch invoke the
same dynamic slot, so CompCert proves their trace, memory, item/index,
control, and yield/exhaustion/error observations equal while leaving the
unselected generic routes opaque. In both cases the producer/type-slot
stability premise remains explicit. The latter removes the handwritten
`FOR_ITER_VIRTUAL` uop contract without pretending that an arbitrary slot
implementation has been understood.

#### Observation quotient for in-place Unicode addition

`BINARY_OP_INPLACE_ADD_UNICODE` demonstrates why the proof target cannot be
raw C-memory equality. Under the installed exact-string and following-local-
store conditions, the fast action calls `PyUnicode_Append`, whereas the
guard-selected `NB_ADD`/`NB_INPLACE_ADD` generic route reaches
`PyUnicode_Concat`. Append may reuse or resize its left allocation; concat may
allocate a fresh result. These choices are Python-internal after the following
`STORE_FAST`, provided the published value and observable exceptional control
agree.

The extractor therefore lowers the two C bodies independently. For concat it
checks the empty-string shortcuts, length/overflow calculation, allocation,
and the two ordered copies. For append it additionally follows
`unicode_resize`, `resize_copy`, `_PyUnicode_ResizeCompact`, `resize_inplace`,
`_PyUnicode_FastCopyCharacters`, `_copy_characters`, and
`_PyUnicode_IsModifiable` to establish that either the retained prefix is
extended at `left_len` or a fresh `left || right` buffer is installed. The
macro receipt separately binds the two exact-string guards, local-alias guard,
installer-selected following `STORE_FAST`, the two numeric selectors, and the
executed generated fast, generic, and store targets. It parses no generic
branch outside that guard-selected route.

Both paths then produce the same typed post-store observation: logical
segments `left || right`, target-local publication, success stack delta
`-2`, instruction delta `+2`, deterministic `OverflowError`, and a
resource-abstracted `MemoryError` alternative for a nonempty operation. The
observer intentionally erases result address, resize-versus-copy strategy,
refcount order, and stack/local payload after an error edge. Resource failure
is not stored in the input state: each outcome existentially chooses success
or `MemoryError`, and the fast and selected-generic executions are related
under that same choice. The final Clight temporary environments are also
existential witnesses inside the execution relation, rather than fields of
the observation. The resource witness is an inductive outcome whose code is
the same code proved for the generated external-callback classifier, not an
arbitrary integer. Consequently resource and strategy temporaries cannot
leak through the quotient, while trace, final memory, and statement outcome
remain observable. CompCert compiles
two generated observation actions that deliberately remain syntactically
different. The fast Clight body contains the append-only strategy
early-return; the generic Clight body does not. More importantly, the
overflow relation and result-length operator are parsed independently from
each raw helper into `UnicodeLengthProjectionIR`. The Python extractor accepts
the supported operator grammar without deciding that either helper implements
concatenation. A third generated function is the canonical observation
`left_length + right_length` with the canonical overflow test. A reusable
Rocq big-step lemma proves fast equivalent to canonical for the source-derived
Boolean strategy value; a second theorem proves generic and canonical Clight
functions identical. Mutating the result operator or overflow relation in
either raw helper is therefore accepted into typed IR and valid C/Clight, but
rejected by the corresponding Rocq certificate. The derived fast--generic
relation is consumed by the common conditional-dispatch schema.
The explicit copy calls are compiled rather than equated by the extractor as
well. `UnicodeSegmentProjectionIR` records the destination offset, source
offset, and count of each logical left/right segment for append's in-place and
allocation arms and concat's allocation arm. A separate fast layout observer
retains the append strategy branch; generic and canonical layout observers do
not. Rocq proves fast-layout equivalent to canonical and generic-layout equal
to canonical. The generated opcode `Outcome` conjoins the ordinary
result/control execution with this layout execution, preventing the layout
certificate from becoming unused metadata. Mutations of any of the three
right-copy destinations are accepted through parsing and C translation but
rejected by the layout certificate.
The configured conversion kernel is checked independently as well. The
extractor content-binds `_PyUnicode_CONVERT_BYTES` from its defining header and
records the four unrolled destination/source lanes, source and destination
advances, tail increments, widening kind pairs, and the same-kind `memcpy`
offset/count expressions in `UnicodeCopyKernelIR`. Source-derived and canonical
kernel observers are separately emitted to C and translated to Clight. Their
execution agreement is conjoined with result/control and segment-layout
execution in the opcode `Outcome`. A lane permutation therefore survives the
typed extractor and C translation but makes the Rocq identity and execution
certificate fail. This removes the former token-presence justification; it
does not by itself identify CPython object-data pointers with the abstract
logical sequence.
The source compiler additionally emits six typed character-cell functions for
all supported source/destination kind pairs. Each cell contains a real C
pointer read and write. A single family-independent Rocq theorem derives the
Clight big-step execution from CompCert `Mem.load`, `sem_cast`, and
`Mem.store`; generated lemmas instantiate it for `1→1`, `2→2`, `4→4`, `1→2`,
`1→4`, and `2→4`. A runtime kind-pair selector chooses the source and
canonical cell functions. Their trace, final memory, and outcome form an
additional conjunct of the opcode observation, while dependent `State` fields
provide the source/destination pointer bindings and concrete load/store
judgments. Thus the typed cell execution is both non-vacuous and consumed by
the final refinement theorem. A valid-C mutation from `*to = *from` to
`*to = *from + 1` is rejected by Rocq. The source compiler also emits one
complete four-assignment C iteration for every widening pair (`1→2`, `1→4`,
and `2→4`). The assignment order and every source lane come from the extracted
`lane_map`; canonical functions are generated independently. Each function
takes only one source and one destination base pointer and retains C array
indexing. Its Clight body consequently computes every lane address with
pointer `Oadd`. A common indexed-cell theorem consumes CompCert
`sem_binary_operation`, `Mem.load`, `sem_cast`, and `Mem.store`; the composition
theorem chains four such executions through the intermediate memories. The
pointer-add equation itself is discharged by definitional computation, so the
generated precondition contains only two base-pointer bindings plus the actual
loads and stores at `sizeof(kind) * index` offsets. The four-lane trace, final
memory, and statement outcome are consumed as a fifth conjunct of the opcode
observation.
Consequently the valid-C lane mutation `to[1] = from[2]` now fails because it
changes the actual Clight memory program, not merely a shape checksum.
The next projection removes those two data pointers from the relational
interface. The extractor recognizes the configured 64-bit, GIL-enabled
`PyObject` prefix, Unicode state bit fields, `PyASCIIObject`,
`PyCompactUnicodeObject`, `PyUnicodeObject`, and the three branches of
`_PyUnicode_DATA` directly from CPython headers and `pyconfig.h`. It renders a
CompCert-readable structural copy of those declarations. Object-level
four-lane functions start from `to_object` and `from_object`, load
`state.compact` and `state.ascii`, compute the compact buffer by structure
pointer addition or load the non-compact `data.any` pointer, and then perform
the indexed copies. Source and canonical functions are translated separately;
their Clight execution relation is a sixth observation conjunct. The generated
state binds the two object pointers rather than postulating object-to-buffer
semantics. Header mutations to a bit-field width or the `data.any` selector
fail the structural lowerer, and lane mutations fail the Clight relation.
The compiler also emits the complete widening conversion rather than stopping
at that representative iteration. Its parameters retain `from_start`,
`to_start`, and `how_many`; the first C `while` executes the extracted four
lane assignments and pointer advances up to the rounded-down end, and the
second `while` executes the extracted one-cell tail advances. Source and
canonical complete-loop bodies are independently translated and related for
arbitrary terminating executions. The generated low-level precondition is an
inductive memory trace: every unrolled step carries four CompCert
`Mem.load`/`Mem.store` pairs plus the condition and pointer advances, and every
tail step carries one load/store pair plus its advances. A common theorem
derives the actual two-`while` Clight `exec_stmt` from this trace. Its trace,
memory, and outcome are the seventh observation conjunct. Thus loop and tail
coverage comes from CompCert's semantics of the actual generated control
flow, not a whole-loop execution premise or handwritten helper contract.
The source-selected same-kind path is compiled separately at the object level.
It reads `state.kind` and the three-way data-address route from each object,
retains only the `from_kind == to_kind` arm, and calls variable-length
`memcpy` with the destination, source, and byte-count factors extracted from
`_copy_characters`. CompCert emits an `EF_external "memcpy"` global and keeps
the external call inside the concrete Clight statement. Rather than assigning
that library function a handwritten Python denotation, the certificate proves
source/canonical statement-execution agreement for the same global
environment. The call's trace, final memory, and outcome are the eighth
observation conjunct. A valid-C mutation of the destination factor is accepted
by Clight but rejected by the generated identity/execution theorem.
The library effect itself remains parameterized by CompCert's
`external_functions_sem`; this removes a handwritten Unicode helper contract,
but does not claim to verify the implementation of the platform `memcpy`.
Consequently this path selects no handwritten
`PyUnicode_Append`/`PyUnicode_Concat` contract and does not obtain its result
from an identical-body reflexivity proof. The remaining trust boundary is the
deep buffer-effect portion of the source-to-observation lowering checker: the
configured-profile ABI bridge is now automatic on both sides. A generated
translation unit includes the build's real `Python.h`, checks retained object
sizes and member offsets with `_Static_assert`, and executes independent
endianness/bit-field mask checks. It is compiled by the `CC` selected from the
configured CPython `Makefile`; the receipt hashes the relevant headers,
configuration, compiler, probe, executable, and layout IR. Separately, the
Rocq certificate computes the generated Clight composite environment and
proves all corresponding `Ctypes.sizeof`, `field_offset`,
`union_field_offset`, and `Bits` equations by reduction. The generated
specialization makes the host receipt and Clight adequacy theorem a concrete
fast-path precondition, so the final dispatch-refinement theorem consumes
both. This establishes the recognized 64-bit, little-endian, GIL-enabled,
non-`Py_TRACE_REFS` profile; unrecognized profiles fail closed.
The generated certificate now consumes non-vacuous object-route and
per-iteration memory premises. The remaining deep buffer boundary is to derive
those premises plus the classifier's concrete callback execution from one
complete CPython heap invariant. Proving libc's byte-preservation behavior is
a separate whole-runtime adequacy obligation; it is not a premise of the
guarded fast/generic relational theorem and is not a requirement that two
independent allocator runs make the same choice. The implementation makes
this separation explicit. `UnicodeResizeAllocatorIR`
is extracted from `_PyUnicode_ResizeCompact`, `resize_inplace`,
`PyObject_Realloc`, the configured `_PyObject_Realloc` provider,
`pymalloc_realloc`, `PyMem_RawRealloc`, `_PyMem_RawRealloc`, and the
allocator-replacement API. It closes the source control classification (NULL
plus `PyErr_NoMemory`, or success updates), separates pymalloc's same-block
and allocate/`memcpy`/free routes, and follows the default raw route to the
platform `realloc` leaf. A common Rocq lemma derives `Scall (Some result)` from
CompCert's `external_call` while retaining the returned pointer. A generated
classifier invokes that source-bound callback and kernel-proves both result
branches: valid non-NULL returns map to `UnicodeResourceSuccess`, while NULL
maps to `UnicodeResourceMemoryError`. Source extraction fixes the external
function, arguments, initial memory, and observed trace for both guarded
paths. The fast and selected-generic observation relations reuse one exact
`external_call` and compiled-classifier execution witness, including its
return value and final memory, rather than interpreting or independently
rerunning the allocator. The final observation therefore uses the same
inductive outcome and exact compiled classifier execution without a per-state
prefix capability, old-prefix load, or per-helper resize contract. Raw classifier
environments, temporaries, callback traces, addresses, and private final
memories remain existentially hidden by the declared resource quotient.
The common library retains `unicode_realloc_prefix_capability` only as an
optional predicate for a future whole-heap/libc adequacy theorem. CompCert
does not infer that unary property from the symbol name, and conditional
refinement no longer assumes it.
Length/overflow,
explicit top-level segment layout, configured copy-lane/advance shape,
single-cell and one-unrolled-iteration CompCert memory execution,
object-level `PyUnicode_DATA` branch/pointer execution, complete widening
loop/tail execution, same-kind `memcpy` external-call execution,
configured-host/Clight layout adequacy, and private Clight temporaries are no
longer part of that informal boundary.

### Step 4: Synthesize the proof instance

EffectIR determines both the concrete transitions and the lower proof
obligations needed by this specialization. In the core
Guard--Action--Cleanup fragment, the generated obligations are:

```text
guard-sufficiency
  the extracted guard entails the action domain recovered from a checked C
  certificate or, at an explicit remaining frontier, a reviewed atomic model

fast-generic-agreement
  the source-derived or explicitly reviewed action followed by extracted
  cleanup agrees with the guard-selected generic operation and has the same
  observable transition

effect-free-deopt
  a failing guard occurs before the action and cleanup, so fallback observes
  the original state
```

The generator does not create a new top-level theorem for each opcode.
Instead, it instantiates one pre-proved conditional-dispatch schema:

```text
conditional-dispatch-refinement
  <- guard-sufficiency
  <- fast-generic-agreement
  <- effect-free-deopt
```

The extracted guard supplies `G`; the compiled action and sequential cleanup
supply `F`;
the family and guard-directed generic evidence supply `Gen`; and the
guard-exit prefix supplies `D`. Source evidence, reviewed common contracts,
generated Clight observation theorems, and existing Rocq lemmas discharge the
selected lower obligations. Once all three middle-stage premises are
available, the common schema yields the final refinement theorem.

The axiom audit also separates this relational result from a full C-runtime
model. The common CompCert theorem depends on CompCert's
`external_functions_sem` and `inline_assembly_sem` parameters, in addition to
standard logic axioms. They describe CompCert's external-call boundary and
are reported as TCB entries; they are not silently reclassified as proved
CPython helper contracts.

### Algorithm summary

```text
ExtractAndSynthesize(CPython source):
    analysis <- CPythonCasesGenerator(source)

    for each specialized member M in analysis.families:
        F   <- family containing M
        seq <- expand macro(M)

        (guards, action, cleanup) <- classify(seq)
        rule <- RuleIR(M, F, guards, action, cleanup)

        guard_effects <- lower each guard using reviewed contracts
        if fast and guarded generic wrappers call the same C leaf:
            pair_ast    <- clightgen(both exact wrapper statements)
            c_relation  <- kernel-check equal C execution observations
            action_effects <- lower using c_relation, leaving leaf opaque
        else if action and guarded generic path fit a supported C fragment:
            fast_ast    <- clightgen(exact fast helper body)
            generic_ast <- clightgen(exact guard-selected generic branch)
            c_contract  <- kernel-check result-or-fallback observations and
                           C-operation agreement
            action_effects <- lower the action using c_contract
        else if distinct fast/generic C states fit a common observer:
            fast_obs    <- source-lower(fast path, observer)
            generic_obs <- source-lower(guard-selected generic path, observer)
            require semantic_hash(fast_obs) = semantic_hash(generic_obs)
            pair_ast    <- clightgen(render(fast_obs), render(generic_obs))
            c_relation  <- kernel-check equal observation executions
            action_effects <- lower using c_relation
        else:
            action_effects <- lower the action using a reviewed contract
        cleanup_effects <- lower each cleanup from its stack signature

        effects <- compose in source order(
            guard_effects,
            action_effects,
            cleanup_effects)

        obligations <- select obligations required by effects
        proof        <- instantiate the common proof schema(
            effects, obligations)

        emit proof, or fail closed if any required contract is missing
```

The generic side is residualized before its observation is compiled. This is
implemented once in `SourceEffectIR`, rather than by a SEND- or CALL-specific
source matcher. A typed `GuardSelectedBranchQuery` supplies a branch direction,
the atomic capabilities required below that direction, capabilities required
or forbidden in the complete retained slice, a prefix policy, and whether the
source interval must be contiguous. It contains no specialized-opcode, helper,
provider-function, or source-line matcher. An optional generic instruction
join key is used only to evaluate an `opcode == TARGET` expression that must
already occur in the selected source. Let `b` be the unique branch whose
selected descendants contain the demanded capabilities. For the contiguous
macro-prefix policy the retained generic slice is

```text
GenericSlice(b) = unconditioned prefix feeding b
                ++ true-descendant effects of b
```

and is accepted only when the selected source span contains no effect from a
different branch. A second prefix policy retains pre-branch condition
evaluation and may content-bind discontiguous spans. Def-use closure adds
producers required by those retained effects; selected call-graph edges are
recomputed from the closed slice, so it does not add later fallback branches.
The explicit `(condition, direction)` predicate is included in the evidence
identity.

For an implicit complementary fallthrough, the opposite branch descendants
must contain the configured terminal capabilities. Those descendants are
removed and the common prefix plus following effects are retained. Any
source-present `opcode == TARGET` branch or reviewed-effect argument is then
residualized by comparison with the generic instruction join key. Missing
selector evidence, a missing terminal capability, or a selected effect pulled
back by def-use closure rejects the candidate.

For repaired `SEND_GEN`, this yields the receiver/guard prefix and
generator-frame entry through
`DISPATCH_INLINED`, while the later virtual and ordinary iterator routes stay
opaque. The receipt hashes the ordered typed effects, not the enclosing
generic opcode body. Thus changing an unselected route preserves the receipt,
whereas deleting or reordering a selected observable effect invalidates it.
Target-directed construction applies the same restriction one stage earlier:
when proving `SEND_GEN`, it builds only that installed member and discovers
the generic generator branch by its checked-frame capabilities. It does not
require a semantic profile for sibling virtual or iterator branches.
Python-frame `CALL` instantiates the same SourceEffectIR query with
`frame-entry` and `checked-frame-dispatch`; its later vectorcall fallback is
likewise outside all semantic, content, and interprocedural hashes. Regression
tests mutate each family's unselected fallback to an unknown helper while the
selected receipt remains unchanged, and delete a selected effect to ensure
that extraction fails closed.

The key distinction is that RuleIR records the unfolded source recipe, whereas
EffectIR states the typed semantic effects of that recipe. Proof synthesis
operates only after this distinction has been made: source structure selects
and composes effects, while either reviewed common contracts or checked
source-to-Clight certificates justify atomic native operations.

### Current strict observable audit

On the audited CPython 3.16 checkout, extraction finds all 91 specialized
members. Thirty-seven rules fit a source-to-Clight observation capability and
all 37 CompCert/Rocq provider certificates kernel-check. Twenty-nine of those
rules select only source-derived requirements. Eight retain explicit context
frontiers: six iterator/truth rules, `CALL_LEN`, and `CALL_TYPE_1`. Across the
entire inventory, 90 rules select a unique proof schema, 89 final theorems
close, `FOR_ITER_GEN` remains an open obligation, and `SEND_GEN` remains
unsupported. The latter two fail closed because their source reaches
`_PUSH_FRAME` without the recursion guard present on the generic route.

The TCB inventory contains 252 selected requirements: 82 source-derived, 53
reviewed whole-transition meanings, and 117 reviewed state frontiers. It
selects no reviewed helper or miscellaneous contract. Thus the experiment
does not claim that 37/91 rules are the only proved rules, nor that all 91 are
source-derived: 89 top theorems close, while 61 plans still consume some
reviewed semantics. Relative to the immediately preceding `CALL_LEN` audit,
the exact builtin one-argument slice removes three reviewed whole-transition
meanings and two reviewed state frontiers, adds nine source-derived
requirements, and leaves TYPE's periodic frontier explicit. The total reviewed
count falls from 175 to 170. The content-bound inventory ID is
`1dd32fb3e6aab3907b246aba2d587de0dc5654d8cdfbeb32b9f0aca36429f58f`
and the bound run ID is
`734b0bf700f6756377ad25a6ea7c07dd6c4ba0cff61ce2236e5c6f3c9bb4135a`.

## Evidence for performance impact

### What can safely be claimed

- PEP 659 describes specialization as the most important interpreter
  optimization both directly and as an enabler of later optimizations. Its
  experiments report specialization-related speedups in the 10--60% range,
  depending on the benchmark [1].
- The complete Python 3.11 release is 25% faster than 3.10 on average over
  `pyperformance`, with individual workloads ranging from 10% to 60% [2].
- The official 3.11 report attributes operation-level improvements of up to:
  - 10% for specialized binary operations;
  - 10--25% for subscript loads and stores;
  - 20% for common calls;
  - 10--20% for method loading;
  - 8% for sequence unpacking;
  - 2% across `pyperformance` for attribute stores [2].
- Python 3.14 enabled the specializing adaptive interpreter in free-threaded
  builds and identifies it, together with other optimizations, as a major part
  of reducing the free-threaded single-thread penalty [11]. This is evidence
  of continued deployment, not an isolated measure of its speedup.

### Claims to avoid

- Do **not** write that specialization alone made Python 3.11 25% faster. The
  25% result includes several Faster CPython changes.
- Do **not** add the per-operation percentages. They are separate "up to"
  measurements under different workloads.
- Do **not** claim that all Python programs benefit equally. I/O-bound programs
  and programs dominated by native extensions may see little benefit [2].
- "The largest source of speedup" is supportable only when scoped to the
  interpreter optimization described by PEP 659. "The only source" is false.

## Evidence that the area remains active

### Specialized inventory by CPython version

The following counts come from the `_specializations` metadata shipped at
each CPython tag. "Members" counts specialized family members, not generic or
pseudo-opcodes.

| CPython version | Families | Specialized members |
| --- | ---: | ---: |
| 3.11.0 | 17 | 71 |
| 3.12.0 | 15 | 64 |
| 3.13.0 | 15 | 74 |
| 3.14.0 | 17 | 84 |
| 3.15.0b4 | 18 | 91 |
| main, 2026-08-24 | 18 | 91 |

The 3.12 decrease reflects removal, consolidation, and reorganization of
families such as `PRECALL` and `LOAD_METHOD`; it is not evidence that
specialization was abandoned. From 3.12 through 3.15, the inventory grew by
27 members, or approximately 42%.

### Source-change activity

At CPython commit `ee521e8ac19ad012ebc4e1b3e71b369988a9b9f8`
(2026-08-24), the yearly number of commits touching the specialization
installer was:

| Year | Commits touching `Python/specialize.c` |
| --- | ---: |
| 2021 | 45 |
| 2022 | 103 |
| 2023 | 58 |
| 2024 | 61 |
| 2025 | 37 |
| 2026 through August 24 | 33 |

The yearly number of unique commits touching either `Python/specialize.c` or
`Python/bytecodes.c` was 45, 126, 207, 202, 175, and 134, respectively. The
`bytecodes.c` totals include generic-bytecode work and therefore should be used
only as evidence that the surrounding execution-definition layer is active,
not as a count of specialization-only changes. The defensible conclusion is
that activity remains high, not that it monotonically increases every year.

Reproduction command:

```sh
git log --format='%ad' --date=format:%Y \
  ee521e8ac19ad012ebc4e1b3e71b369988a9b9f8 \
  -- Python/specialize.c Python/bytecodes.c | sort | uniq -c
```

### Representative recent changes

- January 2026: specialize `CALL_FUNCTION_EX` [3].
- April 2026: specialize `GET_ITER` and broaden `FOR_ITER` for virtual
  iterators [4].
- May 2026: add `SEND` specialization [5].
- May 2026: specialize mixed integer/float in-place binary operations [6].
- July 2026: reduce free-threading lock contention in specialized
  `LOAD_GLOBAL` [7].
- August 2026: broaden `TO_BOOL_INT` to accept non-compact integers [8].

These changes cover new families, new members, concurrency-sensitive cache
behavior, and changes to guard domains. They are precisely the kinds of
changes for which a fixed regression suite may exercise examples but cannot
establish refinement for every admitted state.

## Suggested concise paragraph for `intro.tex`

> Adaptive specialization is a central optimization of modern CPython. PEP
> 659 reports workload-dependent speedups of 10--60%, with attribute access,
> global lookup, and calls among the largest contributors; the Python 3.11
> release as a whole improved by 25% on average over `pyperformance`, although
> that release-level figure also includes frame, call-inlining, and startup
> optimizations. Specialization remains a moving target rather than a completed
> Python 3.11 feature: after a 3.12 reorganization, its inventory grew from 64
> family members in 3.12 to 91 in 3.15, while recent work added call,
> iteration, and coroutine specializations and adapted the mechanism for
> free-threading and JIT execution. This combination of high execution
> frequency and continued semantic churn makes specialization an important
> target for automatic refinement checking.

## Sources

1. [PEP 659 -- Specializing Adaptive Interpreter](https://peps.python.org/pep-0659/)
2. [What's New in Python 3.11 -- Faster CPython and PEP 659](https://docs.python.org/3.11/whatsnew/3.11.html#faster-cpython)
3. [GH-143391 -- Specialize `CALL_FUNCTION_EX`](https://github.com/python/cpython/commit/df355348f077)
4. [GH-147967 -- Specialize `GET_ITER` and `FOR_ITER`](https://github.com/python/cpython/commit/600f4dbd54b)
5. [GH-148963 -- `SEND` specialization](https://github.com/python/cpython/commit/70bd1c2dd29)
6. [GH-149413 -- Mixed integer/float in-place binary specialization](https://github.com/python/cpython/commit/0b75b7338d3)
7. [GH-153720 -- Avoid `LOAD_GLOBAL` specialization lock contention](https://github.com/python/cpython/commit/ac8ba0ca5a0)
8. [GH-155531 -- Allow non-compact integers in `TO_BOOL_INT`](https://github.com/python/cpython/commit/cd98657f0a8)
9. [GH-143732 -- Broader specialization for better JIT performance](https://github.com/python/cpython/issues/143732)
10. [CPython internal JIT documentation](https://github.com/python/cpython/blob/main/InternalDocs/jit.md)
11. [What's New in Python 3.14 -- free-threaded specialization](https://docs.python.org/3.14/whatsnew/3.14.html#free-threaded-mode-improvements)
12. Specialization inventories: [3.11](https://github.com/python/cpython/blob/v3.11.0/Lib/opcode.py), [3.12](https://github.com/python/cpython/blob/v3.12.0/Lib/opcode.py), [3.13](https://github.com/python/cpython/blob/v3.13.0/Lib/_opcode_metadata.py), [3.14](https://github.com/python/cpython/blob/v3.14.0/Lib/_opcode_metadata.py), [3.15](https://github.com/python/cpython/blob/v3.15.0b4/Lib/_opcode_metadata.py), and [main](https://github.com/python/cpython/blob/main/Lib/_opcode_metadata.py).
