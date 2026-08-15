# GuardIR lattice와 공통 CEGIS guard 완화

## 목적

기존 guard 완화기는 opcode/family별 코드가 후보를 직접 나열했다. 같은 의미의
guard라도 새 opcode, uop 이름 변경, conjunct 순서 변경이 생기면 후보를 놓치거나
새 분기를 추가해야 했다.

현재 파이프라인은 후보 생성과 증명 의미를 분리한다.

```text
source guard conjunct
  -> reviewed atomic predicate contract
  -> normalized GuardIR admission formula
  -> finite implication lattice
  -> common CEGIS search
  -> family-specific Rocq proof/refutation oracle
  -> all maximal proved relaxations
  -> reviewed source lowering
  -> re-extracted Rule IR equality check
```

후보 생성기는 opcode, family, template ID, uop 이름을 읽지 않는다. family별 Rocq
모델과 lemma는 증명 oracle로 남는다. 즉 없앤 것은 “어떤 opcode에는 어떤 완화
후보를 시도한다”는 조합 화이트리스트이지, CPython primitive의 의미나 family
semantics를 사람이 검토하는 경계가 아니다.

## GuardIR

GuardIR 식은 `true`, `false`, atom, `And`, `Or`로 구성된다. 현재 검토된 atom은
다음과 같다.

- exact type과 subtype
- compact representation
- integer threshold
- singleton identity
- protocol/slot routing
- capacity
- 의미를 모르는 opaque predicate

`And`와 `Or`는 평탄화, 중복 제거, 안정 정렬을 거쳐 정규화된다. `meet`는
conjunction, `join`은 disjunction으로 계산한다. lattice 순서는 fast path admission
predicate의 implication이다. 예를 들어 다음 관계는 공통 규칙이다.

```text
ExactInt(x)              => IntSubtype(x)
remaining > 1            => remaining > 0
ExactInt(x) /\ Compact(x) => ExactInt(x)
```

알 수 없는 atom 사이의 implication은 추측하지 않는다. source predicate를 원자
contract로 내릴 수 없거나 source로 다시 내릴 수 없는 완화는 후보가 되지 않는다.

`opaque` atom은 “알 수 없는 predicate도 안전하다”는 contract가 아니다. 전체
conjunct 삭제를 family oracle에 질의하기 위한 보수적인 leaf이며, implication은
동일 atom 외에는 만들지 않는다. 대응하는 family Rocq adapter, kernel proof,
reviewed source lowering 중 하나라도 없으면 결과는 `OPEN` 또는 unsupported로 남고
C patch는 발행되지 않는다. 즉 미지원 의미의 최종 동작은 fail-closed다.

현재 원자 contract catalog는 compact exact long, recursion counter threshold,
type exactness, singleton identity, protocol routing, stack capacity와 검토된 opaque
source predicate 삭제 경계를 포함한다. contract는 opcode/family 이름이 아니라 C
predicate의 의미 단위에 붙는다.

## 공통 CEGIS

CEGIS는 원래 guard에 가까운 좁은 후보부터 Rocq oracle에 묻는다. 후보 `g`가 실제
반례 `s`로 기각되면 `g`보다 더 넓은 모든 후보도 `s`를 받아들이므로 같은
반례로 제거한다. 열린 의무는 unsafe로 간주하지 않으며 pruning에도 사용하지
않는다.

안전 후보가 여러 개이고 서로 implication 관계가 없으면 모두 반환한다. 단,
열린 후보가 안전 frontier를 지배할 가능성이 있으면 finite lattice의 maximality를
`open`으로 표시하고 C patch를 발행하지 않는다. profile 조건부 안전도 같은
이유로 `OPEN`이다.

현재 보고서는 독립적인 proof replay를 위해 모든 lattice node의 직접 Rocq artifact
inventory를 보존한다. CEGIS trace 자체는 반례 상향 폐쇄를 사용하며
`query-oracle`과 `eliminate-by-counterexample`을 구분해 기록한다.

## 패치 발행의 fail-closed 조건

C patch는 다음 조건을 모두 만족하는 maximal 후보에 대해서만 생성한다.

- finite GuardIR lattice의 frontier가 complete이다.
- 해당 후보의 Rocq kernel status가 `passed`이다.
- recommendation, mutation, GuardIR relaxation identity가 일치한다.
- atomic predicate contract와 source lowering이 존재한다.
- 정확한 CPython commit과 원본 source shape가 일치한다.
- 패치 후 Rule IR을 재추출했을 때 의도한 guard 변화만 존재한다.
- 보호된 다른 guard/consumer가 바뀌지 않는다.

후보가 여러 개면 임의로 하나를 고르지 않고 모두 독립적인 patch suggestion으로
출력한다. source lowering이 없거나 모호하면 증명이 성공했더라도 패치를 만들지
않는다.

## 재현되는 대표 사례

