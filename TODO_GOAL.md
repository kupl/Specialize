# Goal: 조합 화이트리스트 없는 EffectIR 기반 증명 합성

## 문제

현재 상위 ProofPlan과 Rocq composition theorem은 일반적이지만, family matcher는
다음 요소의 **완성된 조합**을 `variant`로 미리 등록해야 한다.

```text
guard domain
+ action semantics/arity
+ stack protocol
+ cleanup protocol
+ deopt/exit profile
```

이 구조에서는 시스템이 각 요소를 이미 이해하더라도 새로운 조합이 등장하면
fail-closed된다. 최신 CPython main의 `TO_BOOL_INT`가 그 사례다.

```text
CPython 변경:
  _GUARD_TOS_INT
  -> _GUARD_TOS_EXACT_INT

추출 결과:
  guard       = PyLong_CheckExact / exact-int
  installation= PyLong_CheckExact / exact-int
  action      = _TO_BOOL_INT / truth-long-is-zero
  action stack= input 1, output 2 (결과와 원래 입력을 남김)
  cleanup     = _POP_TOP_INT
  net effect  = 입력 정수 하나를 bool 하나로 교체
```

각 원자적 의미와 효과는 추출됐지만 현재 `TRUTHINESS_VARIANTS`에는 다음 두 조합만
있다.

```text
exact-compact-int + retained input + separate POP cleanup
exact-int         + action-consuming replacement
```

따라서 새로 등장한 다음 조합은 선택되지 않는다.

```text
exact-int + retained input + separate POP cleanup
```

이 문제를 새 `TruthinessVariantSpec` 하나로 막지 않는다. 그렇게 하면 조합
화이트리스트를 계속 확장하게 된다.

## 최종 목표

원자적 semantic contract만 사람이 검토해 제공하고, guard/action/cleanup/deopt의
조합은 typed EffectIR와 proof obligation으로부터 자동 합성한다.

```text
SpecializationRule
  -> typed EffectIR components
       GuardContract
       ActionContract
       StackTransition
       CleanupTransition
       DeoptTransition
  -> component compatibility 검사
  -> 순 stack/effect transition 계산
  -> typed proof obligation 생성
  -> 공통 Rocq lemma 합성
  -> kernel check
```

없앨 대상은 **완성된 조합의 화이트리스트**다. 다음과 같은 원자적 의미
catalog/contract는 없애지 않는다.

- `PyLong_CheckExact -> ExactInt`
- `_PyLong_CheckExactAndCompact -> ExactCompactInt`
- `_PyLong_IsZero -> 정수의 zero test`
- stack pop/close/retain/replace의 의미
- 새로운 C helper의 의미와 Rocq witness
- 관찰 경계와 명시적인 proof-profile exclusion

증명기가 알 수 없는 C 함수의 의미를 이름으로 추측해서는 안 된다. 원자적
contract가 없거나 효과 합성에 필요한 side condition을 증명할 수 없으면
fail-closed해야 한다.

## 1차 구현 범위: exact-value truthiness

먼저 `truthiness.exact-value.v1`에 한정해 조합 화이트리스트를 제거한다.

### EffectIR 분해

- [x] runtime guard를 값 도메인과 exit transition으로 독립 정규화한다.
- [x] installer selector를 값 도메인과 독립적으로 추출하고 runtime guard와의
      implication/equality obligation을 만든다.
- [x] fast action을 논리 연산, 전제조건, 사후조건 및 물리적 stack effect로
      분리한다.
- [x] cleanup을 action과 별개의 stack/resource transition으로 정규화한다.
- [x] macro 전체의 고정된 part tuple 비교 대신 각 transition을 순서대로 합성해
      순 stack effect를 계산한다.
- [x] `retained input + POP`과 `action-consuming replace`가 같은 논리적
      `replace(1, 1)` 결과를 만들 수 있음을 공통 stack lemma로 증명한다.

### ProofPlan 및 Rocq 합성

- [x] 값 도메인, action precondition 및 installer invariant의 호환성으로
      `guard-sufficiency`를 생성한다.
- [x] action contract와 generic truthiness semantics로
      `fast-generic-agreement`를 생성한다.
- [x] guard 이전 prefix와 cleanup 전후 상태를 사용해 `effect-free-deopt`를
      생성한다.
