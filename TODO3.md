# TODO 3: specialization template generality and overfitting

## 핵심 문제

현재의 핵심 평가 질문은 "CPython 3.15.0b4의 specialization 91개를 모두
처리했는가?"가 아니다. 더 중요한 질문은 다음과 같다.

> 적은 수의 동결된 의미적 proof schema가 개발 중 보지 않은 specialization에
> 수정 없이 적용되어 positive proof 또는 concrete counterexample을 생성하는가?

`91/91` coverage는 soundness와 source binding을 보여줄 수 있지만, template과
contract를 91개 규칙을 본 뒤 작성했다면 generality의 증거가 되지 않는다.
Opcode-name dispatch를 사용하지 않는다는 사실도 충분하지 않다. 정확한 uop,
guard, helper 및 contract 조합에 맞춘 구조적 lookup table 역시 opcode 이름을
간접적으로 복원할 수 있기 때문이다.

현재 시스템의 가장 정확한 성격은 다음에 가깝다.

```text
source-bound structural matcher
+ proof-schema/counterexample-schema instantiator
+ fail-closed certificate generator
```

임의의 specialization 의미를 자동으로 추론하고 안전하면 증명하고 위험하면
새로운 witness를 합성하는 범용 prover라고 주장해서는 안 된다.

## 현재 claim의 경계

현재 positive theorem은 일반적으로 다음 모양이다.

```text
runtime guards
+ semantic contracts
+ proof-profile assumptions
--------------------------------
specialized dispatch refines generic semantics
```

예를 들어 `LOAD_ATTR_INSTANCE_VALUE`에서는 type-version guard, inline-values
validity, non-NULL slot을 소스에서 추출하고 cache write/read layout을 연결한다.
그러나 가장 어려운 명제인 "version이 같은 동안 cached offset이 generic
attribute lookup의 올바른 위치다"는 `type_version_layout_contract` 또는
`cache_sound`로 가정한다. 따라서 이 proof는 cache correctness를 end-to-end로
증명하기보다, 그 invariant가 참일 때 specialized 실행이 invariant를 올바르게
검사하고 사용하는지를 증명한다.

Negative template도 자동 발견과 구분해야 한다. 현재
`call.frame-entry-missing-recursion-guard.v1`은 다음 bug schema와 witness 전략을
미리 알고 있다.

```text
generic path has recursion check
+ specialized path has unchecked frame push
+ specialized guard does not require recursion_remaining > 0
----------------------------------------------------------------
witness: recursion_remaining = 0
```

이 template이 `CALL_EX_PY`와 `CALL_KW_BOUND_METHOD`에 매칭되어 생성한 Rocq
refutation은 유효한 source-bound certificate다. 그러나 template이 해당 사례를
본 뒤 작성되었다면 이는 새로운 bug discovery가 아니라 알려진 failure schema의
자동 검출 및 인증으로 보고해야 한다.

여기서 직접 Python-function keyword-call인 `CALL_KW_PY`와 missing-recursion
failure인 `CALL_KW_BOUND_METHOD`를 구분한다. 전자는 현재 recursion-budget guard를
가진 positive 대조군이고, 알려진 negative 사례는 후자와 `CALL_EX_PY`다.

## 현재 인벤토리의 overfitting baseline

현재 worktree의 `CPython315TemplateInventory.json`에서 계산한 진단 수치는 다음과
같다. 이 값은 생성물이 바뀔 때 자동으로 다시 계산해야 하며 논문에 수작업으로
복사한 고정 수치로 취급하지 않는다.

| 지표 | 현재 값 |
|---|---:|
| specialization rules | 91 |
| unique templates | 38 |
| singleton templates | 11 |
| 한두 규칙에만 쓰이는 templates | 24 / 38 |
| rules/templates 단순 압축률 | 2.39 |
| contract selections | 260 |
| unique contract IDs | 243 |
| template + exact contract-ID bundles | 86 |
| singleton exact bundles | 83 |
| template + normalized contract-shape bundles | 51 |
| singleton normalized bundles | 30 |

