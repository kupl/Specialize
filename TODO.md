# CPython specialization 템플릿 자동 증명기 TODO

## 0. 연구 목표

CPython의 specialization DSL과 관련 C 소스에서 specialization rule을 자동으로
추출하고, 구조에 맞는 증명 템플릿을 선택하여 다음 conditional contextual
refinement를 Rocq/CRIS 커널이 검사하는 형태로 자동 생성한다.

```text
Guard(s)  -> Specialized(s)        ⊑ Generic(s)
¬Guard(s) -> Generic(Deopt(s))     ⊑ Generic(s)
-------------------------------------------------
             Dispatch(s)           ⊑ Generic(s)
```

### 0.1 핵심 연구 질문

이 프로젝트의 최종 평가는 다음 두 연구 질문에 답해야 한다. 많은 pinned
specialization을 같은 revision에서 재증명한 개수만으로 연구가 완료됐다고 보지
않는다.

#### RQ1 — 기존 증명은 CPython 업데이트에 얼마나 자동 재사용되는가?

시점 `T`에서 extractor/normalizer/template/contract/공통 Rocq lemma registry를 먼저
동결하고, 그 뒤 선택한 수정하지 않은 CPython revision `T+1`을 한 번 실행한다.
새 opcode 이름이나 rule별 backend를 실행 전에 등록하지 않는다.

```text
frozen verifier at T + untouched CPython at T+1
  -> exhaustive discovery
  -> zero-touch proved | safe non-success
  -> immutable first-run report
```

주요 결과는 다음을 분리해 보고한다.

- `zero-touch proved`: registry 수정 없이 자동 발견부터 Rocq kernel check까지 성공
- `contract-assisted`: 새 trusted contract 승인 뒤 성공
- `template-assisted`: 새 template/공통 lemma 추가 뒤 성공
- `extractor-assisted`: 새 source/DSL protocol 지원 뒤 성공
- `unsupported`/`open-obligation`/`extraction-failure`: 끝까지 남은 안전한 실패
- `verification-failure-region`: refinement 부정을 kernel witness가 확인

최종 zero-touch 분모는 held-out revision에서 발견된 **새로 생겼거나 의미가 바뀐
specialization 전체**다. unchanged rule 재생 성공과 changed/new rule 일반화 성공을
분리한다. 최초 실행은 절대 덮어쓰지 않고, adaptation은 parent run을 가진 별도
lineage로만 기록한다.

RQ1 완료 조건:

- [x] 최소 두 개의 unseen update에 같은 freeze-first protocol을 적용한다.
- [x] discovery completeness, zero-touch proof rate, safe-failure taxonomy와
  adaptation effort를 revision별로 같은 표에 기록한다.
- [x] 기존 proof/template의 실제 재사용 단위를 theorem dependency와 artifact hash로
  증명한다.
- [x] 최초 실행, adaptation 실행, strict replay와 평가 스크립트를 공개 가능한
  artifact로 보존한다.

#### RQ2 — 실제 specialization guard는 충분하고 최소한인가?

추출된 guard를 conjunction `G = g1 /\ ... /\ gn`으로 정규화하고, 원래 guard와
각 conjunct를 삭제·완화한 guard를 서로 다른 obligation으로 생성한다.

너무 느슨한 guard 후보:

```text
exists s,
  G(s) /\
  ~ contextual_refinement (Specialized(s)) (Generic(s))
```

제거 가능한 guard 후보 `gi`:

```text
forall s,
  G_without_gi(s) ->
  contextual_refinement
    (Specialized_under G_without_gi s)
    (Generic(s))
```

각 mutation은 정확히 다음 중 하나로 분류한다.

| 판정 | 필요한 증거 | 의미 |
|---|---|---|
| `safe-relaxation` | 완화된 guard의 refinement theorem이 kernel 통과 | 현재 model/profile에서 제거·완화 후보 |
| `guard-necessary` | `G_without_gi /\ ~G` 영역의 부정 witness가 kernel 통과 | 해당 완화가 의미를 깨뜨림 |
| `insufficient-guard` | 원래 `G` 영역의 부정 witness가 kernel 통과 | 실제 guard가 느슨할 가능성 |
| `open-obligation` | 양의 theorem과 부정 witness 모두 없음 | solver/model/contract 부족, 결론 금지 |
| `unsupported-mutation` | guard를 sound NSIR mutation으로 만들지 못함 | extractor/guard DSL 확장 필요 |

`safe-relaxation`은 즉시 upstream 최적화 주장이 아니다. proof profile에서 제외한
reference counting, allocation failure, free-threaded mode, tracing/JIT/signal 효과를
검토하고 실제 CPython patch/runtime 회귀를 확인해야 한다. 반대로
`insufficient-guard`도 곧바로 CPython 버그가 아니다. source reachability와 실제
runtime observation을 재현한 뒤에만 `runtime-confirmed` bug candidate로 승격한다.

RQ2 완료 조건:

- [x] guard conjunct와 provenance를 typed NSIR에서 안정적으로 열거한다.
- [x] exact-type→subclass, version equality 삭제, descriptor/type/layout predicate
  삭제 등 family별 허용 mutation grammar를 정의한다.
- [x] 각 mutation에 대해 refinement와 refutation obligation을 자동 생성한다.
- [x] positive theorem 또는 negative witness가 rule/mutation identity와 source hash에
  결합되고 Rocq kernel을 통과해야만 결론을 낸다.
- [x] 모든 지원 guard를 `safe-relaxation`, `guard-necessary`,
  `insufficient-guard`, `open-obligation`, `unsupported-mutation`으로 전수 보고한다.
- [x] kernel witness에서 최소 Python/C runtime reproducer를 생성·실행하고 formal
  model 결과와 runtime 결과를 별도 축으로 기록한다.
- [x] 기존 `BINARY_OP_ADD_INT` exact-int→subclass 반례를 첫
  `guard-necessary` end-to-end 회귀로 이전한다.

### 0.2 우선순위와 trusted contract의 역할

trusted contract 자체를 모두 C-level lemma로 증명하는 것은 두 RQ의 선행 완료
조건이 아니다. 현재 우선순위에서 contract typing은 다음 측정 오류를 막는 최소
안전 장치다.

- 제거한 guard를 contract precondition에 다시 숨겨 가짜 `guard-necessary`를 만드는
  경우
- helper postcondition을 과도하게 가정해 가짜 `safe-relaxation`을 만드는 경우
- CPython revision이 바뀌었는데 이전 helper 계약을 조용히 재사용하는 경우

따라서 중단된 pure-binary typed pre/postcondition과 독립 lint를 먼저 끝내 pipeline을
green으로 복구하되, 모든 hybrid contract를 catalog로 옮기는 작업 때문에 RQ1/RQ2
실험을 무기한 미루지 않는다. 계약을 실제 proved lemma로 대체하는 C-level helper
verification은 별도 신뢰기반 축소 연구로 측정한다.

### 0.3 작업 에이전트에 줄 persistent goal

다음 goal은 문서 작성이나 pinned parity에서 멈추지 않고 두 연구 질문의 실행 가능한
평가까지 진행한다.

```text
TODO.md의 RQ1과 RQ2를 충족하는 CPython specialization 자동 검증 시스템을
구축하라.

먼저 현재 중단된 typed-contract schema/lint를 최소 범위로 완성하여 pinned
pipeline을 다시 green으로 만들고 check/strict replay를 통과시켜라.

RQ1을 위해 verifier registry를 CPython update를 보기 전에 freeze하고, 수정하지
않은 unseen CPython revision의 모든 specialization을 자동 발견·분류하라.
zero-touch proved, assisted adaptation, safe non-success를 immutable first-run과
parent/child lineage로 측정하라.

RQ2를 위해 추출된 guard conjunct의 삭제·완화 mutation을 자동 생성하고, 각
mutation을 Rocq kernel이 확인한 refinement 또는 refutation artifact에 근거해
safe-relaxation, guard-necessary, insufficient-guard, open-obligation,
unsupported-mutation으로 fail-closed 분류하라. formal witness는 runtime
reproducer와 별도 축으로 연결하고, runtime 확인 전에는 CPython 버그라고 부르지
마라.

각 단계에서 source/NSIR/contract/theorem/artifact hash, proof profile과 observation
boundary를 보존하고, 테스트·held-out evaluation·strict replay와 TODO 증거를 함께
갱신하라. 일부 specialization의 성공이나 문서 정리만으로 goal을 완료 처리하지
마라.
```

자동화의 최종 산출물은 단순한 `proved/failed`가 아니다. 서로 다른 실패 원인을
한 enum에 섞지 않고 각 specialization을 다음 네 개의 독립된 상태 축으로
분류한다. 각 판정 근거와 source provenance도 기계 판독 가능한 보고서에
남겨야 한다.

- `extraction_status`
  - `ok`: source IR과 NSIR 생성에 성공했다.
  - `extraction-failure`: CPython 소스를 sound IR로 정규화하지 못했다.
  - `not-run`: 선행 단계 실패로 실행하지 않았다.
- `match_status`
  - `unique`: 유일한 maximal template이 일치한다.
  - `unsupported-pattern`: 일치하는 template이 없다.
  - `ambiguous-pattern`: 둘 이상의 template 중 유일한 maximal match를 정하지
    못했다.
  - `not-run`: extraction 실패 등으로 matcher를 실행하지 않았다.
- `proof_status`
  - `proved`: 생성된 Rocq 정리가 커널 검사를 통과했다.
  - `open-obligation`: template은 선택됐지만 obligation을 해결하지 못했고,
    refinement의 부정도 증명하지 못했다.
  - `verification-failure-region`: 현재 모델과 관찰 경계에서 refinement가
    성립하지 않는 입력 영역을 Rocq witness로 증명했다.
  - `not-run`: unique match가 없어 증명을 생성하지 않았다.
- `trust_status`
  - `source-derived`: proof에 필요한 사실이 모두 추출된 source evidence에서
    유도됐다.
  - `trusted-contracts-used`: 이름과 범위가 명시된 승인된 계약을 사용해 proof가
    성립했다. 이는 계약 아래에서의 조건부 증명임을 뜻한다.
  - `trusted-contract-required`: 필요한 semantic boundary는 식별했지만 사용할
    수 있는 승인된 계약이 없어 proof가 열려 있다.
  - `not-applicable`: proof를 생성하지 않은 단계다.

예를 들어 helper contract를 사용한 성공은
`proof_status=proved, trust_status=trusted-contracts-used`이고, 계약이 없어서
멈춘 경우는 `proof_status=open-obligation,
trust_status=trusted-contract-required`이다. 이 두 경우를 같은 상태로
보고하지 않는다.

`verification-failure-region`은 CPython 버그 판정과 다르다. proof generation
실패, tactic 실패, timeout, 누락된 trusted contract도 verification-failure
region으로 분류하지 않는다. 이 경우에는 fail-closed 원칙에 따라
`open-obligation` 또는 해당 선행 단계 실패로 남긴다.

### Fail-closed 불변식

- `proof_status=proved`는 생성된 최종 theorem을 Rocq kernel이 검사한 후에만
  설정한다.
- extraction, match, side-condition, contract validation 중 하나라도 실패하면
  `proved`로 승격하지 않는다.
- template을 찾지 못했을 때 이름이나 문자열이 비슷한 backend로 fallback하지
  않는다.
- proof compile 실패를 refinement 반례로 해석하지 않는다.
- `verification-failure-region`은 `~ contextual_refinement ...` 형태의 Rocq
  witness가 compile된 경우에만 설정한다.
- 보고서는 네 상태 축과 사용한 assumptions를 항상 함께 표시한다.
- evidence/construction provider 하나가 특정 CPython revision을 처리하지 못하면 그
  provider에 의존하는 rule만 non-success로 분류한다. 서로 독립인 family까지 같은
  예외로 `extraction-failure` 처리하는 전역 실패 전파는 허용하지 않는다.
- report 생성 전 pipeline이 중단된 경우 이를 `0 proved`인 정상 평가처럼 표현하지
  않는다. 별도 immutable crash artifact에 실패 stage, 예외, source/freeze identity를
  기록하고 zero-touch 분모와 rate는 `null`로 둔다.

### 시스템 수준 완료 계약

이 문서에서 말하는 "자동 증명 시스템"의 입력은 수정하지 않은 CPython checkout과
미리 동결한 template/contract registry이고, 출력은 그 revision에서 발견한 **모든**
specialization의 분류와 kernel-checkable artifact다. 사용자가 opcode 이름 목록이나
generator 함수를 새 rule마다 등록해야 한다면 아직 end-to-end 자동화가 아니다.

한 번의 실행은 다음 조건을 모두 만족해야 한다.

1. source revision에서 specialization과 installation site를 자동 열거하고, 발견된
   rule 수와 처리된 rule 수를 대조한다. 조용히 누락된 rule은 허용하지 않는다.
2. 각 rule에 대해 source IR, NSIR, structural fingerprint, match trace를 생성한다.
3. 기존 구조와 계약 범위 안의 rule은 opcode 이름에 의존하지 않고 ProofPlan과
   Rocq 모듈을 생성한다. 정상 refinement template은 다음 세 obligation 및 최종
   dispatch refinement를 kernel에 검사시키고, failure-region template은 아래의
   별도 부정 witness obligation을 검사시킨다. 두 경로를 같은 compile 결과로
   분류하지 않는다.
   - `guard_sufficient`
   - `guarded_refinement`
   - `deopt_preservation`
   - `conditional_dispatch_refinement`
4. 기존 범위 밖의 rule도 자동으로 발견하고, `extraction-failure`,
   `unsupported-pattern`, `ambiguous-pattern`, `open-obligation` 중 정확한 다음 작업을
   가리키는 상태로 fail-closed 분류한다.
5. `proved` 결과에는 사용한 source fact, trusted contract, profile exclusion,
   observation boundary, 생성 artifact hash와 Rocq/kernel 결과를 함께 기록한다.
6. 같은 source와 registry를 다시 실행하면 의미적으로 동일하고 deterministic한
   ProofPlan/report를 얻는다.

보고서 validator는 다음 impossible state를 거부해야 한다.

- `match_status != unique`인데 `proof_status = proved`
- kernel 성공 기록이 없는데 `proof_status = proved`
- 미승인 contract를 사용했는데 `trust_status = trusted-contracts-used`
- contract를 사용했는데 `trust_status = source-derived`
- 발견 집합과 보고 집합이 다른데 discovery status가 `ok`
- 부정 witness artifact가 없는데 `proof_status = verification-failure-region`

따라서 여기서 `zero-touch proved`란 registry를 동결한 뒤 새 rule을 위해
`SUPPORTED_OPCODES`, opcode별 artifact 표, matcher, template, contract 또는 proof
코드를 수정하지 않고 **자동 발견부터 kernel check까지** 성공한 경우만 뜻한다.
기존 template을 재사용했더라도 새 opcode를 목록에 손으로 추가했다면
`assisted adaptation`이지 zero-touch가 아니다.

### 자동화 성공의 기계 판정식

“자동”이라는 표현을 실행 뒤 사람이 해석하는 주장으로 남기지 않고 report
validator가 검사하는 predicate로 만든다.

```text
automatically_triaged(run) :=
  discovered_rules = reported_rules
  /\ every reported rule has one valid four-axis state
  /\ no unreported or duplicate rule identity

zero_touch_proved(run, rule) :=
  registry_frozen_before_run
  /\ extraction_status(rule) = ok
  /\ match_status(rule) = unique
  /\ proof_status(rule) = proved
  /\ kernel_check(rule) = passed
  /\ all referenced evidence/contracts/artifacts have matching hashes
  /\ no rule-specific code, mapping, template, or contract was added after freeze

kernel_witnessed_failure(run, rule) :=
  registry_frozen_before_run
  /\ extraction_status(rule) = ok
  /\ match_status(rule) = unique
  /\ proof_status(rule) = verification-failure-region
  /\ kernel_check(rule) = passed
  /\ witness proves ~ contextual_refinement for an explicit input predicate
  /\ generic/specialized observations and witness artifact hashes are recorded
```

따라서 새로운 specialization이 기존 구조에 속하지 않아
`unsupported-pattern`으로 끝나더라도 전체 실행은 `automatically_triaged`일 수 있다.
반대로 성공한 rule만 골라 실행하거나 새 opcode를 수동 목록에 추가한 실행은
kernel proof가 있더라도 `zero_touch_proved`가 아니다. coverage와 zero-touch rate의
분모는 항상 discovery 집합으로부터 계산하고 수동으로 입력하지 않는다.

### 새 specialization에 대한 사용자 관점 계약

이 프로젝트가 최종적으로 제공해야 하는 동작을 다음 acceptance scenario로
고정한다. 이 시나리오는 “파이프라인이 자동으로 실행됐다”와 “새 rule이 자동으로
증명됐다”를 혼동하지 않기 위한 최상위 계약이다.

1. 먼저 extractor, normalizer, template, trusted contract와 공통 Rocq lemma의
   registry를 freeze한다.
2. 그 뒤 나온 수정하지 않은 CPython checkout을 입력한다. 사용자는 새 opcode의
   이름이나 생성기 함수를 별도 목록에 추가하지 않는다.
3. 한 번의 실행이 새 rule을 포함한 모든 specialization을 discovery하고, 각 rule의
   source span에서 kernel artifact까지의 provenance를 report에 남긴다.
4. frozen DSL과 의미 template 범위 안의 새 rule은 자동으로 `unique + proved`가
   되고, 이것만 `zero_touch_proved`로 센다.
5. 범위 밖의 새 syntax, guard/action/effect 구조, helper 의미는 각각
   `extraction-failure`, `unsupported-pattern`, `ambiguous-pattern` 또는
   `open-obligation`으로 멈추며, report가 필요한 extractor/template/contract
   확장 지점을 지목한다.
6. non-success는 Python 프로그램에서 관찰되는 CPython 버그라는 뜻이 아니다.
   명시적 입력 영역에서 refinement의 부정을 증명한 kernel artifact가 있을 때만
   `verification-failure-region`이라고 부른다.
7. 사람의 검토로 registry를 확장한 뒤 다시 성공한 결과는 assisted adaptation으로
   새 lineage에 기록한다. 최초 frozen 실행의 zero-touch 결과를 덮어쓰거나 성공으로
   소급하지 않는다.

따라서 새 specialization 하나에 대한 정상적인 최종 출력은 다음 중 정확히 하나다.

| 결과 | 의미 | 다음 조치 |
|---|---|---|
| `zero_touch_proved` | 기존 frozen 구조와 계약으로 자동 증명되고 kernel이 검사함 | 회귀 corpus에 추가 |
| `extraction-failure` | source를 sound IR/NSIR로 만들지 못함 | extractor/normalizer 확장 |
| `unsupported/ambiguous-pattern` | 추출은 됐지만 유일한 기존 구조 template이 없음 | template/side condition 검토 |
| `open-obligation` | 구조는 알지만 lemma 또는 승인된 의미 계약이 부족함 | lemma/contract 검토 |
| `verification-failure-region` | 특정 입력 영역의 refinement 부정을 kernel이 검사함 | 모델 경계 확인 후 CPython 동작 조사 |

### 자동 증명 시스템의 Definition of Done

이 연구에서 “자동 증명기를 만들었다”는 주장은 아래 일곱 gate를 모두 분리해
통과했을 때만 사용한다. 같은 pinned revision에서 template을 개발하고 다시 돌린
높은 coverage만으로는 완료가 아니다.

1. **Exhaustiveness gate**: 수정하지 않은 checkout 하나만 입력해 발견된 모든
   specialization이 report에 정확히 한 번 나타나며 누락·중복이 0이다.
2. **Sound-success gate**: `proved`인 각 rule은 source/NSIR/contract/theorem binding
   validator와 Rocq kernel check를 모두 통과한다. legacy backend 성공은 이 판정의
   대체물이 될 수 없다.
3. **Safe-failure gate**: 모르는 구조, 승인되지 않은 helper, 불완전한 evidence,
   ambiguous match, compile 실패는 각각 명시적 non-success 상태로 남고 어떤
   경우에도 이름 기반 fallback으로 `proved`가 되지 않는다.
4. **Isolation gate**: 한 provider나 capability의 실패는 그것을 실제로 소비하는
   rule에만 전파된다. 모든 rule에 공통인 필수 단계가 실패하면 rule별 가짜 결과를
   만들지 않고 run-level failure artifact로 종료한다.
5. **Sensitivity gate**: guard 약화, effect 삭제, action/helper 교체, cache/version
   join 훼손, deopt/observation 변경 mutation이 `proved`로 잘못 수락되지 않는다.
   목표 false-acceptance는 0이다.
6. **Generalization gate**: template/contract registry를 먼저 freeze한 held-out
   CPython revision에서 최초 실행 결과를 보존하고, rule별 수정 없이 성공한
   `zero_touch_proved`, extractor/normalizer를 바꾼 `extractor-assisted`,
   평가 인프라만 바꾼 `infrastructure-assisted`, contract만 추가한
   `contract-assisted`, template/lemma까지 추가한 `template-assisted`를 분리해
   보고한다.
7. **Effectiveness gate**: 모든 rule을 안전하게 `unsupported`로만 분류하는 도구를
   자동 증명기 완성으로 세지 않는다. 적어도 하나의 held-out revision에서 freeze
   뒤 발견된 changed/new rule의 `zero_touch_proved`가 0보다 커야 한다. 최종 연구
   범위에서는 단순 exact-type/stack specialization과 `LOAD_ATTR` 같은 hybrid
   guard/imaginary-specification family 모두에 positive kernel proof가 있어야 하며,
   family별 coverage와 non-success 원인을 함께 보고한다.

따라서 구현 완료와 논문 평가 완료도 구분한다. pinned revision의 구조군 이전은
template library와 회귀 oracle을 만드는 **구현 단계**이고, frozen held-out 최초
실행은 새 specialization에 대한 자동화 주장을 검증하는 **평가 단계**다.

### 자동화 경계: 실행 자동화와 라이브러리 확장

이 시스템에서 자동화되는 것과 사람이 검토해야 하는 것을 다음처럼 고정한다.

- **자동 실행 경로**: 수정하지 않은 CPython checkout 하나를 입력하면 discovery,
  extraction, normalization, template matching, ProofPlan/Rocq 생성, kernel check와
  fail-closed report까지 한 명령으로 수행한다.
- **zero-touch 증명**: 동결된 extractor/template/contract 범위에 들어온 새 rule은
  opcode별 등록이나 proof script 수정 없이 위 경로에서 `proved`가 된다.
- **사람이 하는 확장**: 새 C 구문은 extractor/normalizer capability를, 새 의미
  경계는 reviewed contract를, 새 구조군은 template와 공통 Rocq lemma를 추가한다.
  이 결과는 각각 `extractor-assisted`, `contract-assisted`, `template-assisted`이며,
  실행 보존·검증기만 바꾼 결과는 `infrastructure-assisted`다. 어느 경우도 최초
  실행의 zero-touch 성과로 소급하지 않는다.
- **초기 비목표**: 임의의 새로운 specialization에서 새 template이나 trusted
  contract를 자동 합성하고 곧바로 신뢰하는 것은 목표가 아니다. 후보 생성기를
  추가하더라도 사람의 승인과 Rocq kernel check를 거쳐야 registry에 들어간다.

따라서 이 연구의 자동 증명기는 “무슨 C 코드든 알아서 증명하는 범용 합성기”가
아니라, **동결된 specialization DSL/semantic-template library를 자동 적용하고,
적용 범위 밖의 변화는 정확한 확장 지점으로 fail-closed하는 시스템**이다.

### 템플릿 자동 증명의 재사용 단위

자동화의 핵심은 새 specialization마다 tactic script를 새로 합성하는 것이 아니라,
구조군별 refinement 정리를 한 번 증명하고 source에서 추출한 parameter와
side condition으로 그 정리를 안전하게 인스턴스화하는 것이다.

```text
CPython source rule
  -> source-derived facts + explicit trusted contracts
  -> normalized structural parameters
  -> unique template + discharged side conditions
  -> pre-proved CRIS refinement theorem의 인스턴스
  -> rule-local generated theorem
  -> Rocq kernel check
```

각 template은 다음 두 층을 분리해야 한다.

1. **한 번 사람이 증명하는 template soundness**: template의 guard, specialized
   action, deopt, observation relation을 만족하는 모든 parameter에 대해 conditional
   contextual refinement가 성립한다는 CRIS/Rocq 정리다.
2. **매 실행 자동으로 확인하는 instantiation**: 해당 CPython rule에서 추출한
   guard/action/effect/construction fact가 template parameter와 side condition을
   만족함을 certificate와 validator로 확인하고, 위 정리를 rule-local 모듈에서
   적용한다.

따라서 generated proof가 우연히 `auto`로 닫혔다는 사실만으로 성공 처리하지 않는다.
최종 artifact는 어떤 공통 template theorem을 어떤 source fact와 contract로
인스턴스화했는지 기록해야 하며, rule-local dependency closure가 소비하지 않는
sibling capability의 evidence나 proof module에 의존해서는 안 된다. 새 rule이 기존
template의 인스턴스가 아니면 tactic 탐색을 확대해 억지로 닫지 않고
`unsupported-pattern` 또는 `open-obligation`으로 남긴다.

이 구조의 완료 조건은 다음과 같다.

- [ ] 모든 production template에 parameterized CRIS soundness theorem이 있다.
- [ ] 모든 `proved` rule에 `template theorem -> instantiation certificate ->
  rule-local theorem -> kernel artifact` dependency가 report로 남는다.
- [ ] generator가 theorem의 결론이나 observation을 바꿔도 binding validator 또는
  kernel dependency validator가 `proved` 전에 거부한다.
- [ ] 한 capability의 generated construction/proof를 제거하거나 변조해도 이를
  소비하지 않는 sibling rule의 kernel proof는 계속 성공한다.
- [ ] opcode 이름을 바꾼 동형 rule은 같은 template theorem을 사용하고, 의미 있는
  guard/action/effect 변화는 같은 template로 조용히 수락되지 않는다.

### Soundness envelope와 신뢰 경계

Rocq kernel 성공만으로 CPython C 구현과 추출된 모델의 일치까지 증명되는 것은
아니다. 최종 주장을 위해 다음 연결 사슬이 끊기지 않아야 한다.

```text
hashed CPython source span
  -> analyzer/source IR
  -> normalized specialization IR
  -> construction/invalidation evidence
  -> structural template binding + ProofPlan
  -> generated Rocq statement
  -> kernel-checked artifact
```

