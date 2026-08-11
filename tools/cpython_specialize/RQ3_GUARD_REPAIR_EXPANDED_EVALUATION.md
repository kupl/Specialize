# RQ3 확장 실험: 여러 specialization guard 위치의 자동 복구

## 발표용 한 문장

CPython 3.15.0b4의 서로 다른 guard 위치 24곳을 일부러 삭제한 결과,
모든 변이를 자동 탐지·진단했고, 개발에 사용하지 않은 held-out 9곳 중
8곳(88.9%)을 사람 개입 없이 원래 C 코드와 정확히 같게 복구해 기존
Rocq 증명 바인딩을 통과시켰다.

## 왜 3개에서 끝내지 않았나

초기 pilot은 세 종류의 결함을 한 번씩만 시험했다. 확장 실험은 같은
결함 종류라도 실제로 다른 opcode와 macro 위치에 반복 주입했다. 독립성
단위는 `macro(opcode)::guard-uop`라는 물리적 source occurrence다.

| 구분 | 재귀/state guard | version guard | callable/type guard | 합계 |
|---|---:|---:|---:|---:|
| development | 5 | 5 | 5 | 15 |
| held-out | 1 | 4 | 4 | 9 |
| 전체 | 6 | 9 | 9 | 24 |

여기에 의미 보존 대조군 5개와 non-guard adversarial 대조군 5개를 더해
총 34개 case를 평가했다. held-out에서 재귀 사례가 한 개인 이유는 고정된
증명 inventory와 현재 source에서 개발 세트와 겹치지 않는 해당 형태의
위치가 한 곳뿐이었기 때문이다.

## 공정한 평가를 위해 나눈 두 세트

- development 15개: 이 사례들을 보면서 version 및 semantic guard 후보
  문법을 완성했다. 따라서 15/15 성공은 개발 세트 결과다.
- held-out 9개: 위치를 먼저 선언하고 repair grammar
  `multi-site-existing-uop-guard-repair.v1`을 동결한 다음 처음 실행했다.
  결과를 본 뒤 성공하도록 후보 생성 규칙을 바꾸지 않았다.

동결 직전 development report ID는
`55fcd2d80a94e7ea7e620aa1cd28434ccd727f7f4d31d3d0c3a36cc273d25ee8`다.
held-out 결과를 포함한 report ID는
`12a6079b3b909df6d0a55783b05199a259854536c5e7c681bf88f360247be5a1`다.

## 자동 복구 절차

1. 실제 `Python/bytecodes.c` macro에서 guard uop 한 occurrence를 삭제한다.
2. 원래 rule의 frozen source hash와 달라졌는지 확인해 손상을 탐지한다.
3. kernel-passed negative witness에서 원본 predicate 문자열과 삭제된 uop
   이름을 제거하고 의미 feature token만 전달한다.
4. raw 추출 rule을 보고 결함을 state, version, semantic guard 삭제 중
   하나로 진단한다.
5. 변이된 source에 이미 존재하는 guard uop catalog와 고정 문법으로
   여러 삽입 후보를 만든다.
6. 모든 후보를 C source에 적용하고 rule을 다시 추출한다.
7. 후보의 rule hash가 기존 positive Rocq theorem에 고정된 source-rule
   hash와 같은지 검사한다.
8. 이 proof gate를 통과한 후보만 C patch로 공개한다. 원본 source는 후보
   생성에는 쓰지 않고 마지막 exact-recovery 채점에만 쓴다.

중요하게도 7단계는 새로운 Rocq 정리를 자동 합성하는 과정이 아니다.
이미 kernel-check된 정리가 증명한 바로 그 rule로 복구됐는지를 frozen
binding으로 확인하는 과정이다.

## 측정 결과

| 지표 | development | held-out | 전체 |
|---|---:|---:|---:|
| 손상 탐지 | 15/15 | 9/9 | 24/24 |
| negative witness 검증 | 15/15 | 9/9 | 24/24 |
| 원인 진단 | 15/15 | 9/9 | 24/24 |
| 후보 생성 | 15/15 | 8/9 | 23/24 |
| frozen proof binding 통과 | 15/15 | 8/9 | 23/24 |
| 원본 C source 정확 복구 | 15/15 | 8/9 | 23/24 |
| 사람 개입 필요 | 0/15 | 1/9 | 1/24 |

- development에서는 후보 199개, held-out에서는 129개, 총 328개를
  생성했다.
- 그중 각 성공 사례의 유일한 proof-passed 후보 23개만 patch로 공개했다.
- 의미 보존 대조군 오탐은 0/5였다.
- non-guard 변이에서는 5/5 모두 repair 후보를 내지 않고 abstain했다.

## held-out 실패 한 건의 의미