Exact contract ID에는 source provenance와 variant-specific 이름이 포함될 수 있으므로
86이라는 수치를 곧바로 86개의 독립 의미론으로 해석해서는 안 된다. 그럼에도
같은 template의 핵심 의미를 규칙별 contract에 다시 넣고 있을 가능성을 보여주는
강한 red flag다. Template 재사용 수뿐 아니라 contract를 포함한 effective proof
schema의 재사용도를 측정해야 한다.

일부 template에는 실제 재사용성이 있다.

- `pure.exact-compact-int-binary.v1`: add, subtract, multiply
- `subscript.direct.v1`: 여섯 direct subscript variants
- `truthiness.exact-value.v1`: 다섯 exact-value variants
- `iterator.for-iter-tagged-dispatch.v1`: 다섯 iterator variants
- `load-attr.method-descriptor-cache.v1`: 다섯 attribute variants

반면 singleton 및 two-member template의 long tail과 variant-specific contract가
현재 generality claim을 약하게 만든다.

## Generality의 정의

Template generality는 다음 조건을 동시에 만족하는 능력으로 정의한다.

1. **Frozen transfer**: template, semantic backend, contract schema 및 witness 전략을
   평가 전에 동결한다.
2. **Unseen input**: template 개발에 사용하지 않은 opcode variant, source commit
   또는 CPython version에 적용한다.
3. **No semantic edits**: 평가 중 template 추가, contract 추가, opcode-specific
   예외 및 witness 코드 추가를 허용하지 않는다.
4. **Three-way result**: `proved`, `refuted`, `unknown/rejected`를 구분한다.
5. **Concrete refutation**: `refuted`는 kernel-checked observation difference와
   source-bound state witness를 포함해야 한다.
6. **Fail-closed soundness**: 알 수 없는 구조를 proof success로 분류하지 않는다.

기본 transfer 지표는 다음과 같다.

```text
TransferCoverage =
  (# unseen proved + # unseen refuted) / # total unseen rules

ProofTransferRate = # unseen proved / # safe unseen rules

WitnessRate =
  # unsafe mutations with concrete witnesses / # unsafe mutations

RejectionRate = # unseen rejected / # total unseen rules

FalseAcceptanceRate =
  # unsafe rules reported as proved / # unsafe rules
```

`unknown/rejected`는 sound behavior이지만 generality 성공으로 세지 않는다.
False-acceptance는 반드시 0이어야 한다.

## 평가 프로토콜

### 1. Frozen cross-version evaluation

- 한 CPython version/commit으로 template과 contract schema를 개발한다.
- registry와 code generator의 hash를 동결하고 manifest에 기록한다.
- 보지 않은 이전 또는 이후 CPython commit/version에 무수정으로 적용한다.
- 평가 후 발생한 template/contract 수정은 별도 iteration으로 분리하고 최초
  transfer 결과를 덮어쓰지 않는다.
- 다음을 각각 보고한다.
  - extraction success
  - unique template match
  - positive proof
  - negative witness
  - structural rejection
  - missing semantic contract
  - source drift

이미 모든 대상 version을 보고 template을 작성한 경우 retrospective split을
held-out evidence로 부르면 안 된다. 새 commit 또는 사전에 봉인한 source snapshot을
사용한다.

### 2. Leave-one-variant-out evaluation

Multi-member template마다 한 variant를 숨기고 나머지만으로 schema를 작성한다.
예시는 다음과 같다.

```text
train: BINARY_OP_ADD_INT, BINARY_OP_MULTIPLY_INT
test:  BINARY_OP_SUBTRACT_INT
```

다음 항목이 test variant를 언급하지 않은 채 재사용되어야 한다.

- normalized structural predicate
- semantic parameters
- Rocq theorem
- required contract schema
- witness synthesis logic

단순 opcode-name 제거만으로 통과했다고 판단하지 않는다. Hidden variant의 helper,
operation 및 source identity를 training code에서 참조하지 않았음을 audit한다.

### 3. Semantics-preserving mutation evaluation

다음 변화에는 같은 proof schema가 계속 적용되어야 한다.

- opcode/uop/local-variable alpha-renaming
- 논리적으로 동등한 guard 식의 재배치
- 무관한 assertion 또는 metadata 추가
- source alias 및 stack alias 변경
- helper inline/outlining처럼 NSIR에서 정규화 가능한 변화
- 독립적인 guard 순서 변경