각 화살표의 입력 hash, 출력 hash, source span, schema version과 validator 결과를
report에서 역추적할 수 있어야 한다. 특히 generator가 잘못된 정리를 만들었지만
그 정리 자체는 kernel이 증명하는 `wrong theorem` 위험을 막기 위해, 생성 theorem의
guard/action/deopt/observation 항목이 ProofPlan과 추출 evidence에 정확히 연결됐는지
독립 validator가 검사해야 한다.

초기 연구의 정확한 주장은 “명시한 profile과 trusted contracts 아래에서,
CPython source에 provenance로 연결된 추출 모델의 conditional contextual
refinement를 kernel-check했다”이다. 다음 항목이 끝나기 전에는 “CPython C 의미
전체를 검증했다”고 주장하지 않는다.

- [x] 각 proof fact가 `source-derived`인지 `contract-derived`인지 필드 단위로
  표시한다. ProofPlan schema v8의 canonical fact ledger와 ledger hash를 positive
  refinement와 negative witness 양쪽에 결합한다.
- [x] 모든 source-derived fact에 source file/span/content hash를 붙이고 plan 생성 시
  원본 checkout을 다시 읽어 hash를 검증한다. 현재 provenance schema v1은
  cases-generator AST의 부정확한 token end를 추측하지 않기 위해 참조된 **파일 전체**를
  보수적인 span으로 사용한다. 더 좁은 statement/expression span은 정확도·보고서 크기
  개선 항목이지 현재 proof를 더 강하게 보이기 위한 전제는 아니다.
- [x] ProofPlan에 나타난 guard/action/deopt/effect가 NSIR 밖의 사실을 암묵적으로
  사용하지 않는지 독립적으로 검사한다. provenance builder와 분리된
  `fact_coverage.py`가 source rule 전체와 NSIR 전체/semantic payload를 독립적으로
  다시 hash하고, guard/action/deopt/macro-parts/exits/runtime-effects 및
  contract/source-evidence의 **정확한 fact path 집합**을 요구한다. positive binding은
  `rule.payload`, `nsir.payload`, `nsir.semantic`의 hash와 직접 대조하며, positive와
  failure-region 모두 incomplete/relabelled ledger이면 kernel success 상태로 승격할 수
  없다. persisted report validator도 같은 coverage manifest를 다시 검사한다.
  missing guard, relabelled action, mutated NSIR semantic hash, missing failure-region
  runtime-effect 변이가 모두 fail-closed함을 단위 테스트로 확인했다. pinned CPython
  3.15.0b4 전체 inventory는 91 extraction-ok + 91 unique + 89 proved + 2
  verification-failure-region + 91 provenance/coverage-passed를 유지했고, strict check와
  replay(`7b97d9b1…`)가 통과했다.
- [x] negative witness adapter의 generated theorem statement hash와 입력
  evidence bundle hash를 report에 기록하고 재생 시 대조한다.
- [x] 같은 statement/evidence binding 검사를 모든 양의 generated theorem으로
  일반화한다. full NSIR, source rule, guard/macro/action, contract/evidence/profile,
  normalized theorem statement를 versioned bundle로 묶고 독립 validator가
  generated Rocq와 report replay에서 다시 계산한다.
- [x] CPython analyzer, custom extractor/normalizer, contract registry,
  observation/profile definition, CRIS/Rocq kernel, Python runtime을 포함한
  content-addressed TCB inventory를 실행별 report와 standalone JSON에 출력한다.
- [x] 추출기의 systematic error를 평가하기 위한 수동 audit 표본과
  semantic-preserving/adversarial source mutation suite를 만든다. 기존 held-out
  3.14 수동 source/NSIR audit는 12개 표본·24개 fact check를 source-span hash에
  결합했고, 10개 fidelity 통과와 당시 미지원 capability 2개
  (`LOAD_ATTR_INSTANCE_VALUE`, `CALL_PY_EXACT_ARGS`)의 명시적 extraction-failure를
  기록한다. 여기에 IR 객체를 직접 바꾸던 기존 mutation 평가와 별도로,
  `source_mutation_evaluation.py`가 임시 `Python/bytecodes.c`를 **실제
  cases-generator analyzer에 다시 입력**하는 source-level suite를 추가했다. ADD_INT
  최소 사례의 whitespace/local alpha-renaming과 LOAD_ATTR cache-writer formatting 등
  semantic-preserving 3개에 CALL installer selector 및 recursion-macro formatting 2개를
  더한 총 5개는 동일 joined evidence/NSIR와 admission을 유지한다(false rejection 0).
  exact-compact guard 약화/helper 교체/null-exit 삭제와 LOAD_ATTR type-version guard
  삭제/dict-entry action 변경/recursive invalidation clear 삭제, 그리고 CALL의
  exact/general selector 변경/function-version cache writer 변경/recursion guard 삭제/
  frame argument count 변경/recursion decrement 변경/function-version clear 변경 등
  adversarial 12개는 structural matcher, writer-reader cache join, frame protocol,
  invalidation validator 중 하나에서 모두 positive admission 전에 닫힌다(false
  acceptance 0). CALL 사례는 독립 Python-frame capability provider가 bytecodes,
  specialize, funcobject source override를 받아 실제 analyzer와 construction evidence를
  다시 만들며, unmodified `CALL_PY_EXACT_ARGS`가 먼저 positive control로 admission돼야
  한다. 여기에 기존 `CALL_KW_BOUND_METHOD`의 missing-recursion refutation을 negative
  transition control로 고정하고, 같은 C DSL macro에 `_CHECK_RECURSION_REMAINING`을
  추가하는 safety-repair 1개를 더했다. 이 변형은 opcode 이름 분기 없이
  `keyword-bound-python` construction variant와 정상
  `call.keyword-python-frame-entry.v1` template으로 이동한다. 따라서 전체 corpus는
  18개(semantic-preserving 5, adversarial 12, safety-repair 1)이며 세 범주 모두 false
  acceptance/rejection 0이다. validator는 18개 mutation corpus와
  ADD_INT/LOAD_ATTR/CALL 세 positive control 및 CALL_KW negative transition control을
  고정해 사례 삭제와 control 위조도 거부한다. provider는
  원본 checkout을 수정하지 않고 동일 analyzer/commit identity 아래 bytecodes,
  specialize, cache-layout, type/function invalidation source override를 받을 수 있다.
  canonical artifact는
  `CPython315SourceMutationEvaluation.json`이며 schema v3에서 네 원본 C 파일의 SHA-256
  ledger, kernel companion 연결, generate/check target, 독립 metric/outcome 재계산
  validator를 갖는다.
  safety-repair는 별도 `CPython315CallKwGuardTransitionEvaluation.json`에서 source
  extraction → capability construction theorem → specialized adapter → rule-local CRIS
  `ctx_refines` certificate 세 모듈을 동일 artifact identity로 parameterize하고 Rocq
  9.0.0 kernel이 모두 검사한다. 이 표본은 대표 corpus이지 exhaustive extractor
  soundness 증명은 아니다; 다음 확장은 LOAD_ATTR direct/callable/class provider
  isolation과 CALL recursion-guard 삭제의 자동 negative-witness 전이다.
- [x] report 하나에서 source commit을 확인하고 extraction/matching/Rocq 생성/
  kernel `.vo` 검사 뒤 full report를 byte-compare하는 replay 명령을 제공한다.

### 주장 수준과 용어

다음 표현은 서로 바꾸어 쓰지 않는다. 특히 `discovered`나 `classified`를
`proved`라고 요약하지 않는다.

| 주장 | 필요한 증거 | 현재 pinned revision |
|---|---|---:|
| discovery-complete | source 발견 집합과 보고 집합이 같고 중복/누락이 0 | 91/91 |
| classification-complete | 발견된 모든 rule에 네 상태 축이 있음 | 91/91 |
| template-covered | opcode 이름 없이 unique structural template이 선택됨 | 91/91 |
| kernel-proved by template pipeline | 생성된 refinement theorem을 Rocq kernel이 수락 | 89/91 |
| kernel-witnessed failure by template pipeline | 명시적 failure predicate의 refinement 부정을 Rocq kernel이 수락 | 2/91 |
| legacy proof baseline | 기존 수동/name-based backend를 포함한 개발 oracle | 89 proved + 2 failure regions |
| zero-touch on held-out revision | frozen registry의 최초 실행에서 수정 없이 kernel proof | 최초 실행이 installation analysis에서 중단되어 rate 미정의 |
| held-out automatic triage after extractor adaptation | adaptation 계보 아래 모든 발견 rule의 fail-closed 분류 | 84/84, 단 84개 모두 extraction-failure |
| held-out after provider-isolation adaptation | family-scoped provider failure와 kernel result를 분리 | 29 extraction-ok / 55 extraction-failure; 3 unchanged proved |
| held-out after pure-binary template adaptation | consuming int/float 구조를 새 template/contract로 일반화 | 29 extraction-ok / 55 extraction-failure; 9 proved(assisted 6 + unchanged 3) |

따라서 현재 말할 수 있는 정확한 문장은 “91개를 자동 발견하고 모두 구조 기반
template pipeline으로 처리하여 89개 refinement와 2개 명시적 failure-region
witness를 kernel-check한다”이다. 2개 failure region을 양의 refinement로 바꿔
세는 의미의 “91개 specialization을 모두 refinement 증명했다”는 문장은 허용하지
않는다.

### 새 specialization 하나에 대한 처리 계약

새 rule이 CPython에 추가됐을 때 도구의 목표 동작을 다음처럼 고정한다. 여기서
“자동 처리”와 “자동 증명”은 같은 말이 아니다.

```text
source에서 새 rule 발견
  -> sound NSIR 추출 실패                 : extraction-failure
  -> 유일한 기존 구조 template 없음       : unsupported/ambiguous-pattern
  -> template은 맞지만 fact/contract 부족 : open-obligation
  -> 양의 정리 생성·독립 binding·kernel 통과: proved
  -> 명시적 부정 witness·독립 binding·kernel 통과
                                          : verification-failure-region
```

- 기존 template과 승인된 contract 범위에 들어오는 새 rule만 zero-touch proof의
  후보가 된다.
- 새 helper나 새 effect가 나타났다고 기존 contract를 이름 유사성으로 재사용하지
  않는다. contract가 승인될 때까지 `trusted-contract-required`로 남긴다.
- template 합성 자체를 자동화하는 것은 초기 목표가 아니다. 초기 자동화는
  **동결된 구조 DSL/registry의 적용과 정확한 fail-closed triage**다.
- runtime 재현은 failure-region의 후속 조사 자료이지 proof status의 근거가 아니다.
  반대로 런타임에서 차이가 관찰되지 않았다는 사실만으로 refinement가 증명되지도
  않는다.
- `proved`의 최소 단위는 opcode 이름이 아니라
  `(source identity, NSIR fingerprint, template binding, contract set,
  theorem statement, kernel artifact)`의 content-addressed 묶음이다.

이 계약 때문에 held-out revision 평가에서는 다음 세 숫자를 섞지 않는다.

1. 자동 발견·분류한 비율
2. registry 수정 없이 커널 증명한 zero-touch 비율
3. contract/template 추가 후 증명한 assisted-adaptation 비율

### 비목표

- 임의의 C 구현 전체를 처음부터 자동 검증하지 않는다.
- helper semantics를 specialization과 generic semantics가 같다는 순환 계약으로
  가정하지 않는다.
- opcode 이름이나 기존 수동 backend의 존재를 증명의 근거로 사용하지 않는다.
- reference counting, allocation failure, free-threaded mode, tracing/profiling,
  Tier 2/JIT, signal 처리는 각 템플릿이 명시적으로 지원하기 전까지 profile
  exclusion으로 유지한다.

## 1. 현재 기준선

현재 pinned 기준선은 CPython 3.15.0b4, commit
`0a6fa6274a6c0ab38758302e85e1625920dbd2ad`이다.

- CPython의 `Tools/cases_generator/analyzer.py`를 이용해
  `Python/bytecodes.c`를 specialization IR v7로 추출한다.
- installation, cache construction, invalidation 등의 cross-file provenance를
  별도 extractor/certificate가 추출한다.
- `sequential/cpython_common/Specialization.v`에는 세 obligation에서 최종
  conditional refinement를 얻는 opcode-independent 정리가 있다.
- 91개 family member의 proof 축에서 89개는 `proved`이고, 2개는 Rocq witness를
  가진 `verification-failure-region`이며, `open-obligation`은 없다. proved
  member가 사용한 trusted contract는 trust 축에 별도로 기록된다.
- `tools/cpython_specialize/patterns.py`와 `CPython315Patterns.json`은 guard,
  stack, exit, semantic boundary를 기준으로 rule을 군집화한다.
- 구조 기반 template pipeline의 첫 범위로 pure binary 6종, exact-sequence
  unpack 3종, exact-value truthiness 5종, exact comparison 3종, direct
  subscript 6종, hybrid Python `__getitem__` frame-entry 1종, `LOAD_GLOBAL` 2종,
  direct-cache `LOAD_ATTR` 4종, callable frame-entry `LOAD_ATTR` 2종, 그리고
  method/nondescriptor `LOAD_ATTR` 5종, class/metaclass `LOAD_ATTR` 2종, 그리고
  versioned mutation `STORE_ATTR` 3종과 Python function/bound-method
  exact/general frame-entry `CALL` 4종, `CALL_KW_PY` 양의 frame-entry 1종과
  `CALL_KW_BOUND_METHOD`/`CALL_EX_PY` 부정 witness 2종, non-Python
  `CALL_NON_PY_GENERAL`/`CALL_KW_NON_PY`/`CALL_EX_NON_PY_GENERAL` 3종과 exact
  `PyCFunction`의 `CALL_BUILTIN_FAST{,_WITH_KEYWORDS}` 2종과 exact method
  descriptor calling convention 4종, exact builtin-class one-argument 3종,
  `CALL_BUILTIN_O`/`CALL_LEN` 2종, backward jump 2종, RESUME maintenance 2종,
  ordered `SEND` 3종, ordered-marker `GET_ITER` 2종, tagged/NULL-marker
  `FOR_ITER` 5종, direct-mutation `STORE_SUBSCR` 2종, exact-container
  `CONTAINS_OP` 2종과 exact-string `BINARY_OP_{ADD,INPLACE_ADD}_UNICODE` 2종,
  descriptor-dispatch `BINARY_OP_EXTEND`, type-version guarded
  `TO_BOOL_ALWAYS_TRUE`, compiler-certified context의
  `LOAD_SUPER_ATTR_{ATTR,METHOD}`, heap/periodic observation의
  `CALL_{BUILTIN_CLASS,ISINSTANCE,LIST_APPEND}`, type-version cache에서 allocation,
  Python `__init__` frame과 cleanup shim까지 잇는
  `CALL_ALLOC_AND_ENTER_INIT`를
  opcode 이름 없이 분류하고,
  ProofPlan/Rocq를 생성하여 kernel check하는 경로가 구현되어 있다.
- 현재 template coverage는 91/91 `unique + trusted-contracts-used`이다. proof 축은
  89 `proved`와 2 `verification-failure-region`으로 나뉘며, 양쪽 모두 별도 생성
  artifact, 독립 evidence/statement binding, kernel acceptance를 요구한다. 양의
  범위는 기존 name-based generator와 생성 theorem의 shadow parity를 확인한다.
- `--all-discovered` 경로는 CPython analyzer가 열거한 91개 전부를 자동 처리하며,
  현재 결과는 91/91 extraction `ok`, 89 `unique + proved`, 2
  `unique + verification-failure-region`, unsupported/ambiguous/open 0,
  discovery 누락 0이다. 이 결과는
  `CPython315TemplateInventory.json`에 고정한다.
- `--all-supported`도 더 이상 `SUPPORTED_OPCODES` 목록을 입력으로 사용하지 않고,
  91개를 먼저 발견한 뒤 unique structural match를 자동 선택한다. 생성 경로와
  kernel target도 opcode별 표가 아니라 template binding에서 계산한다.
- report schema v5는 deterministic `RunManifest`로 CPython/analyzer, proof
  implementation, template/contract registry, proof profile, observation boundary,
  CRIS/Rocq/Python identity를 묶는다. kernel-accepted plan 91개는 생성 Rocq와
  kernel `.vo`의 SHA-256을 기록한다. 양의 plan은 full NSIR/source rule/guard/
  macro/action/contract/evidence/profile과 refinement theorem을, 부정 plan은
  witness theorem과 별도 witness evidence를 content-addressed bundle로 기록한다.
  독립 validator가 양쪽 binding, impossible status 조합과 artifact drift를
  fail-closed로 거부한다. eager evidence/construction provider의 typed 상태 ledger와
  provider별 consumer family도 함께 기록한다.
- 같은 structural variant가 한 revision에 둘 이상 공존해도 source coordinate,
  NSIR fingerprint, template binding에서 만든 rule별 `artifact-v1-*` identity로
  구분한다. 첫 rule은 canonical slot을 사용하고, 충돌한 후속 rule은 generated
  theorem에서 family CRIS proof까지의 전체 Rocq dependency slice를 같은 identity로
  복제한다. validator는 identity 재계산, generated slot 단일 소유권과 복제된
  `.vo` dependency path를 모두 확인하므로 이름만 다른 orphan artifact는
  `proved`가 될 수 없다.
- 구조 pipeline의 `rocq_codegen.py`에는 template-key registry만 남아 있고
  opcode-name registry와 진입점은 `legacy_rocq_codegen.py`로 격리했다. standalone
  단일-opcode CLI와 과거 coverage/obligation/pattern report는 명시적으로 legacy
  API를 사용하며, production template package 전체의 AST import 검사가 legacy
  재유입을 차단한다. byte-for-byte shadow parity는 테스트 전용 개발 oracle이다.

즉, **선언적 DSL과 구조 기반 matcher의 pinned-revision end-to-end parity는
91/91에 도달했다.** 현재의 89개 양의 proof와 2개 부정 witness가 자동 증명기의
회귀 기준선이며, 2개는 양의 증명 성공이 아니라 kernel-witnessed failure
region이다. held-out 3.14.6 최초 실행은 아래 §12.5처럼 extractor에서 중단됐으므로
zero-touch proof rate는 0이 아니라 **미정의**다. 첫 extractor-assisted 재실행은
84/84를 발견·보고했지만 evidence provider의 전역 실패 전파 때문에 모두
`extraction-failure`였다. provider-isolation adaptation 뒤에는 29개가 extraction-ok,
55개가 family-scoped extraction-failure가 되었고 unchanged 3개가 kernel proof까지
도달했다. changed/new 81개 proof는 아직 0이다.

## 2. 목표 아키텍처

```text
CPython source
  │
  ├─ bytecode DSL analyzer
  ├─ installation/cache/invalidation extractors
  ▼
Versioned source IR
  ▼
Normalized Semantic IR (NSIR)
  ├─ source-derived facts
  ├─ proof-profile exclusions
  └─ unresolved semantic boundaries
  ▼
Structural fingerprint + candidate templates
  ▼
Typed template matcher / side-condition checker
  ├─ exactly one match ───────────────┐
  ├─ no match -> unsupported          │
  └─ multiple matches -> ambiguous    │
                                      ▼
                              ProofPlan JSON
                                      ▼
                         Rocq module instantiation
                                      ▼
                     Rocq compilation + CRIS checking
                                      ▼
             result classifier + provenance-rich report
```

중요한 trust boundary는 다음과 같다.

1. Python extractor는 소스 구문과 dataflow에서 사실을 추출한다.
2. matcher는 추출된 사실이 template 요구조건을 만족하는지만 판정한다.
3. generator는 선택된 template과 `ProofPlan`에서 Rocq 정의/정리를 생성한다.
4. 최종 refinement의 신뢰는 Python matcher나 tactic 성공 여부가 아니라 Rocq
   kernel check에 둔다.
5. 소스에서 유도되지 않은 사실은 반드시 이름과 범위가 있는 trusted contract로
   나타나야 한다.

## 3. 제안 디렉터리 구조

```text
tools/cpython_specialize/
  templates/
    __init__.py
    schema.py             # TemplateSpec, ProofPlan, MatchResult
    normalize.py          # 기존 IR -> NSIR
    fingerprint.py        # 이름 비의존 구조 fingerprint
    matcher.py            # 후보 검색, unification, side condition 판정
    registry.py           # template 등록; opcode 등록 금지
    contracts.py          # typed contract schema와 lint
    classifier.py         # 결과 상태 판정
    instantiate.py        # template parameter substitution
    rocq_codegen.py       # 공통 Rocq module rendering
    report.py             # JSON/Markdown coverage 보고서
    cli.py                # extract/match/generate/check 진입점
    families/
      pure_binary.py
      exact_sequence.py
      compare.py
      truthiness.py
      exact_subscript.py
      cache_lookup.py
      cache_store.py
      call_frame.py
      control_transfer.py
  tests/
    fixtures/templates/   # 최소화한 NSIR positive/negative fixtures
    golden/templates/     # ProofPlan 및 Rocq golden artifacts

sequential/cpython_common/
  Specialization.v        # 기존 최종 dispatch 정리
  TemplateCore.v          # template 공통 타입/관계
  PureBinaryTemplate.v
  ExactSequenceTemplate.v
  CacheLookupTemplate.v
  CallFrameTemplate.v
  VerificationRegion.v

tools/cpython_specialize/generated/
  CPython315TemplateMatches.json
  CPython315TemplateProofPlans.json
  CPython315TemplateCoverage.json
```

초기에는 외부 YAML 문법보다 Python의 frozen dataclass를 internal DSL로
사용한다. 타입과 validation을 빠르게 안정화한 뒤, template definition을
외부 데이터로 작성할 실익이 확인되면 versioned JSON/YAML frontend를 추가한다.
Rocq lemma 자체는 문자열로 DSL 안에 넣지 않고 `sequential/cpython_common`의
검증된 정리를 참조한다.

## 4. Normalized Semantic IR

기존 IR은 source fidelity를 계속 보존하고, matcher 앞에 proof-oriented NSIR
정규화 계층을 추가한다. 원본 표현식 문자열만으로 matching하지 않는다.

### 4.1 필수 정규화 어휘

- 값/type predicate
  - exact built-in type: `Exact(int)`, `Exact(float)`, `Exact(tuple)`
  - subclass/instance: `InstanceOf(int)`
  - singleton/tag/null predicate
  - compactness, bounds, arity, layout predicate
- stack protocol
  - 논리적 입력/출력 slot
  - symbolic physical offset
  - variable-width slot expression
  - pop/push/peek 및 exceptional stack state
- guard
  - predicate atom, conjunction, negation
  - deopt/error exit 종류
  - guard evaluation order
- action
  - pure helper call
  - direct arithmetic/comparison
  - direct load/store
  - container access/mutation
  - frame entry/direct call
  - descriptor/user-code-capable lookup
  - control transfer
- outcome/effect
  - return value, exception, deopt
  - heap mutation, frame mutation, instruction pointer 변화
  - profile에서 제외된 effect
- cache/provenance
  - producer write와 consumer read의 physical-layout join
  - type/function/dict version guard
  - invalidation 근거
  - installation selector branch fact
- semantic boundary
  - source에서 직접 해석 가능한 연산
  - contract가 필요한 C helper/invariant
  - generic operation identity와 observation boundary

### 4.2 정규화 불변식

- alpha-renaming이나 opcode 이름 변경은 fingerprint를 바꾸지 않는다.
- guard 순서가 의미 있는 경우 보존하고, 순서가 무관하다고 증명된 conjunction만
  canonical sort한다.
- C expression 원문과 source line은 provenance로 보존하되 template key로 직접
  사용하지 않는다.
- `Exact(int)`와 `InstanceOf(int)`를 합치지 않는다. `ADD_INT` weakened-guard
  반례를 정규화 단계의 negative regression으로 유지한다.
- generic semantics의 사용자 코드/descriptor 호출 가능성을 action effect에
  보존한다.

## 5. Template DSL 스키마

아래는 구현 방향을 보여주는 의사 코드다. 실제 필드에는 schema version과
source provenance를 추가한다.

```python
TemplateSpec(
    template_id="pure.exact_binary.v1",
    parameters=("value_type", "operation", "helper_contract"),
    match=RulePattern(
        stack=BinaryStack(lhs="x", rhs="y", result="r"),
        guards=(ExactType("x", "$value_type"),
                ExactType("y", "$value_type")),
        fast_action=PureBinary("$operation", "x", "y"),
        deopt=ResumeGeneric(same_logical_state=True),
        effects=NoObservableEffects(),
    ),
    requires=(
        SourceFact("generic_operation", equals="$operation"),
        Contract("$helper_contract", kind="helper_semantics"),
    ),
    instantiates=RocqLemma("PureBinaryTemplate.refines"),
    obligations=(
        "guard_sufficient",
        "guarded_refinement",
        "deopt_preservation",
    ),
)
```

각 `ProofPlan`은 최소한 다음을 기록한다.

- 입력 CPython version/commit과 관련 source spans
- 선택된 `template_id`와 schema version
- template parameter substitution
- 사용한 source-derived facts와 각 provenance
- 요구된 trusted contracts와 선언 위치
- 해결된/미해결 side conditions
- 생성될 Rocq imports, definitions, theorem names
- observation boundary와 proof-profile exclusions
- 네 상태 축과 각 전이 근거
- Rocq compiler/kernel 결과와 실패 시 남은 `open-obligation`
- 생성하려는 claim의 종류(`refinement` 또는 `refinement-refutation`)와, 부정
  claim이면 witness 입력 predicate, 양쪽 outcome, 이를 구별하는 observation
- `bug_classification`은 별도 필드로 두고 자동 생성된 failure region에서는
  기본값을 `false`로 둔다.

### 5.1 DSL의 soundness 규칙

- template은 opcode 이름을 match predicate로 사용할 수 없다. 이름은 보고서와
  theorem identifier 생성에만 사용한다.
- template 하나가 match되었다는 사실만으로 `proved`가 되지 않는다.
- source fact와 trusted contract는 서로 다른 타입/namespace로 표현한다.
- `specialized_outcome = generic_outcome` 같은 결론 자체를 가정하는 계약은
  contract lint가 거부한다.
- 계약은 helper semantics, cache stability, descriptor routing처럼 더 작은
  독립 경계를 설명해야 한다.
