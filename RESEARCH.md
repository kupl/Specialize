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
It is parameterized by a reviewed contract environment `Gamma` that maps
atomic CPython predicates and helpers to semantic primitives. For example:

```text
Gamma(_PyLong_CheckExactAndCompact) = ExactCompactInt
Gamma(_PyCompactLong_Add)           = IntegerAdd
```

The lowering is role-directed:

```text
lower_guard(g, Gamma)
  = GuardPredicate(admission condition obtained from g's failing exit)

lower_action(a, Gamma)
  = ActionDomain(a's reviewed preconditions)
    + PureAction(a's reviewed helper meaning)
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
predicate `ExactCompactInt(value)`. In contrast, the helper assignment

```c
result = _PyCompactLong_Add(left, right);
```

is connected to the reviewed `IntegerAdd` contract. The source spelling alone
is never used as a proof of its arithmetic meaning.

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

the pure action

```text
result = Int(value(left) + value(right)),
```

and the generic fallback `BINARY_OP`. If a predicate or helper has no reviewed
contract, lowering produces an unresolved atom and proof generation stops;
the system does not infer semantics from the identifier's spelling.

### Step 4: Synthesize the proof instance

EffectIR determines both the concrete transitions and the lower proof
obligations needed by this specialization. In the core
Guard--Action--Cleanup fragment, the generated obligations are:

```text
guard-sufficiency
  the extracted guard entails the action's reviewed domain

fast-generic-agreement
  the reviewed action followed by extracted cleanup agrees with the
  generic operation and has the same final stack transition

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

The extracted guard supplies `G`; the composed action and cleanup supply `F`;
the family and generic-operation evidence supply `Gen`; and the guard-exit
prefix supplies `D`. Source evidence, reviewed contracts, and existing Rocq
lemmas discharge the selected lower obligations. Once all three middle-stage
premises are available, the common schema yields the final refinement theorem.

### Algorithm summary

```text
ExtractAndSynthesize(CPython source):
    analysis <- CPythonCasesGenerator(source)

    for each specialized member M in analysis.families:
        F   <- family containing M
        seq <- expand macro(M)

        (guards, action, cleanup) <- classify(seq)
        rule <- RuleIR(M, F, guards, action, cleanup)

        guard_effects   <- lower each guard using reviewed contracts
        action_effects  <- lower the action using its reviewed contract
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

The key distinction is that RuleIR records the unfolded source recipe, whereas
EffectIR states the typed semantic effects of that recipe. Proof synthesis
operates only after this distinction has been made: source structure selects
and composes effects, while reviewed contracts justify the meaning of atomic
native operations.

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