`CALL_ALLOC_AND_ENTER_INIT`에서 `_CHECK_RECURSION_REMAINING`을 삭제한 경우,
탐지와 `missing-state-guard` 진단까지는 성공했다. 그러나 고정된 재귀
복구 문법은 rule 안의 유일한 state-counter transfer를 기준으로 삽입
위치를 찾는데, 이 macro는 그 전제를 만족하지 않아 후보를 하나도 만들지
못했다. 따라서 이 사례는 proof 실패가 아니라 후보 생성 단계의
`open` 결과이며 사람이 개입해야 한다.

발표에서는 이 실패를 숨기지 않는 것이 중요하다. 이 결과는 “현재 문법이
처음 보는 모든 guard를 고친다”가 아니라 “처음 보는 proof-covered 위치
9곳에서 8곳을 자동 복구했고, 나머지 한 곳의 문법 한계도 자동으로
fail-closed 처리했다”는 뜻이다.

## 실패를 본 뒤 만든 grammar v2 후속 실험

v1 결과를 동결한 뒤, 위 실패에 대한 별도 follow-up으로 state guard와
source 위치를 함께 열거하는 grammar
`state-guard-source-position-enumeration.v2`를 구현했다. 이 결과는 실패를
본 뒤 만든 development 결과이므로 v1 held-out 8/9를 9/9로 소급 변경하지
않는다.

변이된 `CALL_ALLOC_AND_ENTER_INIT` macro에서 다음 7개 uop 경계를 원본
source를 보지 않고 열거했다.

1. `_RECORD_CALLABLE`
2. `unused/1`
3. `_CHECK_PEP_523`
4. `_CHECK_OBJECT`
5. `_ALLOCATE_OBJECT`
6. `_CREATE_INIT_FRAME`
7. `_PUSH_FRAME`

negative witness가 가리키는 `py_recursion_remaining`을 검사하는 기존 guard
catalog 항목과 이 위치들을 조합해 7개 후보를 만들었다. 그중
`_CHECK_RECURSION_REMAINING`을 `_ALLOCATE_OBJECT` 앞에 넣은 후보만 frozen
positive proof binding을 통과했고, 원본 C source와도 정확히 일치했다.
나머지 6개는 binding mismatch로 자동 탈락했다.

| v2 follow-up 지표 | 결과 |
|---|---:|
| source 위치 후보 | 7 |
| 생성 repair 후보 | 7 |
| proof binding 통과 | 1 |
| 원본 정확 복구 | 1 |
| 공개 patch | 1 |

v2 report ID는
`60dfebb75482ad402bb30cec2f5be9afa47675f612311964748fb099b49dd1dc`다.
이는 알려진 v1 실패 한 건을 복구할 수 있음을 보이지만, v2의 일반화
성능을 주장하려면 v2 grammar를 다시 동결하고 새로운 held-out state-guard
위치에서 평가해야 한다.

## 주장할 수 없는 것

- 임의의 C 버그나 모든 guard 오류 자동 복구
- 새로운 Rocq theorem의 자동 합성
- repair된 CPython binary의 runtime correctness
- 성능 저하가 없다는 주장
- CPython 3.16으로의 자동 이전

이번 실험은 source 재추출과 frozen proof binding 복구를 측정했다. mutant별
CPython rebuild/runtime test와 benchmark는 별도 후속 실험이다.

## 재현

    python3 -m tools.cpython_specialize.rq3_guard_repair_expanded_cli \
      --baseline-root /home/wonseokoh/cpython-callkw-315b4 \
      --project-root /home/wonseokoh/CRIS-examples \
      --source-mutation-report tools/cpython_specialize/generated/evaluation/CPython315SourceMutationEvaluation.json \
      --guard-report tools/cpython_specialize/generated/evaluation/CPython315GuardAdequacyMinimality.json \
      --proof-inventory tools/cpython_specialize/generated/CPython315TemplateInventory.json \
      --output-dir tools/cpython_specialize/generated/evaluation/rq3_guard_repair_expanded

결과 report는
`generated/evaluation/rq3_guard_repair_expanded/rq3-guard-repair-expanded-evaluation.json`이고,
같은 디렉터리의 `repairs/` 아래에 proof-passed patch 23개가 있다.

v2 후속 실험은 다음과 같이 재현한다.

    python3 -m tools.cpython_specialize.rq3_guard_repair_v2_cli \
      --baseline-root /home/wonseokoh/cpython-callkw-315b4 \
      --project-root /home/wonseokoh/CRIS-examples \
      --source-mutation-report tools/cpython_specialize/generated/evaluation/CPython315SourceMutationEvaluation.json \
      --guard-report tools/cpython_specialize/generated/evaluation/CPython315GuardAdequacyMinimality.json \
      --proof-inventory tools/cpython_specialize/generated/CPython315TemplateInventory.json \
      --frozen-v1-report tools/cpython_specialize/generated/evaluation/rq3_guard_repair_expanded/rq3-guard-repair-expanded-evaluation.json \
      --output-dir tools/cpython_specialize/generated/evaluation/rq3_guard_repair_v2