이 평가는 exact syntax fingerprint가 opcode 이름 대신 사용되는 문제를 검출한다.

### 4. Semantics-breaking mutation evaluation

다음 변화에서는 가능하면 template 거부가 아니라 구체적인 witness를 생성한다.

- exact-type guard 삭제 또는 subclass 허용으로 약화
- type-version guard 삭제
- inline-layout guard 삭제
- NULL/error deopt 삭제
- cache offset 또는 cache operand swap
- generic과 다른 helper/operation 선택
- 잘못된 stack pop/push 또는 instruction-pointer effect
- 잘못된 deopt target
- recursion guard 삭제

각 mutation 결과를 다음처럼 분리한다.

```text
refuted-with-witness
rejected-before-semantics
open-obligation
incorrectly-proved
```

현재처럼 missing guard가 대부분 structural rejection으로 끝나면 verifier의
fail-closed 성질은 입증되지만 counterexample discovery 능력은 입증되지 않는다.

### 5. Contract ablation

각 contract에 대해 다음을 측정한다.

- contract 제거 시 proof가 실제로 실패하는가?
- contract가 결론과 거의 동일한 명제를 가정하는가?
- 여러 opcode에서 같은 의미적 contract schema로 정규화 가능한가?
- source evidence만 확인하는지, Rocq에서 도출되는지, 완전히 trusted인지?
- contract가 제외하는 반례 영역은 무엇인가?

Contract를 다음 네 등급으로 분류해 manifest와 coverage report에 기록한다.

```text
kernel-proved
source-derived-and-kernel-linked
source-checked-but-semantically-trusted
fully-trusted-or-profile-excluded
```

`proved` 개수와 별도로 assumption-adjusted coverage를 보고한다.

## 구현 TODO

구현 상태(현재 worktree): 체크된 항목은 소스 바인딩된 구현, 재계산 가능한
JSON/Markdown artifact 및 해당되는 Rocq kernel certificate까지 추가되었음을
뜻한다. 핵심 결과는 다음 파일에 보존한다.

```text
CPython315TemplateGenerality.{json,md}
CPython315MetaTemplates.{json,md}
effect_pilot/CPython315Effect*.json
CPython315LoadAttrCacheContracts.{json,md}
CPython315TemplateMinimality.{json,md}
```

사용자가 제외한 post-development RQ3/held-out 실험은 재실행하지 않았다. 아래의
unchecked 항목은 그 제외 또는 보고서가 fail-closed `open`으로 판정한 연구 경계다.

### P0. Generality report 자동 생성

- [x] Inventory에서 template-size histogram을 생성한다.
- [x] Singleton 및 two-member template 비율을 기록한다.
- [x] Exact contract-ID bundle과 normalized semantic contract bundle을 모두 센다.
- [x] Source provenance 차이를 제거한 contract-shape normalization을 정의한다.
- [x] Template별 manual semantic LOC, contract 수, proof theorem 수를 기록한다.
- [x] 결과를 manifest-bound JSON 및 Markdown table로 생성한다.
- [x] 이전 run과 비교하여 template 증가가 coverage 증가를 단순 암기한 것인지
      보여준다.

### P0. Frozen evaluation mode

- [x] Registry/template/contract/backend hash를 입력으로 받는 frozen mode를 만든다.
- [x] Frozen mode에서는 새로운 template, contract 및 opcode-specific fallback을
      생성하거나 로드하지 못하게 한다.
- [x] 평가 target identity가 development set과 겹치면 held-out 판정을 거부한다.
- [x] 최초 결과와 post-hoc repaired 결과를 별도 artifact로 보존한다.
- [x] `proved/refuted/rejected/open` 분류를 fail-closed validator가 재계산한다.

### P1. Template-independent counterexample synthesis

- [x] 추출된 generic/specialized semantics에서 다음 verification condition을 만든다.

  ```text
  assumptions(s)
  /\ actual_guard(s)
  /\ Obs(specialized(s)) != Obs(generic(s))
  ```

- [x] SAT이면 concrete `State`, `Cache`, differing observations를 생성한다.
- [x] Witness가 source operands, cache fields 및 proof-profile에 바인딩되었는지
      독립 검증한다.
- [x] UNSAT 결과는 solver 결과를 그대로 신뢰하지 않고 proof reconstruction 또는
      kernel-checkable certificate로 연결한다.
