# TODO 4: Effect-IR goal-directed specialization proofs

## 이번 리팩터링의 완료 기준

핵심 질문은 leaf template 수 자체가 아니다.

> 새 specialization이 들어왔을 때 기존 leaf template 이름을 찾기 전에,
> 이름이 제거된 typed Effect IR만으로 capability, typed proof obligation,
> proof schema와 공통 Rocq composition theorem을 결정할 수 있는가?

현재 production 순서는 다음과 같다.

```text
SpecializationRule
  -> NormalizedRule                  source normalization
  -> ProofEffectIR                   name-erased typed effects
  -> SemanticCapability[]            available facts
  -> TypedProofObligation[]          independent VCs
  -> GoalDirectedProof               common theorem selected here
  -> extraction adapter (optional)   source-bound evidence rendering only
  -> semantic-schema contract binding
  -> Rocq kernel check
```

`proof_synthesis.py`는 registry, matcher, family module 및 Rocq renderer table을
import하지 않는다. 또한 `opcode`, `family`, `uop`, `helper`, exact `contract_id`
필드를 읽지 않는다. 이 조건은 자동 AST audit와 mutation test로 검사한다.

## leaf template의 새 역할

기존 38개 사용 template과 family matcher는 당장 삭제하지 않았다. 이들은 다음
source-bound 차이를 처리하는 **extraction adapter**다.

- CPython macro/uop의 서로 다른 stack 및 cache layout
- family별 construction report를 concrete Rocq model parameter에 연결하는 코드
- 기존 generated module 형식과 theorem marker 검증

이 adapter 선택은 `GoalDirectedProof`가 `ready`가 된 뒤에만 실행된다. Adapter는
`proof_schema_id`와 `composition_theorem`을 변경할 수 없다. Renderer API는 이미
합성된 `proof_goal` 인자를 필수로 받으며, kernel dependency 검사는 leaf theorem이
아니라 Effect-IR가 선택한 공통 theorem을 대상으로 한다.

따라서 "38개 template을 다른 registry로 옮긴 것"과는 구분된다. 38개는 여전히
source syntax/model adapter 수로 보고하고, proof schema 수에는 포함하지 않는다.

## 사람이 주는 helper contract와 자동 adapter

Pure binary helper 경로에서는 leaf matcher보다 먼저 다음 과정을 실행한다.

```text
사람: HelperSemanticContract
  - 정확한 C helper binding
  - operation/value domain
  - guard 및 fast-action assertion 요구사항
  - stack/cleanup/exit protocol
  - Rocq helper contract 및 generic-agreement witness
                    |
                    v
자동: ProofEffectIR + AdapterEffectIR 일치 검사
  -> typed obligation 및 contract requirement 생성
  -> 공통 PureBinaryTemplate instance 생성
  -> goal-directed composition 연결
  -> Rocq kernel check
```

따라서 입력은 helper **이름만**이 아니다. Helper의 의미 자체와 Rocq witness는
증명기가 C 함수의 임의 의미를 발명할 수 없으므로 사람이 검토하여 제공하는 TCB다.
반면 opcode/family별 adapter 선택, guard/action/cleanup/deopt 모양 검사, 증명의무
구성, Rocq record 채우기와 kernel 제출은 자동이다. Helper 이름으로 `add`를
추측하지 않고, source에서 추출한 action/generic operation이 계약의 operation과
같은지를 검사한다. 한 helper가 여러 연산에 쓰일 수 있으므로 계약 해석 키도
`(source_helper, semantic_operation)`이다.

Known contract의 guard, assertion, stack cleanup, runtime effect 또는 exit가 달라지면
legacy leaf adapter로 물러나지 않고 reject한다. Contract가 아예 없으면 기존 adapter
경로가 처리할 수는 있지만, 자동 helper adapter 자체의 증명은 open으로 남는다.