- 모든 template은 deopt state relation과 observation relation을 명시한다.
- 서로 다른 template이 match하면 우선순위로 조용히 하나를 고르지 않는다.
  specificity relation으로 유일한 maximal match를 증명하지 못하면
  `ambiguous-pattern`으로 중단한다.
- proof 생성, tactic, compiler, timeout 실패는 `open-obligation`으로 남기며
  별도의 부정 witness 없이 `verification-failure-region`으로 바꾸지 않는다.
- template에 개발자가 opcode별 예상 답(`proved`/`failed`)을 써 넣고 그대로
  분류하지 않는다. failure region은 추출된 guard/action/effect 구조에서 생성된
  명시적 witness theorem으로만 결정한다.
- template 정의에 붙는 weakened-guard 회귀 theorem과 실행 결과에 붙는
  `negative_witness` artifact path를 서로 다른 typed field로 표현한다. 하나의
  문자열 필드를 theorem 이름과 파일 경로로 겸용하지 않는다.

## 6. Matching 및 자동 증명 절차

1. CPython analyzer와 cross-file extractor를 실행한다.
2. versioned source IR을 NSIR로 정규화한다.
3. opcode 이름을 제외한 structural fingerprint로 후보 template을 좁힌다.
4. 후보의 stack/action/guard/effect pattern을 NSIR과 unification한다.
5. side-condition solver가 다음을 분리해 판정한다.
   - source에서 직접 충족됨
   - 승인된 trusted contract가 필요함
   - decidable하지 않음/미지원
   - 모순됨
6. 유일한 template match에서 deterministic `ProofPlan.json`을 생성한다.
7. template 공통 Rocq lemma에 parameter와 extracted certificate를 적용한 모듈을
   생성한다.
8. `rocq compile`과 CRIS build를 실행한다.
9. 성공 시 `proof_status=proved`로 설정하고, 승인된 계약을 사용했는지는
   `trust_status`에 독립적으로 기록한다.
10. 필요한 계약이 없거나 obligation을 해결하지 못하면
    `proof_status=open-obligation`으로 설정한다. 계약 부재는 추가로
    `trust_status=trusted-contract-required`로 기록한다.
11. 증명 로그만 보고 `verification-failure-region`으로 판정하지 않고, 아래
    실패-region 절차로 넘긴다. Rocq 부정 witness가 생성되지 않으면 계속
    `open-obligation`이다.

상태 전이는 단조롭고 fail-closed여야 한다. 예를 들어 `unsupported-pattern`에서
자동으로 opcode-name backend를 선택하거나, `open-obligation`에서 timeout을
근거로 failure region을 만들 수 없다.

초기 side-condition solver는 큰 자동 tactic을 만들지 않는다. boolean equality,
정수/offset 산술, exact-type implication, stack shape equality, source certificate
lookup처럼 결정 가능한 작은 solver들을 조합한다. 나머지는 명시적인 Rocq
obligation으로 생성한다.

### 6.1 새 specialization 투입 시 자동화 계약

“자동 추출·자동 증명”은 모든 새 rule을 무조건 `proved`로 만드는 뜻이 아니다.
고정된 template/contract registry에 새 CPython source를 넣었을 때 다음과 같이
동작해야 한다.

| 새 rule의 상태 | 허용되는 자동 결과 | 사람 작업 |
|---|---|---|
| extractor와 기존 template/contract 범위 안 | `unique + proved` | 없음(zero-touch) |
| 기존 template과 일치하지만 새 helper 경계가 있음 | `unique + open-obligation + trusted-contract-required` | contract 검토·승인 |
| 알려지지 않은 guard/action/effect 구조 | `unsupported-pattern + not-run` | 새 template/lemma 설계 |
| 둘 이상의 template이 동률 | `ambiguous-pattern + not-run` | specificity 규칙 정제 |
| extraction이 source 의미를 보존하지 못함 | `extraction-failure + not-run` | extractor 확장 |
| refinement 부정 witness를 kernel이 확인 | `unique + verification-failure-region` | 모델/관찰 경계 검토 후 runtime·upstream 분석 |

각 실행은 source commit, template/contract registry commit, 입력 rule, 선택 근거,
생성 artifact hash, Rocq 버전과 kernel 결과를 기록해야 한다. 기존 name-based
backend는 shadow oracle로만 사용할 수 있고 자동 성공을 위한 fallback으로는
사용할 수 없다.

### 6.2 실행 단위와 결과 보존

평가 실행은 다음 입력을 묶은 immutable `RunManifest`로 식별한다.

- CPython commit과 source tree dirty 여부
- extractor/normalizer/template registry commit 또는 content hash
- contract registry hash와 승인 집합
- proof profile과 observation boundary version
- Rocq, CRIS, Python 및 analyzer version
- machine-independent command profile과 configuration

wall-clock 시작/종료 시각과 host 성능 정보는 평가 archive의 operational metadata로
별도 기록하며 deterministic run id 계산에서는 제외한다.

held-out revision의 **최초 실행 보고서**는 덮어쓰지 않는다. 이후 contract나
template을 추가한 실행은 부모 run id와 adaptation 종류(`contract-assisted`,
`template-assisted`, `extractor-assisted`, `infrastructure-assisted`)를 기록한다.
그래야 수정 후 성공을
zero-touch 성공으로 잘못 세지 않는다. 생성 Rocq, `.vo`, ProofPlan, source evidence
certificate에는 content hash를 붙이고 report가 그 hash를 참조하게 한다.

## 7. Trusted contract 관리

계약은 자동화를 가능하게 하는 숨은 가정이 아니라 연구 결과의 일부다.

각 계약은 다음 필드를 갖는다.

- stable `contract_id`와 version
- 입력/출력 및 precondition/postcondition
- 적용 가능한 helper/type/layout 범위
- CPython source provenance 또는 외부 specification 근거
- 허용하는 effect와 제외하는 failure mode
- 소비하는 template/ProofPlan 목록
- 더 강한 계약으로의 implication 관계
- 향후 C-level verification으로 대체할 obligation

필수 lint/check:

- [ ] 사용되지 않는 계약 검출. schema v10 report는 우선 pure-binary 12개를
  explicit catalog로 등록해 선택되지 않은 계약을 typed warning으로 보고한다.
  전체 완료에는 나머지 hybrid contract builder도 catalog entry로 옮겨야 한다.
- [x] provenance 없는 계약 거부
- [x] refinement 결론을 그대로 가정하는 순환 계약 거부
- [ ] template 요구보다 과도하게 강한 계약 경고
- [ ] CPython revision 변경 시 재승인/drift check
- [ ] 같은 helper에 충돌하는 계약 검출. 현재 독립 report lint는 동일
  `source_contract`/semantic boundary가 서로 다른 profile을 주장하거나 동일
  `contract_id`가 다른 boundary/profile을 주장하는 충돌은 거부한다. 논리적으로
  모순되는 pre/postcondition까지 판정하려면 해당 필드를 `ContractRequirement`의
  typed predicate로 승격해야 한다.
- [x] profile exclusion이 계약 안에 암묵적으로 숨지 않도록 검사

## 8. Verification-failure region 생성 절차

proof compile 실패와 실제 refinement 반례를 구별한다.

1. 실패한 obligation을 `guard_sufficient`, `guarded_refinement`,
   `deopt_preservation`, construction invariant 중 하나로 국소화한다.
2. missing lemma, missing contract, unsupported semantics, extraction drift를 먼저
   배제한다.
3. executable model에 대해 symbolic 또는 bounded candidate search를 수행한다.
4. 후보 입력 predicate를 최소화한다.
5. 최소 witness와 양쪽 outcome 차이를 Rocq proposition으로 컴파일한다.
6. Rocq가 `not contextual_refinement ...`를 증명할 때만
   `verification-failure-region`으로 등록한다.
7. 보고서에는 `bug_classification: false`를 기본값으로 기록한다.
8. 별도 CPython bug 주장은 실제 runtime 재현과 upstream semantics 검토를 거친
   후에만 사람이 판정한다.

반드시 유지할 negative regression:

- `BINARY_OP_ADD_INT` guard를 exact int에서 int subclass까지 약화하면 사용자
  정의 `__add__` 때문에 generic add와 compact-int fast path가 달라질 수 있다.
- 기존 두 verification-failure region의 witness가 계속 compile되어야 한다.

### 8.1 Failure region을 1급 pipeline 결과로 만들기

schema, matcher, CLI와 report validator가 양의 refinement와 부정 refinement
witness를 서로 다른 typed claim 및 상태 전이로 처리한다. 기존 수동 witness의
존재만으로 세지 않고, source-linked construction evidence에서 생성된 rule별
adapter와 kernel artifact가 있어야 failure region으로 승격한다.

- [x] `ProofClaimKind`를 도입해 양의 refinement와 refinement refutation을 typed
  ProofPlan에서 구분한다.
- [x] `mark_kernel_failure_region`을 구현한다. unique structural match, source-bound
  witness statement, generated witness hash, `.vo` hash와 kernel checker가 모두
  있을 때만 상태를 승격한다.
- [x] validator의 kernel-pass 불변식을 양의 proof와 부정 witness 양쪽에 맞게
  고친다. `kernel_check_status=passed`는 정확히 `proved` 또는
  `verification-failure-region` 중 하나여야 한다.
- [x] positive theorem artifact와 negative witness artifact의 namespace 및 hash
  필드를 분리한다.
- [x] CLI가 proof compile 실패를 witness 성공으로 오인하지 않도록 양 경로의
  build target과 결과 판정을 분리한다.
- [x] witness adapter가 construction evidence, guard 누락, 최소 입력 predicate,
  generic/specialized observation 차이를 모두 import/instantiate하는지 독립
  validator로 검사한다.
- [x] `CALL_EX_PY`와 `CALL_KW_BOUND_METHOD`의 기존 수동 반례를 opcode 이름이 아닌
  구조적 “recursion-budget guard 없음 + frame push” 패턴에서 생성한 witness로
  재현한다.
- [x] 동일 구조에서 recursion guard가 존재하는 `CALL_KW_PY`는 양의 refinement
  경로로 증명하여 failure matcher가 과도하게 넓지 않음을 보인다.
- [x] failure report에는 `bug_classification: false`, 명시적 failure-state
  predicate와 generic/specialized observation을 반드시 기록한다.
- [x] failure report에 runtime 재현 여부와 model/profile boundary를 전용 필드로
  기록한다. ProofPlan schema v9/report schema v10은 `runtime_reproduction_status`를
  `not-assessed | observed | not-observed`로 분리하고, 현재 자동 생성 witness는
  runtime 결과를 추측하지 않고 `not-assessed`로 기록한다. runtime 판정을 붙일
  때는 content-addressed artifact를 요구한다. 별도 `failure_model_boundary`는
  versioned extracted-NSIR model ID, CRIS observation boundary ID와 정확한 profile
  exclusions를 묶으며, 누락·ID 변경·plan과 다른 exclusion은 report validator가
  fail-closed한다.

완료 조건: 한 번의 `--all-discovered --kernel-check` 실행이 정상 CALL_KW는
`proved`, guard가 빠진 두 구조는 `verification-failure-region`으로 분류하고,
세 결과 모두 source evidence부터 kernel artifact까지 replay 가능하다. witness를
삭제하거나 guard/effect를 바꾼 mutation은 `open-obligation` 또는
`unsupported-pattern`으로 fail-closed하며 failure region으로 남지 않는다.

현재 pinned acceptance snapshot은 1개의 양의 `CALL_KW_PY` proof와 2개의 부정
witness 모두 source extraction부터 생성 `.vo`까지 통과한다. 남은 보강 항목은
witness report의 runtime 재현 여부와 model/profile boundary를 전용 필드로 만드는
것이다. adapter theorem statement와 evidence bundle은 독립 validator가 재생 시
대조한다.

## 9. 단계별 구현 계획

### Phase 0 — 기준선 동결 및 측정 장치

- [x] 현재 91개 member의 IR, pattern signature, backend, 계약, proof status를 한
  inventory로 합친다.
- [ ] 현재 `ROCQ_BACKENDS` generator family별 member 수와 공통 code size를
  측정한다.
- [ ] 기존 `make check-cpython-specializations`를 자동 증명기 회귀 oracle로
  고정한다.
- [x] 현재 proof 축의 89 `proved` / 2 `verification-failure-region` /
  0 `open-obligation`과 trust 축을 machine-readable baseline으로 저장한다.
- [ ] 현재 생성 시간, Rocq compile 시간, generated LOC를 측정한다.
- [x] source/template/contract/toolchain을 고정하는 `RunManifest`와 content hash를
  생성한다.
- [x] 최초 held-out 실행의 pipeline crash를 immutable failure artifact로 보존하고,
  adaptation run에 parent evaluation/freeze id를 요구한다.

완료 조건: 같은 pinned source에서 한 명령으로 재현 가능한 baseline report가
생성된다.

### Phase 1 — NSIR과 구조 fingerprint

- [x] `templates/normalize.py`와 versioned NSIR dataclass의 첫 slice를 만든다
  (pure binary + exact sequence + exact-value truthiness/comparison + direct
  subscript + hybrid getitem construction/cache/invalidation).
- [ ] guard, stack, action, outcome/effect, cache provenance 정규화를 구현한다.
- [ ] 기존 `PatternSignature`를 NSIR fingerprint 소비자로 전환한다.
- [x] opcode/uop/stack-variable alpha-renaming fixture를 추가한다.
- [x] exact type와 subclass guard가 다르게 판정되는지 검사한다.
- [ ] 정규화 전후 source span 역추적 테스트를 추가한다.

완료 조건: 모든 91개 rule이 NSIR로 변환되며, opcode 이름 변경 전후 fingerprint가
같고 의미 있는 guard/action 변이는 fingerprint를 바꾼다.

### Phase 2 — Template core와 ProofPlan

- [x] `TemplateSpec`, `ContractRequirement`, `ProofPlan`, `MatchResult`와 네
  status-axis 타입을 구현한다.
- [ ] `RulePattern`과 `SideCondition`을 문자열 diagnostic이 아닌 typed schema로
  완성한다.
- [x] schema versioning과 JSON serialization을 구현한다.
- [x] 유일 match/unsupported/ambiguous 판정과 선행 실패의 `not-run` 전파를
  구현한다.
- [ ] opcode 이름 match를 정적 lint로 금지한다.
- [x] pure-binary 범위의 계약 registry와 순환성/provenance/exclusion lint를 구현한다.
- [ ] 작은 결정 절차와 미해결 Rocq obligation emission을 구현한다.
- [ ] `TemplateCore.v`에서 공통 state/outcome/refinement interface를 정의한다.

완료 조건: synthetic positive/negative/ambiguous fixture의 판정과 ProofPlan이
deterministic하다.

### Phase 3 — 순수 연산 MVP

구현 순서:

1. exact compact-int binary (`ADD`, `MULTIPLY`, `SUBTRACT`)
2. exact-float binary
3. exact-value truthiness
4. `UNPACK_SEQUENCE_{TUPLE,LIST,TWO_TUPLE}`
5. exact comparison

- [ ] 기존 `_generate_int_binary`를 `pure.exact_binary.v1` template로 옮긴다.
- [x] operation은 helper/C expression에서 추출하고 opcode 이름으로 정하지 않는다.
- [x] `_PyCompactLong_<op>` trusted contract를 typed parameter로 전달한다.
- [x] guard sufficiency, guarded refinement, deopt preservation를 공통 lemma로
  생성한다.
- [x] `BINARY_OP_ADD_INT` 이름을 임의로 바꾼 fixture도 자동 match/prove한다.
- [x] exact-int guard를 subclass guard로 mutation한 fixture는 proof가 성공하지
  않고 formal counterexample 경로로 간다.
- [x] `UNPACK_SEQUENCE_{TUPLE,LIST,TWO_TUPLE}`을 exact-sequence template로
  이전하고 installation/arity evidence까지 결합한다.
- [x] `TO_BOOL_{BOOL,INT,LIST,NONE,STR}`를 한 exact-value truthiness template로
  이전하고 installer selector evidence까지 결합한다.
- [x] `COMPARE_OP_{INT,FLOAT,STR}`를 한 exact-value comparison template로
  이전하고 string `==/!=` installation certificate까지 결합한다.
- [ ] 나머지 순수 template family를 같은 방식으로 이전한다.

MVP 완료 조건: opcode-name registry를 보지 않고 int 3종과 float 3종을 추출,
template 선택, Rocq 생성, CRIS compile까지 한 명령으로 수행한다.

### Phase 4 — container와 cache 없는 구조 template

- [x] exact tuple/list/string indexing과 native dict/list-slice outcome을 포함한
  direct subscript template
- [x] dict/set contains template
- [x] list/dict store-subscr template
- [x] iterator/for-iter/send의 단순 구조 template
- [ ] error outcome과 exceptional stack protocol을 TemplateCore에 추가한다.

완료 조건: helper outcome과 예외 경로를 포함해 기존 해당 proof와 parity를
달성하며, effect를 제거하거나 guard를 약화한 mutation을 거부한다.

### Phase 5 — cache/version/descriptor hybrid template

- [x] installation certificate를 generic `ConstructionEvidence` interface로
  정규화한다.
- [x] `BINARY_OP_SUBSCR_GETITEM`에서 cache producer/consumer physical-layout
  join을 검사한다.
- [ ] 이 join을 다른 cache family가 재사용하는 공통 typed side condition으로
  일반화한다.
- [ ] type/function/dict version과 invalidation evidence를 모든 cache family가
  재사용하는 공통 typed side condition으로 만든다. direct-cache `LOAD_ATTR`의
  type/dict version과 callable `LOAD_ATTR`의 type/function version 및 recursive
  invalidation slice는 현재 구현되어 있다.
- [x] `LOAD_GLOBAL_{MODULE,BUILTIN}`을 ordered lookup/cache template로 이전하고
  opcode/uop alpha-renaming 및 provenance mutation을 검증한다.
- [x] `LOAD_ATTR_{INSTANCE_VALUE,SLOT,WITH_HINT,MODULE}`을 하나의 선언적
  direct-cache template로 이전한다.
- [x] 위 direct-cache `LOAD_ATTR`의 generic fallback에서 descriptor 호출과 사용자
  코드 effect를 observation에 보존하고, 이를 제거한 evidence를 거부한다.
- [x] `LOAD_ATTR_{PROPERTY,GETATTRIBUTE_OVERRIDDEN}`을 observable Python-call
  frame-entry hybrid template로 이전한다.
- [x] method/nondescriptor attribute를 descriptor-routing hybrid template로
  이전하고 union cache/profile 분기를 source에서 자동 발견한다.
- [x] class/metaclass attribute를 descriptor-routing hybrid template로 이전하고
  빠진 metaclass-version guard의 Rocq 반례를 유지한다.
- [x] `STORE_ATTR_{SLOT,INSTANCE_VALUE,WITH_HINT}`의 versioned
  mutation/notification 경로를 하나의 구조 template로 이전한다.
- [ ] source-derived evidence와 descriptor/cache trusted contract 비율을 보고한다.

완료 조건: `LOAD_ATTR`의 generic 경로가 사용자 코드를 실행할 수 있다는 effect를
보존하며, guard syntax만 같고 construction provenance가 없는 mutation은
`proved`가 되지 않는다.

### Phase 6 — call/frame/control-flow template

- [x] Python-call 첫 구조군의 PEP 523, exact function/bound method,
  function-version, exact-arity, frame-space, recursion-budget guard를 opcode/uop
  이름과 독립적인 NSIR semantic kind로 정규화한다.
- [x] `CALL_{PY,BOUND_METHOD}_{EXACT_ARGS,GENERAL}` 4종의 dispatcher,
  function-version cache, frame-entry construction evidence를 공통 interface로
  옮긴다.
- [x] 위 4종을 direct/bound-method 및 exact/general parameter를 갖는 하나의
  Python frame-entry template로 이전한다.
- [x] `CALL_EX_PY`, `CALL_KW_{PY,BOUND_METHOD}`의 tuple/keyword argument binding과
  recursion observation을 별도 frame-entry template로 모델링한다.
- [x] positional `CALL_NON_PY_GENERAL`의 네 installer fallback route, Python
  callable exclusion guard, raw vectorcall과 periodic-exception effect를 구조
  template로 이전한다.
- [x] non-Python `CALL_KW` vectorcall과 `CALL_FUNCTION_EX` direct-call template
- [x] exact `PyCFunction`의 FASTCALL/FASTCALL-with-keywords calling-convention
  template
- [x] method-descriptor calling convention template
- [x] fixed-purpose call template
- [ ] recursion, periodic exception, instrumentation observation을 typed effects로
  만든다.
- [x] JUMP/RESUME/SEND control-transfer template를 만든다.
- [x] GET_ITER/FOR_ITER installer order와 tagged-marker protocol을 구조
  template로 만든다.
- [x] 기존 call verification-failure regions를 template-generated witness로
  재현한다.
- [x] failure-region template용 claim kind, 상태 전이, artifact routing과 report
  validation을 구현한다(§8.1).

완료 조건: 정상 call specialization은 구조 기반으로 proof되고, recursion 또는
observation 조건을 삭제한 mutation은 기존 witness와 동일하거나 더 작은 실패
영역을 생성한다.

### Phase 7 — 기존 registry 제거와 새 revision 실행

- [x] legacy opcode-name oracle와 template matcher의 byte-for-byte shadow
  parity를 테스트에서 확인한다.
- [x] generated ProofPlan, assumptions, theorem conclusion, status를 family별로
  비교한다.
- [x] 91개 parity 뒤 opcode-name entry를 production core에서 제거해 legacy
  모듈로 격리한다.
- [x] 모든 기존 member 이전 후 이름 기반 fallback과 legacy import를 CI에서
  금지한다.
- [x] held-out CPython revision에서 추출부터 report까지 실행한다.
- [x] 새 specialization을 네 상태 축으로 자동 triage한다. 대표 조합은
  `unique + proved + source-derived`,
  `unique + proved + trusted-contracts-used`,
  `unique + open-obligation + trusted-contract-required`,
  `unsupported-pattern + not-run`, `ambiguous-pattern + not-run`,
  `unique + verification-failure-region`이다.

완료 조건: pinned revision에서는 기존 결과를 보존하고, held-out revision에서는
새 opcode 이름을 사전 등록하지 않아도 이미 알려진 구조라면 자동 증명된다.

### Phase 8 — 업데이트 재사용과 guard 충분성·최소성 분석

- [x] RQ1용 freeze-first runner가 development source를 본 registry와 unseen update의
  최초 실행을 content hash와 시점 순서로 구분한다.
- [x] unchanged와 changed/new cohort를 분리하고 zero-touch/assisted/non-success를
  자동 계산한다.
- [x] `GuardMutation` typed schema에 source guard identity, mutation kind, 제거·완화된
  conjunct, original/mutated predicate와 provenance를 기록한다.
- [x] exactness 완화, conjunct 삭제, cache/type/function/dict version guard 삭제,
  descriptor/layout guard 삭제를 family capability에 따라 생성한다.
- [x] mutation별 positive refinement adapter와 negative witness adapter를 동일한
  observation/profile/contract 아래 생성한다.
- [x] proof timeout이나 contract 부재를 guard 반례로 승격하지 않는 독립 validator를
  추가한다.
- [x] guard 결과 report에 formal status와 runtime reproduction status를 서로 다른
  축으로 기록한다.
- [x] `BINARY_OP_ADD_INT`에서 exact-int→subclass 완화를 자동 생성하고 기존 수동
  Rocq witness와 같은 `guard-necessary` 결론을 얻는다.
- [x] 최소 한 cache/version family와 한 descriptor/call family에서 conjunct별
  end-to-end 분석을 수행한다.
- [x] safe-relaxation 후보는 excluded effects 검토와 수정 CPython A/B runtime을
  통과하기 전까지 `optimization-candidate`로만 보고한다.
- [x] insufficient-guard 후보는 실제 specialization 도달성과 Python/C 관찰 차이가
  재현되기 전까지 `bug_classification=false`를 유지한다.

완료 조건: 한 명령이 선택한 CPython revision의 지원 guard 전부를 mutation 분모에
남기고, 각 mutation을 kernel evidence가 있는 결론 또는 정확한 fail-closed 상태로
보고하며, 같은 실행을 strict replay할 수 있다.

## 10. 기존 backend 마이그레이션 원칙

`ROCQ_BACKENDS`를 한 번에 삭제하지 않는다.

1. 기존 generator를 baseline oracle로 유지한다.
2. 같은 rule에 기존 backend와 새 template pipeline을 모두 실행한다.
3. 텍스트 동일성보다 다음 semantic parity를 비교한다.
   - 사용한 guard와 stack relation
   - trusted assumptions 집합
   - 세 core obligations와 최종 theorem conclusion
   - extraction/match/proof/trust 네 status 축
4. 차이는 승인된 migration manifest에 기록한다.
5. family parity와 mutation test를 통과하면 해당 name entry를 제거한다.
6. 최종 CI에서는 `rule.name`을 사용한 semantic backend 선택을 실패시킨다.

## 11. 테스트 전략

### Unit/property tests

- [ ] IR -> NSIR 정규화
- [ ] fingerprint alpha-renaming 불변성
- [ ] guard order/effect order 보존
- [ ] stack symbolic offset 계산
- [ ] template unification과 parameter substitution
- [ ] specificity와 ambiguity 판정
- [ ] contract lint와 provenance validation
- [ ] ProofPlan deterministic serialization

### Golden/integration tests

- [x] pinned CPython 전체 91개 추출 및 discovery/report drift check
- [ ] 모든 generated ProofPlan golden check
- [x] 현재 template-covered 91개의 generated Rocq artifact compile
- [x] 양의 refinement theorem 89개와 부정 witness 2개의 kernel check
- [x] 기존 proof 축 89/2/0과 trust 축 status parity
- [ ] assumptions 출력의 예상 contract 집합 비교

### Mutation/negative tests

- [x] opcode와 uop 이름 변경: 여전히 같은 template 선택
- [ ] 예외 처리/제어 흐름이 동일 source call을 여러 bytecode offset으로 복제한
  경우 각 adaptive cache identity를 독립 installation site로 추적