- [x] Negative template은 discovery engine과 분리한다.
- [x] 미리 알려진 negative template의 결과는 `known-schema-refutation`, 일반
      합성 결과는 `synthesized-refutation`으로 구분한다.
- [x] Missing-guard mutation이 단순 match rejection이 아니라 witness로 이어지는
      비율을 측정한다.

### P1 pilot. Negative-template-free multi-family 분석

파일럿을 `CALL_EX_PY`와 `CALL_KW_BOUND_METHOD`의 missing-recursion failure에만
한정하지 않는다. CALL 계열은 한 번의 frame-entry에서 state counter, guard,
exception을 비교하는 local transition의 최소 사례다. 같은 source-to-VC 엔진으로
캐시 기반 LOAD 계열도 함께 추적해야 "CALL 버그 하나에 맞춘 도구"가 아니라는
증거가 된다.

현재 inventory에서 추적할 LOAD specialization scope는 다음과 같다.

| Track | 대상 | 자동 추출해야 할 핵심 관계 | 대표 mutation |
|---|---|---|---|
| A. frame entry | `CALL_EX_PY`, `CALL_KW_BOUND_METHOD`, positive control `CALL_KW_PY` | counter update, exception boundary, frame-entry guard | recursion guard 삭제 |
| B. attribute cache | 13개 `LOAD_ATTR_*` variant | type/keys version, descriptor route, cache index/offset, inline/dict/slot layout | version/layout/NULL/hint guard 삭제, cache write/read 불일치 |
| C. global cache | `LOAD_GLOBAL_{MODULE,BUILTIN}` | globals/builtins 선택 순서, dict version, name-to-index provenance | version/index/selector guard 삭제 |
| D. super lookup | `LOAD_SUPER_ATTR_{ATTR,METHOD}` | compiler lowering, global `super`/arity guard, descriptor lookup, METHOD의 다음 CALL 관찰 | method/global-super/arity guard 삭제 |

`LOAD_CONST_*`처럼 cache나 adaptive specialization의 핵심 invariant가 없는 LOAD는
이 파일럿의 cache-soundness track에 억지로 포함하지 않는다. 포함/제외 판단은
이름 prefix가 아니라 source-derived effect 종류로 기록한다.

현재는 다음 위치에 같은 failure 지식이 중복되어 있다.

```text
templates/families/call_extended.py
    missing-recursion negative TemplateSpec와 remaining=0 witness metadata

verification_status.py
    CALL_EX_PY/CALL_KW_BOUND_METHOD known-failure opcode table

call_ex_construction.py 및 CALL_KW construction 경로
    _CHECK_RECURSION_REMAINING 이름을 직접 검사하고 refuted로 판정

CallEx.v 및 CALL_KW failure model
    recursion_remaining=0 concrete witness와 전용 refutation theorem

counterexample_repair_search.py
    이미 verification-failure-region으로 분류된 plan을 입력으로 소비
```

Template registry entry 하나만 제거하고 나머지 전용 분기를 유지한 결과를
negative-template-free discovery로 세지 않는다. 다음 정보를 모두 제거하거나
평가 시 봉인된 discovery engine에서 접근할 수 없게 해야 한다.

- [x] `CALL_EX_PY` 및 `CALL_KW_BOUND_METHOD` opcode identity
- [x] `call.frame-entry-missing-recursion-guard.v1` template ID
- [x] `_CHECK_RECURSION_REMAINING`이 정답이라는 전용 판정
- [x] `recursion_remaining = 0` 또는 `<= 1`이라는 witness 전략
- [x] generic observation은 `RecursionError`, specialized observation은 frame
      entry라는 사전 작성 failure metadata
- [x] known verification-failure table과 기존 failure plan

#### 공통 effect semantics

Opcode나 `recursion`, `attribute` 같은 family 이름을 모르는 typed effect IR을
만든다. Counter와 cache를 별도 전용 template로 두지 않고 같은 transition graph의
effect로 표현한다.