v2 report와 patch는 `generated/evaluation/rq3_guard_repair_v2/`에 있다.

## 발표 범위: recursion/state v2 일반성

v2의 연구 범위를 recursion/state guard의 위치 복구로 한정한다. v1의
24개 repair target에서 한 번도 사용하지 않은 recursion-limit macro 두
개를 대상으로 측정했다.

| 지표 | 결과 |
|---|---:|
| 새로운 macro | 2 |
| 손상 탐지 | 2/2 |
| negative witness 검증 | 2/2 |
| 원인 진단 | 2/2 |
| 후보 생성 | 2/2 |
| proof binding 통과 | 2/2 |
| 원본 C source 정확 복구 | 2/2 |
| 사람 개입 | 0/2 |

두 macro에서 총 17개 물리적 위치와 repair 후보를 열거했다. 각 case에서
`_CHECK_RECURSION_LIMIT`을 실제 call action 앞에 넣은 후보 한 개만 frozen
proof binding을 통과했고, proof-passed patch 두 개만 공개됐다.

이 recursion/state 전용 결과는 broad v2.1 실행에서 파생한 scoped report다.
범위 선택 시점과 제외 결과의 보존 여부도 report에 명시했다. report ID는
`814461930af9218316a5bc9443ab7a6925c01a2d536b5a357611cfdcf6f70105`이고,
파일은
`generated/evaluation/rq3_guard_repair_v2_recursion_scope/rq3-v2-recursion-scope.json`이다.

발표에서 사용할 결론은 다음과 같다.

> 가능한 guard 위치를 열거하고 proof binding으로 고르는 v2 방식은
> 처음 보는 recursion-limit macro 두 개에서 2/2 정확 복구됐다.

## 부록: 범위 밖 PEP-523 exploratory stress test

recursion/state 범위 밖까지 넓힌 broad v2.1 실행도 삭제하지 않고 부록으로
보존한다. 이 실행은 한 번도 repair target으로 사용하지 않은 opcode 7개를
대상으로 했고, 모든 case는 kernel-passed conjunct-deletion witness와
positive proof binding을 가진다.

| fault class | 새 macro | 정확 자동 복구 |
|---|---:|---:|
| recursion-limit guard 삭제 | 2 | 2/2 |
| PEP-523 guard 삭제 | 5 | 0/5 |
| 전체 | 7 | 2/7 |

세부 지표는 다음과 같다.

- 손상 탐지: 7/7
- negative witness 검증: 7/7
- 올바른 원인 진단: 2/7
- 후보 생성: 2/7
- proof binding 통과 및 원본 정확 복구: 2/7
- 물리적 source 위치: 총 42개
- 실제 생성 후보: 17개
- 공개 patch: 2개

두 recursion-limit case에서는 각각 8개와 9개 위치를 열거했고,
`_CHECK_RECURSION_LIMIT`을 call action 바로 앞에 넣은 후보 한 개씩만 proof
binding을 통과했다. 반복되는 `POP_TOP`도 `POP_TOP#0`, `POP_TOP#1`처럼 서로
다른 물리적 위치로 열거했다.

PEP-523 5개가 실패한 이유는 위치 열거가 아니라 진단 우선순위다. 변이된
rule에는 `py_recursion_remaining` 감소도 존재했고, 현재 진단기는 negative
witness의 `pep523` feature보다 이 미보호 state 감소를 먼저 선택해
`missing-state-guard`로 분류했다. 그 결과 PEP-523 witness token이 v2.1
후보 생성기에 전달되지 않아 후보가 0개였다.

따라서 현재 일반성 결론은 다음과 같다.

> source 위치 열거 방식은 처음 본 recursion-limit macro에서 2/2
> 일반화됐지만, 여러 결함 신호가 동시에 보이는 다른 guard class까지
> 자동 일반화되지는 않았다. 전체 broadened held-out 결과는 2/7이다.

이 결과를 본 뒤 진단기를 다중 가설 방식으로 바꾸는 것은 가능하지만,
그 개선은 v2.2 development가 되며 v2.1의 2/7을 소급 변경할 수 없다.
v2.1 report ID는
`c6c13ad5aecddc9bf5063d4593d953a5a938073ef5df14b070b1d960463fb464`다.
report와 두 patch는
`generated/evaluation/rq3_guard_repair_v2_generalization/`에 있다.