- [x] exact-type guard를 subclass guard로 약화: 증명 거부/반례 생성
- [x] 현재 covered family의 guard/action/effect mutation: 거부
- [x] helper operation 변경: semantic-operation mismatch 검출
- [x] GETITEM cache producer/consumer protocol 변경: construction join 실패
- [x] GETITEM invalidation provenance 변경: cache stability proof 거부
- [x] direct-cache LOAD_ATTR version/layout/invalidation 변경: construction join 또는
  cache stability proof 거부
- [x] direct-cache LOAD_ATTR generic descriptor/user-code effect 삭제: observation
  mismatch 검출
- [x] PROPERTY/overridden-`__getattribute__`의 invocation effect 또는 positional
  argument 삭제: observation/action mismatch 검출
- [x] method/class descriptor LOAD_ATTR의 invocation/routing effect 삭제:
  observation mismatch 검출
- [x] 동일 specificity template 추가: ambiguous 판정
- [x] trusted contract 삭제: `open-obligation + trusted-contract-required`,
  `verification-failure-region` 아님
- [x] negative witness theorem/`.vo` 삭제 또는 hash 변경: failure region 승격 거부
- [ ] 양의 theorem compile 실패/timeout: `open-obligation`, failure region 아님
- [x] CALL recursion guard 추가: 기존 failure template이 더 이상 match하지 않고
  정상 refinement template이 선택됨
- [ ] CALL recursion guard 삭제: 구체적 zero-budget witness가 kernel-check된 경우에만
  failure region

제안 통합 명령:

```sh
python -m tools.cpython_specialize.templates.cli \
  --cpython-root /path/to/cpython \
  --all-supported \
  --proof-plan-out /tmp/proof-plans \
  --rocq-out /tmp/generated-rocq \
  --report-out /tmp/template-coverage.json

make check-cpython-template-prover CPYTHON_ROOT=/path/to/cpython
make check-cpython-template-inventory CPYTHON_ROOT=/path/to/cpython
```

## 12. 평가 계획

현재 91개 specialization만으로 template을 만들고 같은 91개에 성공률을
보고하면 training-set 재현에 불과하다. 평가는 구조 일반화와 변화 탐지 능력을
분리해 측정한다.

### 12.1 데이터 분할

- 개발 집합: 현재 pinned 3.15.0b4의 기존 specialization
- leave-one-specialization-out: 한 member의 name mapping을 숨긴 상태에서 같은
  family template이 선택되는지 측정
- rename set: opcode/uop/지역 변수 이름만 바꾼 semantic-preserving fixtures
- mutation set: guard/action/effect/cache provenance를 한 요소씩 바꾼 fixtures
- held-out revision: template을 고정한 뒤 선택한 이후 CPython commit/tag
- 가능하면 older revision도 사용하여 양방향 version drift를 측정

held-out revision을 실행하기 전에 template과 contract registry를 freeze하고
commit hash를 기록한다. 실패 후 template을 수정하면 그 revision은 더 이상
test set이 아니라 development set으로 표시한다.

### 12.2 비교 baseline

- 현재 opcode-name 기반 `ROCQ_BACKENDS`
- 이름/문자열 heuristic matcher
- 새 NSIR 구조 기반 template matcher
- 수동 proof 작성 시간과 generated proof 작성 시간

### 12.3 핵심 지표

- discovery completeness: source에서 발견한 specialization 수와 최종 보고서의
  rule 수가 같은 비율 및 누락 수(목표 0)
- extraction recall: source specialization 중 sound IR 생성 비율
- template selection precision/coverage
- zero-touch proof rate: 코드/계약 수정 없이 kernel check까지 성공한 비율
- contract-assisted proof rate와 specialization당 contract 수/강도
- extraction-failure, unsupported, ambiguous, open-obligation 비율을 상태 축별로
  보고
- verification-failure-region witness 생성률
- mutation detection rate와 false acceptance 0 여부
- semantic-preserving rename false rejection rate
- 새 revision adaptation effort: 변경 LOC, 새 template/contract 수, 사람 시간
- 생성 및 Rocq compile 시간
- handwritten proof/generator LOC 감소량
- proof fact provenance coverage: proof가 소비한 fact 중 source span 또는 승인된
  contract로 추적되는 비율(목표 100%)
- replay integrity: 보관한 manifest/report에서 evidence, theorem, `.vo` hash가 모두
  재현되는 비율(목표 100%)
- TCB size/change: 실행별 trusted component와 trusted contract의 수 및 변경량
- guard mutation coverage: 발견된 guard conjunct 중 삭제·완화 실험을 생성한 비율
- safe-relaxation rate: kernel-checked 완화 refinement 수 / 생성된 mutation 수
- guard-necessity witness rate: 완화 영역의 kernel-checked refutation 수 /
  생성된 mutation 수
- insufficient-guard rate: 원래 guard 내부의 kernel-checked refutation 수 /
  분석한 원래 guard 수
- guard-analysis unknown rate: `open-obligation + unsupported-mutation` 비율
- runtime confirmation rate: formal insufficient-guard witness 중 실제 CPython에서
  reachability와 observation 차이를 재현한 비율
- contract sensitivity: contract precondition 강화·약화가 guard 판정을 바꾸는 수와
  그중 독립 contract lint가 차단한 수

zero-touch rate의 분모는 held-out revision에서 발견된 새/변경 specialization
전체로 고정한다. 실패한 항목을 분모에서 빼지 않으며, template이나 contract를
수정한 뒤 성공한 항목은 `assisted adaptation`으로 별도 집계한다. 다음 수를 함께
보고한다.

- 최초 실행 zero-touch `proved` 수
- contract만 추가해 증명된 수
- template/공통 lemma까지 추가해 증명된 수
- 끝까지 unsupported/ambiguous/open인 수
- kernel witness가 확인한 verification-failure-region 수
- 잘못 `proved`된 mutation 수(false acceptance; 목표 0)

가장 중요한 안전 지표는 proof coverage보다 **false acceptance가 없는가**이다.
미지원 rule을 `unsupported-pattern`으로 남기는 것은 허용되지만, 다른 template에
잘못 맞춰 `proved`로 보고하는 것은 허용하지 않는다.

평가 표에서는 `proved` 개수만 단독으로 제시하지 않는다. 최소한
`proof_status × trust_status` 교차표를 함께 제공하여 source-derived proof와
trusted-contract-assisted proof를 구분한다.

### 12.4 새 specialization 시나리오 평가

template/contract registry를 freeze한 뒤 다음 네 경우를 별도 fixture 또는 held-out
revision으로 실행한다. 각 경우에 자동 discovery 자체는 모두 성공해야 한다.

| 시나리오 | 기대 결과 | 시스템 코드 수정 |
|---|---|---|
| 이름만 새로운 기존 구조 | `unique + proved` | 0; 진정한 zero-touch |
| 기존 구조이나 승인되지 않은 새 helper 경계 | `unique + open-obligation + trusted-contract-required` | 자동 실행 중 0 |
| 새로운 guard/action/effect 구조 | `unsupported-pattern + not-run` | 자동 실행 중 0 |
| 의미를 깨뜨린 guard/effect/cache mutation | `proved`가 아님; witness가 있으면 failure region | 자동 실행 중 0 |

첫 실행 뒤 contract만 추가한 경우와 template/공통 lemma까지 추가한 경우는 각각
`contract-assisted adaptation`, `template-assisted adaptation`으로 분리한다. 평가
중 새 opcode를 `SUPPORTED_OPCODES`나 artifact mapping에 추가한 것도 수동 adaptation
비용으로 계산한다.

### 12.5 Held-out 평가 원장과 현재 판정

평가 대상은 CPython 3.14.6, commit
`c63aec69bd59c55314c06c23f4c22c03de76fe45`로 확정했다. 개발 기준선은 CPython
3.15.0b4이며, 최초 registry freeze id는
`f9106e0c4bf1970237a80642efb193cbbe3b035e8b9cfc3498b34a09409fe799`다.

최초 zero-touch 실행과 후속 adaptation을 같은 성과로 합치지 않고 다음 immutable
artifact로 보존한다.

| 실행 | adaptation | 결과 | 올바른 해석 |
|---|---|---|---|
| `CPython3146HeldOutFirstAttemptFailure.json` | zero-touch | installation analysis에서 `unmatched closing brace at line 53`로 pipeline 중단 | auditable rule report가 없으므로 proof rate는 0이 아니라 미정의 |
| `CPython3146HeldOutExtractorAssistedEvaluation.json` | extractor-assisted | 84/84 discovery/report, 84 extraction-failure | automatic triage는 완전하지만 proof 성공은 0; zero-touch 결과가 아님 |
| `CPython3146HeldOutProviderIsolationAssistedEvaluation.json` | extractor-assisted, parent=`8e97c60a…` | 84/84 discovery/report; 29 extraction-ok, 55 scoped extraction-failure; 3 kernel-proved | 세 proof는 모두 unchanged cohort이고 changed/new 81개 proof는 0; zero-touch 결과가 아님 |
| `CPython3146HeldOutPureBinaryTemplateAssistedFreshKernelV3Evaluation.json` | template-assisted, parent=`dcbd6203…` | 84/84 discovery/report; 29 extraction-ok, 9 unique proved, 20 unsupported, 55 scoped extraction-failure | changed/new 81개 중 consuming pure-binary 6개를 새 template로 증명; unchanged 3개를 합쳐 총 9개이며 zero-touch 결과가 아님 |
| `CPython3146HeldOutRunFailureInfrastructureAssistedEvaluation.json` | infrastructure-assisted, parent=`c800fdd0…` | 정상 경로의 84/84 분류와 assisted 6/81을 그대로 재현; check/replay 통과 | proof coverage 변화가 아니라 pre-report 실패의 typed immutable artifact 보존 기능을 추가한 실행 |
| `CPython3146HeldOutLoadConstTemplateAssistedEvaluation.json` | template-assisted, parent=`d932363f…` | 84/84 discovery/report; 29 extraction-ok, 11 unique proved, 18 unsupported, 55 scoped extraction-failure; assisted 8/81; check/replay 통과 | 새 두 `LOAD_CONST`를 producer-side installation invariant로 증명; 이전 9개와 구분되는 후속 assisted 결과이며 zero-touch가 아님 |
| `CPython3146HeldOutConsumingCompareTemplateAssistedEvaluation.json` | template-assisted, parent=`4609fa8f…` | 84/84 discovery/report; 29 extraction-ok, 14 unique proved, 15 unsupported, 55 scoped extraction-failure; assisted 11/81; check/replay 통과 | exact-type guard와 action 내부 compact deopt를 결합하고 입력을 action에서 소비하는 3.14 `COMPARE_OP_{INT,FLOAT,STR}` 구조를 한 template로 증명 |
| `CPython3146HeldOutKernelBindingInfrastructureAssistedEvaluation.json` | infrastructure-assisted, parent=`cdc7e4b2…` | proof coverage 14/84와 assisted 11/81 유지; proved 14개 모두 generated `.vo`에서 CRIS kernel `.vo`까지 hashed dependency path 기록; schema v6 check/replay 통과 | common kernel target 성공이 orphan generated module을 잘못 승인하지 않도록 artifact dependency binding을 fail-closed로 추가 |
| `CPython3146HeldOutActionDeoptUnpackTemplateAssistedEvaluation.json` | template-assisted, parent=`107dc6e1…` | 84/84 discovery/report; 29 extraction-ok, 16 unique proved, 13 unsupported, 55 scoped extraction-failure; assisted 13/81; check/replay 통과 | 3.14의 action 내부 `DEOPT_IF` arity protocol을 별도 exact-sequence template로 분류하고 `UNPACK_SEQUENCE_{TUPLE,TWO_TUPLE}` 두 규칙을 generated `.vo`→CRIS kernel dependency binding과 함께 증명 |
| `CPython3146HeldOutConsumingTruthinessTemplateAssistedEvaluation.json` | template-assisted, parent=`18d2ee8a…` | 84/84 discovery/report; 29 extraction-ok, 20 unique proved, 9 unsupported, 55 scoped extraction-failure; assisted 17/81; check/replay 통과 | 3.14의 consuming `TO_BOOL_{INT,LIST,STR}`와 compact-consuming `TO_BOOL_ALWAYS_TRUE`를 typed protocol variant로 분리하고 네 generated proof의 CRIS kernel dependency binding을 검증 |
| `CPython3146HeldOutConsumingSubscriptTemplateAssistedEvaluation.json` | template-assisted, parent=`edcc31ed…` | 84/84 discovery/report; 29 extraction-ok, 25 unique proved, 4 unsupported, 55 scoped extraction-failure; assisted 22/81; check/replay 통과 | 3.14의 action-consuming `BINARY_OP_SUBSCR_{DICT,LIST_INT,LIST_SLICE,STR_INT,TUPLE_INT}`를 action arity, 내부 compact/bounds deopt, `ERROR_IF` exception protocol로 분리하고 다섯 generated proof의 CRIS kernel dependency binding을 검증 |
| `CPython3146HeldOutHybridGetitemTemplateAssistedEvaluation.json` | template-assisted, parent=`7bbc9bc5…` | 84/84 discovery/report; 29 extraction-ok, 26 unique proved, 3 unsupported, 55 scoped extraction-failure; assisted 23/81; check/replay 통과 | 3.14의 `BINARY_OP_SUBSCR_GETITEM`을 direct `eval_frame == NULL` installation gate와 all-`DEOPT_IF` Python-frame entry protocol로 분리했다. 3.15의 specialization API/retained-exit protocol과 같은 logical refinement backend를 공유하되 source evidence variant는 구분하고, generated `.vo`→`SubscriptCRISProof.vo` kernel binding을 검증했다. |
| `CPython3146HeldOutConsumingUnicodeExtendTemplateAssistedEvaluation.json` | template-assisted, parent=`d62747f7…` | 84/84 discovery/report; 29 extraction-ok, 29 unique proved, 0 structural unsupported, 55 scoped extraction-failure; assisted 26/81; check/replay 통과 | 3.14의 consuming `BINARY_OP_{ADD_UNICODE,INPLACE_ADD_UNICODE}`와 14행·3필드 guard-only `BINARY_OP_EXTEND`를 별도 ownership/error/descriptor-layout protocol로 분류했다. 3.15의 retained unicode 및 40행·7필드 guard-or-type descriptor variant와 logical backend를 공유하되 서로 다른 source evidence와 approved table digest를 요구한다. |
| `CPython3146HeldOutLoadAttrCapabilityArtifactWitnessBoundTemplateAssistedEvaluation.json` | template-assisted, parent=`49845dda…` | 84/84 discovery/report; 34 extraction-ok, 34 unique/kernel-proved, 50 capability-scoped extraction-failure; assisted 31/81; check/replay 통과 | family-wide `LOAD_ATTR` provider를 invalidation/direct/callable/method/class capability로 격리하고 3.14 Tier-1 method/nondescriptor 5개를 증명했다. per-rule artifact identity, cross-process run lock, parameterized failure-witness binding을 함께 동결했다. 이는 `LOAD_ATTR` 전체나 `CALL` capability 분해가 끝났다는 뜻은 아니다. |
| `CPython314Branch8ece4daCallCoreCapabilityIsolationAssistedEvaluation.json` | extractor-assisted, parent=`a681fdfb…` | fresh 3.14 commit `8ece4da…`; 84/84 discovery/report; 44 extraction-ok, 40 capability-scoped extraction-failure; 38 unique/kernel-proved, 6 unsupported; changed/new 35/81; check/replay 통과 | CALL core를 여섯 structural capability로 분리해 종전에 family failure에 가려져 있던 CALL 6개를 extraction-ok로 회복했다. 이 6개는 3.14 shape과 3.15 frozen template가 달라 모두 `unsupported-pattern`에서 fail-closed했으며, proof 개수는 38개로 증가하지 않았다. freeze/evaluation/replay id는 각각 `b58e194f…`, `610c3053…`, `dbf0ea9c…`다. |
| `CPython314Branch8ece4daCallKwCapabilityIsolationTemplateAssistedV2Evaluation.json` | template-assisted, parent=`610c3053…` | fresh 3.14 commit `8ece4da…`; 84/84 discovery/report; 45 extraction-ok, 39 capability-scoped extraction-failure; 38 unique/kernel-proved, 7 unsupported; changed/new 35/81; check/replay 통과 | CALL_KW를 direct-Python/bound-method/non-Python 세 capability로 분리했다. non-Python 한 rule은 family-masked failure에서 extraction-ok로 회복됐지만 3.14 construction shape가 없어 unsupported에서 fail-closed했다. direct/bound는 각자 provider에서 installer drift를 보고해 서로와 non-Python rule을 가리지 않는다. proof 개수는 38로 그대로다. freeze/evaluation/replay id는 `8cd81d58…`, `7fcfb218…`, `49099c11…`다. |
| `CPython314Branch8ece4daLoadAttrRemainingProtocolTemplateAssistedEvaluation.json` | template-assisted, parent=`fc36d6fd…` | fresh 3.14 commit `8ece4da…`; 84/84 discovery/report; 53 extraction-ok, 31 capability-scoped extraction-failure; 46 unique/kernel-proved, 7 unsupported; changed/new 43/81; check/replay 통과 | 남은 `LOAD_ATTR_{SLOT,MODULE,PROPERTY,GETATTRIBUTE_OVERRIDDEN,CLASS_WITH_METACLASS_CHECK}` 다섯 source protocol을 서로 독립적으로 정규화했다. 3.14 property의 live code-shape와 overridden-getattribute의 monolithic frame-entry를 별도 callable contract로 유지하며 descriptor/user-code generic 관찰을 축소하지 않았다. freeze/evaluation/replay run id는 `4176e919…`, `86c5713d…`, `e8441939…`다. |
| `CPython314Branch8ece4daReportPolicyInfrastructureAssistedEvaluation.json` | infrastructure-assisted, parent=`86c5713d…` | fresh 3.14 commit `8ece4da…`; 기존 84/84 discovery/report와 `53 extraction-ok / 31 failure`, `46 unique/proved / 7 unsupported`를 그대로 유지; exhaustive `triage-complete` gate, check/replay 통과 | proof 사실 보고서와 CI 수락 정책을 분리했다. 네 typed policy, exit code `0/2/3`, content-addressed violation artifact, all-discovered denominator 검사와 opcode+unique-NSIR baseline identity를 추가했다. freeze/evaluation/replay id는 `74d74924…`, `3ad51342…`, `429a7d19…`다. |
| `CPython314Branch8ece4daCallBuiltinConsumingTemplateAssistedEvaluation.json` | template-assisted, parent=`3ad51342…` | fresh 3.14 commit `8ece4da…`; 84/84 discovery/report; `53 extraction-ok / 31 failure`; `48 unique/kernel-proved / 5 unsupported`; changed/new 45/81; triage/check/replay 통과 | 3.14의 action-internal `DEOPT_IF`, stackref-to-PyObject 변환, consuming cleanup을 갖는 `CALL_BUILTIN_FAST{,_WITH_KEYWORDS}` 두 protocol을 3.15 retained-stackref protocol과 구분해 증명했다. 두 rule만 unsupported에서 proved로 이동했고 나머지 82개 판정은 유지됐다. freeze/evaluation/held-out run id는 `bd76a85a…`, `35de4b7d…`, `b1478091…`다. |
| `CPython314Branch8ece4daCallMethodDescriptorConsumingTemplateAssistedEvaluation.json` | template-assisted, parent=`35de4b7d…` | fresh 3.14 commit `8ece4da…`; 84/84 discovery/report; `54 extraction-ok / 30 failure`; `52 unique/kernel-proved / 2 unsupported`; changed/new 49/81; triage/check/replay 통과 | 3.14의 action-inline exact descriptor/flags/arity/receiver/recursion guards와 consuming FAST, FAST-with-keywords, NOARGS, METH_O 호출·cleanup protocol을 3.15 split-guard retained protocol과 구분해 증명했다. 네 method-descriptor rule만 proved로 이동했고 `NOARGS`의 sibling-provider masking도 제거됐다. freeze/evaluation/held-out run id는 `d01d49c1…`, `7c515ae6…`, `d0ad1c8d…`다. |
| `CPython314Branch8ece4daCallNonPyConsumingTemplateAssistedEvaluation.json` | template-assisted, parent=`7c515ae6…` | fresh 3.14 commit `8ece4da…`; 84/84 discovery/report; `54 extraction-ok / 30 failure`; `54 unique/kernel-proved / 0 structural unsupported`; changed/new 51/81; triage/check/replay 통과 | 3.14의 positional/keyword non-Python fallback을 consuming protocol로, 3.15의 `_Py_VectorCall_StackRefSteal`을 retained protocol로 구분했다. 변환/호출/periodic exception과 exact exclusion guard를 source evidence에 결합한다. freeze/evaluation/run/triage ID는 `e92b358b…`, `f79d5f36…`, `7b772353…`, `0c3fe2e6…`다. 후속 V2/V3 시도는 source drift를 integrity gate가 거부했으며 성공 평가로 세지 않는다. |
| `CPython314Branch8ece4daCallPythonFrameImplicitTemplateAssistedV4Evaluation.json` | template-assisted, parent=`f79d5f36…` | fresh 3.14 commit `8ece4da…`; 84/84 discovery/report; `58 extraction-ok / 26 failure`; `58 unique/kernel-proved / 0 structural unsupported`; changed/new 55/81; triage/check/replay 통과 | 3.14 implicit-stack `CALL_{PY,BOUND_METHOD}_{EXACT_ARGS,GENERAL}` 네 rule을 3.15 record-uop protocol과 별도 source variant로 규격화하고 기존 CRIS frame-refinement backend을 재사용했다. parent 대비 네 rule만 `extraction-failure/not-run` → `ok/unique/proved`로 이동했다. freeze/evaluation/run/triage ID는 `44eaac3c…`, `76d34741…`, `bbc5a017…`, `21b77635…`다. |
| `CPython315RC1F20b504bZeroTouchEvaluation.json` | zero-touch | 미사용 CPython `3.15.0rc1+dev`, commit `f20b504b…`; 91/91 discovery/report; `88 extraction-ok / 3 extraction-failure`; `86 proved / 2 verification-failure-region / 3 not-run`; changed 5, new/removed 0; changed 중 zero-touch proved `0/5`; triage/check/replay 통과 | frozen registry가 변경되지 않은 최초 실행이다. `CALL_BUILTIN_CLASS`, `CALL_ISINSTANCE`, `CALL_LIST_APPEND`는 generic `CALL`의 새 `check_periodics(tstate)` fragment를 extraction contract drift로 감지해 fail-closed했다. `CALL_EX_PY`, `CALL_KW_BOUND_METHOD`는 `call.frame-entry-missing-recursion-guard.v1` 반례 template에 match되어 Rocq kernel이 refinement refutation을 확인했다. freeze/evaluation/run/triage ID는 `be62f148…`, `dd08dcc4…`, `78809280…`, `ef7f47e8…`다. |

첫 실패 원인은 3.14의 multiline preprocessor macro가 brace scanner에 불균형한
토큰으로 전달된 것이었다. preprocessor logical line을 좌표 보존 방식으로 blanking한
뒤 discovery는 회복됐다. 이 변경은 original freeze 뒤의 `extractor-assisted`
adaptation으로 기록하며 최초 실행을 소급해 성공으로 바꾸지 않는다.

두 번째 실행에서는 held-out 84개 중 82개가 changed, 2개
(`LOAD_CONST_IMMORTAL`, `LOAD_CONST_MORTAL`)가 new, 개발 집합의 9개가 removed로
분류됐다. 그러나 3.14에 없는 `_Py_Specialize_Resume` construction evidence를 만드는
provider의 예외가 전역 `try` 경계를 통해 모든 rule로 전파되어 84개 전부가
`extraction-failure`가 됐다. 이는 CPython refinement 반례가 아니라 **pipeline
failure-isolation 결함**이다.

provider-isolation adaptation의 결과와 남은 완료 조건은 다음과 같다.

- [x] eager construction/evidence provider가 자신을 소비하는 structural family를
  선언하고, provider별 성공·실패·예외 종류를 schema v5 report에 기록한다.
- [x] provider 하나의 실패는 그 evidence를 실제로 요구하는 family만
  `extraction-failure` 또는 `open-obligation`으로 만들고, 독립 family의 extraction,
  matching, kernel check는 계속한다.
- [x] control-flow provider에 강제로 예외를 주입해도 pure `BINARY_OP`가 proof
  단계까지 도달하고, 해당 control-flow rule만 fail-closed하는 격리 회귀 테스트를
  추가한다.
- [x] 모든 rule에 공통인 필수 provider가 실패하면 84개의 가짜 rule-level 실패를
  만들지 말고 run-level crash/failure artifact를 생성한다.
- [x] 수정 뒤 새 freeze를 만들고 original freeze, 최초 실패 evaluation, 직전 assisted
  evaluation을 parent id로 잇는다. 기존 artifact는 절대 덮어쓰지 않는다.
- [x] 재실행 뒤 extraction/match/proof/trust 교차표와 assisted proof rate를 산출하고,
  사람이 표본을 검토하기 전에는 triage accuracy를 `unreviewed`로 둔다.
- [x] `LOAD_ATTR`와 `CALL`처럼 같은 analyzer family 안에 여러 evidence capability가
  있는 경우 provider를 capability 단위로 더 분리한다. 한 variant의 drift가 같은
  family의 독립 variant를 막지 않아야 한다.
  - [x] `LOAD_ATTR`를 invalidation/direct/callable/method/class capability로 분리하고,
    3.14 method/nondescriptor 5개가 다른 capability 실패와 독립적으로 proof까지
    도달함을 확인한다.
  - [x] `LOAD_ATTR`의 남은 direct/callable/class drift를 같은 원칙으로 분리했다.
    fresh 3.14의 SLOT/MODULE/PROPERTY/GETATTRIBUTE/CLASS-META 다섯 rule이 각각
    독립 provider, 고유 structural template, rule-local CRIS kernel proof를 갖는다.
  - [x] `CALL`의 fixed-purpose completion
    (`CALL_{BUILTIN_CLASS,ISINSTANCE,LIST_APPEND}`)과 alloc/init frame-entry
    (`CALL_ALLOC_AND_ENTER_INIT`)를 core CALL construction과 서로 독립인 provider로
    분리했다. core provider 또는 alloc provider 실패를 주입해도 purpose rule은
    extraction/matching까지 진행하는 격리 회귀를 통과한다.
  - [x] CALL core 16개를 Python-frame, non-Python-general, builtin-fast,
    method-descriptor, one-arg-builtin-class, fixed-purpose-one-arg 여섯 capability
    provider로 분리했다. 여섯 provider를 각각 실패시키는 회귀에서 해당
    rule만 fail-closed하고 다른 capability 대표 rule은 extraction/matching/
    generation을 계속함을 확인했다. 3.15 전체는 기존 89 proved + 2 failure
    region을 유지했고 fresh 3.14에서는 6개가 family-masked failure에서
    extraction-ok + unsupported로 분리되었다.
  - [x] `CALL_KW_PY`, `CALL_KW_BOUND_METHOD`, `CALL_KW_NON_PY`를 각각
    direct-Python frame-entry, bound-method failure-region, non-Python raw
    vectorcall capability provider로 분리했다. structural feature로 필요한 provider만
    실행하며 한 provider의 예외가 다른 두 rule의 extraction/matching/generation을
    막지 않는 3-way failure-injection 회귀를 통과했다. 양의 두 rule은 독립
    rule-local CRIS `ctx_refines` certificate를 생성하고, 부정 witness는 adapter와
    construction auxiliary를 같은 artifact identity로 parameterize한다.
