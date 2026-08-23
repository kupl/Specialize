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

For the implemented exact-integer and exact-float schemas, the fast action's
actual semantic operation (`add`, `multiply`, or `subtract`) is also extracted
from the helper call or the C expression. Code generation rejects a mismatch
between that source-derived operation and the selected Rocq theorem instance.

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
| `BINARY_OP_ADD_INT` | source-bound `_PyCompactLong_Add` C fragment + kernel-proved arithmetic; only object representation/allocation remains trusted | `AddIntCRISProof.add_int_ctx_refines` |
| `BINARY_OP_MULTIPLY_INT` | source-bound `_PyCompactLong_Multiply` C fragment + kernel-proved arithmetic; only object representation/allocation remains trusted | `MultiplyIntCRISProof.multiply_int_ctx_refines` |
| `BINARY_OP_SUBTRACT_INT` | source-bound `_PyCompactLong_Subtract` C fragment + kernel-proved arithmetic; only object representation/allocation remains trusted | `SubtractIntCRISProof.subtract_int_ctx_refines` |
| `BINARY_OP_{ADD,MULTIPLY,SUBTRACT}_FLOAT` | shared successful direct-uop contract schema | `FloatBinaryCRISProof.float_binary_ctx_refines` |
| `BINARY_OP_{,INPLACE_}ADD_UNICODE` | exact-type installer path joined to generic numeric/sequence dispatch and unicode helpers; in-place refinement is observed after the certified following `STORE_FAST` | `UnicodeAddCRISProof.unicode_add_ctx_refines` |
| `BINARY_OP_SUBSCR_{LIST_INT,TUPLE_INT,STR_INT,USTR_INT,DICT,LIST_SLICE}` | complete macro/guard/stack/action/exception schema plus `NB_SUBSCR` installation provenance; dict and slice helper outcomes are modeled | `SubscriptCRISProof.subscript_ctx_refines` |
| `BINARY_OP_SUBSCR_GETITEM` | exact Python-function/SIMPLE_FUNCTION/arity-two installation, per-type pointer/version writes and reads, type/MRO and function invalidation evidence, plus explicit cache-stability/frame-call contracts | `SubscriptCRISProof.subscript_ctx_refines` |
| `CALL_{PY,BOUND_METHOD}_{EXACT_ARGS,GENERAL}` | direct-function/bound-method dispatcher, method expansion, default-vectorcall/arity selector, `_PyCallCache` version join, symbolic `oparg` stack offsets, all function invalidators, and outcome-bearing frame/vectorcall equivalence | `CallCRISProof.python_call_ctx_refines` |
| `CALL_NON_PY_GENERAL` | all four installation fallbacks, non-Python callable guards, raw-vectorcall/Python-exception and periodic-exception outcomes, plus explicit instrumentation equivalence | `CallCRISProof.python_call_ctx_refines` |
| `CALL_BUILTIN_FAST{,_WITH_KEYWORDS}` | `specialize_c_call` calling-convention arms, exact-C-function/flags guards, symbolic callable offsets, direct helper and periodic exception effects, plus explicit direct-call/vectorcall equivalence | `CallCRISProof.python_call_ctx_refines` |
| `CALL_METHOD_DESCRIPTOR_{FAST,FAST_WITH_KEYWORDS,NOARGS,O}` | `specialize_method_descriptor` flag arms, exact descriptor and receiver-type guards, symbolic callable/self offsets, arity and optional recursion guards, direct-helper and periodic exception effects, plus explicit direct-call/vectorcall equivalence | `CallCRISProof.python_call_ctx_refines` |
| `CALL_{TYPE,STR,TUPLE}_1` | `specialize_class_call` immutable-class and exact-one-argument paths joined to callable/null runtime guards; the indexed source certificate supplies the otherwise absent `oparg = 1` invariant | `CallCRISProof.python_call_ctx_refines` |
| `CALL_KW_{PY,NON_PY}` | keyword-name-preserving call semantics joined to the extracted keyword-call guards; Python frame transfer includes the generic recursion check and non-Python calls retain the generic/direct-call contract | `CallKwCRISProof.call_kw_validated_ctx_refines` |
| `CALL_BUILTIN_CLASS`, `CALL_ISINSTANCE`, `CALL_LIST_APPEND` | fixed-purpose installer provenance joined to generic instrumented vectorcall and specialized helpers; list heap mutation is observable, and the two macros without a final periodic check use the initial signal-quiescent profile | `CallPurposeCRISProof.call_purpose_ctx_refines` |
| `JUMP_BACKWARD_{NO_JIT,JIT}`, `RESUME_CHECK{,_JIT}` | selector provenance, expanded macro order, periodic exception and RESUME deopt guards; tier-2 entry is isolated behind an explicit observational-equivalence contract | `ControlFlowCRISProof.control_flow_ctx_refines` |
| `UNPACK_SEQUENCE_{TUPLE,LIST,TWO_TUPLE}` | direct tuple/list item contracts; source-derived exact-type and fixed-arity installation gates | `UnpackCRISProof.unpack_sequence_ctx_refines` |
| `LOAD_ATTR_INSTANCE_VALUE` | direct uop plus cache-construction/type-version contract | `LoadAttrCRISProof.load_attr_ctx_refines` |
| `LOAD_ATTR_SLOT` | extracted `OBJECT_SLOT`/`DUNDER_CLASS` cache write/read join plus descriptor/layout/version contract | `LoadAttrCRISProof.load_attr_ctx_refines` |
| `LOAD_ATTR_WITH_HINT` | extracted materialized-dict cache join, runtime hint revalidation, and descriptor-routing contract | `LoadAttrCRISProof.load_attr_ctx_refines` |
| `LOAD_ATTR_MODULE` | extracted module keys-version/index cache join plus name-to-index preservation contract | `LoadAttrCRISProof.load_attr_ctx_refines` |
| `LOAD_ATTR_{METHOD,NONDESCRIPTOR}_{WITH_VALUES,NO_DICT}` and `LOAD_ATTR_METHOD_LAZY_DICT` | path-sensitive `_PyLoadMethodCache` union join plus descriptor-routing/lifetime contract | `LoadAttrCRISProof.load_attr_ctx_refines` |
| `LOAD_ATTR_CLASS{,_WITH_METACLASS_CHECK}` | path-sensitive class/metaclass version writes joined to both runtime guards; metaclass descriptor/user-code effects modeled explicitly | `LoadAttrCRISProof.load_attr_ctx_refines` |
| `LOAD_ATTR_{PROPERTY,GETATTRIBUTE_OVERRIDDEN}` | extracted cache writes/reads plus descriptor-analysis and version-invalidation contract | `LoadAttrCallableCRISProof.load_attr_callable_ctx_refines` |
| `LOAD_SUPER_ATTR_{ATTR,METHOD}` | compiler `__class__` exclusion, global-super/arity and low-bit lowering, installer dataflow, generic vectorcall/getattr, direct super lookup/descriptor behavior, and exact runtime guards; METHOD is observed at the certified following `CALL/CALL_KW` boundary | `LoadSuperAttrCRISProof.load_super_attr_ctx_refines` |
| `LOAD_GLOBAL_{MODULE,BUILTIN}` | path-sensitive globals/builtins selector, target-specific version/index cache writes joined to execution reads, ordered generic lookup, and explicit version/name-index provenance contract | `LoadGlobalCRISProof.load_global_ctx_refines` |
| `CONTAINS_OP_{DICT,SET}` | ordered exact-container installation paths joined to `PySequence_Contains`, native `sq_contains` slots, direct helpers, `ERROR_NO_POP`, and membership inversion | `ContainsOpCRISProof.contains_op_ctx_refines` |
| `STORE_ATTR_{SLOT,INSTANCE_VALUE,WITH_HINT}` | extracted `OBJECT_SLOT` or `ABSENT` selector provenance, version/index cache joins, runtime lock/layout/name guards, inline insertion-order and dict-notification effects, and explicit descriptor-routing contracts | `StoreAttrCRISProof.store_attr_ctx_refines` |
| `COMPARE_OP_{INT,FLOAT,STR}` | extracted exact-type guards and direct-uop contracts; a generated installation certificate derives the string `==`/`!=` invariant | `CompareOpCRISProof.compare_op_ctx_refines` |
| `TO_BOOL_{BOOL,INT,LIST,NONE,STR}` | shared exact-value truthiness schema; custom truthiness remains on the generic path | `ToBoolCRISProof.to_bool_ctx_refines` |
| `TO_BOOL_ALWAYS_TRUE` | extracted truth-slot validator, `_PyType_Validate` cache construction, runtime type-version guard, and explicit invalidation contract | `ToBoolCRISProof.to_bool_ctx_refines` |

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
dispatch evidence.  Its Rocq interpretation still uses reviewed family/model
lemmas; source extraction does not manufacture those semantic theorems.