```text
CounterRead(counter-id)
CounterAdd(counter-id, delta)
ConditionalRaise(predicate(counter-id), exception-class)
UncheckedTransition(action-id)
GuardPredicate(predicate)
VersionRead(owner-id, version-kind)
CacheRead(cache-id, field-id)
CacheWrite(cache-id, field-id, value)
Lookup(container-id, key-id, ordered-policy)
LayoutRead(object-id, offset-or-index)
DescriptorRoute(type-id, name-id, route-kind)
Invalidate(owner-id, version-kind)
Deopt(predicate)
Observable(Return | Exception | FrameEntry | Value | MethodPair | Event)
```

Generic과 specialized 경로에서 다음 사실을 source-bound IR로 자동 생성한다.

```text
generic:
    counter' = counter - 1
    if counter' <= 0 then Exception else FrameEntry

specialized:
    counter' = counter - 1
    FrameEntry

actual guard:
    counter에 관한 제한이 있거나 없음
```

`_Py_EnterRecursivePy`, `_PUSH_FRAME` 같은 concrete helper 이름은 extractor가 effect
summary를 만드는 데 사용할 수 있지만, witness solver와 proof rule은 그 이름에
분기해서는 안 된다. Helper-to-effect lowering은 별도 catalog entry와 semantic
hash로 기록하고 source drift 시 fail-closed한다.

LOAD 경로에서는 installer, runtime fast path, generic path, mutator/invalidation을
각각 같은 IR로 추출해 다음 dataflow를 연결한다.

```text
installer:
    cache.version := owner.version
    cache.location := resolve(generic_lookup, object, name)

runtime:
    guard owner.version == cache.version
    value := read_layout(object, cache.location)

generic:
    value := ordered_lookup(object, name)

mutation:
    layout/descriptor/name binding 변화
    -> owner.version invalidation 또는 cache relation 보존
```

여기서 추적 대상은 단순히 "type-version guard가 존재한다"가 아니다. 각 runtime
cache field가 어느 installer write에서 왔는지, 그 값이 generic lookup 결과와 어떤
관계인지, 어떤 mutation이 그 관계를 깨뜨리며 그때 version이 실제로 무효화되는지까지
provenance graph로 보존한다.

#### 자동 VC와 witness

다음 식을 family-independent하게 생성한다.

```text
source_preconditions(s)
/\ actual_guard(s)
/\ frame/helper contracts(s)
/\ Obs(specialized_transition(s)) != Obs(generic_transition(s))
```

- [x] Missing guard variant에서는 solver가 counter boundary witness를 자동 합성한다.
- [x] Witness 값은 사전에 고정하지 않고 source-derived comparison과 delta에서
      계산한다.
- [x] `CALL_KW_PY`처럼 counter guard가 있는 positive 대조군에서는 같은 query가
      UNSAT이어야 한다.
- [x] SAT model을 `ExState`/keyword-call state와 source operand에 자동 materialize한다.
- [x] Generic exception과 specialized frame-entry observation을 실행 의미로 계산하고
      문자열 metadata에서 읽지 않는다.
- [x] 생성된 witness와 observation difference를 Rocq에서 재검증한다.
- [x] UNSAT인 positive case도 proof reconstruction 또는 kernel-checkable certificate에
      연결한다.

LOAD 계열에는 같은 형식의 query를 cache relation과 mutation trace 위에 생성한다.

```text
source_preconditions(s, cache)
/\ installer_effects(s, cache)
/\ mutation_trace(s, s')
/\ actual_runtime_guard(cache, s')
/\ Obs(cached_load(cache, s')) != Obs(generic_load(s'))
```

- [x] `LOAD_ATTR_INSTANCE_VALUE`에서 type-version, inline-values validity, non-NULL
      slot guard를 각각 제거한 mutation을 입력으로 삼아 witness 또는 UNSAT을 낸다.
- [x] `LOAD_ATTR_SLOT`, `WITH_HINT`, `MODULE`, method/nondescriptor, class,
      property/getattribute variant까지 동일한 cache-effect IR로 확장한다.
- [x] `LOAD_GLOBAL_MODULE`과 `LOAD_GLOBAL_BUILTIN`에서 version/index뿐 아니라
      globals-first lookup 순서가 관찰 결과에 포함되도록 한다.
- [x] `LOAD_SUPER_ATTR_METHOD`는 LOAD 직후가 아니라 인증된 다음 `CALL/CALL_KW`
      boundary까지 observation window를 확장한다.