현재 pinned 3.15.0b4 inventory에서 helper contract 경로를 사용하는 것은
`BINARY_OP_ADD_INT`, `BINARY_OP_MULTIPLY_INT`, `BINARY_OP_SUBTRACT_INT` 3개다.
이름을 바꾼 synthetic family/helper에는 leaf match가 전혀 없지만, 동일한 의미
contract 하나를 추가하면 생성된 Rocq 증명이 kernel을 통과한다. 현재 generator의
helper 범위는 pure integer binary의 separate-cleanup/consuming-action protocol이다.

## CALL/cache structural contract와 자동 adapter

CALL/cache에는 C helper 하나의 순수 의미만으로 표현할 수 없는 frame entry,
cache producer/consumer join, version stability/invalidation, observable call 경계가
있다. 따라서 기존에 사람이 검토한 `TemplateSpec` variant를 다음 공통 계약으로
content-address하여 사용한다.

```text
사람: StructuralAdapterContract + Rocq soundness model
  - construction kind / generic operation
  - installation invariant
  - producer-consumer protocol
  - stability/invalidation protocol
  - execution/frame protocol
  - guard/action/stack/observable shape
                    |
                    v
자동: exact six-field protocol join
  -> selected profile의 fail-closed source-shape validation
  -> AdapterEffectIR + contract binding 생성
  -> Rocq model instance 및 goal composition 생성
  -> kernel check
```

이 경로는 family/opcode 이름이나 registry 순서로 profile을 고르지 않는다. 위의
여섯 semantic protocol field가 정확히 하나의 계약을 골라야 하며, 그 후 기존
family validator는 **검색기**가 아니라 선택된 계약의 source-shape validator로만
호출된다. 알려진 construction kind에서 installer/stability/execution protocol이나
guard/action shape가 달라지면 legacy leaf matcher로 fallback하지 않고 reject한다.

Pinned 3.15.0b4에서는 CALL 25개와 cache/construction-backed 21개, 합계 46개가
`effect-ir.call-cache.v1` adapter를 사용한다. Helper 3개까지 합치면 전체 91개 중
49개가 자동 adapter 경로다. 21개 cache 범위는 LOAD/STORE attribute cache,
LOAD_GLOBAL, `BINARY_OP_SUBSCR_GETITEM`, `BINARY_OP_EXTEND`,
`TO_BOOL_ALWAYS_TRUE`를 포함한다. Catalog에는 pinned 및 held-out source shape를
포괄하는 사람이 검토한 semantic variant profile 87개가 있다.

여기서 자동화되었다고 주장하는 것은 adapter 선택, EffectIR 구성, proof binding,
renderer 연결과 kernel 제출이다. CALL frame semantics, cache agreement/stability 및
Rocq model theorem을 C에서 임의로 발명하는 것은 아니다. 새 semantic behavior에는
여전히 사람이 의미 계약과 soundness model을 제공해야 한다. 반대로 새 opcode가
기존 계약과 동일한 protocol을 만족하면 opcode별 adapter 코드를 새로 쓰지 않는다.

## typed obligation vocabulary

현재 자동 합성되는 독립 의무는 다음을 포함한다.

- `guard-sufficiency`
- `fast-generic-agreement`
- `effect-free-deopt`
- `guard-entails-action-domain`
- `contract-establishes-action-domain`
- `source-establishes-action-domain`
- `installer-establishes-cache-invariant`
- `cache-stability-or-invalidation`
- `counter-transition-safety`
- `frame-entry-safety`
- `exception-observation-preservation`
- `selector-order-agreement`
- `conditional-dispatch-refinement`
- `observation-difference` (negative claim)

Fast-action `assert`는 모두 같은 종류가 아니다. Exact-type assertion은 runtime
guard가 충족해야 하고, helper result/error coherence는 helper contract가,
compile-time layout constant는 source extraction이 충족해야 한다. 공통 predicate와
assertion semantic catalog가 이 discharge mode를 제공하지만 proof schema를
선택하지는 않는다. 미등록 assertion은 `unresolved`로 남아 fail-closed 된다.