- [x] 위 결과를 공통 `conditional-dispatch-refinement` theorem에 연결한다.
- [x] template variant ID가 아니라 typed component와 obligation 결과로 Rocq
      binding 및 artifact를 생성한다.
- [x] 기존 `KIntExact` 모델을 새 exact-int stack protocol과 자동 연결한다.

### Variant 구조 정리

- [x] `TRUTHINESS_VARIANTS`의 완성된 조합 나열을 제거하거나 다음의 독립적인
      원자 catalog로 분해한다.
  - 값 도메인/guard semantics
  - action semantics
  - stack/cleanup algebra
  - Rocq logical kind binding
- [x] 두 catalog의 원소를 합친 tuple을 다시 사실상의 variant ID로 만들지 않는다.
- [x] matcher가 opcode, uop 이름 또는 macro 전체 signature로 조합을 선택하지
      않는지 AST audit를 추가한다.

## 금지하는 구현

- `TO_BOOL_INT` 이름을 검사하는 조건문 추가
- `_GUARD_TOS_EXACT_INT + _TO_BOOL_INT + _POP_TOP_INT` 전용 분기 추가
- 새 exact-int/separate-cleanup `TruthinessVariantSpec` 추가
- source predicate 문자열만 같다는 이유로 의미 contract를 선택
- 알 수 없는 action/effect를 무시하고 기존 Rocq 모델로 내려보내기
- matcher를 느슨하게 만들어 구조적 불일치를 통과시키기
- kernel check 없이 `proved`로 표시하기

## 테스트 및 완료 조건

최신 CPython main의 `TO_BOOL_INT`가 다음을 만족해야 한다.

```text
extraction_status                 = ok
match_status                      = unique
proof_status                      = proved
kernel_check_status               = passed
kernel_binding_validation_status  = passed
positive_binding_validation_status= passed
```

추가 완료 조건:

- [x] 신규 opcode별/조합별 화이트리스트 없이 위 결과를 얻는다.
- [x] `TO_BOOL_BOOL`, `TO_BOOL_LIST`, `TO_BOOL_NONE`, `TO_BOOL_STR` 기존 증명이
      모두 유지된다.
- [x] consuming truthiness held-out 회귀가 모두 통과한다.
- [x] uop alpha-renaming 후에도 동일한 EffectIR와 ProofPlan을 생성한다.
- [x] 잘못된 guard predicate는 거부한다.
- [x] action의 zero-test 의미 또는 입출력 stack effect가 바뀌면 거부한다.
- [x] cleanup 삭제, 중복 또는 순서 변경으로 net stack effect가 달라지면 거부한다.
- [x] installer가 exact-int를 보장하지 않으면 거부하거나 open obligation으로
      남긴다.
- [x] 알 수 없는 runtime effect 또는 관찰 가능한 side effect가 추가되면
      fail-closed한다.
- [x] 생성된 theorem과 source/EffectIR/contract binding hash를 검증한다.
- [x] 최신 main 전체 `--all-discovered --kernel-check`를 다시 실행한다.

현재 측정 기준인 CPython `cd98657f0a8767e44c1db40dadedb5e278f7bdac`에서 다른
결과가 변하지 않는다면 기대되는 증분은 다음과 같다.

```text
positive refinement: 85/91 -> 86/91
formal verdict:       87/91 -> 88/91
TO_BOOL_INT:          unsupported-pattern -> proved
```

이 수치는 고정된 목표값이 아니라 회귀 탐지용 기준이다. CPython main 또는 다른
규칙의 상태가 바뀌면 각 rule-level 결과와 분모를 함께 다시 보고한다.

## 완료 검증 (2026-08-13)

CPython main `cd98657f0a8767e44c1db40dadedb5e278f7bdac`에서 전체
`--all-discovered --kernel-check`를 실행했다.

```text
extraction ok:                91/91
unique structural match:     91/91
positive refinement proved:  89/91
failure region proved:        2/91
formal verdict:              91/91
kernel check passed:          91/91
```

`TO_BOOL_INT`는 `exact-int + retained-input-then-pop` 컴포넌트 합성으로
`unique/proved/passed`가 되었고, kernel binding 및 positive binding 검증도
통과했다. 나머지 네 exact-value truthiness 규칙도 같은 검증 상태를 유지했다.