- [x] 새 `LOAD_CONST_{IMMORTAL,MORTAL}`을 source/NSIR 기준의 새 구조로 triage한다.
- [x] pure-binary 6개와 위 `LOAD_CONST` 2개를 제외한 extraction-ok unsupported의
  NSIR drift를 구조별로 분류한다. 특히 3.14 `BINARY_OP`의 `direct-uop` boundary를
  이름 fallback 없이 정규화한다.

extraction-ok drift의 구조 taxonomy와 완료 상태는 다음과 같다.

- consuming `COMPARE_OP` 3개: 외부 exact-type guard와 INT action 내부 compact
  `DEOPT_IF`, action 자체의 입력 close/consume, stack `2 -> 1`. 별도
  `comparison.exact-value-consuming.v1`로 구현되어 모두 proved로 전환됐다.
- unicode add 2개: 3.14 construction selector, consuming cleanup, `ERROR_IF`/`DEOPT_IF`
  protocol을 3.15 retained-input `ERROR_NO_POP`/`EXIT_IF` variant와 분리해 구현했고
  모두 proved로 전환됐다.
- descriptor `BINARY_OP_EXTEND` 1개: 3.14의 14행·3-field guard-only descriptor
  layout을 3.15의 40행·7-field guard-or-type layout과 별도 digest/typed variant로
  승인해 proved로 전환됐다.
- subscript 6개: consuming direct-subscript 5개와 direct installation gate를 쓰는
  hybrid GETITEM 1개로 분리해 구현했고 모두 proved로 전환됐다.
- truthiness 4개: INT의 action 내부 exact-int guard와 LIST/STR consuming action,
  `ALWAYS_TRUE`의 3-part compact-consuming type-version protocol을 별도 variant로
  구현하여 모두 proved로 전환됐다.
- unpack tuple 2개: container/arity 설치 evidence와 fast action은 유지되지만 action
  내부 arity guard가 3.15의 `EXIT_IF` 대신 `DEOPT_IF`를 쓴다. 별도
  `sequence.unpack-exact-{tuple,two-tuple}-action-deopt.v1` template로 구현되어 모두
  proved로 전환됐다.

따라서 최신 3.14.6 assisted 평가에서는 extraction에 성공한 34개가 전부
unique/kernel-proved이며 structural unsupported는 0개다. 새로 회복된 다섯 개는
`LOAD_ATTR_METHOD_{LAZY_DICT,NO_DICT,WITH_VALUES}`와
`LOAD_ATTR_NONDESCRIPTOR_{NO_DICT,WITH_VALUES}`다. 나머지 50개는 여전히
capability-scoped `extraction-failure`이므로 3.14의 전체 84개가 증명된 것은 아니다.

`LOAD_CONST` triage 및 구현 결과(2026-08-05)는 다음과 같다.

- 두 rule의 최초 결과는 source IR/NSIR extraction `ok`, match
  `unsupported-pattern`이었다. 즉 extractor 결함이나 refinement 반례가 아니라 전용
  proof 구조가 없어서 생긴 안전한 거부였다. 후속 template-assisted adaptation에서
  두 rule 모두 `unique + proved + trusted-contracts-used`로 전환됐다.
- 공통 실행 구조는 `family=deopt_target=LOAD_CONST`, direct uop 하나, stack `0 -> 1`,
  runtime exit/effect 없음이다. NSIR은 constant lookup, immortality assert,
  mortal/immortal constructor를 별도 feature로 기록한다.
- 중요한 guard는 specialized opcode 안에 없다. generic `LOAD_CONST`가 같은 constant를
  읽은 뒤 `_Py_IsImmortal(obj)` 결과에 따라 opcode를 self-rewrite한다. 따라서 이
  family는 runtime `EXIT_IF` guard template가 아니라 **producer-side installation
  invariant**를 증명해야 한다.
- 구현된 한 개의 parameterized template는 `immortal`/`mortal` 두 variant를 갖고,
  generic/specialized 양쪽이 같은 `FRAME_CO_CONSTS[oparg]` object를 관찰한다는 사실,
  rewrite branch와 installed opcode의 일치, constant identity와 mortality protocol의
  안정성, stack-reference constructor의 value/ownership 계약을 결합한다.
- 초기 observation에서는 reference-count 값 자체를 제외하되, 그 제외만으로 잘못된
  constructor를 정당화하지 않는다. `PyStackRef_FromPyObjectNew`,
  `...NewMortal`, `...Immortal` 사이의 value equality와 필요한 ownership
  precondition은 별도 trusted contract로 노출한다.
- 이 family에는 specialized-step guard failure가 없으므로 deopt obligation은
  “아직 설치되지 않았거나 rewrite를 수행하지 않은 generic 실행” 보존으로
  구체화한다. 잘못 설치된 opcode를 deopt가 구조해 준다고 모델링해서는 안 된다.
- false-acceptance 회귀 테스트는 rewrite branch 반전, immortality assert 삭제,
  mortal/immortal constructor 교체, constant lookup/oparg drift가 모두 `proved`에
  도달하지 않음을 확인한다. opcode와 action uop alpha-renaming은 같은 NSIR
  fingerprint/template를 유지한다.

따라서 현재 held-out 평가가 입증한 것은 “새 revision도 zero-touch로 자동
증명했다”가 아니다. (1) 최초 zero-touch pipeline은 version drift를 처리하지
못했고, (2) extractor adaptation으로 discovery completeness와 provider 격리를
회복했으며, (3) 그 뒤 source를 보고 만든 consuming pure-binary, `LOAD_CONST`,
consuming `COMPARE_OP`, action-deopt `UNPACK_SEQUENCE`, consuming truthiness,
consuming direct-subscript, hybrid `BINARY_OP_SUBSCR_GETITEM`, consuming unicode-add,
guard-only `BINARY_OP_EXTEND` template가 changed/new 81개 중 26개를 자동
추출·유일 매칭·kernel-check했다. 전체 29 proof 중 나머지 3개는 unchanged cohort다.
다음 gate는 fresh zero-touch artifact를 보존한 채 남은 50개 scoped extraction
failure에서 `CALL`과 `LOAD_ATTR`의 나머지 capability fan-out을 줄이고, TODO 35의
family-wide CRIS certificate side-dependency closure를 revision별로 격리하는 것이다.

V3 freeze id는
`e8c7efaedbacbf50b29c597ab0e02b255313f1c4b2b6b5c56f7449b9c1e9eac8`,
evaluation id는
`c800fdd0c58079ca0ae3548117db03daae2a465e707ccd9fb6d46388d3ffdfef`다.
동일 입력 check와 source/artifact replay를 통과했다. fresh kernel 실행 중 family
module map well-formedness obligation이 stale `.vo`에 가려져 있던 것도 발견해
각 family proof가 optional `mod_tac`으로 이를 명시적으로 닫게 했다.
이 수정 전 V1/V2 freeze를 이용한 두 평가 시도는 kernel 단계에서 중단됐지만
evaluation JSON을 남기지 못했다. freeze 파일은 보존했다. 이후
infrastructure-assisted adaptation은 source-discovery, 공통 installation provider,
Rocq kernel, TCB/report validation의 pre-report 실패를 typed child event와
content-addressed evaluation JSON으로 보존하고, denominator/rate를 `null`로
강제한다. freeze id는
`4cdc7821b7be6cde18cbfffbac6daed5f0ed520219c40c9ac6aa21c9984d472c`,
evaluation id는
`d932363fc0749f2d04591f2e9433f87468ee2fb89c9a151c3d3b20e2b1109220`다.
그 다음 `LOAD_CONST` template-assisted freeze id는
`52d9541a6cdf34281adbd13afb9a8318726701b304258a71884afad5dcb0d014`,
evaluation id는
`4609fa8f8687f31abf343ab1ab3eeabeede4e999bf2372ebd1322853cf58be82`,
replay id는
`efcac30e64797f53ca821087e22974e7d8537a159f4a170208d8c389277b9631`다.
그 다음 consuming comparison template-assisted freeze id는
`299673e6fb8e722d99a8574bc1c3ae546c7305af83c88451ec854fdbf5bc4fe9`,
evaluation id는
`cdc7e4b223a326ace25887d222d001772424c7ec67fd7c13db58546bc7a95842`,
replay id는
`e9759f329ebeffcf3ef17c24e8467185a8d8452d12c21839faffa32e8151af95`다.
kernel dependency binding infrastructure-assisted freeze id는
`69f4427ffb3f2b3e5693ebc1fd959e9f15a2021547a90bbdca883f1603b295ca`,
evaluation id는
`107dc6e1aef1ba52e92f6bd0f8cc4ad2977a0944541801c8a0c85ef8c7c663ca`,
replay id는
`d9cdd190b53336d5d451aaf9429e2d9ee89d580afc619224cdd4684bb83f7b11`다.
이 단계에서 `CString -> CompareOpString`, `KString -> ToBoolString`이라는
기계적 suffix routing이 CRIS가 import하는 `CompareOpStr`/`ToBoolStr` slot과
어긋났음을 확인했다. 이는 CPython 의미 버그가 아니라 generated theorem과
kernel theorem 사이의 **artifact-binding verification gap**이다. 두 route를
수정했고, 이제 모든 proved/failure-region plan은 생성 `.vo` hash와 CRIS target
까지의 Rocq dependency path/hash가 일치해야만 성공 상태가 된다.
그 다음 action-deopt unpack template-assisted freeze id는
`fcba5aeffedc4de3d9b0565a0af7d472e33663ea0643edcdeb7664b34319300a`,
evaluation id는
`18d2ee8a34ae6f576763a4404a8d96d67e9193b7d9e0c1ba305584330b5657e5`,
replay id는
`a5eb48f560b2860c7efb2cb092ff616c53d435c869826a538cf016866e067d39`다.
두 generated theorem의 dependency path는 각각
`UnpackCRISProof.vo -> UnpackSequence{Tuple,TwoTuple}Extracted.vo`로 검증됐다.
또한 mutation test를 추가하는 과정에서 macro part의 stack effect와 독립적인
fast-action arity가 달라도 matcher가 먼저 거부하지 않던 공백을 찾아, 두 표현의
arity coherence를 명시적 fail-closed 조건으로 추가했다. 이는 CPython 버그가 아니라
verification-infrastructure acceptance gap이다. 당시 Python regression은 299개 모두
통과했고, 공통 generated artifact는 평가 후 CPython 3.15.0b4 기준으로 복구했다.
그 다음 consuming-truthiness template-assisted freeze id는
`edcc31edbb99e1f356252219320359c34b2fc25790f808b7f8c4fcbfaf8dbe9f`,
evaluation id는
`f443a6a0f394c4110d8d299aad6fb3c4e690aca3890df019b07e4b98310b2766`,
replay id는
`009244dd097098084c4e7d0dce3c42451844d60c286914d32663d68a4d2a76e2`다.
`TO_BOOL_INT`는 3.15의 exact-compact guard와 구별되는 `KIntExact` 모델을 사용한다.
`TO_BOOL_LIST`/`STR`은 stack `1 -> 1` consuming action으로, `ALWAYS_TRUE`는 기존
5-part replacement+cleanup과 구별되는 3-part consuming replacement로 모델링했다.
네 rule 모두 alpha-renaming을 허용하고 predicate, action arity, close primitive,
cache width, construction protocol mutation은 `proved` 전에 fail-closed한다.
새 held-out truthiness 회귀를 포함한 전체 Python regression은 300개 모두 통과했고,
공통 generated artifact는 다시 CPython 3.15.0b4 기준으로 복구했다.

3.14.6은 최초 실행을 보존한 **일반화 실패 및 adaptation benchmark**로는 계속
유효하지만, 소스를 본 뒤 extractor/template을 수정하는 순간 이후 실행은 blind
held-out 평가가 아니다. 3.14 adaptation이 안정화되면 registry를 다시 동결하고,
그때까지 matcher/template 개발에 사용하지 않은 두 번째 CPython revision 또는
미래 commit을 선택해 최초 실행을 보존해야 한다. 최종 zero-touch 일반화 수치는
이 fresh held-out에서 계산하고, 3.14.6 결과는 adaptation effort와 failure taxonomy를
평가하는 데 사용한다.

## 13. 마일스톤과 완료 정의

### M1 — Template MVP

- [x] typed internal DSL과 NSIR 구현
- [x] int/float pure binary 6개 구조 기반 증명
- [x] opcode/uop rename test 통과
- [x] weakened exact-int guard counterexample 유지
- [x] ProofPlan과 template coverage report 생성

### M2 — 주요 구조군 자동화

- [x] unpack template 이전
- [x] exact-value truthiness template 이전
- [x] exact-value comparison template 이전
- [x] direct subscript 6종 template 이전
- [x] hybrid `BINARY_OP_SUBSCR_GETITEM` template 이전
- [x] 당시 26개 M2 범위에서 기존 backend와 생성 Rocq shadow parity
- [x] 당시 26개 M2 범위 mutation suite에서 false acceptance 0

### M3 — Hybrid verification

- [x] cache/version/construction `ConstructionEvidence` interface
- [x] LOAD_GLOBAL 구조군 이전
- [x] direct-cache `LOAD_ATTR_{INSTANCE_VALUE,SLOT,WITH_HINT,MODULE}` 구조군 이전
- [x] callable `LOAD_ATTR_{PROPERTY,GETATTRIBUTE_OVERRIDDEN}` 구조군 이전
- [x] method/nondescriptor LOAD_ATTR 구조군 이전
- [x] class LOAD_ATTR 구조군 이전
- [x] STORE_ATTR 구조군 이전
- [x] source facts와 trusted contracts를 ProofPlan/report에서 분리
- [x] GETITEM construction provenance/protocol mutation이 proof를 차단

### M4 — 전체 pinned revision parity

- [x] CPython source에서 specialization을 자동 discovery하고 명시적
  `SUPPORTED_OPCODES`/opcode별 artifact routing을 제거
- [x] 91개 전부 template pipeline으로 분류(91 unique, 0 unsupported)
- [x] 기존 proof 축의 89 `proved` / 2 `verification-failure-region` /
  0 `open-obligation`과 trust 축 재현
- [x] production template CLI/codegen에서 opcode-name semantic dispatch 제거,
  legacy standalone/shadow oracle 모듈 격리, AST import 재도입 방지 테스트 추가
- [x] 전체 pipeline 단일 명령/CI화
- [x] source evidence → ProofPlan → theorem statement 연결을 검사하는 독립
  end-to-end validator(양의 refinement와 부정 witness 모두 fail-closed 검증)
- [x] 실행별 content-addressed TCB inventory와 one-command report replay 생성

### M5 — 연구 평가

- [x] template/contract freeze
- [x] held-out CPython 3.14.6 최초 실행 및 crash artifact 보존
- [x] extractor-assisted discovery 복구와 provider-isolation adaptation을 서로 다른
  immutable parent/child evaluation으로 보존
- [x] 3.14.6 최초 zero-touch 결과(`rate=null`)와 assisted failure taxonomy 보고
  (최초 run은 rate 미정의, 첫 assisted run은 84/84 extraction-failure, 두 번째
  assisted run은 29 extraction-ok / 55 scoped failure / unchanged 3 proved, 세 번째
  template-assisted run은 changed/new 6 proved / 총 9 proved까지 기록)
- [x] 같은 analyzer family 안의 provider를 capability 단위로 격리
  (`CALL` core/purpose/alloc-init/keyword와 `LOAD_ATTR`
  direct/callable/method/class subcapability를 독립 fail-closed provider로 분리)
- [x] 공통 필수 provider/pre-report 실패를 typed run-level artifact로 보존하고
  rule-level 소비자 실패와 구분
- [x] generated theorem `.vo`와 CRIS kernel target `.vo` 사이의 Rocq dependency
  path를 rule별로 검증·hash하고 orphan artifact slot을 open-obligation으로 거부
- [x] 3.14 pure-binary 구조를 첫 template-assisted adaptation으로 구현하고 새 freeze,
  kernel evaluation, parent lineage와 changed-file set을 기록
- [x] adaptation changed-file 수, template/contract 증가량, LOC와 사람 시간을 별도
  effort 표로 기록했다. 단, 기존 adaptation의 LOC/사람 시간은 당시 측정되지 않아
  추정값을 만들지 않고 `not-recorded`/`null`로 명시한다.
- [x] 3.14 adaptation 뒤 registry를 다시 동결하고, 아직 보지 않은 두 번째 CPython
  revision(`3.15.0rc1+dev`, `f20b504b…`)에서 fresh zero-touch evaluation을
  수행했다. 91개를 모두 자동 분류했고 changed 5개의 zero-touch proof rate는
  `0/5`( 0%)다. 3개는 extraction contract drift, 2개는 kernel-checked
  verification-failure-region으로 fail-closed했으며 freeze/check/strict replay가
  통과했다.
- [x] 11개 adversarial mutation에 대해 구조 matcher baseline과 이름-only matcher,
  construction provenance 생략, contract lint 생략 정책을 실행 비교했다. baseline
  false acceptance는 0/11이고 ablation은 각각 11/11, 2/2, 3/3이다.
- [x] CPython 3.14.6의 12개 층화 표본(8개 semantic family 포함)에 대해 고정 source
  span/content hash, source→NSIR fact 24개와 triage status를 수동 audit artifact로
  기록했다. extraction 성공 표본의 fidelity는 10/10이며 2개 의도적 extraction
  failure도 audit 분모에 보존한다.
- [x] frozen 최초 실행 failure artifact를 보존하고 첫 extractor-assisted adaptation
  lineage를 재현
- [x] 재현 가능한 artifact와 평가 스크립트를 저장소에 보존

### M6 — Guard adequacy/minimality와 update 재사용 평가

- [x] Phase 8의 typed guard mutation과 kernel-backed 결과 분류 구현
- [x] `BINARY_OP_ADD_INT` 자동 `guard-necessary` end-to-end 회귀
- [x] pure, cache/version, descriptor/call의 최소 세 구조군에 conjunct별 분석 적용
- [x] 원래 guard의 insufficient witness와 완화 guard의 necessity witness를 구분
- [x] formal/runtime 결과 축과 bug/optimization candidate 승격 규칙 구현
- [x] 두 unseen update의 RQ1 비교표와 guard 분석 RQ2 결과표 생성
- [x] 최초 실행·adaptation·runtime artifact의 check/strict replay 통과

연구상 최종 성공은 “모든 새 specialization을 무조건 자동 증명”이나 pinned
revision의 proof 개수를 늘리는 것이 아니다. RQ1에서는 동결된 기존 증명이 unseen
update에 얼마나 zero-touch 재사용되는지를 정량화하고, RQ2에서는 실제 guard의
충분성과 최소성을 kernel-backed mutation analysis로 전수 분류해야 한다. 범위 밖의
변화와 미해결 guard는 필요한 extractor/template/contract/solver 확장 지점을
fail-closed 상태로 구체적으로 보고하는 것이 완료 기준이다.

## 14. 최초 구현 작업 묶음(완료 기록)

첫 구현 PR은 범위를 `BINARY_OP_{ADD,MULTIPLY,SUBTRACT}_{INT,FLOAT}`로 제한한다.

- [ ] `ROCQ_BACKENDS`를 generator function별로 역그룹화한 inventory 생성
- [x] `TemplateSpec`, `ProofPlan`, `MatchResult` 최소 타입 추가
- [x] 기존 IR에서 pure binary에 필요한 NSIR slice 구현
- [x] `pure.exact_binary.v1` template 구현
- [x] `_generate_int_binary`의 operation/helper 검사를 template side condition으로
  이전
- [x] template match 결과와 기존 backend 선택 결과를 shadow report로 비교
- [x] `BINARY_OP_ADD_INT` rename fixture 추가
- [x] int-subclass weakened guard fixture와 Rocq counterexample 연결
- [x] ProofPlan에서 기존 Rocq generator를 먼저 호출하는 compatibility
  instantiator 구현
- [ ] 이후 공통 `PureBinaryTemplate.v` instantiator로 교체
- [x] `make check-cpython-template-prover` 최소 target 추가

첫 PR의 acceptance criteria:

```text
source extraction
  -> name-independent pure-binary match
  -> deterministic ProofPlan
  -> generated Rocq
  -> Rocq/CRIS compile
```

이 경로가 add/multiply/subtract의 이름과 순서에 의존하지 않고 성공하며,
guard/helper/operation mutation은 각각 명확한 이유로 실패해야 한다.

### 14.1 현재 바로 실행할 작업 묶음

이 작업 묶음은 held-out 3.14.6에서 provider-isolation 당시 extraction-ok이지만
unsupported였던 26개를 구조적으로 일반화하기 시작한 단계의 기록이다. 후속
30a--30i adaptation까지 완료된 현재는 extraction-ok 29개가 모두 proved이고,
남은 55개는 구조 matching 이전의 capability-scoped extraction failure다.

현재 확인된 3.14와 3.15의 차이는 단순한 이름 변경이 아니다.

| 구조 | CPython 3.15 개발 template | CPython 3.14 held-out 구조 |
|---|---|---|
| exact-int helper | compact-int guard + `_PyCompactLong_*` | exact-int guard + `_PyLong_*` |
| stack protocol | action 뒤 별도 cleanup/pop | action 안에서 두 입력 close/consume |
| action result | helper-call 경계, 복수 stack output protocol | helper-call 경계 + consuming uop의 `ERROR_IF`, output 1 |
| exact-float creation | 직접 산술 + 기존 float 결과 경계 | `_PyFloat_FromDouble_ConsumeInputs` |

그러므로 3.14 `_PyLong_Add`를 3.15 `_PyCompactLong_Add`와 같은 계약으로 강제
정규화하지 않는다. 수학적 결과가 같은 exact-int 영역이라도 helper precondition,
stack ownership protocol과 예외 경계는 서로 다른 template/contract variant로
표현한다.

구현 순서:

1. [x] local result 변수에 대입되는 `_PyLong_{Add,Multiply,Subtract}`와
   `_PyFloat_FromDouble_ConsumeInputs`를 source-derived semantic boundary로 추출한다.
2. [x] `TemplateSpec`에 action input/output arity, cleanup ownership, exceptional effect를
   선언적으로 표현해 matcher의 template-ID별 임시 분기를 없앤다.
3. [x] exact-int full-helper consuming variant와 exact-float consuming variant를
   opcode 이름 없이 match하는 pure-binary template로 추가한다.
4. [x] `_PyLong_*`의 “exact int 두 개에서 수학적 exact-int 결과” 계약과 float 결과
   생성 계약을 별도 versioned trusted contract로 등록한다. allocation failure와
   reference counting 제외는 proof profile에 드러내고 계약 안에 숨기지 않는다.
5. [x] 기존 generic add/multiply/subtract 의미와 연결하는 Rocq 공통 lemma를
   instantiate하여 guard sufficiency, guarded refinement, deopt preservation와 최종
   dispatch refinement를 kernel-check한다.
6. [x] helper 교체, 연산자 교체, `Exact(int)`를 `InstanceOf(int)`로 약화, input-close,
   `ERROR_IF` 삭제 mutation이 `proved`로 수락되지 않는지 검사한다.
7. [x] adapted registry로 3.14.6을 재평가하기 전에 새 `template-assisted` freeze를
   만들고 부모 evaluation에 연결한다. changed/new 분모와 새 proof 수, changed-file
   set은 기록했다. 변경 LOC/contract/template 수와 사람 시간 표는 아직 남아 있다.
8. [x] `LOAD_CONST_{IMMORTAL,MORTAL}`을 producer-side installation guard를 가진 새
   구조로 triage한다.
9. [x] 위 구조의 parameterized template, installation evidence, constructor contract,
   Rocq backend와 mutation suite를 구현한다.
10. [x] `LOAD_ATTR`/`CALL` provider를 capability 단위로 분해한다.

이 작업 묶음의 acceptance criteria:

```text
CPython 3.14.6 source
  -> local-helper/direct-uop 의미를 source-derived NSIR로 추출
  -> opcode-name fallback 없이 유일한 consuming pure-binary template 선택
  -> explicit trusted contract + deterministic ProofPlan
  -> generated Rocq/CRIS kernel check
  -> 3.15의 89 proved + 2 failure-region 회귀 결과 유지
  -> semantic mutation false acceptance 0
  -> immutable template-assisted evaluation lineage 기록
```

## 15. 결정 기록이 필요한 항목

- [ ] NSIR을 기존 specialization IR v7에 포함할지 별도 versioned artifact로 둘지
  결정한다. 초기 권고: source IR과 proof NSIR의 변경 이유가 다르므로 분리한다.
- [ ] contract 승인 절차와 reviewer 역할을 정한다.
- [ ] template specificity partial order를 선언형으로 할지 matcher 코드로 둘지
  결정한다.
- [ ] bounded counterexample search의 도구와 trusted boundary를 정한다. 탐색기는
  후보만 만들고 최종 witness는 Rocq가 검사해야 한다.
- [ ] CRIS observation relation을 family별 parameter로 둘지 effect class별 공통
  interface로 일반화할지 결정한다.
- [x] held-out은 CPython 3.14.6 (`c63aec69bd59c55314c06c23f4c22c03de76fe45`),
  original freeze는 CPython 3.15.0b4 registry freeze로 확정했다.

## 16. 다음 구현 순서