## 남은 공통 proof schema

정확히 네 개로 강제하지 않고 claim polarity가 요구하는 최소 두 개를 유지한다.

1. `proof-schema.conditional-dispatch.v1`
   - positive 89 rules
   - `CPythonSpecialization.conditional_contextual_refinement`
   - guard가 참이면 fast/generic agreement, 거짓이면 effect-free deopt를 조합한다.
2. `proof-schema.observation-refutation.v1`
   - source-bound failure regions 2 rules
   - `GoalDirectedRefutation.observation_difference`
   - 한 상태의 관찰 차이를 전역 contextual-refinement 반례로 올린다.

두 번째는 결론의 polarity가 반대이므로 positive schema에 억지로 합칠 수 없다.

## contract 선택

Extraction adapter가 source-bound candidate records를 제공한 뒤, proof layer는
`contract_id`, `source_contract`, provenance와 concrete predicate value를 제거한
`semantic_contract_schema_id`로만 resolve한다. 같은 semantic schema candidate가
둘 이상이면 registry 순서나 exact ID로 고르지 않고 ambiguous로 reject한다.
Exact contract record는 선택 키가 아니라 최종 provenance evidence로만 보존한다.

## 자동화된 감사와 보고

`CPython315GoalDirectedProofs.{json,md}`가 다음을 재계산한다.

- before/after proof schema 수
- singleton schema 수
- normalized semantic contract bundle 수
- manual semantic theorem LOC
- typed obligation/capability 사용 횟수
- selector-core의 concrete-name AST read/import 여부
- goal synthesis가 leaf matcher보다 먼저 실행되는지
- 모든 production Python 파일에서 남은 concrete-name read 경로의 전수 목록
- `GoalDirectedProof` 생성 권한이 `proof_synthesis.py` 하나뿐인지
- goal synthesis 호출자가 goal-first pipeline 두 경로뿐인지
- 현재 인벤토리가 가리키는 91개 Rocq 파일에 legacy meta-template 우회가 없는지

현재 측정에서 Python lowering/search mechanism LOC는 manual semantic LOC와 따로
보고한다. 자동화 코드를 숨겨 semantic code 감소로 주장하지 않기 위해서다.

고정된 CPython 3.15.0b4 결과에서는 production Python 217개 파일을 모두 감사했고,
구체 이름을 읽는 77개 파일을 extraction/evidence/reporting 경로로 열거했다.
`GoalDirectedProof`를 생성하는 파일은 `proof_synthesis.py` 하나뿐이고, goal synthesis
호출자는 goal-first 순서를 검사하는 `pipeline.py`, `instantiate.py` 두 파일뿐이다.
현재 인벤토리가 도달하는 Rocq 파일 91개에서는 legacy `MetaTemplates` 의존과 공통
`ProofObligations`가 없는 positive proof가 모두 0개다. 세부 파일 목록과 source hash는
`CPython315GoalDirectedProofs.json`에 기록한다. Production inventory 생성 레시피도
역사적 `MetaTemplates.v`를 더 이상 컴파일하지 않는다.

## 남은 한계와 후속 작업

- `normalize.py`의 일부 predicate meaning recognition은 아직 CPython source condition
  shape와 family context를 사용한다. 이는 proof dispatch가 아니라 lowering이지만,
  더 많은 의미 ID를 공통 predicate catalog로 옮기는 것이 바람직하다.
- Adapter renderer와 기존 family model theorem은 concrete evidence 생성/검증을 위해
  남아 있다. 새 generic Rocq model synthesis가 확대되면 adapter 수도 줄일 수 있다.
- Helper semantics와 generic agreement의 신뢰 경계는 계속 contract/report에 명시한다.
- 모호한 semantic contract schema, 새 assertion shape, 빠진 generic effect 및 빠진
  deopt effect는 자동 선택하지 않고 `rejected/open`으로 남긴다.
- Post-development RQ3/held-out 실험은 이번 범위에서 수행하지 않는다.
