# 반례 기반 repair search

`counterexample_repair_search_cli`는 specialization 반례를 곧바로 임의의
C 코드로 바꾸지 않는다. 대신 유한한 repair grammar 안에서 후보를 만들고,
source 재추출과 Rocq evidence 검증을 통과한 후보만 patch artifact로
공개한다.

## 처리 순서

1. proof inventory에서 `verification-failure-region` witness를 수집한다.
2. 구조화된 witness와 추출 IR을 이용해 원인을 분류한다.
3. CPython에 실제로 정의된 guard uop catalog에서 관련 후보를 찾는다.
4. guard 강화와 보수적 deopt 후보를 추가한다.
5. source 후보를 임시 파일에 삽입하고 specialization rule을 재추출한다.
6. 후보와 정확히 일치하는 kernel-passed Rocq repair evidence를 찾는다.
7. 증명된 후보만 C patch와 proof-bound manifest로 내보낸다.
8. 선택적인 runtime correctness와 throughput 결과를 반영해 순위를 갱신한다.

현재 grammar는 다음 네 종류다.

| 후보 | 생성 방식 | 현재 source lowering |
|---|---|---|
| `insert-existing-guard` | witness와 기존 guard uop의 의미 토큰 매칭 | 자동 |
| `strengthen-guard-condition` | 기존 guard가 witness를 허용할 때 exclusion obligation 생성 | 새 local uop 및 증명 필요 |
| `deopt-on-witness-region` | 모든 반례에 대한 보수적 fallback 후보 | 새 local uop 및 증명 필요 |
| `insert-cache-version-guard` | stale-cache witness와 version guard uop 매칭 | 의존 stack/cache가 맞으면 자동 preflight |

source preflight는 proof가 아니다. 임시 diff의 hash와 재추출 결과만 report에
기록하며, proof가 없는 diff 본문은 output directory에 쓰지 않는다.

## 실행

```sh
python3 -m tools.cpython_specialize.counterexample_repair_search_cli \
  --project-root /path/to/CRIS-examples \
  --proof-inventory tools/cpython_specialize/generated/CPython315TemplateInventory.json \
  --guard-report tools/cpython_specialize/generated/evaluation/CPython315GuardAdequacyMinimality.json \
  --baseline-root /path/to/cpython-3.15.0b4 \
  --output-dir /tmp/counterexample-repair-search
```

출력은 다음과 같다.

```text
repair-search.json
proved/*.repair.json
proved/*.repair.patch
```

`proved/`에는 source preflight뿐 아니라 Rocq kernel evidence까지 통과한
후보만 들어간다. 현재 CPython 3.15 inventory에서는 두 recursion 반례가
`missing-state-guard`로 분류되고, 기존 guard 삽입 후보 두 개만 증명된
patch로 materialize된다. 함께 생성되는 보수적 deopt 후보는
`proof-required`로 남는다.

동일한 결과의 byte-for-byte 재현은 `--check`로 확인한다.

## Runtime 및 성능 ranking

첫 실행에서 생성된 `candidate_id`를 사용해 다음 형식의 결과를 입력할 수
있다.

```json
{
  "schema_version": 1,
  "results": [
    {
      "candidate_id": "<64자리 candidate id>",
      "correctness": "passed",
      "throughput_ratio": 1.02
    }
  ]
}
```

```sh
python3 -m tools.cpython_specialize.counterexample_repair_search_cli \
  ... \
  --runtime-results /path/to/runtime-results.json
```

ranking은 kernel proof, source preflight, runtime correctness, throughput,
patch 크기, 보수적 deopt 비용을 별도 component로 기록한다. runtime
correctness가 `failed`인 후보는 성능이 좋아도 적용 대상이 될 수 없다.
runtime 미평가 후보는 `eligible_for_runtime_evaluation`일 수 있지만
`eligible_for_application`은 아니다.

## 자동화 경계

이 파이프라인은 새로운 반례를 분류하고 후보를 만드는 부분을 일반화한다.
그러나 새로운 의미의 정리를 자동으로 발명하지는 않는다.

- 기존 theorem과 정확히 맞는 후보: patch까지 자동 생성
- source 구조만 맞고 theorem이 없는 후보: preflight 후 `proof-required`
- 새 guard/deopt uop가 필요한 후보: obligation만 생성
- source 재추출이 실패한 후보: `source-preflight-failed`

따라서 사람이 새로 해야 하는 일은 주로 새로운 defect class의 Rocq
model/theorem과, 기존 uop로 표현할 수 없는 source transformation을 추가하는
것이다. 그 작업이 한 번 등록되면 이후 같은 repair contract는 자동
탐색·검증·patch 생성 경로를 재사용한다.