Mutation tests cover opcode/uop alpha-renaming, weakened exact-type guards,
helper/operation disagreement, missing contracts, malformed typed layouts,
and unresolved semantic atoms. Missing or changed evidence never falls back
to an opcode-name backend: it remains rejected, unsupported, or open.

This prototype does not prove arbitrary C helper bodies. Compact-long
add/subtract/multiply are the first complete narrowed exception: a source-bound verifier
checks their exact CPython C fragments, 30-bit digit representation, signed
64-bit intermediate type, and compiler syntax, then binds those facts to
kernel-checked Rocq arithmetic/no-overflow theorems. The report carries three
content-addressed receipts and leaves only `medium_value`,
`medium_from_stwodigits`, allocation, and null-exit behavior as an explicit
trusted contract.  For CPython 3.14's `_PyLong_{Add,Subtract,Multiply}` wrappers,
the verifier additionally checks the exact wrapper-to-dispatch edge and the
compact dispatch branch.  The large-integer algorithms and representation/
allocation frontier remain explicit contracts. Other helper bodies remain
explicit trusted contracts or future C-verification obligations. The `LOAD_ATTR` case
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
joined into a typed generated certificate. The structure matcher selects
`truthiness.type-version-always-true.v1` from normalized guard/cache/stack/action
and construction protocols without consulting the opcode or uop spellings.
The residual claim that matching valid tags preserve the validated truth-slot
property remains an explicit hybrid contract. The versioned-property schema now also joins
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
extends the same schema to dictionary keys versions and proves the cached
index read against generic module lookup. The method/nondescriptor extractor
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
`im_func` and non-NULL `im_self`. The general rules retain
`_PyEvalFramePushAndInit`'s `ERROR_NO_POP` effect and use an outcome-bearing
hybrid contract for argument/default binding, rather than silently reusing the
unchecked exact-arity frame contract. This work also forced the general IR to
distinguish logical slot ordinals from physical offsets such as `oparg + 1`,
and fixed exit classification so NULL-sentinel guards are not silently
discarded as allocation failures. `CALL_NON_PY_GENERAL` now extends this
schema across all four source installation fallbacks. Its Outcome semantics
preserves both raw-vectorcall failure and `_CHECK_PERIODIC_AT_END` failure;
raw vectorcall versus generic non-instrumented wrapper equivalence is exposed
as the explicit hybrid contract needed for arbitrary extension code.
`CALL_BUILTIN_FAST` and `CALL_BUILTIN_FAST_WITH_KEYWORDS` now reuse that
variable-width representation and one parameterized Rocq semantics. Their
source join checks the two `specialize_c_call` flag cases, exact-C-function
guards, `oparg + 1` physical offsets, direct helpers, stack pops, and both
Python-exception effects. All four method-descriptor rules now extend that
join through `specialize_method_descriptor`: the extractor certifies the four
flag selector arms, exact descriptor and receiver types, physical
`oparg + 1`/`oparg` stack positions, arity, the `NOARGS`/`O` recursion guards,
direct-call failures, stack pops, and periodic exceptions. One name-independent
`call.exact-method-descriptor.v1` structural template selects all four calling
conventions and instantiates the parameterized Rocq semantics. The three single-argument
builtin-class rules now join `specialize_class_call`'s immutable-class and
`nargs == 1 && oparg == 1` selectors to their execution macros. Their indexed
source certificate makes the installed arity available to guard sufficiency;
a Rocq counterexample proves that the runtime callable/null guards alone do
not imply it. The three variants now share the name-independent
`call.exact-builtin-class-one-arg.v1` template. `CALL_BUILTIN_O` and `CALL_LEN`
now extend the same source join
through `specialize_c_call`'s dominating function-pointer/arity checks and
positive/negative `len` selector paths. Their indexed Rocq certificate makes
those installation facts available to runtime guard sufficiency; explicit
counterexamples show that neither the non-NULL C function pointer nor
`CALL_LEN`'s installed `oparg = 1` follows from the execution guard alone. The
two variants share `call.fixed-purpose-native-one-arg.v1`; both templates
remain fail-closed under opcode/uop renaming and source/effect mutations. The
shared CRIS theorem now covers sixteen CALL specializations. The iterator
cluster now begins with end-to-end proofs for `GET_ITER_SELF` and
`GET_ITER_VIRTUAL`: source extraction joins the ordered installer, execution
guards, and `_PyEval_GetIter`'s ordered generic branches. In particular, the
SELF certificate preserves the negative virtual-branch fact that its runtime
guard omits. All five `FOR_ITER_*` rules are now covered as well. Their source
certificate joins the ordered installer, expanded bytecode macros,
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
refinement closes. Both `STORE_SUBSCR_*` rules are now end-to-end as well.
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
the same proof route. Both
`LOAD_GLOBAL_*` rules are also
end-to-end: their construction certificate distinguishes the repeated cache
writes by installation target, retains the negative module-miss edge for the
builtin path, and joins every version/index word to its execution read. A
Rocq counterexample records why equal numeric versions without name/index
provenance are insufficient for refinement. `CALL_EX_NON_PY_GENERAL` is now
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

The fixed-purpose call cluster adds proved backends for `CALL_BUILTIN_CLASS`,
`CALL_ISINSTANCE`, and `CALL_LIST_APPEND`. Its source certificate joins each
installer branch to the expanded specialized macro and generic instrumented
`CALL`. The observation includes heap contents, so list mutation cannot be
erased by the abstraction. `CALL_ISINSTANCE` and `CALL_LIST_APPEND` omit the
generic final periodic check; they are therefore proved under the project's
initial signal-quiescent profile. A compiled Rocq counterexample shows that
dropping this premise creates a verification-failure region. This records the
boundary of the theorem and does not classify the CPython implementation as
a bug. These three rules are selected by
`call.fixed-purpose-observable-completion.v1`; opcode/uop alpha-renaming keeps
the same semantic variant and artifact route.

The `CALL_FUNCTION_EX` cluster joins `_Py_Specialize_CallFunctionEx`, the
single-word cache, tuple conversion, both expanded specialized macros, generic
inlined frame entry, `start_frame`, and `_Py_EnterRecursivePy`.
`CALL_EX_NON_PY_GENERAL` is proved under explicit tuple-conversion and direct
`PyObject_Call` contracts. For `CALL_EX_PY`, the extracted guard permits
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
