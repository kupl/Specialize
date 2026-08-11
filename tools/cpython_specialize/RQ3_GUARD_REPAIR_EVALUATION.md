# RQ3: specialization guard 자동 repair pilot

## 연구 질문

> 인위적으로 손상시킨 CPython specialization guard를 시스템이 어느 정도
> 자동으로 탐지·진단·수정·검증할 수 있는가?

RQ3-pilot-v1은 CPython 3.15.0b4
(0a6fa6274a6c0ab38758302e85e1625920dbd2ad)에 고정한 mutation
experiment다. 이 결과는 임의의 CPython 버그 전체가 아니라, 선언된
template·Rocq witness·bounded repair grammar가 다루는 guard 손상에 대한
결과다.

## 실험 계약

총 8개 case를 사용한다.

- repair target 3개
  - BINARY_OP_ADD_INT: exact-compact guard를 PyLong_Check로 약화
  - LOAD_ATTR_WITH_HINT: type-version guard 삭제
  - CALL_PY_EXACT_ARGS: recursion-budget guard 삭제
- 의미 보존 대조군 3개
  - ADD source whitespace
  - LOAD_ATTR cache-writer whitespace
  - CALL recursion macro whitespace
- non-guard adversarial 대조군 2개
  - ADD helper를 subtraction으로 변경
  - ADD null-result exit 삭제

repair generator에는 변이된 source, raw extracted rule, template diagnostic,
원본 predicate를 제거한 Rocq negative-witness metadata, 변이된 source에서
추출한 기존 guard uop catalog만 제공한다. 원본 source와 주입한 diff는
candidate 생성에 제공하지 않는다. 원본 source는 마지막 exact-recovery
채점에만 사용한다.

## 절차

1. 실제 Python/bytecodes.c 또는 Python/specialize.c에 mutation을 적용한다.
2. 기존 source mutation evaluator로 template admission 실패를 탐지한다.
3. admission 전체가 실패하더라도 C DSL을 raw rule로 추출한다.
4. raw IR과 kernel-passed negative witness로 원인을 분류한다.
5. 고정된 grammar로 후보를 만든다.
   - 진단이 요구한 helper로 guard predicate 강화
   - 변이 source의 기존 uop catalog에서 state/version guard 열거
6. 각 후보를 C source에 삽입하고 다시 추출한다.
7. repaired rule hash가 frozen positive Rocq theorem의 source-rule binding과
   일치하는 후보만 proof replay 성공으로 인정한다.
8. proof gate를 통과한 후보만 C patch로 공개한다.

LOAD_ATTR_WITH_HINT에서는 일반화된 catalog가 version 관련 기존 guard와
가능한 source placement 조합 23개를 열거하며,
_GUARD_TYPE_VERSION 한 개만 positive proof binding을 통과한다. 즉 이
case에서는 정답 guard 이름을 source repair lookup table로 지정하지 않았다.

## 측정 결과

| 지표 | 결과 |
|---|---:|
| guard mutant 탐지 | 3/3 (100%) |
| kernel negative witness 연결 | 3/3 (100%) |
| 원인 진단 | 3/3 (100%) |
| repair 후보 생성 | 3/3 (100%) |
| source 재추출 성공 | 3/3 (100%) |
| frozen proof binding을 통과한 repair | 3/3 (100%) |
| 원본 source 정확 복구 | 3/3 (100%) |
| 사람 개입이 필요했던 target | 0/3 (0%) |
| 의미 보존 대조군 오탐 | 0/3 (0%) |
| non-guard 대조군에서 올바른 abstention | 2/2 (100%) |

총 25개 후보가 생성됐고 proof gate를 통과한 3개 patch만 공개됐다.

| target | 후보 수 | proof 통과 | 정확 복구 |
|---|---:|---:|---:|
| ADD exact-compact guard 약화 | 1 | 1 | yes |
| LOAD_ATTR type-version guard 삭제 | 23 | 1 | yes |
| CALL recursion guard 삭제 | 1 | 1 | yes |

## 증명 결과를 읽는 법

여기서 repair proof는 새로운 Rocq 정리를 자동 합성했다는 뜻이 아니다.
repaired rule이 이미 kernel-check된 positive theorem에 묶인 source-rule
hash와 정확히 같음을 확인하는 proof replay다. 다른 rule hash를 가진
후보에는 기존 정리를 재사용하지 않으며 patch도 발행하지 않는다.

현재 작업 트리의 generated positive .v/.vo 일부는 frozen inventory 생성
이후 다른 실험으로 변경·삭제됐다. 따라서 report는 다음 둘을 분리한다.

- frozen inventory가 기록한 kernel-passed proof binding: 3/3
- 현재 작업 트리 artifact 해시의 독립 재검증: 0/3

후자는 proof 실패가 아니라 worktree drift이며, 이번 결과에서는 현재
artifact를 다시 kernel compile했다고 주장하지 않는다. negative witness
source와 .vo는 현재 파일 hash까지 검증했다.

## 아직 측정하지 않은 것

- repaired mutant마다 CPython을 rebuild한 runtime test
- performance benchmark와 throughput 변화
- repair grammar 밖의 새로운 guard 형태
- 새 Rocq theorem 자동 합성
- CPython 3.16 cross-version repair

따라서 RQ3의 현재 답은 “고정한 세 guard fault class에서는 자동 복구가
3/3 성공했다”이다. “일반적인 모든 반례를 자동 수정한다”는 결론은 아니다.

## 재현

    python3 -m tools.cpython_specialize.rq3_guard_repair_cli \
      --baseline-root /home/wonseokoh/cpython-callkw-315b4 \
      --project-root /home/wonseokoh/CRIS-examples \
      --source-mutation-report tools/cpython_specialize/generated/evaluation/CPython315SourceMutationEvaluation.json \
      --guard-report tools/cpython_specialize/generated/evaluation/CPython315GuardAdequacyMinimality.json \
      --proof-inventory tools/cpython_specialize/generated/CPython315TemplateInventory.json \
      --output-dir tools/cpython_specialize/generated/evaluation/rq3_guard_repair

같은 명령에 --check를 붙이면 report와 patch가 최신 실행 결과와
byte-for-byte 같은지 검사한다.

결과 report:
generated/evaluation/rq3_guard_repair/rq3-guard-repair-evaluation.json.