현재 pinned revision의 91개 구조 parity와 name fallback 제거, 그리고 마지막으로
동결·재생을 마친 3.14.6 lineage의 34개 assisted proof는 끝났다. 후속 개발
snapshot에서는 CALL fixed-purpose 3개와 alloc/init 1개가 추가로 kernel-check되어
38/84까지 도달했지만, schema v8 provenance를 포함한 새 freeze/evaluation/replay를
마치기 전에는 이 수치를 immutable 연구 결과로 승격하지 않는다. fresh second
held-out zero-touch 결과도 별도 immutable artifact로 보존했다. 이제는 최초 결과를
덮어쓰지 않은 상태에서 남은 capability-scoped extraction failure를 family보다
작은 evidence capability 단위로 더 격리한다.
각 단계는
새 family의 정상 case뿐 아니라 evidence 삭제·version guard 약화·layout 변경·effect
삭제 mutation을 함께 추가해야 완료로 센다.

1. [x] `RunManifest`, artifact hash, report invariant validator를 구현한다.
2. [x] 양의 refinement 89개에도 negative witness와 같은 독립
   evidence/statement binding validator를 적용했다. binding이 없거나 source,
   action, contract, theorem statement가 달라지면 kernel 실행 전에 fail-closed한다.
3. [x] proof fact마다 `source-derived`/`contract-derived` provenance를 붙이고,
   source-derived fact에는 span/content hash를 의무화했다. schema v8 validator는
   non-empty/canonical ledger, unique fact path, origin binding, ledger digest를
   report replay에서 검사하고, plan 생성 시에는 실제 source를 다시 hash한다.
4. [x] rule별 parameterized artifact identity를 도입해 같은 structural variant가
   동시에 존재할 때의 canonical-slot 충돌을 제거했다. source/NSIR/template
   identity가 다르면 별도 generated/CRIS proof namespace를 만들고, 실제 float
   family dependency slice와 synthetic collision을 Rocq kernel로 검사한다.
5. [x] `LOAD_GLOBAL_{MODULE,BUILTIN}` 두 rule을 ordered-lookup/cache template로
   이전한다.
6. [x] 이를 재사용해 `LOAD_ATTR_{INSTANCE_VALUE,SLOT,WITH_HINT,MODULE}`을
   direct-cache template로 이전한다.
7. [x] property와 overridden `__getattribute__`처럼 specialized 경로 자체가
   Python frame에 진입하는 `LOAD_ATTR` family를 별도 hybrid template로 이전하고
   callable/owner/name observation 차이를 보존한다.
8. [x] method/nondescriptor attribute의 descriptor routing, union cache와 stack
   protocol을 구조 template로 이전한다.
9. [x] class attribute의 metaclass/version routing을 구조 template로 이전한다.
10. [x] `STORE_ATTR_{SLOT,INSTANCE_VALUE,WITH_HINT}`의 cache/version,
   raw mutation, dict notification 구조를 하나의 template로 이전한다.
11. [x] direct/bound-method × exact/general Python CALL 4종을 공통 frame-entry
   template로 이전한다.
12. [x] §8.1의 first-class failure-region pipeline을 구현하고
    `CALL_KW_PY`(positive), `CALL_EX_PY`/`CALL_KW_BOUND_METHOD`(negative witness)를
    같은 구조군의 acceptance gate로 통과시킨다.
13. [x] fixed-purpose non-Python CALL을 calling-convention 구조군으로 이전한다.
    method-descriptor 4종, positional general-vectorcall, exact `PyCFunction`
    FASTCALL 2종과 non-Python CALL_EX/CALL_KW gate는 통과했다.
14. [x] JUMP/RESUME/SEND를 typed control-transfer/effect template로 이전한다.
15. [x] GET_ITER/FOR_ITER를 installer order와 tagged-marker 구조 template로 이전한다.
16. [x] STORE_SUBSCR의 exact-container guard, mutation effect, generic
    `PyObject_SetItem` observation을 구조 template로 이전한다.
17. [x] `CONTAINS_OP_{DICT,SET}`의 exact-container guard, generic membership
    dispatch, error/boolean observation을 구조 template로 이전한다.
18. [x] `BINARY_OP_{ADD,INPLACE_ADD}_UNICODE`의 exact-string guard,
    generic numeric dispatch, mutation/alias observation을 구조 template로 이전한다.
19. [x] `BINARY_OP_EXTEND`의 descriptor table, oparg/guard-or-type selector,
    external-cache producer/consumer, indirect action/error/cleanup을 구조 template로
    이전한다. 승인된 40행 의미 digest가 달라지면 fail-closed한다.
20. [x] `TO_BOOL_ALWAYS_TRUE`의 truth-slot validation, type-version cache와
    invalidation 경로를 구조 template로 이전한다. validator의 세 slot exclusion,
    `_PyType_Validate`의 nonzero version assignment, cache writer/reader, runtime
    guard와 recursive invalidation을 결합하고 residual stability premise를 별도
    hybrid contract로 유지한다.
21. [x] `LOAD_SUPER_ATTR_{ATTR,METHOD}`의 compiler/runtime 경계와 METHOD의
    following-call observation을 구조 template로 이전했다. compiler의 global
    `super`/arity/`__class__` exclusion과 low-bit lowering, installer selector,
    runtime guard/action/descriptor protocol을 하나의 evidence bundle로 묶는다.
    ATTR은 opcode 직후, METHOD는 compiler-certified following `CALL/CALL_KW`
    뒤에서 관찰하며 해당 경계나 source protocol이 변하면 fail-closed한다.
22. [x] 남은 fixed-purpose/alloc-init CALL 4종을 구조 template로 이전했다.
    builtin-class/isinstance/list-append는 result·exception·heap·periodic effect를
    관찰하는 completion template로 분류하고, alloc/init은 type-version cache
    writer/reader, GenericAlloc, Python `__init__` frame, EXIT_INIT_CHECK cleanup을
    결합한 별도 frame-entry template로 분류한다. opcode/uop alpha-renaming은 같은
    route를 유지하고 installer/cache/frame/effect mutation은 fail-closed한다.
23. [x] 91개 parity 뒤 name-based backend를 production core에서 제거했다.
    opcode-name registry/generator는 `legacy_rocq_codegen.py`의 명시적 테스트·개발
    oracle로만 격리했고 standalone CLI와 과거 report도 legacy API를 사용한다.
    production template package 전체의 AST import 검사와 기존 CLI 검사가 이름 기반
    fallback의 재도입을 금지한다.
24. [x] registry를 freeze하고 held-out CPython 3.14.6 최초 실행 실패와 두 단계
    assisted evaluation을 immutable artifact로 보존했다. 최초 run은 report 생성 전
    중단되어 zero-touch rate가 미정의이고, triage accuracy는 수동 audit 전까지
    `unreviewed`다.
25. [x] provider 실패를 consumer family에만 전파하고 provider 상태를 schema v5
    typed ledger로 기록한다.
26. [x] `LOAD_ATTR`/`CALL` provider를 family보다 작은 evidence capability 단위로
    분해했다. CALL core/purpose/alloc-init/CALL_KW와 `LOAD_ATTR`
    direct/callable/method/class의 sibling drift가 서로의 extraction/proof를 가리지
    않는 회귀를 갖는다.
26a. [x] 공통 필수 provider 및 source/kernel/validation 단계의 pre-report 실패를
    run-level artifact로 승격하고, immutable check에서 성공/실패 artifact set
    drift를 거부한다.
27. [x] 3.14 `_PyLong_*` local-result helper와 float consume-input helper를 이름 기반
    opcode dispatch 없이 추출한다.
28. [x] 3.14 exact-int/float consuming action protocol을 선언적 template와 별도 trusted
    contract/Rocq lemma로 구현한다.
29. [x] 새 template-assisted freeze와 held-out kernel evaluation을 만들고 기존
    provider-isolation evaluation을 parent로 연결한다.
30. [x] `LOAD_CONST_{IMMORTAL,MORTAL}`을 producer-side installation guard 구조로
    triage한다.
30a. [x] `LOAD_CONST` parameterized proof template와 contract/backend를 구현한다.
30b. [x] 나머지 unsupported NSIR drift를 unicode-add 2, descriptor-binary 1,
    subscript 6, comparison 3, truthiness 4, unpack 2의 구조군으로 triage한다.
30c. [x] consuming `COMPARE_OP_{INT,FLOAT,STR}` 3개를 guard-placement/stack
    protocol variant로 구현하고 held-out kernel proof와 immutable lineage를 만든다.
30d. [x] generated module과 CRIS proof target의 dependency binding을 schema v6
    first-class evidence로 추가하고 잘못된 `String` canonical slot 두 곳을 고친다.
30e. [x] 3.14 `UNPACK_SEQUENCE_{TUPLE,TWO_TUPLE}`의 action-internal `DEOPT_IF`
    arity protocol을 별도 exact-sequence template로 구현하고 held-out kernel proof,
    mutation fail-closed test, immutable lineage를 만든다.
30f. [x] 3.14 `TO_BOOL_{INT,LIST,STR}`의 consuming exact-value protocol과
    `TO_BOOL_ALWAYS_TRUE`의 compact-consuming type-version construction protocol을
    별도 typed variant로 구현하고 held-out kernel proof, alpha/mutation test,
    immutable lineage를 만든다.
30g. [x] 3.14 `BINARY_OP_SUBSCR_{DICT,LIST_INT,LIST_SLICE,STR_INT,TUPLE_INT}`의
    action-consuming stack protocol, action 내부 compact/bounds deopt와 `ERROR_IF`
    exception edge를 typed direct-subscript variant로 구현했다. opcode/uop alpha-renaming,
    guard/action/effect/evidence mutation false acceptance 0, 3.15 direct-subscript 6종
    회귀, held-out generated `.vo`→`SubscriptCRISProof.vo` kernel binding과 immutable
    lineage를 검증했다. freeze id는 `152a0fb6…`, evaluation id는 `7bbc9bc5…`,
    replay id는 `c74a0dd2…`다.
30h. [x] 3.14 `BINARY_OP_SUBSCR_GETITEM`의 설치 조건을
    `direct-eval-frame-null`, 실행 구조를
    `python-frame-entry-two-positional-all-deopt`라는 typed protocol로 추가했다.
    3.15의 `specialization-enabled-api`/retained-exit variant와 동일 template 안에서
    source-derived evidence로 구별하며, guard/exit/action-arity/frame-push/evidence/cache
    producer mutation을 fail-closed로 거부했다. 양 버전의 explicit kernel check와 3.15
    91-rule 회귀를 통과했고, immutable lineage의 freeze id는 `8d98ae97…`, evaluation
    id는 `d62747f7…`, replay id는 `88c36bc4…`다. held-out 결과는 26/84 proved,
    assisted 23/81이며 남은 structural unsupported는 unicode-add2 두 규칙과
    `BINARY_OP_EXTEND` 한 규칙이다.
30i. [x] 남은 3.14 structural unsupported 세 규칙을 typed variant로 구현했다.
    unicode add 두 규칙은 retained-input cleanup과 consuming cleanup, `ERROR_NO_POP`과
    `ERROR_IF`, inplace `EXIT_IF`와 `DEOPT_IF`, action output arity를 각각 구분한다.
    `BINARY_OP_EXTEND`는 3.15의 40행·7필드 guard-or-type table digest와 3.14의
    14행·3필드 guard-only table digest `0367b1d6…`를 별도 승인하며, selection/guard/
    exception/cleanup/result-claim protocol을 source-derived evidence로 묶는다. 두 새
    mutation suite와 양 버전 kernel check를 통과했고, held-out의 extraction-ok 29개는
    전부 unique/kernel-proved가 됐다. immutable lineage의 freeze id는 `3eea6ccf…`,
    evaluation id는 `49845dda…`, replay id는 `95256931…`이며 assisted 결과는
    26/81이다. 이는 **3.14 전체 84개를 증명했다는 뜻이 아니라**, 현재 provider가
    구조 추출에 성공한 29개 안의 structural unsupported가 0이라는 뜻이다. 나머지
    55개는 capability-scoped extraction failure로 계속 fail-closed한다.
30j. [x] `LOAD_ATTR` evidence provider를 invalidation/direct/callable/method/class
    capability로 분리했다. provider status schema v2는 capability consumer 집합을
    기록하며, direct provider 실패를 주입해도 method rule이 unique match/proof로
    진행하는 격리 테스트를 통과한다. 3.14의 Tier-1 no-record/secondary-`DEOPT_IF`
    method protocol을 source-derived variant로 추가해 method/nondescriptor 5개를
    새로 kernel-proved했고, 전체 결과는 34/84 proved, assisted 31/81, 남은
    extraction failure 50개다. per-rule artifact namespace, complete-run file lock,
    parameterized refutation witness의 artifact-identity 결합도 함께 검증했다.
    immutable freeze id는 `a7ef824e…`, evaluation id는 `85b64eed…`, replay id는
    `524e5e43…`이다. 이 항목은 남은 direct/callable/class `LOAD_ATTR`와 `CALL`
    capability가 완료됐다는 뜻이 아니다.
31. [x] rule별 parameterized artifact identity로 동일 family variant 동시 존재 시의
    canonical artifact slot 충돌을 제거했다. opcode/uop alpha-renaming에는 안정적이고
    source coordinate·NSIR·template binding 변화에는 민감한 `artifact-v1-*` identity를
    schema v7 ProofPlan에 기록한다. canonical slot이 이미 점유됐으면 generated theorem,
    이를 소비하는 specialized module, family CRIS proof의 dependency slice를 모두
    `__artifact_<id>` namespace로 복제한다. synthetic 3단계 dependency와 실제
    `BINARY_OP_ADD_FLOAT` family 복제본이 Rocq kernel compile을 통과하며, missing path,
    stale identity, duplicate generated slot은 validator가 fail-closed한다. 3.15 전체
    inventory도 91개의 서로 다른 identity/slot, 89 proved와 2 kernel-checked
    verification-failure-region을 유지한다.
32. [x] 수동 source/NSIR audit와 adversarial mutation 결과를 포함한 held-out
    taxonomy, adaptation effort 및 ablation 표를 생성했다. schema v2 study report는
    3.14.6 held-out report/evaluation, source-span audit, 3.15 mutation artifact를 각각
    content hash로 결합한다. `make check-cpython-study
    HELDOUT_CPYTHON_ROOT=/path/to/cpython-3.14.6`가 이를 byte-for-byte 재검사한다.
    mutation은 pre-kernel admission 평가이며 Rocq kernel soundness 평가로 과장하지
    않고, corpus도 대표 표본이지 exhaustive하다고 주장하지 않는다.
33. [x] registry를 다시 동결한 **뒤** 공식 CPython 3.14 branch의 미사용 commit
    `8ece4da730f21e7fb1bf1f14fb0c66ba7f7cec9d`를 선택해 최초 zero-touch 실행을
    보존했다. discovery/report는 84/84로 완전하고 automatic triage는 84/84다.
    changed/new 81개 중 24개가 기존 template로 kernel-proved되어 zero-touch proof
    rate는 29.63%다. 전체 report는 27 proved, 55 capability-scoped extraction failure,
    2 unsupported-pattern이며, 후자의 `BINARY_OP_SUBSCR_GETITEM`과
    `TO_BOOL_ALWAYS_TRUE`도 조용히 증명하지 않고 fail-closed했다. unmutated held-out
    source에는 false-acceptance oracle를 적용하지 않아 count를 0으로 꾸미지 않고
    `not-applicable-to-unmutated-source`로 기록했다. freeze id는 `060c1532…`,
    evaluation id는 `731bbbfa…`이고 실행 전후 registry drift는 없다.
34. [x] fresh 3.14 결과의 55 extraction failure를 provider capability별로 묶고,
    두 unsupported NSIR drift를 별도 분석했다. 최초 zero-touch artifact는 덮어쓰지
    않고 새 extractor-assisted lineage를 만들었다. 원인은 타입 version만 소비하는
    rule도 `_PyFunction_ClearVersion` wrapper 증거까지 요구하던 provider 결합과,
    3.14의 `func_clear_version(interp, func)` 직접 호출 protocol을 인식하지 못한
    것이었다. type-only report와 type+function report를 분리하고 `LOAD_ATTR` 실패를
    direct/callable/method/class capability에 한정했으며, wrapper-delegation과
    direct-interpreter-clear를 서로 다른 source-derived protocol로 검증한다.
    registry/template 변경 없이 기존 `subscript.python-getitem-frame.v1`과
    `truthiness.type-version-always-true.v1`이 각각
    `BINARY_OP_SUBSCR_GETITEM`, `TO_BOOL_ALWAYS_TRUE`에 unique match되어 kernel-proved
    되었고, method/nondescriptor `LOAD_ATTR` 5개도 type-only 증거로 kernel-proved
    되었다. 결과는 84/84 triage, extraction-ok/unique/proved 34개,
    capability-scoped extraction failure 50개, unsupported 0개이며 changed/new proof는
    24/81에서 31/81로 늘었다. 남은 50개는 call 20, for-iter 4,
    load-attr-direct 4, call-kw/control-flow/store-attr 각 3,
    contains/load-attr-class/load-attr-callable/load-global/load-super/store-subscr 각 2,
    send 1로 정확히 격리된다. 의미 변경만 기록한 freeze id는 `0d515d6d…`,
    evaluation id는 `5556cda9…`이다. closure 재현 Make 진입점까지 변경 합집합으로
    묶은 consolidated freeze id는 `ae0e8c46…`, evaluation id는 `8a559190…`이고
    strict replay id는 `0175d325…`이다. 함수 invalidation 실패 주입 시 callable `LOAD_ATTR`만
    fail-closed하고 method rule은 계속 증명되는 회귀와, fresh 3.14 direct-clear
    protocol subprocess 회귀를 추가했다. 전체 `tools/cpython_specialize/tests`도
    331/331 통과했다.
35. [x] parameterized **generated theorem**뿐 아니라 최종 rule-specific CRIS kernel
    certificate의 side-dependency closure도 revision별로 격리한다. fresh report를
    저장한 뒤 다른 3.14 build가 canonical family sibling들을 재컴파일하면
    `BINARY_OP_SUBSCR_*` 5개와 `TO_BOOL_*` 5개의 최종 `.vo` digest만 바뀌어 strict
    byte replay가 실패했다. generated theorem digest, ProofPlan, theorem identity와
    kernel acceptance는 동일했으므로 CPython refinement 실패가 아니라 certificate
    reproducibility failure다. family-wide `Specialized/CRISProof`가 모든 sibling
    generated module을 import하는 구조를 rule-specific proof target 또는 immutable
    dependency snapshot으로 바꾸고, 교차 revision build 뒤에도 저장 report가
    byte-for-byte replay되는 회귀를 추가한다. direct-subscript, exact-truthiness,
    exact-sequence는 template binding으로 rule-local `SMod`/`ctx_refines` certificate를
    생성하며 opcode-name dispatch를 사용하지 않는다. main generated theorem이 필요로
    하는 `UnpackInstallationExtracted` 같은 generated auxiliary도 같은
    `artifact-v1-*` identity로 재작성·복제한다. kernel validator는 transitive closure의
    generated dependency가 current theorem 또는 동일 identity auxiliary가 아니면
    fail-closed한다. 최초 수정 뒤 교차 revision replay에서 남은
    `UNPACK_SEQUENCE_LIST` drift를 찾아 이 auxiliary closure까지 포함시켰으며, 이는
    CPython 의미 버그가 아니라 certificate reproducibility gap이었다. 최종 dev
    inventory는 다시 91/91, 89 proved, 2 kernel-checked verification-failure-region을
    유지한다. temp output-root의 최초 canonical slot allocation도 별도 prior revision이
    없을 때만 허용해 non-kernel classification 경로를 보존했다. 최종
    closure-only infrastructure-assisted freeze id는 `c0f5db48…`, fresh 3.14 commit
    `8ece4da…` 중간 평가 id는 `98ff0de9…`이고 당시 24/81 changed/new proved를
    유지했다. 이후 TODO 34의 source-derived invalidation protocol 보완을 적용한
    consolidated lineage에서는 31/81로 증가하며, closure 자체의 dev 89+2 판정은
    바뀌지 않는다. freeze/check, held-out evaluate/check, strict replay Make 타깃은
    모두 `.PHONY`로 등록했다.
    저장 뒤 다른 3.14 commit `c63aec…`을 빌드해 subscript construction
    `43a81e… -> 8065e2…`, truthiness construction `d681d1… -> e43b91…`, unpack
    installation `e44f60… -> 3ba254…`으로 canonical `.vo`를 바꾼 상태에서도 strict
    byte replay가 통과했으며 closure 교차-revision replay id는 `9cf85eea…`다.
    consolidated final replay id는 `0175d325…`다.
36. [x] fact-provenance 및 CALL capability split을 새 immutable lineage로 확정한다.
    구현 자체는 ProofPlan/report schema v8, fact ledger, CALL purpose/alloc-init
    provider와 3.14 consuming protocol까지 완료했다. 다음 네 gate를 모두 통과해야
    이 항목을 완료로 바꾼다.
    - [x] CPython 3.15.0b4 전체 91-rule sequential kernel run에서 기존
      `89 proved + 2 verification-failure-region`을 유지했고, 91개 모두 non-empty,
      source-validated fact ledger를 갖는다. CALL purpose/alloc-init rule의 ledger도
      각각 14/15/16/14개 source fact를 최종 ProofPlan과 결합한다.
    - [x] 전체 Python regression suite 342/342를 통과했고 provenance 누락,
      source hash 변경, origin 변조, provider failure injection이 모두 `proved` 전에
      fail-closed한다. 기존 3.14 held-out direct tests도 production과 동일하게
      `source span -> fact ledger hash -> generated Rocq -> binding validation` 순서를
      사용하므로 provenance 검사를 우회하지 않는다.
    - [x] consolidated parent에서 새 `template-assisted` freeze를 만들고, 수정하지 않은
      3.14 branch commit을 fresh 실행하여 report/evaluation/replay를 immutable하게
      보존한다. purpose 3개와 alloc/init 1개의 증가는 zero-touch가 아니라 assisted
      adaptation으로만 센다. 새 freeze id는 `a681fdfb…`, evaluation id는
      `29dd595c…`, strict replay id는 `473d643c…`이다. held-out 결과는 84개 중
      extraction-ok/unique/kernel-proved 38개이며 changed/new cohort는 35/81
      (43.21%)다. 이전 assisted 결과의 34개보다 늘어난 정확히 네 rule은
      `CALL_BUILTIN_CLASS`, `CALL_ISINSTANCE`, `CALL_LIST_APPEND`,
      `CALL_ALLOC_AND_ENTER_INIT`이다.
    - [x] CALL core 16개를 Python-frame, non-Python-general, builtin-fast,
      method-descriptor, one-arg-builtin-class, fixed-purpose-one-arg capability로 나누고,
      각 capability drift가 다른 CALL rule을 가리지 않는 회귀를 추가한다.
      `CALL_KW` 3개는 별도 provider/capability로 유지해 core split과 독립적으로
      확장한다. 현재 구현 및 acceptance 상태는 다음과 같다.
      - [x] 기존 monolithic construction extractor를 여섯 typed capability provider로
        분리하고 structural feature로 provider를 선택한다. opcode-name routing은
        사용하지 않는다.
      - [x] capability별 source report와 Rocq construction certificate를 독립 생성한다.
        여섯 provider가 모두 성공할 때만 기존 combined module을 compatibility facade로
        만들며, 새 rule-local proof의 필수 dependency로 사용하지 않는다.
      - [x] 여섯 CALL 구조군의 generated logical proof가 각자 자신의 construction
        module과 CRIS `ctx_refines` bridge를 사용하도록 routing했다.
      - [x] core 16개 모두의 rule-local construction auxiliary, generated semantics,
        CRIS `ctx_refines` certificate를 같은 artifact identity로 묶어 fresh kernel
        run으로 검사했다. 최종 3.15 run id는 `36828bb4…`, report digest는
        `5d50b876…`이다.
      - [x] 여섯 provider를 각각 실패시키는 전수 failure-injection 회귀를 추가했다.
        실패한 capability의 대표 rule은 `extraction-failure/not-run`이 되고, 다른
        capability의 대표 rule은 `ok/unique`와 generated theorem을 유지한다. 별도
        purpose/alloc-init 상호 격리 회귀도 유지한다. 이 검사는 1 test/6 subcases,
        84.310초로 통과했다.
      - [x] CPython 3.15 전체 91-rule 결과가 다시 `91 extraction-ok + 91 unique +
        89 proved + 2 verification-failure-region`이고, 91개 fact provenance가 모두
        `passed`인지 확인했다. legacy `call-core-construction`은 report에서 사라지고
        여섯 capability provider가 각각 `passed`로 기록된다.
      - [x] split 뒤 추가된 rule-local closure와 여섯 capability 전수
        failure-isolation 회귀를 포함한 전체 Python regression 346/346이
        통과했다. 과도하게 넓은 feature predicate가 `CALL_BUILTIN_O`를
        method-descriptor로 오분류하던 verifier routing 결함을 발견해
        descriptor-specific helper feature 집합으로 축소한 뒤 재검증했다.
      - [x] 새 extractor-assisted freeze에서 수정하지 않은 fresh 3.14
        commit `8ece4da…`를 재평가하고 check/strict replay를 통과했다.
        freeze/evaluation/replay id는 `b58e194f…`, `610c3053…`, `dbf0ea9c…`다.
        84개 중 44 extraction-ok, 40 capability-scoped extraction-failure, 38 proved,
        6 unsupported였다. 새로 노출된 여섯 core CALL은 증명 증가가 아니라
        3.14 semantic shape drift를 정확한 template 확장 지점에서 fail-closed한
        isolation/triage 개선으로 해석한다. changed/new proof는 기존과 같은
        35/81 (43.21%)이다.