`TO_BOOL_INT`의 exact-and-compact guard는 diamond lattice를 만든다.

```text
Exact /\ Compact
  -> Exact                       (compactness deletion)
  -> Subtype /\ Compact         (exact -> subtype)
  -> Subtype                     (두 완화의 join)
```

`CALL_KW_PY`의 `remaining <= 1` exit predicate는 admission
`remaining > 1`로 정규화되고, 공통 threshold contract가 `remaining > 0`, 즉
source exit predicate `remaining <= 0`을 생성한다. 어느 경우에도 후보 생성기가
두 opcode 이름을 검사하지 않는다.

## 정량 평가

Guard analysis report에서 독립적인 평가 artifact를 만든다.

```sh
python3 -m tools.cpython_specialize.guard_cegis_evaluation_cli \
  --guard-report /path/to/guard-report.json \
  --out /path/to/guard-ir-cegis-evaluation.json \
  --project-root /path/to/CRIS-examples
```

평가기는 lattice/candidate/contract 수, complete/open search, oracle verdict,
maximal frontier, 실제 발행 후보, oracle query와 counterexample elimination 수를
기록한다. 또한 AST로 후보 생성기가 `opcode`, `family`, `template_id`, `uop`을
읽지 않는지 검사하고 generator hash를 평가 identity에 묶는다.

2026-08-14에 같은 구현 해시와 `--kernel-check`로 수행한 fresh 결과는 다음과
같다.

| CPython | Rule 추출 | formal verdict | guard/lattice | 후보 | complete/open | query/pruned | 최대 안전 패치 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 3.14.6 (`c63aec69`) | 84/84 | 83/84 | 233/196 | 201 | 147/49 | 201/0 | 13 |
| 3.15.0b4 (`0a6fa627`) | 91/91 | 91/91 | 244/205 | 239 | 183/22 | 224/15 | 21 |
| main, 3.16.0a0 (`cd98657f`) | 91/91 | 91/91 | 242/203 | 235 | 171/32 | 221/14 | 15 |

3.14의 유일한 `not-run`은 그 버전의 `LOAD_CONST_IMMORTAL`이며, 82개 positive
refinement와 1개 verification-failure region은 모두 커널 검사를 통과했다.
3.15와 main은 각각 89개 positive refinement와 2개 failure region으로 91개
전체에 formal verdict와 kernel result가 있다. `pruned`는 이미 얻은 반례를
implication order로 전파해 생략한 oracle query 수다.

버전별 content-addressed 정량 결과는 다음 파일에 보존한다.

- `generated/evaluation/CPython3146GuardIRCegisEvaluation.json`
- `generated/evaluation/CPython315GuardIRCegisEvaluation.json`
- `generated/evaluation/CPythonMainCd98657fGuardIRCegisEvaluation.json`

3.15 보고서는 저장소에 함께 보존된 Rule IR, guard report와 Rocq source까지 완전
replay할 수 있는 canonical corpus다. 3.14와 main JSON은 fresh run의 source commit,
구현/generator identity, report hash 및 정량 결과를 보존한 cross-version 결과다.
두 버전의 임시 per-candidate Rocq source inventory까지 canonical corpus로
배포한다는 주장은 하지 않는다.

## 사람이 계속 제공해야 하는 경계

- 새 C predicate/helper의 atomic semantic contract
- 그 contract의 안전한 C source lowering
- family별 Rocq 실행 의미와 proof/refutation lemma
- 관찰 경계와 profile exclusion
- runtime 성능 평가와 upstream review

따라서 이 시스템의 completeness 주장은 “임의의 C predicate 전체”가 아니라,
검토된 원자 contract로 만든 각 유한 GuardIR lattice에서 oracle frontier가 complete인
경우의 모든 maximal safe relaxation에 한정된다.

## 완료 감사표

| 요구사항 | 권위 있는 증거 |
|---|---|
| identity-independent 후보 생성 | `guard_ir.py` AST audit와 held-out 전체 conjunct rename/order test |
| And/Or, meet/join, implication | `test_guard_ir.py`의 정규화·De Morgan·강약 관계 test |
| 모든 maximal safe 후보 | synthetic incomparable-frontier test와 CEGIS report validator |
| unsafe pruning과 open frontier 차단 | counterexample upward-closure 및 open-maximality test |
| 증명된 후보만 C patch | patch manifest validator, 21개 materialize/re-extract integration test |
| `TO_BOOL_INT`, `CALL_KW_PY` | canonical 3.15 guard report와 source patch integration corpus |
| source mutation fail-closed | 18개 source mutation corpus의 5 preserving/12 adversarial/1 repair |
| 3.14, 3.15, main 비퇴행 | 위 정량표의 fresh extraction 및 Rocq kernel 결과 |

각 정량 JSON은 입력 guard report hash, generator hash, identity audit와
completeness 범위를 하나의 content-addressed evaluation ID에 묶는다.