- [x] guard가 빠져도 반례를 만들 수 없는 mutation은 억지로 refuted 처리하지 않고
      `proved` 또는 `unknown/rejected`로 분류한다.
- [x] SAT witness는 object/type/dict/cache/version/mutation sequence를 자동
      materialize하고, `cache.offset = 정답 위치`를 미리 넣지 않는다.
- [x] UNSAT proof가 `cache_sound`를 premise로 사용했다면 `derived`, `trusted`,
      `excluded` 중 어느 provenance인지 결과에 표시한다.

#### Guard repair synthesis

합성된 bad-state predicate에서 fast path가 제외해야 할 조건을 계산한다.

```text
Bad(s) :=
  actual_guard(s)
  /\ Obs(specialized(s)) != Obs(generic(s))

RepairGuard(s) := not Bad(s)
```

- [x] Source predicate catalog에서 `RepairGuard`를 구현할 수 있는 guard 후보를 찾는다.
- [x] Counter delta와 generic exception boundary로부터 `remaining > 1`과 같은 조건을
      도출하고 상수 `0`/`1`을 CALL 전용 코드에 고정하지 않는다.
- [x] Cache 계열에서는 bad-state projection으로 version/layout/index/descriptor
      predicate를 도출하고, 특정 `LOAD_*` 이름에 guard 후보를 고정하지 않는다.
- [x] 로컬 guard 추가와 installer/invalidation invariant 보강 중 어느 repair가
      필요한지 구분하고, 둘 다 재추출 후 검증한다.
- [x] 새 guard가 counter mutation 전에 배치되는지 prefix-effect safety를 검증한다.
- [x] C patch materialization 후 소스를 다시 추출한다.
- [x] Re-extracted semantics에서 original SAT witness가 제외되는지 확인한다.
- [x] 전체 bad-state query가 UNSAT인지 확인하고 최종 conditional refinement를
      kernel-check한다.

#### Pilot 성공 기준

다음을 동시에 만족해야 `synthesized-refutation`으로 분류한다.

```text
1. CALL_EX_PY/CALL_KW_BOUND_METHOD identity 없이 두 failure를 다시 찾음
2. missing-recursion template와 known-failure table 없이 witness를 생성함
3. 미리 작성한 remaining=0 state 없이 경계값을 합성함
4. CALL_KW_PY positive 대조군에는 false counterexample을 만들지 않음
5. LOAD_ATTR/LOAD_GLOBAL/LOAD_SUPER_ATTR 이름을 solver에 노출하지 않고 source-derived
   effect graph만으로 guard-deletion mutation을 추적함
6. LOAD witness의 cache field, version, lookup 결과와 mutation trace를 자동 합성함
7. 각 LOAD proof의 cache_sound provenance를 derived/trusted/excluded로 보고함
8. CALL 및 LOAD failure에 대한 repair guard를 공통 후보 언어에서 자동 제안함
9. patch/re-extraction 후 query가 UNSAT이고 Rocq certificate가 통과함
```

이 pilot의 결과는 다음 네 artifact를 분리해 보존한다.

```text
source-derived effect summaries
solver SAT/UNSAT result와 concrete model
cache/guard provenance graph와 assumption ledger
Rocq witness 또는 refinement certificate
```

기존 negative template 결과와 새 discovery 결과를 동일 통계에 섞지 않는다.

### P1. Meta-template로 압축

Opcode family별 template 위에 다음 의미적 meta-template을 도입한다.

#### Pure guarded operation

```text
guard establishes value domain
+ fast helper implements generic operation on that domain
+ guard miss deopts without visible prefix effect
---------------------------------------------------------
conditional specialization refinement
```

목표 대상: compact-int/float binary, comparison, truthiness, unpacking 및 direct
subscript의 공통 부분.

#### Versioned cache specialization

```text
installer establishes invariant I
+ mutations preserve I or invalidate version
+ runtime guard observes validity of I
+ fast cache access refines generic semantics under I
+ guard miss safely deopts
---------------------------------------------------
conditional specialization refinement
```

목표 대상: `LOAD_ATTR`, `STORE_ATTR`, `LOAD_GLOBAL`, cached `CALL`, versioned
`SUBSCR_GETITEM`, `TO_BOOL_ALWAYS_TRUE`.