37. [x] `CALL_KW` 세 구조의 capability isolation과 rule-local proof closure를
    별도 template-assisted lineage로 확정한다. source provider 분리뿐 아니라 양의
    rule-local CRIS certificate template도 추가되므로 extractor-assisted로
    축소 표기하지 않는다.
    - [x] monolithic `call-kw-construction`을 production rule의 필수 dependency에서
      제거하고 direct-Python, bound-method, non-Python 세 source report와 Rocq
      construction module을 독립 생성한다. 세 report가 모두 있을 때만 standalone
      호환용 combined report/facade를 만들며 새 rule-local proof는 이를 import하지
      않는다.
    - [x] routing은 opcode 이름이 아니라 normalized semantic feature만 사용한다.
      direct Python은 keyword-count/frame-return/recursion guard, bound method는
      self+function binding과 unchecked frame push, non-Python은 raw keyword
      vectorcall 구조로 선택한다. alpha-renaming 뒤에도 같은 capability가 선택된다.
    - [x] `CALL_KW_PY`와 `CALL_KW_NON_PY`는 parameterized extracted semantics와
      stable `CallKw` semantics만 import하는 rule-local CRIS `ctx_refines`
      certificate를 생성한다. `CALL_KW_BOUND_METHOD`의 refinement-refutation adapter와
      capability construction auxiliary도 같은 artifact identity로 닫아 canonical
      auxiliary를 몰래 참조하지 못하게 했다.
    - [x] 세 provider를 하나씩 예외 처리하는 3-way 격리 회귀, independent report와
      legacy combined report의 정확한 동치, capability별 theorem ownership,
      parameterized negative closure 검사를 추가했다. 전체 Python regression은
      355/355를 통과했다.
    - [x] CPython 3.15.0b4 전체 sequential kernel run과 report check에서
      `91 extraction-ok + 91 unique + 89 proved + 2
      verification-failure-region`을 유지했다. 세 CALL_KW provider는 각각
      `passed`이며 양의 두 rule은 `CallKwRuleCRISProof__artifact_*`, bound-method는
      identity-bound failure adapter `.vo`가 kernel과 binding validator를 통과한다.
    - [x] CALL core split freeze/evaluation을 parent로 하는 별도 freeze와 수정하지
      않은 fresh CPython 3.14 commit `8ece4da…`의 held-out report/evaluation/replay를
      전용 artifact 파일에 보존한다. 이 단계의 목적은 proof 수를 억지로 늘리는 것이
      아니라 CALL_KW 한 구조의 drift가 다른 구조를 가리지 않고 정확한 capability에서
      fail-closed하는지를 측정하는 것이다. freeze/evaluation/replay의 전체 content ID는
      각 immutable JSON artifact가 authoritative하게 보존한다.
      첫 freeze 뒤 held-out kernel 38개는 통과했지만 final registry check에서
      implementation aggregate hash가 달라져 실행 전체가 fail-closed했다. 당시 freeze는
      덮어쓰지 않고, canonical proof inputs를 3.15로 다시 materialize/check한 뒤 `V2`
      artifact lineage에서 재평가했다. V2 freeze/evaluation/replay id는
      `8cd81d58…`, `7fcfb218…`, `49099c11…`이며 check와 strict replay가 통과했다.
      이 사례는 proof 성공과 evaluation immutability 성공을 별개 gate로 유지해야 하는
      이유를 보여준다. aggregate mismatch를 다음부터 파일 단위로 즉시 설명할 수 있도록
      freeze에 implementation path/hash ledger를 넣는 일은 후속 인프라 과제로 남긴다.
    - [x] fresh 3.14의 최종 분포는 `45 extraction-ok + 39 extraction-failure +
      38 proved + 7 unsupported`다. parent보다 non-Python CALL_KW 한 rule이
      extraction-ok/unsupported로 이동했고 proof 수와 changed/new 35/81은 변하지 않았다.
      `CALL_KW_PY`와 `CALL_KW_BOUND_METHOD`는 각자 capability provider에서
      `specialize_py_call_kw` installer drift를 보고하며, `CALL_KW_NON_PY`는 독립 extraction
      뒤 3.14 construction variant 부재를 정확한 template 확장 지점으로 보고한다.
38. [x] CALL_KW bound-method의 recursion guard **추가**를 source-to-kernel 양방향
    template 전이로 구현한다.
    - [x] 수정하지 않은 3.15.0b4 소스는 계속
      `keyword-bound-missing-recursion + refinement-refutation`으로 분류한다.
    - [x] 임시 `Python/bytecodes.c`의 bound-method macro에 guard 한 줄을 추가하면 실제
      cases-generator, 독립 bound-method provider, construction evidence가 이를
      `keyword-bound-python`으로 추출하고, missing-recursion template이 아니라 양의
      keyword-frame refinement template을 unique하게 선택한다.
    - [x] `CallKw.v`에 강화된 source guard의 sufficiency/refinement/deopt 정리를
      추가하고, guarded construction module과 specialized adapter, rule-local CRIS
      certificate를 한 artifact identity로 생성한다. 세 `.v`를 임시 overlay에서
      순서대로 컴파일해 최종 `ctx_refines` theorem까지 kernel-check한다.
    - [x] canonical transition artifact의 ID는 `eeeb7083…`이며 Make generate/check와
      report tamper 회귀를 제공한다. 이는 실제 CPython checkout에 동일 guard가
      추가되면 사람의 opcode 등록 없이 failure-region에서 proved로 이동할 수 있다는
      template 재사용 사례다.
    - [x] source-mutation schema v3는 동일 repair descriptor를 transition evaluator와
      공유하고 kernel companion을 명시한다. transition validator는 세 compiled source의
      정확한 artifact suffix, source SHA-256, `.v -> .vo` 대응, 최종 adapter/certificate
      binding을 독립 재계산하며 malformed path도 예외 누출 없이 fail-closed한다.
      source-mutation ID는 `38def4eb…`, transition ID는 `eeeb7083…`이다. 관련
      extractor/template/parameterized-artifact/report 회귀 307개가 통과했고, 이어서
      pinned 3.15.0b4 inventory generate/check가 run ID `d370815d…`에서
      `91 extraction-ok + 91 unique + 89 proved + 2 verification-failure-region`을
      유지했다.
39. [x] `LOAD_ATTR` direct/callable/class provider 내부의 sibling masking을 제거한다.
    현재 capability 이름은 분리되어 있지만 direct report는
    `INLINE_VALUES + OBJECT_SLOT + DUNDER_CLASS + MATERIALIZED_DICT_HINT + MODULE_DICT`,
    callable report는 `PROPERTY + GETATTRIBUTE_IS_PYTHON_FUNCTION`, class report는
    immutable/metaclass-check route를 각각 하나의 all-or-nothing construction/codegen
    단위로 묶는다. fresh 3.14에서 `OBJECT_SLOT`의 `_Py_AFTER_ITEMS` drift 하나가 다른
    direct rule까지, PROPERTY cache shape drift가 GETATTRIBUTE까지, metaclass write drift가
    두 class rule까지 가리는 것이 남은 failure coupling이다.
    - [x] execution NSIR로 direct 네 subcapability(instance-value/slot/with-hint/module),
      callable 두 subcapability(property/getattribute), class 두 route를 opcode 이름 없이
      선택한다. alpha-renaming 회귀도 동일 structural capability를 선택한다.
    - [x] construction builder와 Rocq construction module을 subcapability별로 생성하고,
      rule-local artifact가 자기 subcapability auxiliary만 import하도록 dependency slice를
      줄인다. 모든 subprovider가 성공할 때만 기존 combined report/module을 compatibility
      facade로 생성한다. direct/class는 `LoadAttrRuleCRISProof__artifact_*`, callable은
      `LoadAttrCallableRuleCRISProof__artifact_*`에서 source-bound adapter theorem을 최종
      CRIS `ctx_refines`로 닫는다.
    - [x] 각 subprovider를 하나씩 실패 주입해 sibling extraction/matching/generation/kernel
      proof가 유지되는지 검사하고, 3.15 91-rule 분포가 변하지 않음을 확인한다.
      여덟 subprovider 각각의 선택적 failure-injection과 dependency-slice 회귀를 포함한
      두 핵심 test batch 321개가 통과했다. pinned 3.15.0b4 run ID `46d038e4…`는
      `91 extraction-ok + 91 unique + 89 proved + 2 verification-failure-region`이며,
      여덟 LOAD_ATTR subprovider와 해당 rule-local kernel binding은 모두 통과한다.
    - [x] 새 freeze 뒤 fresh 3.14 최초 결과를 보존해 기존 capability-masked failure가
      독립 `extraction-ok + unsupported/proved`로 얼마나 이동하는지 보고한다. freeze ID는
      `c9f52ae6…`, evaluation ID는 `77ba7d3e…`, strict replay run ID는 `1d574262…`이다.
      직전 lineage의 전체 분포 `45 extraction-ok / 39 extraction-failure`에서
      `48 / 36`으로 이동했다. `LOAD_ATTR_INSTANCE_VALUE`, `LOAD_ATTR_WITH_HINT`,
      `LOAD_ATTR_CLASS` 세 규칙은 sibling drift에 가려진 extraction-failure에서 독립
      extraction-ok로 이동했고, 3.14 execution semantics 차이를 각각
      `LOAD_ATTR fast action semantics changed` 또는
      `class LOAD_ATTR stack/cache part protocol changed`라는 unsupported-pattern으로
      fail-closed 보고한다. 따라서 proved 수는 38로 그대로이며, 이 단계의 개선은
      미검증 규칙을 증명된 것으로 세지 않고 실패 경계를 더 정확히 국소화한 것이다.
      나머지 다섯 drift도 slot `_Py_AFTER_ITEMS`, module lazy-import check, property cache
      shape, getattribute specialization-enabled check, metaclass write라는 독립 provider
      진단으로 보존된다. evaluate `--check`, strict replay, 마지막 pinned 3.15 inventory
      generate/check가 모두 통과했다.
40. [x] fresh 3.14에서 새로 분리된 세 LOAD_ATTR execution variant를 semantic template로
    지원한다.
    - [x] `INSTANCE_VALUE`/`WITH_HINT`의 3.14 fast action과 3.15 action을 비교했다. 두
      경로는 같은 generic attribute 관찰로 refinement되지만 source-level 실행 protocol은
      같지 않다. 3.14는 tier-1 action이 owner를 닫는 `1 -> 1` stack effect와 secondary
      `DEOPT_IF`를 사용하고, 3.15는 owner를 결과로 보존하는 `1 -> 2` effect, secondary
      `EXIT_IF`, `_RECORD_TOS_TYPE`/`POP_TOP`을 사용한다. 이 차이를 지워 하나로 매칭하지
      않고 정확한 parts/action/exit evidence를 요구하는
      `load-attr.versioned-direct-cache-tier1-owner-close.v1`을 추가했다. 실제 3.14의
      `LOAD_ATTR_INSTANCE_VALUE`와 `LOAD_ATTR_WITH_HINT`는 이 template에 각각 고유
      매칭되고, alpha-renaming은 유지되는 반면 action output·parts·contract mutation은
      fail-closed한다.
    - [x] `LOAD_ATTR_CLASS`도 3.14가 3.15의 `_RECORD_TOS` part를 갖지 않는다는 점을
      source evidence에 남긴
      `load-attr.class-descriptor-cache-tier1-no-record.v1`로 분리했다. immutable-metaclass
      route만 이 template에 들어가며, metaclass-check sibling을 이름으로 흡수하지 않는다.
      세 규칙 모두 rule-local `LoadAttrRuleCRISProof__artifact_*`까지 생성되어 Rocq
      kernel, positive source binding, fact provenance, `.v -> .vo` binding 검사가
      `passed`다.
    - [x] 추가 전 최초 결과는
      `CPython314Branch8ece4daLoadAttrSiblingCapabilityIsolationTemplateAssisted.json`에
      보존했다. 새 assisted freeze ID는 `3d4120f1…`, evaluation ID는 `fc36d6fd…`,
      strict replay run ID는 `af48add4…`이다. 84개 held-out rule 중 extraction 분포는
      `48 ok / 36 failure`로 그대로이고, match/proof 분포만
      `38 unique + 10 unsupported + 38 proved`에서
      `41 unique + 7 unsupported + 41 proved`로 이동했다. 독립 비교에서 바뀐 rule은
      `LOAD_ATTR_INSTANCE_VALUE`, `LOAD_ATTR_WITH_HINT`, `LOAD_ATTR_CLASS` 정확히 세 개이며
      나머지 81개 판정은 동일하다. pinned 3.15.0b4 최종 run ID `a03ff7c7…`는
      `91 extraction-ok + 91 unique + 89 proved + 2 verification-failure-region`을
      유지했고 새 tier-1 template에 잘못 매칭된 3.15 rule은 없다. 관련 핵심 회귀
      168개와 extractor/provider/fact/kernel/held-out 회귀 154개, 합계 322개가 통과했다.
41. [x] fresh 3.14의 남은 다섯 LOAD_ATTR provider drift를 독립 source protocol로
    정규화한다.
    - [x] `LOAD_ATTR_SLOT`의 `_Py_AFTER_ITEMS` 차이는 3.14에서 fast result 의미를
      바꾸는 action이 아니라 construction/audit 표현의 차이임을 확인했다. 따라서
      3.14 provider는 audit-only source protocol을 정확히 요구한다. MODULE은 3.15의
      lazy-import rejection을 소급 가정하지 않고, 3.14 installer가 실제로 보장하는
      module `__getattr__` 부재를 별도 routing contract로 사용한다.
    - [x] PROPERTY는 cache layout 자체는 세 field이지만 3.14 installer가 물리적으로
      type/descriptor 두 binding만 쓰고 function-version 대신 live `func_code` shape를
      검사한다. GETATTRIBUTE는 별도의 monolithic Tier-1 `eval_frame == NULL` protocol과
      function-version contract를 사용한다. 두 source theorem을 하나의 허위 generic
      theorem으로 합치지 않았고 descriptor 또는 사용자 Python code가 실행되는 generic
      관찰 경계를 유지했다.
    - [x] `LOAD_ATTR_CLASS_WITH_METACLASS_CHECK`는 3.14의 class-first
      `class -> type_version`, `meta -> keys_version` cache write 순서를 별도 source
      evidence와 construction theorem으로 모델링했다.
    - [x] 최초 다섯 `extraction-failure` 결과를 이전 evaluation에 그대로 보존했다.
      assisted report에서는 정확히 다섯 rule이 `extraction-ok + unique + proved`로
      이동해 전체 분포가 `53 ok / 31 failure`, `46 unique / 7 unsupported / 31 not-run`,
      `46 proved / 38 not-run`이 되었다. rule-local artifact identity는 각각
      CLASS-META `c271616c2e26e9a9065e`, GETATTRIBUTE `503d160d855c08ddd130`,
      MODULE `d770d2835c04ae5e9bdf`, PROPERTY `6488ab17b11aa1128bd5`,
      SLOT `904b35adb04a2ecffdaf`다. guard/cache/action/contract/source mutation은 해당
      provider만 fail-closed하며 alpha-renaming은 동일 structural match를 유지한다.
    - [x] `make check-cpython-load-attr-remaining-protocol`, held-out evaluate/check/replay와
      pinned `make check-cpython-template-inventory`가 통과했다. freeze/evaluation/held-out
      run id는 `4176e919d7602ea64107d6ecf5f3649c9942e0c131be5cad492bd55e7104801c`,
      `86c5713d9dee46b156ac60cb2329996c539936ed937dfbc67a224ff6d0b9c513`,
      `e8441939b41a9901d01441f7c66a94ee12cac34ed1eb8c24317ad365a6aea638`다.
      pinned 3.15.0b4는 run id `28da4a56185d2dd6acc6d9c0d904388c261871c4688280bc7b4a44fb8aaecdd4`와
      `91 extraction-ok + 91 unique + 89 proved + 2 verification-failure-region`을
      유지했고 3.14 전용 Tier-1 template에 잘못 매칭된 rule은 없다.
42. [x] fresh 3.14의 consuming exact-`PyCFunction` FASTCALL 두 protocol을 자동
    증명한다.
    - [x] `CALL_BUILTIN_FAST`와 `CALL_BUILTIN_FAST_WITH_KEYWORDS`가 3.14에서는
      guard를 action 내부 `DEOPT_IF`로 실행하고 `(callable,self,args) -> res`로 입력을
      소비한다는 구조를 추출했다. stackref-to-`PyObject` 변환, 임시 배열 cleanup,
      `DECREF_INPUTS`, conversion/call/periodic exception 세 effect를 3.15의
      retained-stackref helper protocol과 구분한 construction contract로 만든다.
    - [x] opcode 이름이 아니라 exact-C-function guard와 direct-cast/action feature의
      결합으로 builtin capability를 선택한다. method-descriptor 내부의 같은 C cast를
      builtin으로 오분류하지 않으며, 두 source protocol은 서로 다른 variant id와 parts,
      guard offset, ownership/effect 조건을 요구하되 같은 `CallBuiltinFast.v` logical
      refinement theorem을 사용한다.
    - [x] 두 held-out rule의 unique match, alpha-renaming, guard/action/effect/output 및
      construction-evidence mutation fail-closed, missing trusted contract open-obligation을
      전용 테스트로 고정했다. pinned 3.15.0b4 전체 inventory는 run id
      `035bb07dcc2c50d43752b385f691a620d8b30da4daf7404ffc0a5028742c89bd`에서
      `91 extraction-ok + 91 unique + 89 proved + 2 verification-failure-region`과
      kernel check를 유지한다.
    - [x] 새 immutable freeze 뒤 수정하지 않은 fresh 3.14 전체 84-rule evaluation에서
      `53 extraction-ok / 31 failure`, `48 unique/kernel-proved / 5 unsupported`를
      얻었다. parent와의 plan-level 비교에서 두 builtin rule만
      `unsupported-pattern + not-run -> unique + proved`로 이동했고 나머지 82개는
      동일하다. artifact identity는 FAST `520c1bed9fc805d3b39b`, KEYWORDS
      `50bdd4678028fb132ca5`이며 둘 다 rule-local generated proof와 CRIS kernel binding이
      `passed`다. freeze/evaluation/held-out run/triage result id는 각각
      `bd76a85abf705a0a073d6d791e92b17cd7494d9e21174ef5a098980d8646d373`,
      `35de4b7d11a341b159e43964b046a0ab73630ad61bd6dcc26b5d78b80d246f06`,
      `b147809106203b933b2e875845586c391d836ff5a755afb8a0a36570b25537ff`,
      `7ef8477a3bf1a8b085ed6f51d4438065e00515d5cf168a26da6ac0b1dccc0b68`다.
43. [x] fresh 3.14의 consuming exact-method-descriptor 네 calling convention을
    자동 증명한다.
    - [x] `CALL_METHOD_DESCRIPTOR_{FAST,FAST_WITH_KEYWORDS,NOARGS,O}`가 모두
      `unused/1 + unused/2 + action + _CHECK_PERIODIC`의 3-input/1-output consuming
      protocol임을 source에서 추출했다. 3.14의 exact descriptor, flags, total arity,
      receiver type, 선택적 recursion guard는 별도 guard uop이 아니라 action 내부
      `EXIT_IF`이고, 각 guard가 물리 offset `(oparg + 1, oparg, 0)` 전체에 결합된다.
      이를 3.15의 split-guard/retained-stackref 네 variant와 섞지 않는다.
    - [x] FAST 두 variant의 `STACKREFS_TO_PYOBJECTS` 변환·cleanup·`DECREF_INPUTS`와
      conversion/call/periodic exception 세 effect, NOARGS의 stackref close/dead cleanup,
      METH_O의 borrowed-stackref trampoline·`DECREF_INPUTS`와 call/periodic 두 effect를
      각각 정확한 action feature와 trusted consuming contract로 고정했다. 네 variant는
      서로 다른 guard 순서와 helper를 요구하지만 같은 `CallMethodDescriptor.v`의
      conditional contextual refinement 정리를 사용한다.
    - [x] capability 선택은 opcode 이름이 아니라 exact-method-descriptor guard와
      helper/direct-cast/trampoline feature로 수행한다. exact `PyCFunction` keyword cast와
      descriptor keyword cast를 구분하며, construction report가 네 sibling을 모두
      검증하되 한 rule의 결과를 다른 rule에 바인딩하지 않는다. 이 확장으로 이전에
      provider failure에 가려졌던 `CALL_METHOD_DESCRIPTOR_NOARGS`도 독립 추출된다.
    - [x] 전용 회귀에서 네 unique match, action-uop/opcode alpha-renaming, guard/helper/
      effect/output/part/construction-evidence mutation의 fail-closed, trusted contract 제거의
      open obligation을 확인했다. pinned 3.15.0b4 전체 inventory는 run id
      `9bad6cbdca948078096531972107d3c9bfd988810b8788d67a230269d4963dd9`에서
      `91 extraction-ok + 91 unique + 89 proved + 2 verification-failure-region`과
      kernel check를 유지한다.
    - [x] 새 immutable freeze 뒤 fresh 3.14 전체 84-rule evaluation은
      `54 extraction-ok / 30 failure`, `52 unique/kernel-proved / 2 unsupported`를
      기록했다. parent와 비교해 FAST, FAST_WITH_KEYWORDS, O는
      `ok + unsupported + not-run -> ok + unique + proved`, NOARGS는
      `extraction-failure + not-run + not-run -> ok + unique + proved`로 이동했으며
      나머지 80개 판정은 동일하다. 남은 structural unsupported는
      `CALL_KW_NON_PY`, `CALL_NON_PY_GENERAL` 두 개다.
    - [x] rule-local artifact identity는 FAST `65a86d1a78ed85dd6b02`, KEYWORDS
      `da0270ec5b44cdcbbb83`, NOARGS `5040655e58cce4047514`, O
      `63de5440f4d251fd8782`이며 네 generated proof와 CRIS kernel binding이 모두
      `passed`다. freeze/evaluation/held-out run/triage result id는 각각
      `d01d49c1da1a866ac5385997b3c702e9f4c096a48a212551a3cb2c201a58c5bf`,
      `7c515ae6b646c6f3d06393393a817ab762fd9f74661046e7f92722a881ed0ec8`,
      `d0ad1c8d83b11e2d0568fa579dca270d37816a560592f9dbcff1403c16d64b1b`,
      `68c86e6f42402f010f497adde4ed1124340b996ef47c6944fc1b7eff05edcf4b`다.
44. [x] fresh 3.14의 positional/keyword consuming non-Python vectorcall 두
    protocol을 자동 증명한다.
    - [x] `CALL_NON_PY_GENERAL`과 `CALL_KW_NON_PY`에서 Python function 및 exact
      bound-method exclusion guard는 3.15와 동일하지만, action이
      `_Py_VectorCall_StackRefSteal` 대신 `STACKREFS_TO_PYOBJECTS ->
      PyObject_Vectorcall -> STACKREFS_TO_PYOBJECTS_CLEANUP -> DECREF_INPUTS`를
      수행함을 별도 `*-consuming` variant로 추출했다. keyword variant는 exact
      tuple `kwnames` 크기로 positional count를 계산하고 `kwnames`를 닫는 protocol도
      요구한다.
    - [x] conversion failure의 `ERROR_IF(true)`, call failure의
      `ERROR_IF(res_o == NULL)`, consuming `_CHECK_PERIODIC` failure를 서로 다른 세
      Python-exception effect로 고정했다. guard predicate/semantic kind뿐 아니라 두
      source condition 문자열도 template schema에 결합하여 조건 drift가 같은 의미
      분류로 오인되어 수락되지 않게 했다.
    - [x] capability routing은 opcode 이름이 아니라 non-Python exclusion guards,
      stackref conversion/cleanup, `PyObject_Vectorcall`, input decref feature의 결합으로
      선택한다. positional/keyword construction provider와 trusted consuming contract는
      분리하지만 기존 `CallNonPyGeneral.v` 및 `CallKw.v`의 conditional contextual
      refinement 정리를 재사용한다.
    - [x] 전용 held-out 회귀에서 두 unique match, opcode/action-uop alpha-renaming,
      guard/action/effect/output/construction-evidence mutation의 fail-closed, trusted
      contract 제거의 open obligation을 확인했다. 이 과정에서 guard condition을 직접
      비교하지 않던 verifier 과소검사를 찾아 schema side condition으로 보완했다.
    - [x] 최종 pinned 3.15.0b4 전체 inventory는
      `91 extraction-ok + 91 unique + 89 proved + 2 verification-failure-region`을
      유지하고 두 retained non-Python CALL의 kernel check가 모두 `passed`다.
    - [x] fresh 3.14 전체 84-rule immutable evaluation의 완료 조건은 기존 두
      `unsupported-pattern`만 `unique + proved`로 이동해 `54 extraction-ok / 30
      capability-scoped extraction-failure`, `54 unique/kernel-proved / 0 structural
      unsupported`, changed/new 51/81을 기록하고 나머지 82개 판정이 동일한 것이다.
      실제 V1 evaluation에서 이 조건과 나머지 82개 판정 동일성을 확인했다. 두
      content-addressed NSIR/rule artifact와 freeze/evaluation/held-out run/triage ID는
      immutable V1 evaluation 산출물에 보존되어 있고 두 generated proof 모두
      kernel `passed`다. V2/V3의 source-drift 거부는 성공 평가로 세지 않는다.
45. [x] fresh 3.14의 implicit-stack Python function/bound-method frame CALL 네
    protocol을 자동 증명한다.
    - [x] 3.14 installer의 직접 `_PyInterpreterState_GET()->eval_frame` PEP 523
      gate와 3.15의 `_PyInterpreterState_IsSpecializationEnabled` gate를 같은 성공
      전제의 서로 다른 exact source protocol로 식별한다. 나머지 default vectorcall,
      optimized-code, function-version failure와 cache write/selector ordering은 기존과
      동일하게 fail-closed 검증한다.
    - [x] 3.14의 `CALL_{PY,BOUND_METHOD}_{EXACT_ARGS,GENERAL}`에는 3.15의
      `_RECORD_CALLABLE/_RECORD_BOUND_METHOD`가 없어 합성 macro 입력이 암묵적으로
      표시되고 exact initializer가 `replicate(5)`임을 별도 `*-implicit-stack`
      variant로 정규화했다. guard condition, physical offsets, frame action/effect,
      cache read와 implicit action arity를 모두 template side condition으로 결합한다.
    - [x] logical exact/general 및 bound/unbound refinement는 기존
      `CallPyExactArgs.v` CRIS backend를 공유한다. trusted fast-frame contract에는
      implicit composite stack boundary가 같은 callable/self/argument 상태를 뜻한다는
      전제를 명시하고, source-derived protocol과 logical theorem을 혼동하지 않는다.
    - [x] 전용 held-out 회귀에서 네 unique match, opcode alpha-renaming, guard/action/
      input/exit/construction-evidence mutation의 fail-closed와 PEP 523 installer source
      mutation 거부를 확인했다. 격리된 Rocq 빌드에서도 네 rule의 generated proof와
      rule-local CRIS contextual refinement가 모두 kernel `passed`다.
    - [x] pinned 3.15 전체 inventory 회귀를 재생성하고 새 immutable freeze를 만든 뒤,
      fresh 3.14 전체 evaluation에서 이 네 rule만
      `extraction-failure -> unique + proved`로 이동하는지 확인한다. 기대 집계는
      `58 extraction-ok / 26 capability-scoped extraction-failure`,
      `58 unique/kernel-proved / 0 structural unsupported`, changed/new 55/81이며
      나머지 80개 판정은 parent와 동일해야 한다. freeze/evaluation/replay/triage
      ID는 `44eaac3c557511d482d70b848674ebc2d7d4298e0b11300c2a8b007f8c0d7a58`,
      `76d3474128919c00dbddb504479bc9da38d9ab224ae45417663f18fd6df05b4e`,
      `bbc5a017be9aac3f8ea55726056e62e143adcc53fe09a01b0b569b5a6285e447`,
      `21b7763536a8f23320b0ecb9662d45eef98d8aadd4749f38145ada2372810fb9`다.
      rule-local NSIR/artifact는 exact PY `5c34b15a…`/`8e729fcd…`, general PY
      `9e764b67…`/`4841465a…`, exact bound `89b71455…`/`0b10d2cf…`, general
      bound `8738193a…`/`3e873d3a…`이며 모두 kernel/binding `passed`다.