관련 unit/mutation/alpha-renaming/held-out/report 회귀와 생성된 공통
`ToBoolCRISProof.vo`가 Rocq 커널에서 통과했다.

후속 검증에서 CPython cases generator가 `SYNC_SP`, `SAVE_STACK`,
`RELOAD_STACK`을 같은 `sync_sp` instruction property로 분류한다는 사실을
공통 `cpython.frame-stack-sync.v1` 원자 contract로 반영했다. 두 source
protocol은 같은 semantic hash를 사용하지만, 실제 연산의 삭제·중복·혼합 및
frame switch 전후 순서 변경은 fail-closed한다.

```text
BINARY_OP_SUBSCR_GETITEM           proved / kernel passed
LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN  proved / kernel passed
LOAD_ATTR_PROPERTY                 proved / kernel passed
```

## 후속 확장 순서

1. exact-value truthiness
2. pure binary
3. direct subscript와 단순 mutation family
4. cache/version stability family
5. CALL/frame-entry family

각 단계에서 새 family의 완성된 조합을 공통 registry에 추가하는 방식은 허용하지
않는다. 필요한 것은 새로운 **원자적 의미 contract** 또는 새로운 **효과 합성
lemma**여야 하며, 어느 쪽을 추가했는지 TCB inventory에 구분해 기록한다.

CALL/cache 단계에서는 다음 효과가 추가로 필요하다.

- installer가 cache invariant를 수립한다는 증명
- producer/consumer cache layout의 일치
- version stability 또는 invalidation
- recursion/counter transition
- frame-entry safety
- observable call boundary

이 효과들도 완성된 CALL variant로 묶지 않고 독립적인 typed obligation과 Rocq
composition lemma로 확장한다.

## 후속 Goal: GuardIR lattice + 공통 CEGIS guard 완화

opcode/family별 완화 후보 화이트리스트를 제거하고, source predicate의 원자 의미와
논리 구조만으로 유한 후보 lattice를 만든다.

- [x] `And`/`Or`, exact/subtype, compactness, integer threshold, identity,
      routing, capacity를 표현하는 정규화 GuardIR을 추가한다.
- [x] implication order와 정규화된 meet/join을 구현한다.
- [x] reviewed atomic predicate contract로만 source predicate를 GuardIR에 내린다.
- [x] opcode, family, template ID, uop 이름을 읽지 않는 후보 생성기를 만든다.
- [x] Rocq proof/refutation oracle을 사용하는 공통 CEGIS 탐색기를 만든다.
- [x] 반례의 상향 폐쇄로 더 넓은 unsafe 후보를 제거한다.
- [x] 서로 비교 불가능한 maximal safe 후보를 모두 반환한다.
- [x] open/profile-conditional 후보가 maximality를 바꿀 수 있으면 패치를 막는다.
- [x] conjunct 삭제, exact→subtype, exact+compact→exact, recursion threshold를
      공통 lattice에서 재현한다.
- [x] `TO_BOOL_INT`와 `CALL_KW_PY` patch가 공통 경로로 생성되고 재추출됨을 확인한다.
- [x] rename, conjunct order, held-out identity 독립성 테스트를 추가한다.
- [x] GuardIR/CEGIS/proof/source hash를 C patch manifest에 묶는다.
- [x] 후보 생성기 identity 독립성 AST audit와 정량 평가기를 추가한다.
- [x] CPython 3.14, 3.15, main 전체 fresh extraction/kernel/guard 회귀를 고정한다.
- [x] 전체 테스트와 생성 artifact audit를 마치고 정량 결과를 문서화한다.

사람이 계속 제공하는 TCB 경계는 atomic predicate contract/source lowering,
family별 Rocq semantics/lemma, observation profile이다. 임의의 C helper 의미를
이름만 보고 추측하거나, source lowering이 없는 증명 결과를 패치로 내보내지 않는다.

## 사용자에게서 받을 구현 Goal

```text
TODO_GOAL.md의 "1차 구현 범위: exact-value truthiness"를 구현하라.
TO_BOOL_INT 전용 분기나 새 조합 variant를 추가하지 말고, guard/action/cleanup을
독립 typed EffectIR component로 분해하여 기존 KIntExact 의미와 공통 stack lemma를
조합하라. 모든 mutation/held-out 회귀와 최신 CPython main 전체 kernel check를
통과시키고 rule-level 증명률 변화를 보고하라.
```