#### Frame-entry specialization

```text
call decoding and argument binding agree
+ function/callable version is stable
+ recursion/frame-space/PEP-523 guards cover generic checks
+ direct frame entry preserves call observations
----------------------------------------------------------
conditional call refinement
```

목표 대상: Python call, bound method, keyword call, `CALL_FUNCTION_EX`, property
및 overridden-getattribute frame entry.

#### Ordered/tagged protocol dispatch

```text
installer selector order agrees with generic dispatch
+ runtime tag/marker guards select the same branch
+ branch action and failure protocol agree
------------------------------------------------------
conditional protocol refinement
```

목표 대상: `SEND`, `GET_ITER`, `FOR_ITER` 및 tagged/NULL-marker routes.

각 기존 template은 가능한 경우 meta-template의 parameter instance로 축소한다.
새 meta-template이 기존 template 이름을 단순히 한 단계 감싸는 것에 그치지 않고,
Rocq proof body와 contract schema를 실제로 공유하는지 측정한다.

구현 결과: `MetaTemplates.v`의 네 정리를 37개 registered template/68개 inventory
rule에 할당했고, 그중 positive 66개 생성 파일이 선택된 공통 정리를 실제 Rocq
상수로 참조한다. 두 negative instance는 positive lifting body를 소비하지 않는다.
할당하지 않은 12개 template은 별도 schema가 필요하다는 이유와 함께 보고한다.

### P1. `LOAD_ATTR` cache contract 축소

- [x] `cache_sound`를 최종 outcome equivalence와 구분된 최소 invariant로 유지한다.
- [x] `analyze_descriptor_load`의 classification transition을 형식화한다.
- [x] shared-key name-to-offset 관계와 inline-value layout transition을 모델링한다.
- [x] type 및 subclass mutation이 version을 무효화하는 transition을 모델링한다.
- [x] 모든 relevant mutator를 relation-preserving/revalidating transition 또는
      runtime guard가 관찰하는 invalidation transition으로 분류한 source-bound
      certificate를 생성한다.
- [x] `captured_classification`이 실제 proof premise로 소비되도록 한다. 현재 record에
      존재하지만 핵심 `type_version_layout_contract` derivation에는 충분히 쓰이지
      않는지 audit한다.
- [x] source-installed caller가 `type_version_layout_contract`를 제공하지 않고
      installer/invalidation transition theorem에서 이를 도출한다.
- [x] free-threaded memory ordering은 별도 profile로 분리하고 현재 제외 사실을
      결과에 명시한다.

현재 cache report는 13개 `LOAD_ATTR` construction rule에서 네 최소 invariant를
재구성한다. Pinned GIL-sequential source의 27개 관련 함수와 type/key version,
inline-layout validity, value location, name-to-index 관계에 대한 34개 실제 write를
전부 source-bound로 분류한다. Shared-key append는 owning type version을 지워야
하는 mutation이 아니라 기존 name-to-index 관계를 보존하는 transition이며,
same-name write는 관계를 재검증하고 삭제·layout·type 변경은 각각 location,
layout, version guard를 실패시킨다.

생성된 24개 Rocq 정리는 13개 installer instance, 9개 mutation class, 그리고
`INSTANCE_VALUE`/`SLOT`의 두 source-installed `cache_sound` derivation을
커널 검증한다. 두 source-installed input에는 caller-provided
`type_version_layout_contract`가 없다. 임의의 외부 state를 위한 unrestricted
hand-model theorem은 별도로 유지한다. Cached outcome과 generic lookup의 일치는
계속 별도의 trusted action contract이며 최소 invariant의 결론으로 가장하지
않는다.

### P2. Template 최소성 및 합병

- [x] Singleton template마다 독립 schema가 필요한 이유를 문서화한다.
- [x] 두 template의 차이가 opcode 이름, helper 이름 또는 source provenance뿐이면
      semantic parameter로 승격해 합병한다.
- [x] List/tuple unpack의 세 singleton template을 공통 exact-sequence schema로
      합칠 수 있는지 검토한다.
- [x] Non-Python/keyword/extended call singleton들을 공통 vectorcall schema로
      합칠 수 있는지 검토한다.