46. [x] 두 번째 미사용 revision CPython `3.15.0rc1+dev`
    (`f20b504b17d1b35a1404b80ff3578dc9e4762660`)을 registry freeze 뒤
    zero-touch로 실행하고 최초 artifact를 보존했다. development/held-out
    run은 91개를 모두 discovery/report했고, unchanged 86개는 proved,
    changed 5개는 `0 proved / 2 verification-failure-region / 3 extraction-failure`다.
    세 extraction failure는 generic `CALL`의 `check_periodics(tstate)` source drift,
    두 failure region은 recursion guard가 없는 Python frame-entry 구조에 대한
    kernel-checked refutation으로 분류됐다. freeze/evaluation/held-out run/triage
    result ID는 각각
    `be62f148ac7449fb57ef72941f38a91347189716933de2270662ec4e62896a69`,
    `dd08dcc4833ba1564b39927b3cf78a38562df4ab214d8864efdfbe092833865f`,
    `78809280fc0e38d95315fde3c27307927cf76e01ec09c301f2c6a6d3156e8dca`,
    `ef7f47e8c6c31f278c351fb256ab5186da5e1f32118fbd19ae9a504fa9678a97`
    이며 registry drift는 없고 evaluation check·strict replay·triage-complete policy가
    모두 통과했다. 이 결과는 시스템의 fail-closed 안전성은 보여주지만,
    새 changed rule에 대한 zero-touch 자동 증명 일반화는 아직 개발 대상임을
    명시한다.
47. [x] 두 번째 held-out의 generic `CALL` drift를 typed protocol로 확장했다.
    `check_periodics_at_end(tstate, frame)`의 helper file/line/body와
    `LOAD_SPECIAL` suppression을 source-derived evidence로 추출하고, helper body나
    suppression 조건이 달라지면 해당 capability만 fail-closed하는 mutation 회귀를
    추가했다. 최초 periodic-helper-only freeze는 동시 registry 변경을 감지해 실행
    전체가 거부되었으므로 증명 결과로 세지 않는다. 이후 현재 `CALL_KW`
    implicit-stack/guarded-frame template과 함께 다시 동결한 assisted V2의
    freeze/evaluation/held-out run/triage result ID는 각각
    `47b8529189efe90c6e9cd4430690d65e4c3e24c9cb6b963da0144c1617599a87`,
    `96422daeb118af3537392a4edc03ca5d9f554e8f8dad132f9fedada1aedae0d9`,
    `6c825f23895233780308c21419b793a8c76629c67dfbec47265e232d4e029ce0`,
    `77add25145009cd8c25feba4fcb1a602025708cd0808b7c6c76b562559dffecb`
    이다. 91개 모두 extraction-ok/unique/kernel-passed이고, 89개는 proved,
    recursion-guard 관련 2개는 기존과 동일한 verification-failure-region이다.
    parent zero-touch 결과와 직접 비교하면 `CALL_BUILTIN_CLASS`,
    `CALL_ISINSTANCE`, `CALL_LIST_APPEND` 세 규칙만
    `extraction-failure -> unique + proved`로 회복했으며 artifact ID는 각각
    `artifact-v1-2052c87d9e5c89379d82`,
    `artifact-v1-7235895adf41dab53b47`,
    `artifact-v1-99baa27ea7eb0df8ab2b`이다. pinned development report와의 semantic
    changed/new cohort는 두 recursion failure뿐이므로 assisted proved는 `0/2`이고,
    이는 parent outcome recovery `3`과 서로 다른 지표임을 명시한다. evaluation
    check, triage-complete policy, strict replay가 모두 통과했고 strict replay run ID도
    `6c825f23895233780308c21419b793a8c76629c67dfbec47265e232d4e029ce0`로 일치한다.
48. [x] assisted 결과의 semantic cohort와 parent outcome recovery를 기계적으로
    분리했다. adapted freeze는 opt-in parent held-out report의 SHA-256/run/source
    identity를 결합하고, evaluation은 동일 source commit과 동일 discovery 집합에서만
    extraction/match/proof/trust/kernel 다섯 축의 rule별 전이를 계산한다. parent report
    hash, source commit, rule 집합, transition/count를 변조하면 validator가 거부한다.
    최초 f20 zero-touch 결과를 parent로 둔 schema v9/V3의 freeze/evaluation/held-out
    run/triage result ID는 각각
    `185442b2436a91c70e781c53a16cb856770ca95694ba75f0b86552d6ba02657c`,
    `e0d9f9586001370d894674cbe73983266f2f99331f77cbb7465efd8b7ba12d8f`,
    `534dd8fd0ae9bca3d43194da6870e3dbc72fe210ec2a93d398cf331afeb1aecf`,
    `4114db32da22ac737e45144490448b3b7c103bd7ff51ff44488b2a94ecddbbdf`
    이다. 91개 중 89 proved/2 verification-failure-region과 semantic changed/new
    `0/2`는 유지되며, 별도 parent comparison은 정확히 세 규칙
    (`CALL_BUILTIN_CLASS`, `CALL_ISINSTANCE`, `CALL_LIST_APPEND`)의
    `extraction-failure -> proved`, kernel acceptance loss 0, claim-kind change 0을
    보고한다. 두 failure-region은 runtime `not-assessed`와 명시적 model/observation/
    profile boundary를 가진다. freeze check, byte-for-byte evaluation check,
    triage-complete policy와 strict replay가 모두 통과했다. 관련 신규/validator 회귀
    28개는 통과했다. 이후 unicode-add construction schema 기대값도 정합화했고,
    최종 전체 template/extractor 회귀는 274/274가 통과했다.
49. [x] trusted contract 검사를 contract 생성기와 독립된 report-set lint로
    확장했다. typed diagnostic은 stable/versioned ID, trusted source annotation,
    non-empty provenance, 명시적 profile exclusion, contract/ProofPlan profile의
    정확한 일치, 동일 contract ID의 boundary/profile 충돌, 동일 helper boundary의
    profile 충돌을 검사한다. report validator가 이 진단을 fail-closed error로
    소비하므로 생성기가 잘못된 계약을 만들거나 serialized report가 변조되어도
    성공으로 남지 않는다. circular refinement postcondition은 기존 generator lint를
    mutation test로 고정했다. 이어 pure-binary 12개를 첫 explicit catalog로
    등록하고 미사용 계약을 error와 구분된 typed warning으로 report에 보존했다.
    pinned 3.15 inventory의 91 rule/260 contract occurrence에는 error 0건,
    현재 revision에 없는 consuming-int/float 계약 warning 6건이 있고, schema v10
    재생성 run ID
    `35d18c9fa81eacfed6201b44637f15f2cce93d08b0d499cb78b0999c49a080a5`에서
    `91 unique + 91 kernel-passed + 89 proved + 2 verification-failure-region`을
    유지했다. full byte-for-byte inventory check, ADD_INT 단독 end-to-end
    (`c2c7d157149d129988c641943b0ea9777e071c3be824b7f69e1ae36c51a5dabf`),
    contract/report/provenance 회귀 32개가 통과했다. 최종 전체 template/extractor
    회귀도 274/274가 통과했다. 아직 남은 contract lint 확장 과제는 hybrid 계약의 explicit catalog 이전,
    typed pre/postcondition implication을 이용한 over-strong/논리 충돌 검사와
    revision별 reviewer 재승인이다.
50. [x] RQ1/RQ2 최종 평가와 fail-closed strict replay를 고정했다.
    proof implementation SHA-256은
    `19fef441e339d54eda5287ca1885f9baf1f9052f198d96593d58b0165da9f0d0`이고,
    통합 결과는
    `tools/cpython_specialize/generated/evaluation/CPythonRQ1RQ2ResearchEvaluation.json`
    (evaluation ID
    `6208433e7bc4596804ddc4b08b721078cf1f33e2f7fca97a1d6d17e18637c9d3`)에
    보존했다. 이 보고서의 12개 RQ1/RQ2 완료 predicate는 모두 `true`이며,
    `all_completion_conditions_met=true`다.

    - RQ1 첫 unseen update `8ece4da…`는 84개를 전수 발견했다. changed/new 81개 중
      최초 zero-touch proved는 24개(`29.6296%`)이고, 최초 taxonomy는
      `29 extraction-ok / 55 extraction-failure`, `27 unique / 2 unsupported`,
      `27 proved / 57 not-run`이다. 최종 infrastructure-assisted lineage는
      `60 extraction-ok / 24 extraction-failure`, `59 proved / 1
      verification-failure-region / 24 not-run`이며 changed/new 56/81 proved다.
      freeze/evaluation/final run/strict-replay result ID는 각각 `ead1d1bd…`,
      `6831ab29…`, `b9c32fcf…`, `df95f4ee…`이고 theorem dependency reuse 38건의
      양쪽 `.vo`와 dependency-path hash를 기록했다.
    - RQ1 두 번째 unseen update `f20b504b…`는 91개를 전수 발견했다. changed 5개 중
      최초 zero-touch proved는 0개(`0%`)이고 3 extraction-failure와 2
      kernel-checked verification-failure-region으로 fail-closed했다. 최종
      template-assisted lineage는 `91 extraction-ok + 91 unique + 89 proved + 2
      verification-failure-region`이며 final changed cohort 2개는 0/2 proved다.
      freeze/evaluation/final run/strict-replay result ID는 각각 `fe427347…`,
      `8cb3392c…`, `0023cabf…`, `f07eb2f6…`이고 theorem dependency reuse 89건을
      hash로 결합했다. 두 revision의 사람 시간은 사후 추정하지 않고
      `human_minutes=null`, `not-recorded-contemporaneously`로 남겼다.
    - RQ2 pinned `3.15.0b4`는 91개 중 89개 typed guard NSIR을 얻고, 244 conjunct와
      244 mutation을 전수 보고해 coverage `1.0`을 유지했다. 결론은
      `3 guard-necessary + 1 safe-relaxation + 240 open-obligation`이며 false
      acceptance는 0이다. exact-int subclass, LOAD_ATTR metaclass type-version,
      CALL recursion의 pure/cache-version/descriptor-call 세 evidence family가 각각
      source/rule/mutation/contract/theorem hash와 Rocq 9.0 kernel artifact를 가진다.
      `BINARY_OP_ADD_INT`의 좌·우 exactness 완화 두 건은 자동 생성된
      `guard-necessary` witness이고, safe relaxation은 runtime 미평가 상태에서
      `optimization_candidate=true`, `upstream_ready=false`로만 기록된다.
    - pinned/3.14/RC1 guard report ID는 각각 `4b84dc69…`, `d6681ca2…`,
      `8ea3df98…`이다. 세 보고서 모두 formal/runtime 상태 축을 분리하고 244/172/244
      mutation을 전수 보존했으며 strict replay가 통과했다. pinned에서 실제
      specialization divergence가 관찰된 두 original-guard failure도 model theorem,
      runtime observation, `bug_classification`을 분리해 기록한다.
    - 최종 검증은 두 held-out evaluation preservation check, 두 full strict replay,
      세 guard generation/check/replay, 통합 evaluation check, pinned 91-rule inventory
      generate/check, 전체 template/extractor 274/274와 신규 guard/replay/evaluation
      validator 40/40을 포함한다.

### 16.1 다음 실행의 판정표

새 specialization에 자동 증명기를 돌렸을 때의 사용자-visible 결과와 해당 단계의
완료 조건을 다음처럼 고정한다. 이 표는 모든 결과를 단순한 `proof failed`로
축약하지 않기 위한 실행 계약이다.

| 관찰된 변화 | 기대 상태 | 자동으로 하는 일 | 사람의 다음 작업 |
|---|---|---|---|
| 기존 extractor와 frozen template/contract 범위 안 | `unique + proved` | ProofPlan/Rocq 생성, kernel check, provenance/hash 검증 | zero-touch 회귀 corpus에 추가 |
| 새 C/DSL syntax | `extraction-failure` | 영향 capability만 중단하고 나머지는 계속 처리 | extractor/normalizer 확장 |
| 추출됐지만 새 guard/action/effect 구조 | `unsupported-pattern` 또는 `ambiguous-pattern` | 이름 기반 fallback 없이 match trace 보존 | template/side condition 설계 |
| 구조는 같지만 helper 의미 계약이 없음 | `open-obligation + trusted-contract-required` | 필요한 boundary와 소비 fact를 보고 | contract 검토·승인 |
| 명시적 입력 predicate에서 refinement 부정 theorem이 kernel 통과 | `verification-failure-region` | witness와 observation 경계를 hash로 결합 | 모델 경계 확인 후 CPython 동작 조사 |
| 공통 discovery/kernel/report 단계 자체가 중단 | run-level failure artifact | rate/분모를 `null`로 두고 partial success로 위장하지 않음 | 인프라 복구 후 새 lineage 실행 |

이 판정표의 핵심은 “새 specialization이면 항상 자동으로 증명”이 아니라,
**알려진 구조는 자동 증명하고 알려지지 않은 변화는 정확한 확장 지점에서 안전하게
멈추는 것**이다. 새로운 template/contract를 사람이 추가한 뒤의 성공은 반드시
assisted lineage이며 최초 zero-touch 결과를 덮어쓰지 않는다.

### 16.2 CLI/CI 종료 의미와 coverage 분모

프로세스 종료 성공과 proof 성공을 같은 boolean으로 표현하지 않는다. 사용자가 새
CPython checkout에 도구를 한 번 실행했을 때 다음 두 질문은 서로 독립이다.

1. **실행이 건전하게 끝났는가?** 모든 source rule을 빠짐없이 발견·보고했고,
   report/manifest/provenance/kernel binding validator가 통과했는가?
2. **정책상 수락 가능한가?** 모든 rule이 proved여야 하는가, 새 non-success만 없어야
   하는가, 아니면 fail-closed triage가 완전하면 되는가?

따라서 최종 CLI는 다음 계약을 제공해야 한다.

- `--all-discovered --kernel-check`는 자동 증명 시스템의 authoritative 실행이다.
  발견된 모든 rule을 report 분모에 남기며, 안전하게 분류된
  `extraction-failure`/`unsupported-pattern`/`open-obligation`이 있어도 exhaustive
  triage와 artifact validation이 성공했다면 실행 자체는 성공할 수 있다. 이 종료
  성공을 “모두 증명됨”으로 해석해서는 안 된다.
- `--all-supported`나 family/opcode 선택 실행은 개발·회귀 편의를 위한 부분집합
  실행이다. 그 결과를 전체 specialization coverage, zero-touch rate 또는 held-out
  성공률의 분모로 사용할 수 없다.
- report 생성 전 discovery, kernel, TCB 또는 validation 단계가 실패하면 non-zero로
  종료하고 immutable run-failure artifact를 남긴다. 이 경우 proof rate는 0이 아니라
  `null`이다.
- 유효한 exhaustive report에 적용하는 별도 policy gate를 구현한다. 최소 정책은
  `triage-complete`, `all-proved`, `no-new-non-success`, `baseline-compatible`이다.
  policy 실패는 이미 생성된 사실 보고서를 폐기하거나 결과 상태를 바꾸지 않고,
  별도 non-zero CI 판정과 위반 rule 목록만 만든다.
- `all-proved`는 `verification-failure-region`도 proof artifact가 있다는 이유로 성공으로
  세지 않는다. 이 정책은 모든 rule의 `proof_status=proved`를 요구한다.
- `no-new-non-success`와 `baseline-compatible`은 opcode 이름만 비교하지 않고 stable
  source/rule identity와 structural fingerprint를 사용한다. rename된 동일 구조와
  실제 신규·변경 구조를 구분한다.

구현 체크리스트:

- [x] 독립 `templates.policy_cli`에 `triage-complete`, `all-proved`,
  `no-new-non-success`, `baseline-compatible`을 `ReportPolicy` typed enum으로
  구현했다. 통과는 exit `0`, malformed/non-authoritative report는 `2`, 유효한
  report의 policy 위반은 `3`이며, 사실 report를 수정하지 않고 rule별 위반과
  content-addressed `result_id`를 가진 JSON artifact를 쓴다.
- [x] `selection_mode=all-discovered`, `--kernel-check`, source/selection completeness,
  discovered=selected=reported, plan/order/count/status summary, TCB run binding과 최종
  fail-closed 상태 조합을 독립 재검사하는 authoritative denominator validator를
  추가했다. `--all-supported`와 부분 opcode report는 policy 적용 전에
  `invalid-report`로 거부된다.
- [x] 같은 report가 `triage-complete`에는 통과하고 `all-proved`에는 실패하는
  fixture를 추가했다. 실제 pinned 3.15 report도 triage는 `91 total / 89 proved /
  2 non-success`로 통과하지만 all-proved는 `CALL_EX_PY`와
  `CALL_KW_BOUND_METHOD` 두 `verification-failure-region`을 위반으로 내며 exit `3`을
  반환한다. failure-region proof를 양의 refinement 성공으로 세지 않는다.
- [x] pre-report crash, incomplete discovery, valid non-success report, 100% proved
  report의 exit/result matrix를 CLI 통합 테스트로 고정했다. 비교 정책은 먼저 stable
  opcode identity로 대응하고, 이름이 바뀐 경우에는 양쪽에서 유일한
  `nsir_fingerprint`만 rename successor로 승인한다. 새/변경 non-success와 baseline
  evidence regression/removal 회귀도 포함한다.

재현 명령은 다음과 같다.

```text
make generate-cpython-template-triage-policy
make check-cpython-template-triage-policy
make apply-cpython-report-policy \
  CPYTHON_REPORT_POLICY=no-new-non-success \
  CPYTHON_REPORT_POLICY_BASELINE_ARG='--baseline <baseline-report.json>'
make check-cpython-report-policy-freeze
make check-cpython-held-out-report-policy
make replay-cpython-held-out-report-policy
```

pinned triage policy result id는 `0b669b94d5b6ece93723ecc85a568dedcff295bf19aec3d1cfe70b77379a7b07`,
held-out triage policy result id는
`9fd1cc489f0ea74efa193cb4d69da9d52ce241b73b139b9301b8c5cc883ca96d`다.

이 계약이 구현되면 CI 사용자는 “새 specialization을 자동으로 발견하고 안전하게
분류했는가”와 “현재 배포 정책상 미증명 rule을 허용하는가”를 명시적으로 선택할 수
있다. 논문 평가는 항상 첫 번째의 exhaustive artifact에서 수치를 계산하고, 두 번째
정책의 선택으로 분모를 줄이지 않는다.

`LOAD_GLOBAL` acceptance gate는 통과했다.

```text
unchanged CPython 3.15.0b4
  -> discovery 91/91
  -> LOAD_GLOBAL 2개 unique structural match
  -> construction/cache evidence join
  -> generated Rocq + CRIS kernel check
  -> name/backend/artifact opcode table 변경 0
  -> cache/version/provenance mutation false acceptance 0
```

직접 cache read형 `LOAD_ATTR` 네 rule의 acceptance gate도 통과했다.

```text
unchanged CPython 3.15.0b4
  -> LOAD_ATTR_{INSTANCE_VALUE,SLOT,WITH_HINT,MODULE} 자동 discovery
  -> type/dict version + cache layout + invalidation evidence join
  -> descriptor precedence와 generic user-code effect 보존
  -> generated Rocq + CRIS kernel check
  -> opcode/uop rename 후 같은 structural template 선택
  -> version/layout/invalidation/descriptor mutation false acceptance 0
```

callable Python-frame `LOAD_ATTR` 두 rule의 acceptance gate도 통과했다.

```text
unchanged CPython 3.15.0b4
  -> LOAD_ATTR_{PROPERTY,GETATTRIBUTE_OVERRIDDEN} 자동 discovery
  -> descriptor routing + callable effect + type/function-version evidence join
  -> generic과 specialized 양쪽의 사용자 코드 호출 trace 보존
  -> generated Rocq + CRIS kernel check
  -> opcode/uop rename 후 같은 structural template 선택
  -> routing/effect/version mutation false acceptance 0
```

method/nondescriptor `LOAD_ATTR` 다섯 rule의 acceptance gate도 통과했다.

```text
unchanged CPython 3.15.0b4
  -> installer branch에서 WITH_VALUES/NO_DICT/LAZY_DICT profile 자동 발견
  -> _PyLoadMethodCache union layout + descriptor pointer writer/reader join
  -> type/keys version, lazy-dict absence, method/nondescriptor stack protocol 검증
  -> generated Rocq + CRIS kernel check (5/5)
  -> opcode/uop rename 후 같은 structural template 선택
  -> guard/action/layout/invalidation/contract mutation false acceptance 0
```

class/metaclass `LOAD_ATTR` 두 rule의 acceptance gate도 통과했다.

```text
unchanged CPython 3.15.0b4
  -> specialize_class_load_attr 분기에서 metaclass_check route 자동 발견
  -> metaclass/class version + descriptor pointer cache writer/reader join
  -> exact class guard와 recursive type-version invalidation evidence 결합
  -> generic metaclass descriptor/user-code/class lookup observation 보존
  -> generated Rocq + CRIS kernel check (2/2)
  -> opcode/uop rename 및 guard/action/layout/invalidation mutation 검증
  -> metaclass guard 제거 반례를 Rocq kernel이 확인
```

`STORE_ATTR` 세 rule의 acceptance gate도 통과했다.

```text
unchanged CPython 3.15.0b4
  -> installer/dataflow에서 SLOT/INSTANCE_VALUE/WITH_HINT target 자동 발견
  -> _PyAttrCache version/index writer/reader join과 recursive invalidation 결합
  -> object slot, managed inline values, materialized dict-hint mutation 분류
  -> generic descriptor/user-code store effect와 fast mutation/notification 보존
  -> generated Rocq + CRIS kernel check (3/3)
  -> opcode/uop rename 후 같은 structural template 선택
  -> guard/action/layout/invalidation/contract mutation false acceptance 0
```

Python function/bound-method CALL 네 rule의 acceptance gate도 통과했다.

```text
unchanged CPython 3.15.0b4
  -> specialize_py_call selector에서 exact/general × bound/unbound target 자동 발견
  -> _PyCallCache.func_version writer/reader와 func_clear_version mutator join
  -> exact/general argument binding, stack-space, recursion-budget, frame switch 검증
  -> generic Python-call event/return/exception observation 보존
  -> generated Rocq + CRIS kernel check (4/4)
  -> opcode/uop rename 후 같은 structural template 선택 및 artifact routing 유지
  -> guard/action/effect/cache/invalidation/contract mutation false acceptance 0
```

`CALL_EX_PY`와 `CALL_KW_{PY,BOUND_METHOD}` acceptance gate 및 non-Python
positional `CALL_NON_PY_GENERAL`과 `CALL_KW`/`CALL_EX` gate는 통과했다. 정상
`CALL_KW_PY`는 refinement proof, guard가 없는 두 구조는 template-generated
Rocq witness로 분류된다. exact `PyCFunction` FASTCALL과 method descriptor 4종
gate와 fixed-purpose one-argument 5종 gate, JUMP/RESUME/SEND control-transfer
7종 gate, GET_ITER/FOR_ITER iterator 7종 gate, STORE_SUBSCR mutation 2종,
CONTAINS_OP membership 2종 gate, unicode add 2종, descriptor-driven
`BINARY_OP_EXTEND`, `TO_BOOL_ALWAYS_TRUE`, compiler/runtime 경계를 가로지르는
`LOAD_SUPER_ATTR_{ATTR,METHOD}` gate도 통과했다. unicode
in-place 경로는 uop 중간 상태가 아니라 installer가 보장한 다음 `STORE_FAST` 뒤의
alias-visible local/stack 관찰로 검증한다. `BINARY_OP_EXTEND`는 승인된 descriptor
table semantic digest, cache pointer와 runtime guard/action 결합을 검증한다.
`TO_BOOL_ALWAYS_TRUE`는 truth-slot validator, type-version cache/invalidation,
runtime guard와 `True` 치환을 결합하고 guard/cache/action/invalidation mutation을
fail-closed로 거부한다. `LOAD_SUPER_ATTR_METHOD`는 raw stack이 달라도 뒤따르는
호출 결과와 effect가 일치하는 contextual boundary를 사용한다. fixed-purpose
CALL 세 rule은 heap/periodic observation을 보존하고 alloc/init은 cache에서 cleanup
shim까지의 frame protocol을 결합한다. name-based legacy backend의
test/development-only 격리는 완료했다. registry freeze 뒤 두 held-out revision의
최초 실행·adaptation·TCB/strict-replay 및 세 revision의 guard mutation 평가는
§16의 50번 기록으로 완료했다. 어느 단계에서도
새 구조를 이름 기반 backend로 조용히 처리하지 않는다. 기존 template/contract로
증명되지 않는 새 specialization은 자동 발견된 상태에서 `unsupported-pattern` 또는
`open-obligation`으로 남아야 하며, 이것도 자동 triage 성공의 일부다. 다음 연구
확장은 240개 guard open obligation의 solver/template coverage 확대, runtime 미평가
safe-relaxation의 수정 CPython A/B 실험, hybrid trusted contract의 C-level 증명이다.
