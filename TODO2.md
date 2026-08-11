# TODO 2

## Guard mutation 정리

다음 guard-deletion mutation은 실제 safe relaxation 탐색에서 성과가 없으므로
제거할 예정이다.

- `version-equality-deletion`
  - Version guard 삭제 결과는 전부 `guard-necessary` 또는 미해결이다.
- `layout-predicate-deletion`
  - Layout guard 삭제 결과는 전부 `guard-necessary` 또는 미해결이다.
- `descriptor-predicate-deletion`
  - Descriptor predicate 완전 삭제에서는 안전한 완화 사례가 없다.

위 mutation들의 후보 생성과 분석 경로를 제거하고, 이들에 의존하는
recommendation 및 C fix/source-realization·materialization 코드도 함께 제거한다.
관련 테스트, 문서, 생성 산출물도 새 mutation grammar에 맞게 갱신한다.

`routing-predicate-deletion`은 실제 safe relaxation 사례가 있으므로 이번 제거
대상에 포함하지 않는다. Descriptor 관련 `exact-type-to-subclass` 완화 역시
descriptor predicate 완전 삭제와 다른 mutation이므로 유지한다.

## 의미적 maximal guard relaxation 선택

현재 maximal 선택은 `generalization_atoms_removed`의 집합 포함관계에
의존한다. 이를 개발자가 붙인 atom label이 아니라, 안전한 완화 후보들이
실제로 허용하는 상태 영역의 포함관계에 기반하도록 바꾸는 방안을 검토한다.

현재 `negative_obligation`은 다음과 같은 unsafe witness의 존재를 묻기 때문에,
이미 `safe-relaxation`으로 증명된 후보들의 영역 크기를 직접 비교할 수 없다.

```text
exists s,
  mutated_guard(s) /\
  ~ original_guard(s) /\
  ~ refinement(s)
```

따라서 원래 guard를 `G0`, 두 안전 후보를 `GA`, `GB`라고 할 때 새로 허용된
영역을 다음처럼 정의하고, 별도의 pairwise dominance obligation을 추가한다.

```text
NewA(s) := GA(s) /\ ~G0(s)
NewB(s) := GB(s) /\ ~G0(s)

forall s, NewA(s) -> NewB(s)
exists s, NewB(s) /\ ~NewA(s)
```

두 조건이 모두 커널 검증되면 `NewA`가 `NewB`의 strict subset이므로 A를
maximal recommendation에서 제외한다. 원래 guard가 모든 후보에 포함된다는
계약이 있으면 `GA -> GB`와 `GB /\ ~GA` witness로 단순화할 수 있다.

구현 검토 사항:

- 같은 conjunct의 `safe-relaxation` 후보끼리만 pairwise 비교한다.
- inclusion theorem과 strict-extension witness를 Rocq kernel artifact에
  결합한다.
- 포함관계가 증명되지 않은 후보들은 임의로 정렬하지 않고 incomparable 또는
  open obligation으로 남긴다.
- `generalization_atoms_removed`는 설명 및 사전 필터용 metadata로만 유지하고,
  최종 maximal 판정 근거에서는 제외한다.
- C-like predicate 문자열 비교가 아니라 각 mutation adapter가 제공하는 Rocq
  guard semantics를 사용한다.
- 후보 수가 conjunct당 소수이므로 O(n^2) pairwise 검증 비용은 허용 가능한지
  측정한다.

이 변경으로 얻는 maximal은 여전히 유한 mutation grammar가 생성한 후보
집합 안에서의 semantic maximal이다. 임의의 논리식 전체에서 weakest safe
guard를 합성하는 것은 범위에 포함하지 않는다.

## Guard repair의 deopt 안전성

반례 repair에서 기존 guard의 조건만 같은 위치에서 강화하는 경우와, 새로운
guard를 별도 위치에 삽입하는 경우를 구분한다.

- 기존 guard의 조건만 강화하고 guard 이전 실행 prefix가 바뀌지 않으면 기존
  `deopt-preservation` 증명을 재사용한다.
- 새로운 guard를 삽입하면 새 guard 이전에 실행되는 C/source-IR prefix가
  generic 재실행에 필요한 상태를 훼손하지 않는지 별도로 검증한다.

현재 family model은 대부분 `deopt s := s`로 정의되어 있어
`deopt-preservation`이 reflexivity로 끝난다. 따라서 이 증명만으로는 실제 C
prefix가 operand stack, instruction pointer, exception state, reference count,
recursion counter, cache 또는 heap을 변경한 뒤 deopt하는 문제를 검출할 수
없다.

구현 검토 사항:

- repair placement부터 새 guard까지의 source-IR effect를 분류한다.
- generic 재실행 전에 복구되지 않는 stack write/pop, IP 변경, exception 변경,
  refcount 변경, counter 변경 및 기타 visible side effect가 있으면 해당 배치를
  거부한다.
- opcode별로 모델에 포함되지 않은 concrete CPython 상태도 placement safety
  계약의 protected effect 목록에 포함한다.
- C materializer가 guard를 안전한 prefix 경계에 배치했음을 재추출 결과로
  확인하고 manifest에 근거를 기록한다.
- repaired semantics에 기존 `deopt-preservation`을 적용할 수 있다는 근거와
  최종 `conditional-dispatch-refinement` 재구성을 proof artifact에 포함한다.

즉, guard 강화로 새로 deopt되는 상태 영역의 크기 자체를 다시 증명하는 것이
아니라, 그 상태들이 deopt할 때까지 실행한 prefix와 새 guard의 실제 배치가
안전한지를 검증한다.

## 공통 predicate semantic catalog

guard, installation condition, fast-action `assert(...)`가 같은 CPython
predicate를 서로 다른 매핑 테이블과 family별 로직으로 해석하는 중복을
제거한다. 예를 들어 `PyLong_CheckExact`의 의미는 어느 추출 경로에서든
동일한 `exact-int` Rocq semantics로 낮춰져야 한다.

구현 검토 사항:

- 현재의 guard `PREDICATE_SEMANTICS`, fast-action
  `_ACTION_ASSERTION_SEMANTICS`, installation certificate의 family별 predicate
  해석을 하나의 typed `PredicateSemanticCatalog`로 통합한다.
- 각 catalog entry에 C predicate 이름, arity, operand kind, Rocq predicate,
  logical/physical stack binding 제약과 적용 가능한 source context를 명시한다.
- guard·install·assert 추출물이 같은 catalog entry ID와 의미 hash를
  ProofPlan, provenance ledger, generated Rocq artifact에 기록하게 한다.
- 동일 C predicate가 경로별로 다른 의미·arity·operand binding으로
  해석되면 generation을 fail-closed한다.
- 미등록 predicate는 문자열 추출만 보존하고 `unresolved`로 남기며,
  명시적 template/contract 없이 증명에 사용하지 않는다.
- 기존 compact-int pilot과 guard/installation 회귀를 공통 catalog으로
  이전한 후, predicate 삭제·이름 변경·arity 변경·잘못된 stack
  binding이 세 경로 모두에서 fail-closed하는 mutation test를 추가한다.