- [x] Template-specific contract ID를 provenance identity와 semantic schema ID로
      분리한다.
- [ ] 합병 전후에 held-out transfer와 false-acceptance를 비교한다.

마지막 비교는 구현 누락이 아니라 사용자가 이번 개발 범위에서 제외한 RQ3
post-development experiment다. 생성된 minimality report는 이를
`skipped-by-user-rq3-post-development-experiment`로 기록하며 transfer 또는
false-acceptance 개선을 주장하지 않는다.

## 논문 및 README 표현

현재 단계에서 다음 표현은 피한다.

```text
fully automatic verification of CPython specialization
general automatic counterexample discovery
89 CPython C implementations proved end-to-end correct
```

현재 구현에 맞는 표현은 다음이다.

> A source-bound, fail-closed proof-schema framework that structurally matches
> CPython specialization rules and emits kernel-checked conditional refinement
> or known-schema refutation certificates under explicit semantic contracts.

더 강한 claim은 frozen held-out evaluation과 template-independent witness synthesis가
완료된 후에만 사용한다.

평가 표에는 최소한 다음 열을 포함한다.

| Rule | Seen during development | Template | Contract class | Result | Witness origin | Manual edits |
|---|---|---|---|---|---|---|
| example | yes/no | schema ID | proved/trusted/excluded | proved/refuted/rejected | synthesized/known-schema/none | count |

## 완료 기준

다음 조건을 만족할 때 template generality에 대한 강한 주장을 검토한다.

- Frozen unseen-source evaluation 결과가 재현 가능하고 manifest에 바인딩된다.
- False-acceptance가 0이다.
- Positive transfer, concrete witness, rejection을 구분해 보고한다.
- Negative 결과 중 known-schema와 synthesized witness를 구분한다.
- `CALL_EX_PY`와 `CALL_KW_BOUND_METHOD`를 opcode identity, negative template,
  known-failure table 및 수작업 witness 없이 다시 발견한다.
- 같은 공통 effect engine이 guarded positive 대조군 `CALL_KW_PY`를 증명하거나
  최소한 false counterexample 없이 UNSAT certificate를 생성한다.
- 합성된 recursion repair를 재추출한 뒤 전체 observation-difference query가
  UNSAT이고 kernel certificate가 통과한다.
- 같은 effect engine이 13개 `LOAD_ATTR_*`, 2개 `LOAD_GLOBAL_*`, 2개
  `LOAD_SUPER_ATTR_*`의 installer/runtime/generic/mutation dataflow를 추적한다.
- LOAD guard-deletion 평가에서 concrete cache/version/mutation witness 또는
  kernel-checkable UNSAT/rejection 사유를 생성한다.
- 모든 LOAD 결과는 핵심 cache contract를 `derived`, `trusted`, `excluded`로
  분류한 assumption ledger를 포함한다.
- Template과 normalized contract bundle의 singleton 비율이 감소한다.
- 주요 cached family에서 핵심 invariant가 결론에 가까운 trusted contract로 남지
  않고 installer/invalidation 모델에서 더 많이 도출된다.
- 새로운 guard-deletion mutation의 상당 부분이 단순 rejection이 아니라 concrete
  witness로 이어진다. 목표 비율은 평가 전에 사전 등록한다.
- Template 추가 없이 처리한 새로운 CPython source revision을 최소 하나 공개한다.

## 우선순위 요약

```text
P0  현재 overfitting 수치 자동 보고
P0  template/contract frozen evaluation mode
P1  CALL 계열 + LOAD specialization 17종 negative-template-free discovery pilot
P1  counter/cache 공통 effect IR과 template-independent witness/repair synthesis
P1  LOAD_ATTR/LOAD_GLOBAL/LOAD_SUPER_ATTR provenance 및 assumption ledger
P1  네 가지 의미적 meta-template로 proof body와 contract 압축
P1  LOAD cache_sound의 installer/invalidation derivation 확대
P2  singleton template 합병 및 manual semantic cost 감소
```

Coverage를 더 늘리기 전에 이 평가와 압축을 우선한다. 앞으로의 핵심 결과는
"몇 개를 처리했는가"가 아니라 "동결된 몇 개의 독립 의미 schema가 보지 않은
몇 개를 처리했는가"로 보고한다.
