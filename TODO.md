# CPython specialization 템플릿 자동 증명기 TODO

> 기준일: 2026-08-09
>
> **현재 작업 목록은 바로 아래 `현재 상태와 활성 백로그`가 기준이다.** 뒤의
> Phase/Milestone 체크리스트는 설계 근거와 완료 이력을 보존한 상세 기록이다.
> `RQ1/RQ2 평가 완료`는 연구 전체나 244개 guard conjunct의 증명 완료를 뜻하지 않는다.

## 현재 상태와 활성 백로그

### 사용자가 요구한 두 목표와 현재 판정

1. **추가·변경 specialization의 기존 증명 자동 재사용(RQ1)**: 수정하지 않은
   CPython checkout을 입력으로 받아 specialization을 전수 발견하고, 동결된
   extractor/normalizer/template/contract/Rocq lemma만으로 `zero-touch proved` 또는
   원인이 분리된 안전한 비성공을 산출한다. 이 실행 경로와 fail-closed 판정은
   구현됐다. 최신 freeze-first 측정은 implementation `dcd5ee299878…`를 freeze
   `8ab0db8f8330…`로 먼저 동결하고 **그 뒤에** upstream을 fetch해 처음 관찰한
   untouched CPython main `8ed1479619a3…`와 `998b89020456…`에 같은 freeze를
   적용했다. 각 revision에서 91개를 전수 발견했고 `84 unique + 7
   unsupported-pattern`, `82 proved + 2 verification-failure-region + 7 not-run`으로
   자동 분류했다. development와 의미가 달라진 11개 중 기존 template/contract를
   수정하지 않고 `LOAD_ATTR_{METHOD,NONDESCRIPTOR}_WITH_VALUES` 두 개를
   kernel-proved해 zero-touch proof rate는 각각 `2/11`(18.18%)이다.
   `CALL_EX_PY`와 `CALL_KW_BOUND_METHOD`는 명시적 failure region, 나머지 7개는
   안전한 미지원으로 남았다. immutable first-run evaluation은
   `50364848d500…`/`c779afbfea9a…`이며 둘 다 source/run/report hash를 strict
   replay했다. 최초 결과 뒤에는 proof template/contract가 아니라 research 집계기의
   “conjunct당 mutation 하나” 가정만 수정했고, 변경 파일 두 개를 assisted lineage에
   명시했다. 현재 implementation `8c9e88b50302…`, development run
   `8f725003bc7a…`, 최종 freeze `f6a94779a8c3…`/`cfdf06d6effd…`에서도 parent
   failure를 새 proved로 회수한 수는 0이며, zero-touch 수치를 소급 변경하지 않는다.
2. **guard 충분성·최소성·안전한 일반화(RQ2)**: 원래 guard 안에서 refinement가
   깨지면 `insufficient-guard`(너무 느슨함), conjunct 삭제·predicate 완화 뒤에도
   refinement가 증명되면 `safe-relaxation`(너무 빡빡함), 완화 영역의 반례가
   증명되면 `guard-necessary`로 분류한다. syntactic 완화가 source universe에서 새
   상태를 전혀 추가하지 않으면 `guard-equivalent`로 따로 분류한다. 여러 safe
   relaxation 사이의 포함관계를
   계산해 현재 모델에서 가장 일반적인 검증 조건을 별도 recommendation으로
   보고한다. 원래 guard가 불충분하면 그 mutation의 최소성 결론을 금지하고,
   알려진 구조적 실패 원인에 대한 보강 guard를 합성해 별도 Rocq refinement로
   검증한다. 최신 pinned 3.15.0b4는 244개 conjunct에서 278개 완화 후보를 만들고
   `guard-necessary` 228개, `safe-relaxation` 21개, `guard-equivalent` 7개,
   `open-obligation` 22개로 전수 보고한다. 두 unseen main revision은 각각 209개
   conjunct에서 241개 후보를 만들고 `guard-necessary` 191개,
   `safe-relaxation` 14개, `open-obligation` 36개로 분류한다. 세 보고서 모두
   `mutation_coverage=1.0`이며, 하나의 conjunct에 exactness 완화와 삭제처럼 여러
   후보가 생길 수 있다는 invariant도 통합 평가 회귀로 고정했다. pinned/main의
   불충분한 CALL rule 두 개에는 recursion-budget 보강 후보를 자동 생성했고 모두
   kernel-proved했다. 보강 guard도 다시 삭제·임계값 완화 mutation을 생성한다.
   완전 삭제는 필요한 조건으로 반박됐고, `1 < py_recursion_remaining`을
   `0 < py_recursion_remaining`으로 넓힌 rule-local 조건은 refinement와 nonempty
   domain-extension witness가 모두 kernel-proved됐다. 이어서 공유
   `_CHECK_RECURSION_REMAINING`의 모든 소비 rule에도 같은 numeric mutation을
   적용했다. 1-frame CALL 다섯 개는 safe-relaxation이고, init cleanup shim과 init
   frame 두 개를 전송하는 `CALL_ALLOC_AND_ENTER_INIT`은 remaining=1 반례로
   guard-necessary다. 따라서 pinned/RC1의 전역 helper 완화는 반박되고 rule-local
   variant만 추천되며, alloc/init 소비자가 없는 3.14에서는 전역 완화가 증명된다.

따라서 두 항목은 모두 설계·평가 목표에 반영돼 있다. 통합 evaluation
`9e12ebf709d8…`은 두 unseen RQ1 first-run, 세 revision의 RQ2 report, strict replay,
pinned safe-relaxation 실제 A/B를 현재 implementation `8c9e88b50302…`에 묶고
15개 fail-closed completion predicate를 모두 통과했다. 이 수치는 모든
specialization이나 모든 guard가 증명됐다는 뜻이 아니다. 현재 활성 연구 과제는
두 main revision의 7개 `unsupported-pattern`, 36개 `open-obligation`, pinned의 22개
`open-obligation`을 새 action/effect/construction adapter와 더 강한 C-level contract로
줄이는 것이다. 이 도구의 연구 목적은 CPython 버그 수를 세는 것이 아니라 guard의
충분성·필요성·일반화 가능성을 fail-closed로 분류해 specialization 품질을 높이는
것이다. `_PUSH_FRAME`/`_CREATE_INIT_FRAME`의 recursion-counter effect는 이제
CPython C uop 본문의 직접 counter access에서 자동 추출하며, ProofPlan의 extracted
`macro_parts`와 결합해 transfer depth를 계산한다. 남은 trusted boundary는
cases-generator tokenization과 fail-closed direct-counter-access recognizer이고,
per-uop semantic effect catalog는 더 이상 사용하지 않는다.

proof-to-runtime 연결은 pinned 3.15.0b4의 maximal proved `safe-relaxation`
**21/21**까지 확장됐다. 각 mutation은 논리 proof, reviewed source lowering/trusted
contract, generated-case provenance, 독립 `--enable-pystats` executable과 runtime
observation에 묶인다. `TO_BOOL_INT` 1개, compact-int subclass 5개, rule-local recursion
threshold 5개, method descriptor subtype 4개, dynamic NON_PY routing 5개,
`CALL_LIST_APPEND` 1개다. 전체 generate/check aggregate가 현재 evaluator hash
`8c9e88b50302…`로 21개 artifact를 재생성·strict replay했다.

이 결과는 “safe relaxation”과 “채택할 optimization”을 의도적으로 분리한다.
NON_PY routing 5개는 의미 보존과 실제 domain extension을 확인했지만 기존 Python 전용
opcode 재-specialization보다 느렸으므로 upstream 추천이 아니다. 반대로
`CALL_LIST_APPEND`의 inherited list subclass는 baseline miss에서 patched hit로 이동하고
override subclass의 사용자 코드 dispatch도 보존했으며 이번 측정에서 subclass 경로가
약 36% 빨랐다. 현재 통합 report는 21/21 의미 보존, bug claim 0, 자동 upstream
추천 0을 확인하며 성능 측정을 correctness와 별도 축으로 유지한다. 다음 활성 작업은
두 main revision의 미지원 7개와 open 36개를 줄이고, pinned open 22개의
contract/profile gap을 좁히며, extraction/compile/replay 시간과 generated LOC를
측정하는 것이다.

### 완료된 평가 마일스톤

- [x] pinned CPython 3.15.0b4의 91개 specialization을 전수 discovery하고
  91개 모두 structural template에 유일하게 대응시켰다.
- [x] pinned proof 결과를 89 `proved` + 2 kernel-checked
  `verification-failure-region`으로 분리하고 strict replay했다.
- [x] frozen verifier를 두 unseen revision에 적용해 RQ1 zero-touch 재사용률과
  fail-closed taxonomy를 보존했다.
- [x] 세 revision에서 RQ2 guard mutation을 전수 생성·분류하고 Rocq artifact와
  runtime 결과 축을 분리했다.
- [x] RQ1/RQ2 통합 평가의 기계 판정식 15개와 strict replay를 통과했다.
- [x] C uop 본문에서 recursion-counter effect를 자동 추출하고, 버전별 auxiliary와
  transitive Rocq dependency closure를 content-addressed 경로로 격리했다.
- [x] pinned maximal proved safe relaxation 21개를 proof-bound source patch와 독립
  CPython actual A/B로 전수 실행하고 하나의 aggregate strict-replay gate로 묶었다.

현재 RQ2 pinned 결과는 244개 guard conjunct에서 278개 완화 후보를 생성해
`guard-necessary` 228개, `safe-relaxation` 21개, `guard-equivalent` 7개,
`open-obligation` 22개다.
exact-and-compact guard에는 compactness 삭제, exactness 완화, 두 조건 동시 완화를
각각 생성한다. 열린 항목의 현재 원인 분류는 `profile-exclusion-gap` 14개와
`original-guard-insufficient` 8개뿐이다. 마지막 분류는
원래 guard 자체가 이미 refinement를 깨뜨리므로 그보다 약한 mutation의 최소성
결론을 금지한다.
`open-obligation`은 **안전한 평가 종료 상태**일 뿐 증명 성공이 아니다. 따라서
현재까지 완료된 것은 자동 discovery/triage와 RQ1/RQ2 평가 마일스톤이고,
guard 최소성의 대부분과 자동 증명기의 soundness 구조는 계속 연구 대상이다.
kernel이 확인한 `safe-relaxation`은 별도 `safe_generalization_recommendations`에
포함관계상 최대인 검증 후보로 기록한다. 이전 snapshot의 일곱 건은
`CALL_PY_EXACT_ARGS`의
recursion predicate 삭제, `TO_BOOL_INT`의 compactness 삭제, 네 direct integer-index
`BINARY_OP_SUBSCR_{LIST,STR,TUPLE,USTR}_INT`와 `STORE_SUBSCR_LIST_INT` index의
exactness 완화 후보이다. 이 중 CALL recursion 후보는 generic recursion-error 효과를
모델에 추가한 뒤 `guard-necessary`로 바로잡혔다. 따라서 기존 열한 후보는
`TO_BOOL_INT` 한 건, SUBSCR 계열 다섯 건, 네
`CALL_METHOD_DESCRIPTOR_{FAST,FAST_WITH_KEYWORDS,NOARGS,O}` receiver guard와
`CALL_LIST_APPEND` receiver guard다. SUBSCR
후보는 compact payload 조건을 유지하면서 exact `int`에서 `int` subclass까지
넓힌다. method-descriptor 후보는 기존 direct-call hybrid contract 아래 exact
receiver check `Py_IS_TYPE(self, method->d_type)`를 subtype check
`PyObject_TypeCheck(self, method->d_type)`로 넓힌다. list-append 후보는 3.15의
`PyList_CheckExact(self)`를 layout-compatible `PyList_Check(self)`로 넓히며, 3.14가
이미 그 일반 조건을 사용한다. 추가 네 후보는 positional/keyword
`CALL_{,KW_}NON_PY`의 Python-function 및 exact-bound-method 제외 guard를 각각
삭제한다. raw vectorcall이 `_PyFunction_Vectorcall` 또는 `method_vectorcall`을 통해
동일한 Python-call 관찰로 돌아옴을 source file hash에 묶은 trusted contract와
positive Rocq theorem으로 확인했다. 열여섯 번째 후보는
`CALL_EX_NON_PY_GENERAL`의 exact-default-Python-function 제외 guard 삭제로,
`PyObject_Call`의 Python vectorcall dispatch를 source-bound contract와 positive
Rocq theorem으로 확인했다. 여기에 1-frame CALL의 rule-local recursion threshold
완화 5개를 더한 21개가 현재 maximal proved recommendation 집합이다. 21개 모두
patched CPython A/B를 통과했지만, 그 사실만으로 upstream 제안이 되지는 않는다.
추가 `guard-equivalent` 두 건은 `SEND_GEN`의 generator/coroutine union과
`SEND_ASYNC_GEN`의 async-generator-asend exactness 완화다. 세 runtime type 모두
`Py_TPFLAGS_BASETYPE`이 없어 source universe에 proper subtype이 없다.
이 RQ2 수치는 guard report schema v11, inventory report schema v12,
ProofPlan schema v11, positive binding schema v3, extractor schema v8인 implementation
hash `8dad9d89a868…`에서 다시 생성·strict replay한 현재 snapshot이다.
pinned/3.14/3.15rc1 guard report ID는
`7a3bcb6cfe66…`/`dcefefa26274…`/`c11c852cfa8f…`이고 replay receipt ID는
`f6697e1394c6…`/`3caef11dc8e7…`/`72b77144c73f…`다. pinned/RC1은 278개 후보 중
`guard-necessary` 228개, `safe-relaxation` 21개, `guard-equivalent` 7개,
`open-obligation` 22개다. 3.14는 177개 후보 중 `guard-necessary` 150개,
`safe-relaxation` 16개, `guard-equivalent` 2개, `open-obligation` 9개다.
열린 원인은 계속 pinned/RC1 `profile-exclusion-gap` 14개와
`original-guard-insufficient` 8개, 3.14는 각각 4개와 5개뿐이다.

별도 repair-minimality lattice는 guard 전체 삭제를 pinned/RC1 2건과 3.14 1건에서
`guard-necessary`로 반박하고, `0 < py_recursion_remaining` 완화를 같은 수만큼
`safe-relaxation`으로 증명한다. guard report schema v11은 source에 이미 있는
공유 `_CHECK_RECURSION_REMAINING` 소비자도 모두 `<= 1`에서 `<= 0`으로 mutation한다.
`CallRecursionThreshold.v`의 reusable projection theorem은 remaining=1이 원래
guard에는 막히지만 relaxed guard에는 들어오는 nonempty witness임을 증명한다.
Python function/bound-method direct/general 네 rule과 `CALL_KW_PY`는 한 frame만
전송하므로 모두 safe-relaxation이다.

반면 `CALL_ALLOC_AND_ENTER_INIT`은 `_CREATE_INIT_FRAME`에서 cleanup shim을 만들며
counter를 한 번 감소시키고, 뒤의 `_PUSH_FRAME`에서 init frame 때문에 다시 한 번
감소시킨다. 따라서 remaining=1에서 generic two-frame entry는 recursion error지만
unchecked specialized transfer는 두 frame을 진행한다는 Rocq refutation이 닫힌다.
pinned/RC1의 공유 helper 전역 완화는 `refuted`, rule-local variant가 필요하다.
3.14에는 이 two-frame 소비자가 없어 기존 다섯 소비자가 모두 safe이므로 해당
revision의 전역 helper 완화는 `proved`다. 두 판정 모두 source patch·A/B 전이므로
`upstream_ready=false`다. guard report schema v11은 structural template에 depth를 하드코딩하지
않고 extractor가 보존한 macro sequence에서 `_PUSH_FRAME`과
`_CREATE_INIT_FRAME` 소비자를 찾아 1/2 transfer depth를 자동 계산한다. 누락·중복·
protocol과 맞지 않는 macro shape는 theorem adapter를 선택하지 않고 fail-closed한다.
두 uop의 counter access는 source body/statement hash와 함께 자동 추출되고,
조건부·누락·변경·예상 밖 access는 exact-set 검증에서 fail-closed한다. 남은 trusted
boundary는 CPython cases-generator tokenization과 direct-counter-access recognizer다.
최신 RQ1 immutable first-run은 implementation `dcd5ee299878…`, freeze
`8ab0db8f8330…`, evaluation `50364848d500…`/`c779afbfea9a…`다. research 집계
invariant 수정 뒤의 current implementation은 `8c9e88b50302…`, development run은
`8f725003bc7a…`, final freeze는 `f6a94779a8c3…`/`cfdf06d6effd…`이며 통합
evaluation은 `9e12ebf709d8…`다. 이전 `7c08b7378215…`와
`6570423d1c19…` 계보도 immutable 보존한다. 서로 다른 implementation snapshot의
zero-touch 결과를 합쳐 하나의 재사용률로 보고하지 않는다.

### P0 — 자동 증명 soundness 구조

- [x] production template 전체의 `template_id -> parameterized theorem` inventory를
  생성하고, 생성 artifact가 등록된 certificate/theorem marker와 Rocq dependency를
  갖지 않으면 `proved`로 승격하지 못하게 했다. 현재 structural theorem으로 이전된
  family는 exact-compact-int binary, exact-int-consuming binary, exact-float
  binary(direct/consuming), exact-value comparison(direct/consuming)이며, 나머지 양의
  template은 아직 공통 obligation-lifting theorem을 쓴다.
- [x] `TemplateCore.v`에 공통 state/outcome/observation/contextual-refinement
  interface와 conditional dispatch theorem을 정의하고, exact compact-int pilot가
  이 core의 obligation certificate도 생성하도록 연결한다.
- [x] `pure.exact-compact-int-binary.v1`을 첫 사례로 다음 의존 사슬을 구현한다.

  ```text
  template soundness theorem
    -> source/contract side-condition certificate
    -> rule-local instantiation theorem
    -> CRIS/Rocq kernel artifact
  ```

- [x] 위 의존 사슬과 각 hash를 ProofPlan/report/strict replay가 검증하게 한다.
  report의 content-addressed `template_soundness` inventory가 theorem source hash,
  certificate kind, 생성 marker와 kernel dependency artifact를 기록한다.
- [x] 한 template의 theorem·certificate·observation을 변조했을 때 소비 rule만
  fail-closed하고 sibling rule은 영향을 받지 않는 회귀를 추가한다.
- [x] `pure.exact-float-{binary,consuming-binary}.v1`을 두 번째 arithmetic
  structural family로 이전했다. 추출된 operation/generic/helper/guard/specialized와
  helper contract·generic agreement를 `ExactFloatBinaryTemplate.Instance`로 묶고,
  공통 guard sufficiency/refinement/deopt/conditional-dispatch theorem을 재사용한다.
  generated semantics record는 source-binding validator가 각 필드를 독립 확인할 수
  있도록 명시적으로 유지한다.
- [x] `Python/bytecodes.c`의 fast-action uop에 명시된 `assert(...)`를 자동 추출해
  typed `ActionPrecondition` IR로 보존하고, guard-sufficiency의 우변을 수동 작성하는
  범위를 줄인다. 첫 pilot는 `_BINARY_OP_ADD_INT`의
  `PyLong_CheckExact(left_o)`, `PyLong_CheckExact(right_o)`,
  `_PyLong_BothAreCompact(left_o, right_o)`로 한다. local alias
  (`left_o = PyStackRef_AsPyObjectBorrow(left)`)를 logical/physical stack offset까지
  역추적하고, predicate 의미 매핑 뒤 source-derived runtime guard가 추출된 action
  precondition을 함의하는 Rocq side condition을 생성한다. assert 삭제·predicate
  변경·alias 변경·새 assert 추가 mutation은 기존 proof를 fail-closed해야 한다.
  이 IR은 **명시된 assertion의 전제만** 나타내며, helper 내부나 소스에 적히지 않은
  암묵적 precondition의 완전한 추론으로 간주하지 않는다. 그런 전제는 계속 별도
  C 검증 또는 명시적 trusted contract로 남긴다. pilot은 add에 더해 같은
  compact-int template을 쓰는 multiply/subtract까지 재생성·kernel-check되었다.
- [ ] pilot 통과 뒤 91개 production rule의 모든 template family로 확장한다.
  공통 obligation-lifting만 쓰는 family를 구조별 parameterized theorem으로 순차
  이전하는 작업을 포함한다.

완료 조건: 모든 `proof_status=proved`가 공통 parameterized theorem의 유효한
인스턴스임을 report와 Rocq dependency closure에서 역추적할 수 있어야 한다.

### P1 — guard 분석의 결론적 coverage 확대

- [x] 남은 86개 `open-obligation`을 template family와 원인별로 분해한다. 현재 pinned
  matrix는 `trusted-contract-gap` 19, `mutation-template-gap` 40,
  `model-effect-gap` 14, `profile-exclusion-gap` 13이며 report validator가 합계와
  개별 mutation을 재계산한다.
- [x] 안전성이 kernel로 증명된 완화 후보들 사이의 atom 포함관계를 계산해,
  결합의 안전성을 임의로 가정하지 않고 conjunct별 최대 검증 일반화 조건을
  보고한다. recommendation과 rank/atom 변조도 validator가 재계산해 거부한다.
- [x] `LOAD_ATTR_WITH_HINT`/class/callable family의 dict/type version,
  descriptor routing, layout/invalidation guard까지 hybrid coverage를 확장한다.
- [x] `LOAD_ATTR_INSTANCE_VALUE`의 type-version/inline-valid/non-null과
  `LOAD_ATTR_SLOT`의 type-version/non-null 삭제 다섯 건에 대해, 삭제된 guard는
  통과하지만 원래 guard는 실패하고 fast/generic 관찰이 달라지는 Rocq negative
  witness adapter를 추가했다. opcode rename 뒤에도 structural template binding으로
  같은 adapter를 선택하며, validator는 mutation/claim/theorem/source 결합을
  재계산한다. source NSIR의 predicate는 raw `EXIT_IF`/`DEOPT_IF` 탈출 조건임을
  명시하고, guard 삭제는 `exit_condition=false`로 정규화해 항상 deopt하는
  반대 의미의 vacuous proof를 막는다.
- [x] `LOAD_ATTR_CLASS`와 `LOAD_ATTR_CLASS_WITH_METACLASS_CHECK`의 class
  type-version 삭제 두 건을 template의 class-kind binding으로 구분하고, 남은
  exact-class/metaclass guard는 통과하지만 stale class cache와 generic dynamic
  lookup의 관찰이 달라지는 Rocq negative witness로 닫았다.
- [x] 위 두 class specialization의 `PyType_Check(owner)` 삭제 두 건을
  `PyTypeObject` physical precondition 위반 witness로 닫았다. non-class owner에서
  generic은 정상적인 `AttributeError`를 내지만, unchecked class-cache projection은
  내부 invariant 밖이므로 unsafe C cast를 실행하지 않고 Rocq에서만 차이를 증명한다.
  class adapter 라우팅도 family/value-domain/class-kind binding으로 일반화해 3.14의
  다른 template ID에서 owner-type 두 건과 기존 class/metaclass-version 세 건을
  rule별 코드 수정 없이 함께 재사용했다.
- [x] `LOAD_ATTR_MODULE`의 getattro routing, dict keys-version, cached-value non-null
  guard 삭제 세 건을 Rocq negative witness로 닫았다. `Py_TYPE(...)->tp_getattro`
  predicate를 exact-type guard로 잘못 분류하던 mutation grammar도 routing predicate로
  수정해 의미 없는 `PyObject_TypeCheck(...)->tp_getattro` 후보 생성을 막았다.
- [x] `LOAD_ATTR_WITH_HINT`의 type-version, dict non-null, hint bounds, unicode
  entry-layout, cached key identity, cached value non-null 삭제 여섯 건을 C guard 평가
  순서와 unchecked physical projection을 표현하는 typed Rocq witness로 닫았다.
- [x] 다섯 `LOAD_ATTR_{METHOD,NONDESCRIPTOR}_*` variant의 type-version 5건,
  inline-valid 2건, keys-version 2건, lazy-dict absence 1건을 method-kind와
  removed-guard로 매개변수화한 공통 Rocq negative witness generator로 닫았다.
- [x] `LOAD_ATTR_PROPERTY`와 `LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN`의 type-version,
  stack-space, PEP 523, function-version 삭제 여덟 건을 callable-kind 기반 Rocq
  witness로 닫았다. generic model은 hook event와 live function arity/type-error를
  관찰하며, 원래 positive refinement도 이 효과를 포함한 채 kernel check를 통과한다.
- [x] exact-float ADD/MULTIPLY/SUBTRACT의 좌·우 `PyFloat_CheckExact`를
  `PyFloat_Check`로 완화하는 여섯 후보를 operation/side 기반 공통 adapter로 닫았다.
  float subclass의 direct/reflected operator가 반환하는 값과 payload만 계산하는 fast
  projection의 차이를 Rocq negative witness와 Python model projection에서 각각
  확인한다. 동일 adapter는 3.15 direct-uop와 3.14 consuming helper-call template에
  구조적으로 재사용된다.
- [x] exact-compact-int ADD/MULTIPLY/SUBTRACT의 좌·우 compactness 삭제 여섯 후보를
  `_PyCompactLong_*`의 명시적 physical precondition witness로 닫았다. 완화 guard가
  non-compact exact int를 허용하면 C helper의 `_PyLong_BothAreCompact` assertion과
  `_PyLong_CompactValue` precondition에 도달하므로 안전한 일반화가 아니다. unsafe C
  실행을 강제하지 않고 runtime은 `not-assessed`로 유지한다.
- [x] exact dict/set membership과 plain/in-place unicode add의 exact-type→subclass
  완화 여섯 후보를 container/operation/side binding 기반 structural adapter로 닫았다.
  generic protocol의 `__contains__`/`__add__`/`__radd__`/`__iadd__` dispatch와 direct
  base-payload projection의 차이를 Rocq negative witness와 Python runtime projection에서
  확인했다. unicode adapter는 3.14 consuming protocol에도 그대로 재사용된다.
- [x] direct `BINARY_OP_SUBSCR`에서 container exactness, integer-index exactness와
  compactness를 분리했다. list/string/tuple의 `int` subclass index는 base integer
  payload로 같은 원소를 선택하므로 compactness를 유지한 exactness 완화 네 건을
  positive refinement로 증명했다. 반면 container subclass의 `__getitem__` dispatch
  제거 다섯 건과 non-compact index를 unchecked compact projection에 넣는 여덟 건은
  negative witness로 닫았다. 이어서 nonnegative/bounds/layout/slice-type/singleton-table
  guard 삭제 열 건도 action의 raw projection과 physical precondition을 모델링한 공통
  generator로 닫았다. dict mapping-table presence와 `mp_subscript` identity 삭제 두
  건도 custom mapping dispatch와 unchecked pointer evaluation witness로 닫았다.
  free-threaded 전용 list NULL guard 한 건만 현재 profile 밖이라 열린 상태를 유지한다.
  opcode rename과 3.14 guard dialect에서도 구조적 adapter가
  재사용된다. `Py_TYPE(x)->slot`을 exact-type 완화로 오분류하던 grammar도 v2에서
  routing-predicate deletion으로 바로잡았다.
- [x] `UNPACK_SEQUENCE_{LIST,TUPLE,TWO_TUPLE}`의 exact-type→subclass 완화 세 건과
  physical length guard 삭제 세 건을 Rocq negative witness로 닫았다. list/tuple
  subclass는 `__iter__`가 내놓는 generic 값과 inherited physical payload를 직접 읽는
  fast projection이 달라지며, Python model projection에서도 세 exactness 반례를
  관찰했다. length guard 삭제는 direct item read의 physical precondition 밖이므로
  unsafe C 실행 없이 Rocq에서 generic `ValueError`와 fast projection 차이만 확인한다.
  adapter 선택은 opcode와 concrete template ID가 아니라 `UNPACK_SEQUENCE` family,
  `sequence_container`, `sequence_arity_mode` binding을 사용해 3.14의
  `*-action-deopt.v1` dialect에도 여섯 건 모두 자동 재사용됐다. `LOCK_OBJECT` 삭제 한
  건은 free-threaded mode가 제외된 현재 profile 밖이므로 결론 없이
  `profile-exclusion-gap`으로 분리했다.
- [x] `RESUME_CHECK`와 `RESUME_CHECK_JIT`이 공유하는 eval-breaker/instrumentation-
  version guard 삭제 두 건을 구조적 Rocq negative witness로 닫았다. 남은 signal
  clock은 Emscripten signal 처리, TLBC index는 `Py_GIL_DISABLED` 전용 효과이므로
  각각 `signal-handling`/`free-threaded-mode` 제외에 귀속해 결론을 만들지 않았다.
  adapter는 opcode/template ID가 아니라 `RESUME` family, bytecode-control-state,
  resume-maintenance generic operation, control kind와 `_RESUME_CHECK` guard 역할로
  선택되며 pinned과 3.15rc1에 같은 generator가 자동 재사용된다.
- [x] `STORE_SUBSCR_DICT`의 mapping-table/assignment-slot routing 삭제 두 건과
  `STORE_SUBSCR_LIST_INT`의 compactness·exact-list·bounds 완화 네 건을 구조적
  negative witness로 닫았다. index exactness만 삭제하고 compactness를 유지하는
  후보는 모든 guard 통과 상태에 대한 positive refinement로 증명해 일곱 번째
  maximal `safe-relaxation`으로 보고한다. list lock은 free-threaded 전용 효과이므로
  `profile-exclusion-gap`으로 유지한다. alias-visible list subclass/user `__setitem__`
  효과를 모델에 추가한 뒤에도 기존 StoreSubscr CRIS contextual refinement를
  재컴파일했다.
- [x] `BINARY_OP_SUBSCR_GETITEM`의 PEP 523, heap-type, cached-function non-null,
  function-version, frame-stack-space guard 삭제 다섯 건을 Python frame-call effect
  negative witness로 닫았다. generic model에 PEP 523 hook event와 arity error를
  추가하고 기존 cache-sound CRIS refinement를 재증명했다. 같은 structural adapter는
  3.15의 frame-entry protocol과 3.14의 `*-all-deopt` dialect에 rule별 수정 없이
  재사용됐다.
- [x] direct/bound-method × exact/general Python `CALL` 네 variant의 PEP 523,
  callable/method/function shape, self-null, function-version, exact-arity,
  frame-stack-space, recursion-budget guard 삭제 24건을 하나의 structural Rocq
  negative-witness generator로 닫았다. generic Python call에 PEP 523 hook event와
  recursion error를 명시하고, bound method 내부 callable의 exact-Python-function
  조건을 physical precondition으로 분리한 뒤 기존 네 positive refinement도 다시
  증명했다. opcode와 concrete template ID를 바꾼 회귀에서도 family/value-domain/
  generic-operation/call-frame-variant 및 guard 역할만으로 같은 adapter가 선택된다.
  이 과정에서 이전 `CALL_PY_EXACT_ARGS` recursion 삭제 `safe-relaxation`은 모델이
  generic recursion error를 누락해 만든 verifier false positive임을 확인하고
  `guard-necessary`로 수정했다.
- [x] 네 `CALL_METHOD_DESCRIPTOR` variant의 열린 guard 18건을 공통 structural
  adapter로 닫았다. descriptor shape, calling convention, arity, recursion 조건
  14건은 negative witness로 `guard-necessary`임을 증명했다. receiver의 exact-type
  조건 네 건은 subtype 조건으로 완화한 positive refinement를 증명해, 단순한
  “guard가 빡빡함” 판정이 아니라 `PyObject_TypeCheck(self, method->d_type)`라는
  구체적인 최대 검증 조건을 recommendation으로 생성한다. 같은 adapter는 3.15의
  split-guard direct protocol과 3.14의 action-inline consuming protocol에 rule별
  등록 없이 재사용된다.
- [x] observable fixed-purpose `CALL_BUILTIN_CLASS`, `CALL_ISINSTANCE`,
  `CALL_LIST_APPEND`의 열린 guard 8건을 의미별로 분리했다. callable type/vectorcall,
  call layout, callable identity, self presence 여섯 건은 negative witness로 필수임을
  증명했다. 3.15 list receiver exactness는 `PyList_Check`까지 넓힌 positive theorem으로
  열한 번째 안전 일반화가 됐고, 3.14에서는 이미 같은 일반 조건을 사용하므로 그
  조건 자체를 삭제한 반례가 자동 선택된다. list lock 한 건은 free-threaded 제외
  범위라 결론 없이 `profile-exclusion-gap`으로 유지한다.
- [x] exact builtin class one-argument `CALL_{STR,TUPLE,TYPE}_1`의 self-null과
  callable-identity guard 삭제 여섯 건을 kind/guard-role 기반 공통 structural
  adapter로 닫았다. self-null 삭제는 generic two-argument builtin call의
  `TypeError`와 fixed one-argument helper 결과가 다르고, callable identity 삭제는
  교체된 callable의 generic 결과와 고정된 `str`/`tuple`/`type` helper 결과가
  달라지는 Rocq negative witness를 생성한다. 세 kind 모두 Python runtime model
  projection에서도 차이를 관찰했고, opcode별 증명 등록 없이 pinned과 3.15rc1에
  같은 adapter가 재사용됐다.
- [x] fixed-purpose native one-argument `CALL_BUILTIN_O`/`CALL_LEN`의 열린 guard
  여섯 건을 structural adapter로 닫았다. calling convention, arity, recursion,
  null-self, callable identity 다섯 건은 generic exception/return과 unchecked fixed
  helper 결과가 달라지는 Rocq negative witness로 `guard-necessary`임을 증명했다.
  `PyCFunction_CheckExact`를 `PyCFunction_Check`로 넓히는 한 건은 retained `METH_O`
  영역에서 유일한 built-in subtype `PyCMethod_Type`이 들어올 수 없음을
  `Include/methodobject.h`와 `Objects/methodobject.c`의 commit/file hash에 묶어
  `guard-equivalent`로 판정했다. 새 commit에는 이 계약을 적용하지 않으며, 최적화
  recommendation에도 포함하지 않는다.
- [x] exact-C-function `CALL_BUILTIN_FAST`와
  `CALL_BUILTIN_FAST_WITH_KEYWORDS`의 exactness/calling-convention guard 네 건을
  공통 structural adapter로 닫았다. flags 삭제 두 건은 wrong-signature direct C
  helper projection과 generic vectorcall이 달라지는 `guard-necessary` witness다.
  exactness 두 건은 retained `METH_FASTCALL` 또는
  `METH_FASTCALL | METH_KEYWORDS` 아래 `PyCMethod_Type`의 extra `METH_METHOD` flag
  때문에 source domain이 늘지 않음을 source-bound contract와 Rocq equivalence로
  증명해 `guard-equivalent`로 분류한다. 같은 adapter/contract는 동일 source digest의
  3.14 dialect에도 재사용된다.
- [x] `CALL_NON_PY_GENERAL`과 `CALL_KW_NON_PY`의 Python-function/exact-bound-method
  제외 guard 네 건을 공통 positive adapter로 닫았다. raw vectorcall의 exact Python
  function과 bound method 경로를 opaque external call로 잘못 관찰하지 않고,
  `_PyFunction_Vectorcall`/`_PyEval_Vector` 및
  `method_vectorcall`/`_PyObject_VectorcallPrepend`를 거쳐 generic Python call과 같은
  return/exception/PEP-523/recursion 관찰을 만든다는 imaginary specification을
  사용한다. 이 계약은 `Python/bytecodes.c`, `Python/ceval.c`, `Objects/call.c`,
  `Objects/classobject.c`, `Include/internal/pycore_call.h`의 commit별 전체 SHA-256에
  묶이며 unknown commit에서는 matcher가 fail-closed한다. opcode/template ID를 바꾼
  회귀와 3.14 consuming vectorcall dialect에서도 동일 adapter가 선택된다. 네 후보는
  현재 제외 범위인 refcount lifetime, tracing/profiling, signal timing을 포함하지 않는
  observation boundary 아래의 `safe-relaxation`이며, 아직 upstream 제안은 아니다.
- [x] cached allocation/init frame-entry `CALL_ALLOC_AND_ENTER_INIT`의 PEP 523,
  self-null, callable-type, type-version, recursion, combined frame-stack-space guard
  여섯 건을 parameterized `GuardComponent` model과 structural adapter로 닫았다.
  같은 모델에서 3.15 split direct protocol의 여섯 guard와 3.14 consuming protocol의
  다섯 guard를 구분하며, opcode/template ID를 바꿔도 protocol binding으로 adapter가
  재사용된다. 각 삭제는 original guard를 실패시키면서 mutated guard를 통과하고
  generic class-call completion과 cached init/cleanup completion이 달라지는
  `guard-necessary` witness를 생성한다.
- [x] original guard가 `insufficient-guard`이면 그 conjunct의 삭제·완화가
  `safe-relaxation`이나 `guard-necessary`로 승격되지 못하게 precedence gate를
  추가했다. 해당 mutation은 `original-guard-insufficient`로 남고 adapter도 실행하지
  않는다. validator는 report를 조작해 완화 결론이나 evidence를 붙여도 거부한다.
- [x] `iterator.for-iter-tagged-dispatch.v1`의 actionable open 7건 중 세 건을
  공통 structural adapter로 닫았다. `FOR_ITER_GEN`의 PEP 523 guard 삭제는 generic
  generator resume이 외부 frame hook 효과를 관찰하지만 direct-frame fast path는
  우회하는 Rocq witness로 `guard-necessary`임을 증명했다. list/tuple exact-type을
  subtype check로 완화하는 두 후보는 subtype self-iterator가 NULL marker와 사용자
  `__next__` 결과를 생산하는 반면 exact-builtin fast path는 tagged-index protocol과
  물리 payload를 전제하는 반례로 닫았고, Python model projection에서도 차이를
  관찰했다. opcode와 template ID를 바꾼 회귀에서도 family/value-domain/
  generic-operation/iterator-kind/uop 역할만으로 같은 adapter를 선택한다. 이어서
  generator/range의 exact-type→subclass 두 건은 `Py_TPFLAGS_BASETYPE`이 없는 C type
  선언을 source commit/file hash에 묶은 finality contract와 Rocq guard-equivalence
  certificate로 닫았다. proper subtype 상태가 존재하지 않으므로 이 둘은
  `safe-relaxation`이나 optimization recommendation이 아니라 `guard-equivalent`다.
  남은 두 건은 모두 free-threaded 제외 범위다.
- [x] `LOAD_GLOBAL_MODULE`과 `LOAD_GLOBAL_BUILTIN`의 세 exact-dict 완화 후보를
  dict-subclass mapping effect로 모델링했다. generic helper는 어느 namespace라도
  non-exact이면 mapping protocol을 사용하지만, 완화된 fast path는 raw dict entry를
  읽어 subclass `__getitem__`을 건너뛴다. module globals, builtin-path globals,
  builtin-path builtins를 구분한 세 Rocq negative witness와 Python projection을
  추가하고, structural family/kind/uop binding으로 adapter를 선택한다.
- [ ] 각 대상에 positive refinement와 negative witness adapter를 보강하고,
  `safe-relaxation`/`guard-necessary`로 결론 난 비율의 coverage curve를 기록한다.
- [ ] recursion·periodic exception·descriptor/user-code invocation을 typed effect로
  모델링해 단순 profile exclusion이나 문자열 contract에 숨기지 않는다.
- [ ] 현재 `safe-relaxation` 후보는 patched CPython A/B runtime 실험을 통과하기
  전까지 `optimization_candidate=true, upstream_ready=false`로 유지한다.

완료 조건: open obligation 수가 줄어드는 것뿐 아니라, 새 결론마다 source/rule/
mutation/contract/theorem hash와 Rocq kernel artifact가 있어야 하며 false acceptance는
계속 0이어야 한다.

### P1 — trusted contract와 TCB 축소

- [ ] pure-binary 12개에만 적용된 explicit contract catalog를 hybrid contract
  전체로 확장한다.
- [ ] CPython revision별 contract drift와 reviewer 재승인 절차를 구현한다.
- [ ] family별 source-derived fact와 trusted-contract-derived fact 비율을 보고한다.
- [ ] `_PyCompactLong_Add` contract를 첫 C-level 검증 후보로 삼고, 이후
  `LOAD_ATTR`의 descriptor/type/dict-version 계약으로 확장한다.

### P2 — 일반화 및 논문 평가 보강

- [x] verifier implementation hash `6570423d1c19…`를 freeze `670662ca9037…`로 먼저
  동결한 뒤에 upstream을 fetch하고, 그때 처음 선택한 untouched CPython main
  `5ffefdb10809…`에서 RQ1을 반복했다. changed 11개 중 2개를 zero-touch
  kernel-proved하고 나머지를 원인별 fail-closed했으며, 최초 evaluation
  `be0faf895755…`와 replay receipt `89fda99581d7…`를 보존했다. 과거 freeze를 현재
  결과로 덮어쓰지 않으며, 통합 evaluation의 current-verifier check도 유지한다.
- [x] UNPACK 및 class-owner guard adapter까지 포함한 current development hash
  `7c08b7378215…`를 immutable freeze `e485e7b3c53b…`로 먼저 동결했다. 그 뒤 main
  tip이 이미 관찰한 revision과 같아 사전에 고정한 fallback인 official 3.15 branch를
  fetch했고, untouched `10c48a935988…`에서 RQ1 zero-touch 평가를 반복했다. 91/91
  discovery/unique match, 89 unchanged proof 재생, changed 두 CALL rule의 2개
  verification-failure-region, changed/new `0/2` proof와 automatic triage `91/91`을
  얻었다. evaluation `3728e52b4a0d…`, triage policy `7dcd18dafd76…`, strict replay
  `50e6903f783d…`가 통과했고 registry/hash 변화는 없었다. 이전 `6570423d1c19…`
  평가 계보와 결과를 합치거나 덮어쓰지 않는다.
- [x] 이미 관찰된 CPython 3.16.0a0 commit `1d90627f…`의 최초
  `template-assisted` 진단을 보존했다. 당시 91/91 discovery/report, unchanged
  62개 재증명, changed 29개 assisted proof `0/29`였고 이를 zero-touch 성공으로
  세지 않는다.
- [x] 위 source/evidence drift를 별도 adaptation lineage로 처리했다. 이동한
  `type_modified_unlocked`, 변경된 compiler fragment와 type-cache result protocol을
  추출하고, 3.16의 `insert_split_key`가 shared keys owning type을 invalidation하는
  source edge를 요구해 keys-version guard가 사라진
  `LOAD_ATTR_{METHOD,NONDESCRIPTOR}_WITH_VALUES` 두 rule을 기존 LOAD_ATTR refinement
  theorem으로 kernel-proved했다. 최종 전체 결과는 91 extraction-ok, 84 unique,
  7 unsupported, 82 proved, 2 verification-failure-region, 7 not-run이다. 현재
  development와 비교한 changed 11개 중 assisted proved는 `2/11`이며, 이미 본
  source에 대한 adaptation이므로 zero-touch로 세지 않는다.
- [x] 누적 content-addressed Rocq 파일 때문에 `_CoqProject` 생성이 OS `ARG_MAX`를
  넘긴 최초 실패를 immutable evaluation으로 보존하고, GNU Make `file` 함수로
  preamble과 각 theory를 직접 기록하는 infrastructure-assisted child lineage에서
  전체 evaluation/check/triage-complete/strict replay를 통과했다. template/contract
  registry는 이 수정에서 바뀌지 않았다.
- [x] implementation `dcd5ee299878…`를 먼저 freeze한 뒤 fetch한 untouched main
  `8ed1479619a3…`/`998b89020456…`에서 독립 zero-touch 평가를 수행했다. 두 revision
  모두 changed/new 11개 중 2개를 기존 증명으로 kernel-proved하고, 2개 failure
  region과 7개 unsupported를 fail-closed했다. 최초 결과 뒤 발견한 research 집계
  invariant 오류는 proof template/contract와 분리해 변경 파일 두 개의 assisted
  lineage로 기록했다. current `8c9e88b50302…`에서 pinned와 두 main의 guard
  278/241/241개 후보, 21개 pinned A/B, 모든 strict replay를 다시 생성해 통합
  evaluation `9e12ebf709d8…`의 15개 completion predicate를 통과했다.
- [ ] 남은 7개 `unsupported-pattern`의 action/effect/construction adapter를 추가하고,
  `CALL_EX_PY`와 `CALL_KW_BOUND_METHOD`의 두 kernel-checked failure region은 source
  reachability/runtime 축과 분리한 채 유지한다.
- [x] 위 진단에 맞춰 extractor/template를 보강한 당시 verifier를 먼저 동결한 뒤,
  그 이후에 fetch한 untouched CPython main `3e12d549…`에서 진짜 RQ1 zero-touch
  평가를 수행했다. changed 11개 중 기존 template/contract 수정 없이 WITH_VALUES
  두 rule을 kernel-proved(`2/11`)했고, 두 CALL rule은 verification-failure-region,
  일곱 rule은 unsupported-pattern으로 fail-closed했다. 상세 lineage와 ID는 55번에
  기록한다.
- [ ] extraction, plan/code generation, Rocq compile, strict replay 시간과 generated
  LOC를 측정한다.
- [ ] 모든 ProofPlan의 golden/assumption-set 회귀와 positive compile-failure/timeout
  fail-closed 회귀를 완성한다.
- [ ] 재현 가능한 container/opam lock/CI 및 CRIS submodule의 HTTPS 접근 경로를
  정리한다.

### P3 — 모델 범위 확장

- [ ] error outcome과 exceptional stack protocol을 공통 TemplateCore에 포함한다.
- [ ] cache producer/consumer join과 type/function/dict invalidation을 공통 typed
  side condition으로 일반화한다.
- [ ] bounded counterexample search는 후보 생성기로만 사용하고 최종 witness는
  Rocq kernel이 검사하도록 도구와 신뢰 경계를 결정한다.
- [ ] 동일 source call이 여러 bytecode offset에 복제되는 경우 각 adaptive cache
  installation identity를 독립적으로 추적한다.

### 다음 작업 묶음

다음 구현은 공통 obligation-lifting에 남아 있는 template family를 구조별
parameterized theorem으로 옮기는 작업과, P1의 guard/effect adapter 확대로 이어간다.
exact compact-int와 exact-float binary의 parameterized theorem은 각각 ADD/MULTIPLY/
SUBTRACT 세 rule에서 rule-local certificate와 kernel dependency까지 연결됐다.
3.14의 exact-int-consuming ADD/MULTIPLY/SUBTRACT도 compactness를 가정하지 않는 별도
structural theorem에 연결됐고,
content-addressed report와 consumer-local 변조 isolation 회귀가 이를 검증한다.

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
| `guard-equivalent` | source-bound contract 아래 원래/완화 guard 동치 theorem이 kernel 통과 | syntactic 완화의 추가 상태가 비어 있어 최적화 추천 아님 |
| `guard-necessary` | `G_without_gi /\ ~G` 영역의 부정 witness가 kernel 통과 | 해당 완화가 의미를 깨뜨림 |
| `insufficient-guard` | 원래 `G` 영역의 부정 witness가 kernel 통과 | 실제 guard가 느슨할 가능성 |
| `open-obligation` | 양의 theorem과 부정 witness 모두 없음 | solver/model/contract 부족, 결론 금지 |
| `unsupported-mutation` | guard를 sound NSIR mutation으로 만들지 못함 | extractor/guard DSL 확장 필요 |

판정 우선순위는 original guard 충분성 검사가 mutation 최소성 검사보다 앞선다.
original이 `insufficient-guard`이면 모든 약한 mutation은
`open-obligation + original-guard-insufficient`로 지배되며 `safe-relaxation` 또는
`guard-necessary` 추천을 만들지 않는다. 먼저 original guard를 보강한 새 rule을
정의·증명한 뒤 그 보강 guard에 대해 최소성 분석을 다시 시작해야 한다.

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
- [x] 모든 지원 guard를 `safe-relaxation`, `guard-equivalent`, `guard-necessary`,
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
- [x] 모든 `proved` rule에 `template theorem -> instantiation certificate ->
  rule-local theorem -> kernel artifact` dependency가 report로 남는다.
- [x] generator가 theorem의 결론이나 observation을 바꿔도 binding validator 또는
  kernel dependency validator가 `proved` 전에 거부한다.
- [x] 한 capability의 generated construction/proof를 제거하거나 변조해도 이를
  소비하지 않는 sibling rule의 kernel proof는 계속 성공한다.
- [x] opcode 이름을 바꾼 동형 rule은 같은 structural template binding을 사용하고,
  의미 있는 guard/action/effect 변화는 같은 template로 조용히 수락되지 않는다.
  공통 parameterized theorem reference까지 같음을 보장하는 작업은 P0에 남아 있다.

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
- [x] template 요구보다 과도하게 강한 계약 경고. 현재 explicit catalog가 있는
  pure-binary 범위에서 typed precondition 차이를 warning으로 보고한다.
- [ ] CPython revision 변경 시 재승인/drift check
- [x] 같은 helper에 충돌하는 계약 검출. 독립 report lint는 동일
  `source_contract`/semantic boundary의 profile 충돌, 동일 `contract_id`의
  boundary/profile 충돌, 겹치는 typed precondition 아래의 모순된 postcondition을
  거부한다. hybrid contract의 typed catalog 이전은 별도 미완성이다.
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
- [x] 이 항목은 91-rule structural template inventory와 legacy shadow-oracle
  격리로 대체했다. name-based `ROCQ_BACKENDS` 자체의 code-size 측정은 더 이상
  production 목표가 아니다.
- [x] 기존 `make check-cpython-specializations`를 자동 증명기 회귀 oracle로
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
- [x] guard, stack, action, outcome/effect, cache provenance 정규화를 구현한다.
- [x] production matcher/fingerprint를 NSIR 소비자로 전환했다. 기존
  `PatternSignature`는 legacy/development report용으로만 남긴다.
- [x] opcode/uop/stack-variable alpha-renaming fixture를 추가한다.
- [x] exact type와 subclass guard가 다르게 판정되는지 검사한다.
- [x] 정규화 전후 source span 역추적 테스트를 추가한다.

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
- [x] opcode 이름 match를 정적 lint로 금지한다.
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

- [x] 기존 `_generate_int_binary`를 `pure.exact_binary.v1` template로 옮긴다.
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
- [x] 나머지 순수 template family를 같은 방식으로 이전한다.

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

- [x] IR -> NSIR 정규화
- [x] fingerprint alpha-renaming 불변성
- [x] guard order/effect order 보존
- [x] stack symbolic offset 계산
- [x] template unification과 parameter substitution
- [x] specificity와 ambiguity 판정
- [x] contract lint와 provenance validation
- [x] ProofPlan deterministic serialization

### Golden/integration tests

- [x] pinned CPython 전체 91개 추출 및 discovery/report drift check
- [ ] 모든 generated ProofPlan golden check
- [x] 현재 template-covered 91개의 generated Rocq artifact compile
- [x] 양의 refinement theorem 89개와 부정 witness 2개의 kernel check
- [x] 기존 proof 축 89/2/0과 trust 축 status parity
- [x] assumptions 출력의 예상 contract 집합 비교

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
- [x] CALL recursion guard 삭제: 구체적 zero-budget witness가 kernel-check된 경우에만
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

- [x] `ROCQ_BACKENDS`를 generator function별로 역그룹화한 inventory 생성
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

- [x] NSIR을 source-fidelity specialization IR과 분리된 versioned artifact로 둔다.
- [ ] contract 승인 절차와 reviewer 역할을 정한다.
- [x] 현재 schema에서는 typed numeric specificity와 unique-maximal 판정을 matcher
  코드에 둔다. 향후 선언형 partial order 전환은 필요성이 확인될 때 별도 제안한다.
- [ ] bounded counterexample search의 도구와 trusted boundary를 정한다. 탐색기는
  후보만 만들고 최종 witness는 Rocq가 검사해야 한다.
- [x] 현재 proof profile은 공통 observation boundary ID를 사용하고 family별
  observable payload를 binding한다. typed effect 일반화는 P1/P3의 별도 구현 과제다.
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
    회귀도 274/274가 통과했다. pure-binary catalog에서는 typed pre/postcondition을
    이용한 과강도 warning과 논리 충돌 거부까지 구현했다. 남은 contract 과제는
    hybrid 계약의 explicit typed catalog 이전과 revision별 reviewer 재승인이다.
50. [x] 당시 동결한 verifier의 RQ1/RQ2 통합 평가와 fail-closed strict replay를
    고정했다. 아래 수치와 ID는 이후 verifier 확장으로 덮어쓰지 않는 역사적
    first-run artifact다.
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
      272 generalization candidate를 전수 보고해 coverage `1.0`을 유지했다. 결론은
      `3 guard-necessary + 1 safe-relaxation + 268 open-obligation`이며 false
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
51. [x] 현재 verifier에서 `LOAD_ATTR_INSTANCE_VALUE`와 `LOAD_ATTR_SLOT` guard
    refutation coverage를 확장했다. pinned 3.15.0b4와 RC1은 각각
    `8 guard-necessary + 1 safe-relaxation + 263 open-obligation`이며, 기존 대비
    다섯 개 open obligation을 kernel 결론으로 닫았다. 새 결론은 instance-value의
    type-version/inline-valid/non-null과 object-slot의 type-version/non-null 삭제다.
    3.14 report는 대상 structural adapter가 없어 `172 open-obligation`을 유지한다.
    proof implementation hash는 `c9a35ff1406e…`, pinned/3.14/RC1 report ID는 각각
    `1226d2c3eb5e…`, `7d810273fab7…`, `eda637987254…`, strict replay receipt ID는
    `f074e0f63207…`, `ea78b0df68c8…`, `f4aca464f396…`다. 세 report의 generate/check/
    replay/check-result와 9개 adapter kernel compile 회귀가 통과했다. 이 확장으로
    verifier hash가 바뀌었으므로 RQ1의 다음 유효 평가는 이 구현을 새로 freeze한 뒤
    나온 untouched CPython revision에서 수행해야 한다. 전체 specialization 회귀도
    419/419가 901.896초에 통과했다.
52. [x] 현재 registry의 경계를 확인하기 위해, 이전 first-run에서 이미 관찰된
    CPython 3.16.0a0 commit `1d90627f1660…`을 `template-assisted` lineage로
    재평가했다. 91개를 모두 발견·보고했고, unchanged 62개는 기존 template과
    theorem dependency를 재사용해 kernel `proved`가 됐다. changed 29개는
    `25 extraction-failure + 3 unsupported-pattern + 1
    verification-failure-region`으로 분류돼 assisted proved는 `0/29`다. 25개
    extraction failure는 주로 이동한 `type_modified_unlocked` 정의와 변경된 await
    compiler fragment에 대한 source evidence drift이고, 세 unsupported rule은
    `BINARY_OP_SUBSCR_GETITEM`, `FOR_ITER_GEN`, `TO_BOOL_ALWAYS_TRUE`다.
    `CALL_EX_PY` 한 건만 기존 negative-witness template로 kernel refutation을
    재확인했다. evaluation/report run/triage/replay ID는 각각
    `f2259207ca69…`, `0b7fae44263a…`, `626179e4983e…`, `54bdab71360a…`이며,
    evaluation byte-for-byte check, triage-complete policy, strict replay와
    replay-result check가 통과했다. 이 실행은 source를 이미 본 뒤 만든
    `template-assisted` 진단이므로 현재 verifier의 RQ1 zero-touch 성공으로 세지
    않는다.
53. [x] 3.16 source protocol drift와 shared-key invalidation을 명시적으로 지원한 뒤
    전체 kernel evaluation을 새 immutable lineage에서 완료했다.
    `_PyType_Modified` helper 이동과 type-cache result protocol, compiler fragment
    변화를 revision별 evidence로 추출하고, `Objects/dictobject.c::insert_split_key`가
    `_PyDictKeys_AsSharedKeys(keys)`의 `dsk_owning_type`에 type invalidator를 호출한다는
    정확한 source edge를 추가했다. 이 edge가 없거나 호출이 변조되면 해당
    WITH_VALUES evidence만 fail-closed한다. 이를 이용해 3.16에서 keys-version cache와
    guard가 제거된 `LOAD_ATTR_METHOD_WITH_VALUES`와
    `LOAD_ATTR_NONDESCRIPTOR_WITH_VALUES`를 type-version-only variant로 정규화하고,
    기존 `LoadAttrMethod.v` refinement 구조의 새 kind를 instantiation했다.

    전체 3.16 결과는 `91 extraction-ok`, `84 unique + 7 unsupported`, `82 proved +
    2 verification-failure-region + 7 not-run`이다. current development와 비교한
    changed 11개 중 위 두 WITH_VALUES rule이 assisted proved(`2/11`)이고,
    `CALL_EX_PY`와 `CALL_KW_BOUND_METHOD`는 기존 부정 witness로 닫혔다. 남은 7개
    unsupported는 `BINARY_OP_SUBSCR_GETITEM`, `CALL_BOUND_METHOD_EXACT_ARGS`,
    `CALL_PY_EXACT_ARGS`, `FOR_ITER_GEN`, `LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN`,
    `LOAD_ATTR_PROPERTY`, `SEND_GEN`이다.

    최초 full run은 누적 content-addressed `.v` 목록을 shell `echo` argv로 전달하다
    OS `ARG_MAX`에서 중단됐고 evaluation `bfb0a710…`에 pipeline-failure로 보존했다.
    Makefile preamble과 각 theory를 GNU Make `file` 함수로 직접 쓰게 수정하고 2 MB가
    넘는 synthetic inventory 회귀를 추가했다. template/contract registry가 동일한
    infrastructure-assisted child freeze `66f99009…`에서 evaluation `49099c7d…`,
    run `9d196c2c…`, triage policy `e5f19b4c…`, strict replay `142befda…`가 모두
    통과했다. implementation hash는 `fa59d0eb8fc1…`이다. 이 결과는 changed rule에서
    기존 theorem dependency를 재사용할 수 있음을 보여주지만, source를 이미 본 뒤의
    assisted lineage이므로 RQ1의 새 zero-touch 표본으로 소급하지 않는다.
54. [x] 위 infrastructure 수정으로 implementation hash가 바뀐 뒤 RQ2 세 revision
    report와 strict replay receipt를 현재 hash `fa59d0eb8fc1…`로 다시 생성·검사했다.
    pinned 3.15.0b4는 244 conjunct/272 mutation에서 `8 guard-necessary + 1
    safe-relaxation + 263 open-obligation`, 3.14는 172 mutation 전부
    open-obligation, RC1은 pinned와 같은 272개 분류를 유지한다. report ID는 각각
    `f16b19f915d0…`, `018b459d7cb1…`, `f02177846428…`, replay receipt ID는
    `e3c682bab054…`, `f4e667e9080d…`, `c7d534029478…`이며 generate/check/replay/
    check-result가 모두 통과했다. 새 shared-key/ARG_MAX 회귀를 포함한 전체 Python
    suite도 424/424가 943.870초에 통과했다.
55. [x] current verifier를 freeze `92b26bea7fd9…`로 먼저 동결하고, 그 뒤 공식
    CPython main을 fetch해 commit `3e12d5492381…`(3.16.0a0)을 별도 detached
    worktree에서 처음 관찰하는 RQ1 zero-touch 평가로 실행했다. registry drift는
    없었고 evaluation `a743ec795453…`, run `04748fb2ae4c…`가 `91/91 extraction-ok`,
    `84 unique + 7 unsupported`, `82 proved + 2 verification-failure-region + 7
    not-run`을 보고했다. development 대비 changed 11개 중
    `LOAD_ATTR_METHOD_WITH_VALUES`와 `LOAD_ATTR_NONDESCRIPTOR_WITH_VALUES` 두 개가
    기존 theorem/contract만으로 자동 증명되어 zero-touch proof rate는 `2/11`
    (`18.18%`)이다. `CALL_EX_PY`, `CALL_KW_BOUND_METHOD`는 기존 부정 witness로
    verification-failure-region에 남았고, 나머지 일곱 changed rule은
    `BINARY_OP_SUBSCR_GETITEM`, `CALL_BOUND_METHOD_EXACT_ARGS`,
    `CALL_PY_EXACT_ARGS`, `FOR_ITER_GEN`, `LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN`,
    `LOAD_ATTR_PROPERTY`, `SEND_GEN`의 unsupported-pattern이다. evaluation `--check`,
    triage-complete result `7db88e623db1…`, strict replay/result check
    `01f256face44a…`가 모두 통과했다. 이는 1번 목표의 end-to-end 가능성을 실제
    unseen revision에서 입증하지만, 임의의 새 구조까지 전부 자동 증명한다는 뜻은
    아니다.

    최초 실행과 replay에서 `_CoqProject` writer와 별개로 `COQDIRS` 계산이 전체
    `COQTHEORIES`를 `for` 문의 argv에 다시 확장해 비치명적 `ARG_MAX` 경고를 냈다.
    보존된 zero-touch 결과 이후 이를 source-tree `find` stream으로 바꿔 argv 크기와
    무관하게 만들고 정적 회귀를 추가했다. 이 후속 infrastructure 변경은 위 frozen
    zero-touch 결과를 소급 변경하지 않는다. current pinned artifact는 새
    implementation hash `8d609d457d35…`로 즉시 복구해 run `d4a12fb95ea6…`에서
    다시 `91 unique / 89 proved / 2 verification-failure-region`을 확인했다. pinned
    RQ2 report/replay도 `a727ed51889a…`/`d6968413b867…`로 갱신했고, 244 conjunct와
    272 mutation의 `8 guard-necessary + 1 safe-relaxation + 263 open-obligation`,
    false acceptance 0을 유지한다. 다음 unseen 평가 전에는 이 current verifier를
    다시 freeze해야 한다.
56. [x] exact-compact-int guard mutation adapter를 ADD 전용에서 operation-parameterized
    family로 일반화했다. ADD/MULTIPLY/SUBTRACT 각각의 좌·우 operand에 대해
    `exact-type-to-subclass`와 `exact-and-compact-deletion`을 구분하고, 해당 완화가
    사용자 `__add__/__radd__`, `__mul__/__rmul__`, `__sub__/__rsub__` 관찰을 건너뛰는
    witness를 생성한다. 12개 adapter가 source identity와 mutation identity에 결합된
    Rocq `guard_necessary` theorem으로 kernel 통과했고 runtime projection도 같은
    divergence를 관찰했다. compactness만 제거한 6개는 `_PyCompactLong_*` trusted
    contract의 입력 범위를 벗어나므로 결론을 만들지 않고 `trusted-contract-gap`으로
    유지한다.

    pinned 3.15 report는 244 conjunct/272 mutation에서 `18 guard-necessary + 1
    safe-relaxation + 253 open-obligation`으로 개선됐고 false acceptance는 0이다.
    open 원인은 `trusted-contract-gap 93 + mutation-template-gap 98 +
    model-effect-gap 62`다. report/replay ID는 `12f8f02273ce…`/
    `0d21c436ad48…`, current inventory run은 `4622226920a5…`다. generate/check와
    strict replay/check-result가 모두 통과했다.

    이 과정에서 runtime witness `.py` 생성물이 전역 proof implementation hash에
    다시 입력되어 최초 실행이 직전 inventory를 stale하게 만드는 순환성을 찾았다.
    Python implementation hash에서 `generated/`와 기존의 test/cache를 제외하고,
    생성 Python/Rocq/artifact 변경에는 hash가 안정적이되 실제 analyzer/Rocq source
    변경에는 달라지는 회귀를 추가했다. 최종 inventory와 guard report는 같은 안정된
    implementation hash `727881409b00…`를 사용한다.
57. [x] `load-attr.class-descriptor-cache.v1`의 class type-version guard 삭제를
    두 class specialization에 공통 적용하는 structural refutation adapter로
    구현했다. `LOAD_ATTR_CLASS`는 `ClassImmutableMetaclass`,
    `LOAD_ATTR_CLASS_WITH_METACLASS_CHECK`는 `ClassWithMetaclassCheck`라는 추출된
    template binding으로 구분하므로 opcode rename에 의존하지 않는다. witness는
    남은 exact-class guard와 필요한 metaclass-version guard를 통과하면서 class
    version만 stale하게 만들고, fast path의 cached descriptor `42`와 generic
    dynamic class lookup 결과 `99` 및 lookup event가 달라짐을 보인다. 두 생성
    `guard_necessary` theorem은 Rocq kernel을 통과했고, Python model projection도
    class attribute 변경 전 cached value와 변경 후 generic result의 차이를 관찰했다.

    pinned 결과는 244 conjunct/272 mutation에서 `20 guard-necessary + 1
    safe-relaxation + 251 open-obligation`이며 false acceptance는 0이다. open 원인은
    `trusted-contract-gap 93 + mutation-template-gap 98 + model-effect-gap 60`이다.
    inventory run은 `4c7936e9cd2f…`, guard report/replay ID는
    `61d1379f052e…`/`71c616f9fab6…`이고 세 artifact는 모두 implementation hash
    `12c549795303…`에 결합됐다. 21개 structural mutation adapter의 kernel compile을
    포함한 guard-analysis 14개 테스트와 inventory check, guard report check,
    strict replay/check-result가 모두 통과했다.
58. [x] `LOAD_ATTR_MODULE`의 세 guard를 `load-attr.versioned-direct-cache.v1`의
    `module-dict` binding으로 자동 라우팅하는 negative witness adapter로 구현했다.
    getattro routing 삭제는 사용자 getattro 결과와 cached module-dict 결과의 차이,
    keys-version 삭제는 stale index가 가리키는 값과 현재 queried name lookup의 차이,
    non-null 삭제는 삭제된 entry를 fast path가 소비하는 invariant failure와 module
    `__getattr__` 관찰의 차이를 각각 증명한다. 세 `guard_necessary` theorem과 mutation/
    source identity 결합이 Rocq kernel을 통과했고 Python model projection도 세 차이를
    모두 관찰했다.

    이때 `Py_TYPE(owner)->tp_getattro`를 단순 `Py_TYPE` 문자열 때문에
    `exact-type-to-subclass`로 분류하고 `PyObject_TypeCheck(owner)->tp_getattro`라는
    의미 없는 후보를 만들던 mutation grammar 오류를 발견했다. 이를 별도
    `routing-predicate-deletion`으로 정규화하고 회귀 테스트로 고정했다. pinned 결과는
    `23 guard-necessary + 1 safe-relaxation + 248 open-obligation`, open 원인은
    `trusted-contract-gap 92 + mutation-template-gap 97 + model-effect-gap 59`, false
    acceptance는 0이다. inventory/report/replay ID는 `87cfcec42c1a…`/
    `22d8d031684c…`/`e47f83e73713…`이며 공통 implementation hash는
    `44c0fc662e61…`다. 24개 structural adapter kernel compile을 포함한 15개 테스트와
    inventory check, report check, strict replay/check-result가 모두 통과했다.
59. [x] `LOAD_ATTR_WITH_HINT`의 여섯 물리 guard 중 현재 논리 모델이 정확히
    표현하는 type-version, cached entry key identity, cached value non-null 세 삭제만
    structural negative witness로 연결했다. type-version witness는 class에 data
    descriptor가 설치된 뒤 stale instance-dict 값을 읽는 차이, key-identity witness는
    stale hint가 다른 key의 값을 읽는 차이, non-null witness는 삭제된 entry 소비와
    generic user lookup 관찰의 차이를 보인다. 세 theorem과 Python model projection이
    모두 divergence를 확인했다.

    dict-null과 hint-bounds 삭제는 해당 check 직후의 포인터 역참조를 표현하는 memory
    safety semantics가 없고, unicode key-kind 삭제는 모델 필드가 없으므로 adapter를
    만들지 않았다. 회귀 테스트가 이 세 건을 계속 open으로 유지해 논리 모델보다
    강한 결론을 내리지 못하게 한다. pinned 결과는 `26 guard-necessary + 1
    safe-relaxation + 245 open-obligation`, open 원인은 `trusted-contract-gap 92 +
    mutation-template-gap 97 + model-effect-gap 56`, false acceptance는 0이다.
    inventory/report/replay ID는 `5301439b404c…`/`ecf5131c68e9…`/
    `92440b23bc2a…`, 공통 implementation hash는 `45c44ed22de0…`다. 27개 structural
    adapter kernel compile을 포함한 16개 테스트와 inventory/report check,
    strict replay/check-result가 모두 통과했다.
60. [x] `load-attr.method-descriptor-cache.v1`의 다섯 pinned specialization과 10개
    guard mutation을 opcode별 증명 복제 없이 하나의 parameterized adapter로 닫았다.
    추출된 `load_attr_method_kind`가 `MethodWithValues`, `MethodNoDict`,
    `MethodLazyDict`, `NondescriptorWithValues`, `NondescriptorNoDict`를 선택하고,
    removed-guard 매개변수가 type-version, inline-valid, keys-version,
    lazy-dict-absence witness 상태를 구성한다. type-version 변화는 새 descriptor/user
    lookup과 stale cached descriptor의 차이를, 나머지 layout/dict guard 변화는 새
    instance attribute가 cached non-data descriptor를 가리는 차이를 증명한다.

    10개 `guard_necessary` theorem이 Rocq kernel을 통과했고 opcode rename 뒤에도 같은
    structural binding으로 선택되며 Python model projection도 모두 divergence를
    관찰했다. pinned 결과는 `36 guard-necessary + 1 safe-relaxation + 235
    open-obligation`, open 원인은 `trusted-contract-gap 92 + mutation-template-gap 96 +
    model-effect-gap 47`, false acceptance는 0이다. inventory/report/replay ID는
    `92649e387f3f…`/`7e74c9d33071…`/`b6355b6a44be…`, 공통 implementation hash는
    `1c3112d061bb…`다. 37개 structural adapter kernel compile을 포함한 16개 테스트와
    inventory/report check, strict replay/check-result가 모두 통과했다.
61. [x] descriptor/user-code 호출을 수행하는 `LOAD_ATTR_PROPERTY`와
    `LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN`에서 현재 callable model이 직접 표현하는
    type-version과 stack-space guard 네 건을 structural refutation adapter로 닫았다.
    type-version witness는 owner type 변경 뒤 generic route가 새 property/getattribute
    함수를 호출하지만 stale cache는 이전 함수를 호출하는 result/event 차이를 보인다.
    stack-space witness는 남은 type/PEP523/function-version guard가 모두 통과하면서
    unchecked frame entry가 internal invariant에 도달하고 generic call은 정상 관찰을
    내는 차이를 보인다. 안전한 실제 stack exhaustion 재현은 만들지 않아 runtime
    상태를 `not-assessed`로 유지했고, type-version 두 건만 Python projection을
    기록했다.

    `_PyThreadState_HasStackSpace` predicate가 uop 이름의 `PROPERTY/GETATTRIBUTE` 문자열
    때문에 descriptor guard로 분류되던 grammar 오류도 `capacity-predicate-deletion`으로
    수정했다. 여섯 stack-space mutation 모두 이 typed kind로 정규화되는 회귀를
    추가했다. PEP 523 hook과 function-version 두 종류 네 건은 generic hook effect와
    live code/arity 변화가 모델에 없으므로 여전히 open이다. pinned 결과는 `40
    guard-necessary + 1 safe-relaxation + 231 open-obligation`, open 원인은
    `trusted-contract-gap 92 + mutation-template-gap 92 + model-effect-gap 47`, false
    acceptance는 0이다. inventory/report/replay ID는 `3933ed540dfb…`/
    `8347b801aa70…`/`d0b9456d921c…`, 공통 implementation hash는
    `e1cfbed334a9…`다. 41개 structural adapter kernel compile을 포함한 17개 테스트와
    inventory/report check, strict replay/check-result가 모두 통과했다.

62. [x] 위 callable family의 남은 PEP 523와 function-version guard 네 건을 typed
    generic effect와 structural Rocq refutation adapter로 닫았다. generic callable
    의미는 활성 PEP 523 hook을 `EPep523Hook` event로 관찰한 뒤 실제 property 또는
    `__getattribute__` call event를 내며, specialized direct frame entry는 hook event를
    생략한다. function-version witness는 같은 live function의 version/arity가 cache
    작성 뒤 바뀐 상태를 구성해, guard를 삭제한 fast path가 stale frame 계약으로
    정상 결과를 내지만 generic call은 arity mismatch `ETypeError`를 내는 차이를
    보인다. 원래 callable positive refinement의 cache soundness에는 expected arity를
    추가했고, PEP 523가 꺼진 정상 guard 안에서 강화된 generic semantics와 fast path가
    여전히 같음을 다시 증명했다.

    두 opcode 이름이 바뀌어도 `load_attr_callable_kind`, `_CHECK_PEP_523`, frame uop의
    `func_version` predicate로 네 adapter를 선택한다. runtime은 안전하게 hook/함수
    mutation을 강제하는 CPython reproducer가 아직 없으므로 `not-assessed`로 유지한다.
    pinned 결과는 `44 guard-necessary + 1 safe-relaxation + 227 open-obligation`, open
    원인은 `trusted-contract-gap 92 + mutation-template-gap 90 + model-effect-gap 45`,
    false acceptance는 0이다. inventory/report/replay ID는 `0c60186bd62b…`/
    `d5132f217ab8…`/`4afb8156ba1b…`, 공통 implementation hash는
    `c2c8774b3ab1…`다. 45개 structural adapter kernel compile을 포함한 guard 분석
    테스트 17개와 callable model compile, inventory/report check,
    strict replay/check-result가 모두 통과했다.

63. [x] `LOAD_ATTR_WITH_HINT`에서 남아 있던 dict-null, cached-hint bounds,
    `DICT_KEYS_UNICODE` layout guard 세 건을 typed physical-access failure model로
    닫았다. positive `guard`를 C 평가 순서인 type-version, dict non-null, hint bounds,
    unicode layout, key identity, value non-null로 분해하고 `guard_sufficient`와
    `guarded_refinement`를 다시 증명했다. 삭제 mutation에서는 null dict dereference가
    internal invariant에 도달하는 경우, bounds 밖 raw entry가 우연히 후속 key/value
    검사를 통과해 잘못된 값을 반환하는 경우, general-key layout을 unicode-entry로
    투영해 다른 값을 반환하는 경우를 각각 명시적으로 모델링했다. 이 셋은 원래
    guard가 실패하고 나머지 조건 아래 mutated path와 generic path의 관찰이 다름을
    Rocq kernel이 확인한다.

    routing은 opcode 이름이 아니라 `load_attr_variant=materialized-dict-hint`와
    `_LOAD_ATTR_WITH_HINT` predicate의 `dict == NULL`, `hint >=`, `dk_kind` 구조를 쓴다.
    실제 프로세스에서 invalid memory access를 강제하지 않아 runtime은
    `not-assessed`로 유지한다. pinned 결과는 `47 guard-necessary + 1 safe-relaxation +
    224 open-obligation`, open 원인은 `trusted-contract-gap 92 + mutation-template-gap
    90 + model-effect-gap 42`, false acceptance는 0이다. inventory/report/replay ID는
    `e34c345fa650…`/`e8bdb6fc10b3…`/`bd35b0a16da2…`, 공통 implementation hash는
    `109345dddcb3…`다. 48개 structural adapter kernel compile을 포함한 guard 분석
    테스트 17개와 positive model compile, inventory/report check,
    strict replay/check-result가 모두 통과했다.

64. [x] RQ1의 reusable-proof 단위를 강화해 exact-float binary direct/consuming
    template을 generic obligation-lifting에서 독립 structural parameterized theorem으로
    이전했다. `FloatBinaryTemplate.v`의 `ExactFloatBinaryTemplate.Instance`는 추출된
    operation, generic path, trusted helper, guard, specialized path와 guard/action binding,
    helper contract, guarded generic agreement를 입력으로 받는다. 여기서 guard
    sufficiency, guarded refinement, deopt preservation, 공통 `TemplateCore` 및
    `CPythonSpecialization` conditional refinement, dispatch equality를 한 번 증명한다.
    생성기는 ADD/MULTIPLY/SUBTRACT별로 이 record만 인스턴스화하며 수동으로 같은 증명
    script를 복제하지 않는다.

    `pure.exact-float-binary.v1`과 3.14 dialect의
    `pure.exact-float-consuming-binary.v1` 모두 같은 theorem/certificate/kernel artifact에
    등록했다. generated source에서 공통 theorem marker 하나를 제거하면 해당 consumer만
    fail-closed하고 sibling은 계속 검증되는 회귀를 추가했다. 처음 semantics record를
    공통 definition alias로 축약했을 때 source-binding validator가 세 rule을
    `open-obligation`으로 내린 것을 확인했고, 추출 guard/specialized/generic/deopt 필드를
    명시적으로 보존해 provenance 검사와 theorem reuse를 동시에 만족시켰다.

    pinned CPython 3.15.0b4의 float ADD/MULTIPLY/SUBTRACT 세 generated artifact와 CRIS
    wrapper가 모두 kernel check를 통과했고, 전체 inventory는 다시 91/91 unique,
    89 proved, 2 verification-failure-region이다. direct/held-out-consuming 및 soundness
    변조 회귀 14개, canonical inventory check와 byte-for-byte strict replay가 통과했다.
    inventory run id는 `5c7ef7feea2c…`, template-soundness report id는
    `62ace9a02efe…`, 공통 implementation hash는 `ce9a2ac459d8…`다.

65. [x] 3.14 consuming `_PyLong_{Add,Multiply,Subtract}` family를 compact-int
    theorem에 잘못 끼워 맞추지 않고 별도 `ExactIntBinaryTemplate`로 이전했다.
    compact helper theorem은 두 operand의 compactness를 요구하지만 이 family의
    `PyLong_CheckExact` guard는 non-compact exact int도 허용하므로, 그 theorem을
    재사용하면 guard를 증명 안에서 몰래 강화하게 된다. 새 instance는 exact-int
    guard/action binding, 모든 exact int에 대한 `_PyLong_*` helper contract,
    operation별 generic agreement만 요구하며 guard sufficiency, guarded refinement,
    deopt와 conditional dispatch를 독립적으로 증명한다.

    `pure.exact-int-consuming-binary.v1` soundness entry가
    `ExactIntBinaryTemplate.Instance`와 공통 theorem 및 `PureBinaryTemplate.vo`를
    fail-closed marker로 요구하도록 바꿨다. CPython 3.14 checkout에서 세 연산의
    generated source를 새 codegen으로 다시 만들고 각각 Rocq kernel compile해 모두
    global context 아래 닫힘을 확인했다. exact-int marker 변조는 해당 consumer만
    거부하고 float-consuming sibling은 유지되는 회귀를 포함해 관련 테스트 16개가
    통과했다.

    변경 뒤 pinned 3.15 inventory도 compact-int consumer 세 개를 다시 kernel check해
    91/91 unique, 89 proved, 2 verification-failure-region을 보존했다. 최신 inventory
    run id는 `144e23e67c15…`, template-soundness report id는 `903082c924f7…`, 공통
    implementation hash는 `39c90dc18ace…`다. 이 migration 뒤 RQ2 snapshot은 새
    implementation hash로 재생성해야 한다.

66. [x] exact-float binary guard의 exact-type→subclass 완화 여섯 건을 공통
    parameterized negative-witness adapter로 닫았다. 값 모델에
    `VFloatSubclass(payload, binary_override)`와 subclass-aware generic ADD/MULTIPLY/
    SUBTRACT를 추가하고, 완화 guard는 한쪽 operand에 `PyFloat_Check`를 허용하지만
    fast path는 두 payload만 trusted float helper에 전달하도록 모델링했다. 좌·우
    witness는 각각 direct/reflected 사용자 연산 결과와 fast projection이 다르며,
    ADD/MULTIPLY/SUBTRACT 여섯 theorem 모두 Rocq kernel에서 통과했다. 같은 여섯 Python
    model projection도 CPython 3.15.0b4 interpreter에서 divergence를 관찰했다.

    routing은 opcode 이름이 아니라 `pure.exact-float-{binary,consuming-binary}.v1`,
    `fast_action_operation`, `_GUARD_{NOS,TOS}_FLOAT` 구조를 사용한다. 따라서 pinned
    3.15 direct-uop뿐 아니라 3.14 helper-call/consume-inputs dialect에서도 proof adapter를
    수정 없이 재사용했다. 전체 guard-analysis 회귀 18개와 54개 pinned adapter compile이
    통과했다. 현재 pinned 결과는 `53 guard-necessary + 1 safe-relaxation + 218
    open-obligation`, open 원인은 `trusted-contract-gap 86 + mutation-template-gap 90 +
    model-effect-gap 42`다. 3.14 결과는 `16 guard-necessary + 156 open-obligation`,
    3.15rc1은 pinned와 같은 `53 + 1 + 218`이다.

    값 모델 변경 뒤 91-rule inventory도 재생성해 91 unique, 89 proved, 2
    verification-failure-region을 보존했고 run `4058c22015a0…`의 strict replay가
    통과했다. 공통 implementation hash는 `7dce25caf428…`이며 pinned/3.14/RC1 guard
    report ID는 `804197bdcdbb…`/`c391cdb77be2…`/`cd23592b742b…`, 각 replay receipt ID는
    `5cd8e7fcd7d6…`/`5419a10af1ff…`/`34296be876ea…`다.

67. [x] exact-compact-int binary의 compactness-only 삭제 여섯 건을
    `_PyCompactLong_{Add,Multiply,Subtract}` physical-precondition witness로 닫았다.
    각 operation과 좌·우 side를 매개변수화한 adapter는 삭제된 guard에서
    `VExactInt compact_limit`을 허용하고, 남은 exact-type guard는 통과하지만
    `compact_helper_precondition`은 실패함을 먼저 증명한다. 이어 fast path의 internal
    invariant 관찰과 generic arbitrary-precision 결과가 refinement 관계가 아님을 Rocq
    kernel이 확인한다. 이는 제거한 compactness를 trusted helper contract 안에 다시
    숨기는 vacuous proof가 아니라, 삭제로 노출된 C precondition failure를 별도 theorem으로
    드러낸 것이다.

    CPython 3.15.0b4의 `_PyCompactLong_*` 구현은 `_PyLong_BothAreCompact`를 assert하고
    `_PyLong_CompactValue`를 사용한다. release/debug의 unsafe 실행을 재현 프로그램으로
    강제하지 않으므로 여섯 runtime 상태는 `not-assessed`다. 전체 guard-analysis 회귀
    18개와 60개 structural adapter compile이 통과했다. pinned/3.15rc1 결과는
    `59 guard-necessary + 1 safe-relaxation + 212 open-obligation`, open 원인은
    `trusted-contract-gap 80 + mutation-template-gap 90 + model-effect-gap 42`다. 3.14는
    compact-int direct family가 없으므로 `16 guard-necessary + 156 open-obligation`을
    보존했다.

    최종 inventory는 91 unique, 89 proved, 2 verification-failure-region이며 run
    `58beeb36a577…`의 strict replay가 통과했다. 공통 implementation hash는
    `64489919fbeb…`다. pinned/3.14/RC1 guard report ID는
    `8180d88d6d7c…`/`8c12d6eed262…`/`691218194379…`, replay receipt ID는
    `309f9eaf07f8…`/`ade486ba43a6…`/`f15070198642…`다.

68. [x] `comparison.exact-value.v1`의 `COMPARE_OP_{INT,FLOAT,STR}` exact-value
    guard 완화 열 건을 구조적 comparison adapter로 닫았다. comparison 값 모델에
    int/float/string subclass와 rich-comparison override를 추가하고, generic 경로는
    override를 관찰하지만 완화된 fast path는 subclass를 base payload로 투영하도록
    모델링했다. exact-type→subclass 좌·우 여섯 건과 exact-and-compact 동시 완화
    좌·우 두 건에서 generic과 fast result가 달라지는 negative witness를 Rocq kernel이
    확인했다.

    int compactness-only 삭제 좌·우 두 건은 `_COMPARE_OP_INT`가 사용하는
    `_PyLong_CompactValue`의 physical precondition을 별도로 표현했다. non-compact exact
    int는 완화 guard를 통과하지만 helper precondition을 만족하지 않아 internal
    invariant 관찰과 arbitrary-precision generic comparison이 다르다. unsafe C helper
    실행은 강제하지 않아 이 두 runtime 상태는 `not-assessed`로 유지했다. 나머지
    subclass 완화 여덟 건은 Python direct/reflected rich comparison과 base-payload
    projection의 차이를 runtime에서 모두 관찰했다.

    routing은 opcode 이름이 아니라 `comparison.exact-value.v1`의
    `comparison_kind=CInt/CFloat/CString`과 `_GUARD_{NOS,TOS}_{INT,FLOAT,UNICODE}` 구조를
    사용한다. opcode rename 회귀와 `comparison.exact-value-consuming.v1` 전환 회귀도
    같은 adapter를 선택한다. 그 결과 3.14 consuming dialect에서도 별도 adapter 수정
    없이 exact-type 완화 여섯 건을 닫아 `22 guard-necessary + 150 open-obligation`이
    됐다. pinned/3.15rc1은 `69 guard-necessary + 1 safe-relaxation + 202
    open-obligation`, open 원인은 `trusted-contract-gap 70 + mutation-template-gap 90 +
    model-effect-gap 42`다.

    70개 structural adapter kernel compile을 포함한 guard-analysis 회귀 20개가
    통과했다. pinned inventory는 91/91 unique, 89 proved, 2
    verification-failure-region을 유지하며 run `c242e3524b48…`의 strict replay가
    통과했다. 공통 implementation hash는 `434356bae0ad…`다. pinned/3.14/RC1 guard
    report ID는 `92e63e0ed141…`/`c51f7e020381…`/`1978c8ab6ce2…`, replay receipt ID는
    `59bccb08bb30…`/`7fd391cc7ff1…`/`425dcb60acb3…`다.

69. [x] `truthiness.exact-value.v1`의 `TO_BOOL_{BOOL,INT,LIST,NONE,STR}` guard
    완화 일곱 건을 구조적 truthiness adapter로 닫았다. 값 모델에 int/list/string
    subclass의 `__bool__`/`__len__` override와 fast base-payload projection을 추가했다.
    exact-type→subclass 또는 exact-and-compact 동시 완화 네 건, bool/None singleton
    guard 삭제 두 건은 generic truthiness와 fast result가 다른 negative witness를 Rocq
    kernel이 확인했다. 안전하게 실행 가능한 여섯 refutation projection은 Python에서도
    모두 divergence를 관찰했다.

    이 과정에서 `PyStackRef_BoolCheck`와 `PyStackRef_IsNone`을
    `isinstance(bool/NoneType)`로 바꾸던 mutation grammar 오류를 수정했다. `bool`과
    `NoneType`은 subclass 확장이 없는 닫힌 domain이므로 그 rewrite는 원래 guard와
    동치이고 일반화가 아니다. 이제 두 predicate는 실제로 더 일반적인
    `singleton-identity-deletion`을 생성한다. 같은 수정은 `SEND_VIRTUAL`의 IsNone
    obligation에도 적용되어 가짜 exact-type 완화를 제거한다.

    반면 `TO_BOOL_INT`의 compactness-only 삭제는 negative witness가 아니라 positive
    refinement가 증명됐다. fast path의 `_PyLong_IsZero`는 `lv_tag & SIGN_MASK`만 읽고
    compact payload precondition을 요구하지 않으므로, 모든 non-compact exact int에서도
    generic truthiness와 같다. 시스템은 이를 두 번째 `safe-relaxation`으로 분류하고
    `_PyLong_CheckExactAndCompact` 대신 `PyLong_CheckExact`를 현재 mutation lattice의
    maximal proved recommendation으로 자동 보고한다. 실제 CPython 변경 제안 전에는
    patched interpreter A/B와 성능 평가가 남아 있다.

    routing은 opcode 이름이 아니라 `truthiness.exact-value.v1`의
    `truth_kind=KBool/KInt/KIntExact/KList/KNone/KString`과 mutation kind를 사용한다.
    따라서 compact guard가 없는 3.14 `KIntExact` dialect도 전용 theorem instance로
    같은 subclass adapter를 재사용한다. pinned/3.15rc1은 `75 guard-necessary + 2
    safe-relaxation + 195 open-obligation`, open 원인은 `trusted-contract-gap 62 +
    mutation-template-gap 91 + model-effect-gap 42`이고, 3.14는 `27 guard-necessary +
    145 open-obligation`이다.

    77개 pinned adapter와 3.14 `KIntExact` adapter kernel compile을 포함한
    guard-analysis 회귀 24개가 통과했다. pinned inventory는 91/91 unique, 89 proved,
    2 verification-failure-region을 유지하며 run `d9302d07f77c…`의 strict replay가
    통과했다. 공통 implementation hash는 `700a386259d0…`다. pinned/3.14/RC1 guard
    report ID는 `3f18c7d92a13…`/`62f39d097397…`/`2f8ae44f91bd…`, replay receipt ID는
    `a2acd05e119d…`/`a6761afa484b…`/`3fe868c13dcf…`다.

70. [x] exact-container membership 두 건과 exact-unicode add 네 건을 opcode별
    스크립트가 아닌 structural negative-witness adapter로 닫았다.
    `membership.exact-container-direct.v1`에서는 `contains_op_kind=ContainsDict/ContainsSet`
    binding으로 `CONTAINS_OP_{DICT,SET}`의 exact-type→subclass 완화를 라우팅한다.
    dict/set subclass의 `__contains__`는 generic `PySequence_Contains` 관찰을 바꿀 수
    있지만 direct `PyDict_Contains`/`_PySet_Contains` projection은 base container
    payload를 읽으므로, 두 완화 영역에서 refinement가 깨지는 witness를 Rocq kernel이
    확인했다. 두 Python projection에서도 같은 divergence를 관찰했다.

    `binary.unicode-add-exact.v1`에서는
    `unicode_add_kind=UnicodeAddPlain/UnicodeAddInplace`와
    `_GUARD_{NOS,TOS}_UNICODE`의 operand 위치만으로 네 adapter를 선택한다. unicode
    subclass가 좌측 `__add__`/`__iadd__` 또는 우측 reflected `__radd__` dispatch를
    바꾸는 generic semantics와, raw exact-string concatenation을 수행하는 fast
    projection을 분리했다. plain/in-place × left/right 네 negative witness가 모두
    kernel을 통과했고 Python에서도 모두 divergence를 관찰했다. opcode를 임의로
    rename한 회귀에서도 같은 binding으로 선택되므로 이름 allow-list 재사용이 아니다.
    inplace의 local-alias identity conjunct 삭제 한 건은 아직
    `mutation-template-gap`으로 남겨 결론을 내리지 않는다.

    이 네 unicode witness는 3.14 consuming protocol에도 rule별 코드를 추가하지 않고
    재사용되어 3.14 결과를 `31 guard-necessary + 141 open-obligation`으로 개선했다.
    pinned/3.15rc1은 `81 guard-necessary + 2 safe-relaxation + 189 open-obligation`,
    open 원인은 `trusted-contract-gap 56 + mutation-template-gap 91 +
    model-effect-gap 42`다. pinned runtime 축은 `model-projection-observed 59 +
    not-assessed 213`이며 runtime 관찰을 formal 판정과 별도로 유지한다.

    83개 pinned structural adapter kernel compile을 포함한 guard-analysis 회귀 28개가
    통과했다. pinned inventory는 91/91 unique, 89 proved, 2
    verification-failure-region을 유지하며 run `ed4e46892cbc…`의 strict replay가
    통과했다. 공통 implementation hash는 `a272962085aa…`다. pinned/3.14/RC1 guard
    report ID는 `94022a9a8731…`/`32535ad04542…`/`02139d525240…`, replay receipt ID는
    `e5ed247d6b06…`/`899d12ea7c4c…`/`afdc34877952…`다.

71. [x] guard mutation grammar를 v2로 올리고 direct subscript family의 17개 열린
    obligation을 구조적 adapter로 닫았다. 기존 grammar는 `Py_TYPE(x)->slot` 같은
    type-field access와 `Py_TYPE(x) != &Type` identity test를 모두 단순 문자열 치환해
    `PyObject_TypeCheck(x)->slot` 같은 무의미한 predicate를 만들 수 있었다. 이제
    balanced `Py_TYPE(expr) != &Type`만 exact-type→subclass 완화로 변환하고,
    `Py_TYPE(expr)->slot`은 routing-predicate deletion, 나머지 equality/exclusion은
    conjunct deletion으로 분류한다. 중첩된 `PyStackRef_AsPyObjectBorrow(...)`도 괄호를
    보존하고, malformed rewrite가 생성되지 않는 회귀를 추가했다.

    `subscript.direct.v1`에서는 opcode 이름 없이 `subscript_kind`, uop, mutation kind로
    adapter를 선택한다. 네 int-index specialization의 exactness만 제거하되 compact
    payload 조건을 유지하면 `int` subclass도 동일한 integer payload로 같은 원소를
    선택한다. 이를 공통 `relaxed_index_exactness_refinement` theorem instance 네 건으로
    증명해 `safe-relaxation`과 maximal recommendation으로 승격했다. 반대로 list/slice,
    tuple, str/ustr container exactness 삭제 다섯 건은 subclass `__getitem__` dispatch와
    raw base-payload projection이 달라지고, index compactness 또는 exact+compact 삭제
    여덟 건은 unchecked compact projection의 physical precondition이 깨지므로 모두
    `guard-necessary` negative witness로 닫았다. container 반례 다섯 건은 Python
    projection에서도 divergence를 관찰했고, unsafe non-compact helper 실행은 강제하지
    않아 runtime을 `not-assessed`로 유지했다.

    그 결과 pinned/3.15rc1은 `94 guard-necessary + 6 safe-relaxation + 172
    open-obligation`, open 원인은 `trusted-contract-gap 32 + mutation-template-gap 93 +
    model-effect-gap 47`이다. pinned runtime 축은 `model-projection-observed 64 +
    not-assessed 208`이다. 3.14의 다른 guard dialect에서도 새 rule별 코드를 추가하지
    않고 일곱 adapter가 재사용되어 `35 guard-necessary + 3 safe-relaxation + 134
    open-obligation`이 됐다. 이는 기존 증명 library가 revision/DSL 차이에 구조적으로
    재사용되는 RQ1 증거이자, 필요 guard와 제거 가능한 guard를 동시에 분리하는 RQ2
    사례다.

    100개 pinned adapter kernel compile과 Python projection을 포함한 guard-analysis
    회귀 32개가 통과했다. pinned inventory는 91/91 unique, 89 proved, 2
    verification-failure-region을 유지하며 run `d3f6633e2635…`의 strict replay가
    통과했다. 공통 implementation hash는 `498e62413ef4…`다. pinned/3.14/RC1 guard
    report ID는 `b95cc611d478…`/`b8d4e37d7630…`/`a8505e1e0751…`, replay receipt ID는
    `8d72c2ac4d12…`/`2e7eee8c483e…`/`88643ee6ddf8…`다.

72. [x] direct subscript action 내부의 guard deletion 열 건을 opcode 이름이 아닌
    `subscript_kind`, uop, semantic helper와 predicate shape로 라우팅하는 공통 Rocq
    negative-witness generator로 닫았다. 대상은 list/tuple/string bounds, slice input
    type, compact-ASCII layout, `_PyLong_IsNonNegativeCompact`, ASCII singleton table
    bounds이다. 각 witness는 삭제된 guard는 통과하지만 원래 guard는 실패하고,
    unchecked direct projection이 generic indexing과 다른 값·예외 또는 명시적 physical
    invariant 관찰을 내도록 구성했다.

    특히 nonnegative guard를 삭제하면 compact negative int의 수학적 값이 아니라
    `long_value.ob_digit[0]`의 magnitude를 raw index로 사용한다. 길이 3인 tuple/string에
    `-1`을 넣으면 generic은 마지막 원소를 고르지만 fast projection은 index 1을
    선택하는 차이를 Rocq와 Python model projection 세 건에서 확인했다. out-of-bounds,
    non-slice helper 입력, non-ASCII layout/singleton table 위반은 unsafe C 실행을
    강제하지 않고 `EInternalInvariant` physical-precondition witness로 남겨 runtime을
    `not-assessed`로 유지한다. `Py_GIL_DISABLED` 분기에만 있는 list `res_o == NULL`은
    현재 profile이 free-threaded mode를 제외하므로 결론을 만들지 않고 유일한 direct
    subscript `mutation-template-gap`으로 보존했다.

    pinned/3.15rc1은 `104 guard-necessary + 6 safe-relaxation + 162 open-obligation`,
    open 원인은 `trusted-contract-gap 32 + mutation-template-gap 83 + model-effect-gap
    47`이다. pinned runtime 축은 `model-projection-observed 67 + not-assessed 205`다.
    3.14의 list-nonnegative/unicode dialect에서도 같은 generator 여덟 건이 자동
    재사용되어 `43 guard-necessary + 3 safe-relaxation + 126 open-obligation`이 됐고,
    open 원인은 `trusted-contract-gap 23 + mutation-template-gap 50 + model-effect-gap
    53`이다.

    110개 pinned structural adapter kernel compile과 negative-index Python projection을
    포함한 guard-analysis 회귀 33개가 통과했다. 세 revision의 report 보존 검사와
    replay `--check-result`도 모두 통과했다.

    pinned inventory는 91/91 unique, 89 proved, 2 verification-failure-region을
    유지하며 run `d096e211eff8…`의 strict replay가 통과했다. 공통 implementation
    hash는 `09e3116bd063…`다. pinned/3.14/RC1 guard report ID는
    `e81be375d6f4…`/`86ca656531ba…`/`943d208aba29…`, replay receipt ID는
    `301f98bfbb4e…`/`dc651f533c43…`/`7323f07ebaf4…`다.

73. [x] `BINARY_OP_SUBSCR_DICT`의 mapping-table presence와 `mp_subscript` function
    identity 삭제 두 건을 structural dict-routing witness로 닫았다. generic semantics는
    이제 `native_subscript=false`인 dict-like value의 custom mapping dispatch와 event를
    관찰하고, fast projection은 `_PyDict_Subscript` 계약을 직접 호출한다. custom dict
    subclass의 `__getitem__` 결과와 `dict.__getitem__` base projection이 달라지는
    witness를 Rocq와 Python model projection에서 확인했다.

    mapping-table presence guard 삭제는 이어지는
    `tp_as_mapping->mp_subscript` dereference의 physical precondition을 깨뜨리므로,
    mapping slot이 없는 `VOther` 상태에서 generic TypeError와 unchecked guard evaluation의
    `EInternalInvariant`가 다른 negative witness로 모델링했다. unsafe pointer dereference는
    runtime에서 실행하지 않는다. 이로써 pinned `subscript.direct.v1`의 30개 mutation 중
    29개가 kernel 결론을 가졌고, 남은 한 건은 제외 profile의 `Py_GIL_DISABLED` 분기에만
    있는 list `res_o == NULL` guard다.

    pinned/3.15rc1은 `106 guard-necessary + 6 safe-relaxation + 160 open-obligation`,
    open 원인은 `trusted-contract-gap 32 + mutation-template-gap 82 + model-effect-gap
    45 + profile-exclusion-gap 1`이다. pinned runtime 축은
    `model-projection-observed 68 + not-assessed 204`다.
    3.14는 guard dialect가 달라 `43 guard-necessary + 3 safe-relaxation + 126
    open-obligation`을 유지하며, 같은 free-threaded guard를
    `profile-exclusion-gap`으로 분리한다.

    112개 pinned structural adapter kernel compile과 dict runtime projection을 포함한
    guard-analysis 회귀 34개가 통과했다. pinned inventory는 91/91 unique, 89 proved,
    2 verification-failure-region을 유지하며 run `14382c845e0a…`의 strict replay가
    통과했다. 공통 implementation hash는 `009d2a415fa5…`다. pinned/3.14/RC1 guard
    report ID는 `1c07deb2ee4e…`/`c6eb3ef2b459…`/`5bbd44b967e4…`, replay receipt ID는
    `33d83c809436…`/`ceea00a770ec…`/`50af0f93b3e3…`다.

74. [x] guard/effect adapter 확장 뒤의 **current verifier**로 freeze-first RQ1을 다시
    수행했다. 먼저 pinned 3.15.0b4의 91개 전수 inventory를 implementation hash
    `6570423d1c19…`, run `12e28cfd6638…`로 생성하고 strict replay receipt
    `15fee8f84bfa…`를 확인했다. 그 상태를 immutable freeze
    `670662ca9037…`로 기록·재검사한 뒤에만 CPython upstream을 fetch했다.

    freeze 뒤 처음 선택한 untouched CPython 3.16.0a0 main `5ffefdb10809…`의 최초
    zero-touch run은 91개를 모두 발견·보고했고, 80 unchanged와 11 changed를 분리했다.
    changed 분모에서 기존 `load-attr.method-descriptor-cache.v1` theorem/contract만으로
    `LOAD_ATTR_METHOD_WITH_VALUES`와 `LOAD_ATTR_NONDESCRIPTOR_WITH_VALUES`를
    kernel-proved해 `2/11`(`18.18%`) zero-touch proof rate를 얻었다. `CALL_EX_PY`와
    `CALL_KW_BOUND_METHOD`는 kernel-checked verification-failure-region, 나머지 일곱
    changed rule은 unsupported-pattern으로 남아 automatic triage는 `91/91`이다.
    최초 evaluation ID는 `be0faf895755…`, held-out report run/replay run ID는
    `4a8b9f92e84f…`, replay receipt ID는 `89fda99581d7…`다. 어떤 template, contract,
    extractor, 공통 Rocq lemma도 held-out 실행 전에 추가하지 않았다.

    동일 current implementation hash에서 RQ2 세 report도 다시 생성·strict replay했다.
    pinned/3.14/RC1 guard report ID는 `972073e54dfb…`/`d65d16a69bc7…`/
    `41a850fbd6f6…`, replay receipt ID는 `dfc8abe98474…`/`3060a09eeb4f…`/
    `ac77736ee438…`다. 판정 분포는 pinned/RC1 `106 guard-necessary + 6
    safe-relaxation + 160 open-obligation`, 3.14 `43 + 3 + 126`을 유지한다. 이로써
    최신 RQ1과 RQ2 evidence가 하나의 verifier snapshot에 결합됐다.

75. [x] UNPACK family의 exactness와 arity guard 열린 의무 여섯 건을 공통 logical
    model과 structural negative-witness generator로 닫았다. `value`에 list subclass의
    physical payload, iteration override, lock availability를 분리해 추가하고,
    `UNPACK_SEQUENCE_{LIST,TUPLE,TWO_TUPLE}` 각각에서 subclass 완화와 length guard
    삭제가 generic unpack과 다름을 Rocq kernel이 확인했다. exactness 세 건은 Python
    model projection도 divergence를 관찰했고, unsafe arity-deletion C 실행은 하지 않았다.

    라우팅은 opcode나 concrete template ID가 아니라 `UNPACK_SEQUENCE` family와
    `sequence_container`/`sequence_arity_mode` binding을 사용한다. 따라서 3.15의
    direct template뿐 아니라 3.14의 `*-action-deopt.v1` dialect에서도 같은 여섯
    adapter가 수정 없이 재사용됐다. 제외 profile에서만 의미가 있는 list
    `LOCK_OBJECT` 한 건은 `profile-exclusion-gap`으로 분리했다.

    이어서 `LOAD_ATTR_{CLASS,CLASS_WITH_METACLASS_CHECK}`의 `PyType_Check(owner)`
    삭제 두 건도 non-class owner의 unchecked `PyTypeObject` projection witness로 닫았다.
    class routing을 family/value-domain/class-kind binding으로 일반화한 결과, 3.14의
    다른 template dialect에서 새 두 건과 기존 version 증명 세 건이 함께 재사용됐다.

    pinned/3.15rc1은 `114 guard-necessary + 6 safe-relaxation + 152 open-obligation`,
    open 원인은 `trusted-contract-gap 29 + mutation-template-gap 76 + model-effect-gap
    45 + profile-exclusion-gap 2`다. runtime 축은 `model-projection-observed 71 +
    not-assessed 201`이다. 3.14는 `54 + 3 + 115`, open 원인은
    `trusted 20 + mutation 43 + model 50 + profile 2`가 됐다. 120개 structural
    adapter compile을 포함한 guard-analysis 회귀 36개가
    통과했다.

    current RQ2 implementation hash는 `7c08b7378215…`다. pinned/3.14/RC1 report ID는
    `ad1336320ab2…`/`dfb2f05247e4…`/`197b1988ffa1…`, replay receipt ID는
    `6bee58b738a7…`/`9ee1423d09b0…`/`28a6c874c5c4…`다. 이 변경 뒤 verifier는 아직
    새 RQ1 freeze-first held-out 실행 전이므로 74번의 immutable RQ1 결과와 하나의
    current snapshot으로 합치지 않는다.

76. [x] 75번의 current verifier를 대상으로 새 freeze-first RQ1 계보를 완성했다.
    pinned CPython 3.15.0b4 inventory는 91/91 discovery/unique match, 89 proved와
    2 verification-failure-region이며 implementation hash `7c08b7378215…`, run
    `b5d2a88b5886…`, strict replay receipt `a16bcd04f691…`다. 이 상태를 immutable
    freeze `e485e7b3c53b…`로 생성·재검사한 뒤에만 upstream을 fetch했다.

    freeze 뒤 CPython main tip `5ffefdb10809…`가 이미 관찰한 revision과 같았으므로
    이를 재사용하거나 ancestor를 고르지 않고, 사전에 고정한 deterministic fallback인
    official 3.15 branch를 새로 fetch했다. untouched commit `10c48a935988…`
    (`3.15.0rc1+dev`)의 최초 실행은 91개를 모두 발견·보고하고 91개 모두 unique
    match했다. unchanged 89개는 기존 artifact/theorem으로 kernel-proved했다.
    changed cohort는 `CALL_EX_PY`와 `CALL_KW_BOUND_METHOD` 두 개이며, 둘 다 기존
    structural negative-witness 경로가 `verification-failure-region`을 다시 확인해
    zero-touch proof rate는 `0/2`, failure-region rate는 `2/2`, automatic triage는
    `91/91`이다. 따라서 이번 반복은 changed proof 재사용의 양성 사례가 아니라
    **변경 감지와 거짓 성공 없는 자동 실패 판정의 양성 사례**다.

    held-out run은 `82cc58caf292…`, evaluation은 `3728e52b4a0d…`, triage-complete
    policy result는 `7dcd18dafd76…`, strict replay receipt는 `50e6903f783d…`다.
    evaluation은 `registry_modified_since_freeze=false`와
    `registry_modified_since_original_freeze=false`를 기록하며, 최초 report/evaluation은
    adaptation 결과로 덮어쓰지 않는다. 이로써 75번 RQ2 결과와 같은 verifier hash를
    사용한 최신 RQ1 evidence가 생겼지만, 서로 다른 held-out revision의 재사용률은
    계속 별도 cohort로 보고한다.

77. [x] `LOAD_GLOBAL_{MODULE,BUILTIN}`의 version/non-null guard 열린 의무 다섯
    건을 공통 ordered-lookup logical model과 structural negative-witness generator로
    닫았다. module globals-version, builtin globals-version, builtin builtins-version을
    각각 삭제하면 stale cached index가 현재 globals-first lookup과 다른 값을 내는
    상태를 구성했고, 삭제 guard 통과·원래 guard 실패·refinement 부정을 Rocq kernel이
    확인했다. 세 version witness는 Python model projection에서도 divergence를
    관찰했다.

    module/builtin의 `res_o == NULL` 삭제 두 건은 뒤따르는 raw cache-result 사용의
    physical precondition을 깨뜨린다. null/out-of-range 상태의 generic lookup 결과와
    unchecked fast action의 internal-invariant outcome이 다름을 Rocq로 증명하되, unsafe
    C dereference는 runtime에서 실행하지 않았다. exact-dict→subclass 완화 세 건은
    raw dict-layout/version 계약이 subclass를 정당화하지 않으므로
    `trusted-contract-gap`으로 계속 열어 두었다. 즉 logical map만 보고 가짜
    `safe-relaxation`으로 승격하지 않는다.

    라우팅은 opcode와 concrete template ID가 아니라 `LOAD_GLOBAL` family,
    `ordered-global-lookup`, `load_global_kind`와 guard uop 역할을 사용한다. pinned과
    3.15rc1의 다섯 mutation이 같은 adapter에서 자동으로 닫혔고, 3.14 inventory에는
    해당 LOAD_GLOBAL template이 없어 기존 결과를 유지했다. pinned/3.15rc1은
    `119 guard-necessary + 6 safe-relaxation + 147 open-obligation`, open 원인은
    `trusted 29 + mutation 74 + model 42 + profile 2`다. pinned runtime 축은
    `model-projection-observed 74 + not-assessed 198`이다. 3.14는 `54 + 3 + 115`를
    유지한다.

    125개 structural adapter kernel compile을 포함한 guard-analysis 회귀 37개가
    통과했다. current RQ2 implementation hash는 `aed90c8fdd8d…`다.
    pinned/3.14/RC1 report ID는 `b9c135aed093…`/`bdfe5066f268…`/
    `39eb1452045c…`, replay receipt ID는 `300221ffcd5b…`/
    `ab8d9fda71e4…`/`f3c60794095a…`다. 세 report의 deterministic `--check`와 세
    receipt의 `--check-result`가 모두 통과했다.

78. [x] `TO_BOOL_ALWAYS_TRUE`의 type-version guard 삭제 열린 의무를 구조적
    negative witness로 닫았다. cache가 version 7의 truth-slot-absent type을 가리킨
    뒤, 현재 type은 version 8에서 `nb_bool`이 생겨 `False`를 반환하는 상태를
    모델링했다. 원래 version guard는 실패하지만 version을 삭제한 guard는 통과하고,
    generic truthiness의 `False`와 specialized constant `True`가 달라짐을 Rocq
    kernel이 확인했다. Python model projection도 같은 divergence를 관찰했다.

    adapter는 opcode/concrete template ID 대신 `TO_BOOL` family,
    `validated-heap-type` value domain, `AlwaysTrueTypeVersion` binding과
    `_GUARD_TYPE_VERSION` 역할로 선택된다. 따라서 pinned, 3.14, 3.15rc1 세 dialect의
    동일 mutation이 수정 없이 모두 `guard-necessary`가 됐다. pinned/3.15rc1은
    `120 guard-necessary + 6 safe-relaxation + 146 open-obligation`, 3.14는
    `55 + 3 + 114`다. pinned open 원인은
    `trusted 29 + mutation 74 + model 41 + profile 2`, runtime 축은
    `model-projection-observed 75 + not-assessed 197`이다.

    126개 structural adapter kernel compile을 포함한 guard-analysis 회귀 37개가
    통과했다. current RQ2 implementation hash는 `1a9b7ffa2dcb…`다.
    pinned/3.14/RC1 report ID는 `6acac7a9f5e6…`/`6182188292ec…`/
    `11a8bdf8ec33…`, replay receipt ID는 `ebbfd408e590…`/
    `23ec5b099cc1…`/`3c053f5c4143…`다. 최종 세 report `--check`와 세 receipt
    `--check-result`가 모두 통과했다.

79. [x] descriptor-dispatch `BINARY_OP_EXTEND`의 `_GUARD_BINARY_OP_EXTEND`
    삭제 열린 의무를 구조적 negative witness로 닫았다. cache에는 이전 descriptor
    action이 남아 있지만 현재 descriptor lookup은 다른 action을 선택하는 상태에서,
    원래 match guard는 실패하고 삭제된 guard는 통과하며 specialized stale action과
    generic current action의 관찰이 달라짐을 Rocq kernel이 확인했다.

    adapter는 opcode나 concrete predicate 철자가 아니라 `BINARY_OP` family,
    `descriptor-dispatched-binary-operation` generic operation,
    `BinaryDescriptorDispatch` template kind와 `_GUARD_BINARY_OP_EXTEND` uop 역할로
    선택된다. 이 때문에 3.15의 `! match`뿐 아니라 3.14의 `! res` guard dialect에도
    같은 증명이 수정 없이 재사용됐다. opcode, template ID, predicate 변수를 각각
    바꾼 회귀에서도 동일 structural routing을 확인했다.

    pinned/3.15rc1은 `121 guard-necessary + 6 safe-relaxation + 145 open-obligation`,
    open 원인은 `trusted 29 + mutation 73 + model 41 + profile 2`이며 pinned runtime
    축은 `model-projection-observed 76 + not-assessed 196`이다. 3.14는
    `56 + 3 + 113`, open 원인은 `trusted 20 + mutation 42 + model 49 + profile 2`다.
    127개 structural adapter kernel compile을 포함한 guard-analysis 회귀 38개가
    통과했다.

    current RQ2 implementation hash는 `78e1a7ba4f4d…`다. pinned/3.14/RC1 report
    ID는 `ec5e587a81e2…`/`011b2b26bef0…`/`5565e5e72222…`, replay receipt ID는
    `c2e9e0035536…`/`894a87f932cf…`/`03e47c885e46…`다. 세 report의 deterministic
    `--check`와 세 receipt의 `--check-result`가 모두 통과했다.

80. [x] `STORE_ATTR_{INSTANCE_VALUE,SLOT,WITH_HINT}`의 열린 guard 11개를 현재
    proof profile과 의미에 맞게 분리했다. type-version 삭제 세 건과 managed-inline
    dict/layout 삭제 한 건, materialized-dict hint의 dict 존재·bounds/Unicode layout·
    key identity·old-value non-null 삭제 네 건은, 원래 guard는 실패하지만 완화 guard는
    통과하고 generic descriptor/store mutation과 cached fast write가 달라지는 구조적
    Rocq negative witness로 닫았다. old-value null은 unchecked reference-counting
    projection의 physical precondition 밖이므로 unsafe C를 실행하지 않고
    `EInternalInvariant` outcome으로 모델링했다.

    adapter 선택은 opcode/concrete template ID가 아니라 `STORE_ATTR` family,
    descriptor-aware store value/generic-operation, `store_attr_kind`와 guard uop/순서를
    사용한다. opcode와 template ID를 바꾼 회귀에서도 같은 여덟 adapter가 선택됐고,
    pinned과 3.15rc1에서 rule별 추가 없이 모두 재사용됐다. 반면 세 `LOCK_OBJECT`
    삭제는 free-threaded mode를 제외한 현재 profile에서 필요성을 주장할 수 없으므로
    `guard-necessary`로 만들지 않고 `profile-exclusion-gap`으로 재분류했다.

    pinned/3.15rc1은 `129 guard-necessary + 6 safe-relaxation + 137 open-obligation`,
    open 원인은 `trusted 29 + mutation 72 + model 31 + profile 5`다. runtime 축은
    `model-projection-observed 76 + not-assessed 196`으로 유지한다. STORE_ATTR가 없는
    3.14 inventory는 `56 + 3 + 113`을 유지한다. 135개 structural adapter kernel
    compile을 포함한 guard-analysis 회귀 39개가 통과했다.

    current RQ2 implementation hash는 `978583ad891b…`다. pinned/3.14/RC1 report
    ID는 `21fb27a58699…`/`369551a863d2…`/`11027188fed9…`, replay receipt ID는
    `2616f9dcb191…`/`ac79547e6cc4…`/`310df31223c6…`다. 세 report의 deterministic
    `--check`와 세 receipt의 `--check-result`가 모두 통과했다.

81. [x] `GET_ITER_{SELF,VIRTUAL}`의 type-slot selector guard 삭제 두 건을
    `iterator_kind`로 매개변수화한 구조적 Rocq witness로 닫았다. self-slot guard를
    삭제하면 self iterator가 아닌 값도 같은 객체와 NULL marker를 내도록 강제하지만
    generic ordered dispatch는 `TypeError`를 낸다. virtual `_tp_iteritem` guard를
    삭제하면 virtual slot이 없는 self iterator에 tagged-zero marker를 붙이지만 generic은
    NULL marker를 붙인다. 두 경우 모두 완화 guard 통과, 원래 guard 실패, contextual
    refinement 부정을 kernel이 확인했다.

    adapter는 opcode/concrete template ID나 predicate 변수명이 아니라 `GET_ITER`
    family, iterable-slot/marker value domain, `ordered-get-iter-dispatch`,
    `iterator_kind`와 guard uop 역할로 선택된다. opcode와 template ID를 바꾼 회귀에서도
    같은 두 adapter가 선택됐고 pinned/3.15rc1에 rule별 수정 없이 재사용됐다.
    별도로 `BINARY_OP_INPLACE_ADD_UNICODE`의 target-local alias guard 삭제는 현재
    reference-counting 제외 profile에서 필요성을 주장하지 않고
    `profile-exclusion-gap`으로 재분류했다.

    pinned/3.15rc1은 `131 guard-necessary + 6 safe-relaxation + 135 open-obligation`,
    open 원인은 `trusted 29 + mutation 69 + model 31 + profile 6`이다. runtime 축은
    `model-projection-observed 76 + not-assessed 196`으로 유지한다. GET_ITER가 없는
    3.14 inventory는 `56 + 3 + 113`을 유지한다. 137개 structural adapter kernel
    compile을 포함한 guard-analysis 회귀 40개가 통과했다.

    current RQ2 implementation hash는 `2a4bcc7647fc…`다. pinned/3.14/RC1 report
    ID는 `bb19485d80d6…`/`a592fcf5cff3…`/`91501c4a82d3…`, replay receipt ID는
    `c89cceafc8c4…`/`58df6badb1eb…`/`a171e2523663…`다. 세 report의 deterministic
    `--check`와 세 receipt의 `--check-result`가 모두 통과했다.

82. [x] iterator/send ordered-dispatch의 열린 protocol guard 다섯 건을 구조적
    negative witness로 닫았다. `FOR_ITER_VIRTUAL`의 non-null marker 삭제는 NULL
    marker를 raw tagged-index action에 보내고, `SEND_VIRTUAL`의 None-value 및
    non-null-marker 삭제는 generic `_PyIter_Send` 분기와 raw virtual iteritem action을
    갈라 놓는다. `FOR_ITER_GEN`과 `SEND_GEN`의 `gen_try_set_executing` 삭제는 이미
    실행 중인 generator에서 generic 재진입 오류와 raw frame-entry 실행 outcome이
    달라짐을 모델링한다. 다섯 mutation 모두 완화 guard 통과, 원래 guard 실패,
    contextual refinement 부정을 Rocq kernel이 확인했다.

    adapter는 opcode/concrete template ID가 아니라 `FOR_ITER`/`SEND` family,
    marker/resumption value domain, ordered generic operation, `iterator_kind`/`send_kind`,
    guard uop과 `gen_try_set_executing` helper 역할로 선택된다. opcode와 template ID를
    바꾼 회귀에서도 같은 adapter가 선택됐고 pinned/3.15rc1에 rule별 수정 없이
    재사용됐다. CPython 원문에서 `#ifdef Py_GIL_DISABLED` 아래에만 존재하는
    list `result < 0` race guard와 range unique-reference guard는 현재
    free-threaded 제외 profile에서 필요성을 주장하지 않고 `profile-exclusion-gap`으로
    재분류했다.

    pinned/3.15rc1은 `136 guard-necessary + 6 safe-relaxation + 130 open-obligation`,
    open 원인은 `trusted 29 + mutation 62 + model 31 + profile 8`이다. runtime 축은
    `model-projection-observed 76 + not-assessed 196`으로 유지한다. 해당 iterator/SEND
    family가 없는 3.14 inventory는 `56 + 3 + 113`을 유지한다. 142개 structural
    adapter kernel compile을 포함한 guard-analysis 회귀 41개가 통과했다.

    current RQ2 implementation hash는 `0015bd28d9f7…`다. pinned/3.14/RC1 report
    ID는 `fa0d41ac3e19…`/`0a6bf0dfd837…`/`335e627368f1…`, replay receipt ID는
    `fb9f50feb04a…`/`dae1e16b3e1f…`/`67a1f394c113…`다. 세 report의 deterministic
    `--check`와 세 receipt의 `--check-result`가 모두 통과했다.

83. [x] `LOAD_SUPER_ATTR_{ATTR,METHOD}`의 exact-global-super identity와 class-type
    guard 삭제 네 건을 `load_super_attr_kind`/removed-guard로 매개변수화한 구조적
    Rocq witness로 닫았다. global identity를 삭제하면 shadowed `super`의 generic
    result와 exact-super direct lookup이 달라지고, class-type guard를 삭제하면 generic
    `TypeError`와 unchecked direct lookup이 달라진다. plain variant는 opcode 결과와
    descriptor event를 직접 비교하고, method variant는 raw stack shape가 아니라
    compiler-certified following-CALL 결과와 method-call event까지 관찰한다.

    adapter는 opcode/concrete template ID가 아니라 `LOAD_SUPER_ATTR` family,
    descriptor/call-effect value domain, generic super-lookup operation,
    `load_super_attr_kind`, guard uop/순서와 `PyType_Check` 역할로 선택된다. opcode와
    template ID를 바꾼 회귀에서도 같은 네 adapter가 선택됐고 pinned/3.15rc1에 rule별
    수정 없이 재사용됐다.

    pinned/3.15rc1은 `140 guard-necessary + 6 safe-relaxation + 126 open-obligation`,
    open 원인은 `trusted 29 + mutation 58 + model 31 + profile 8`이다. runtime 축은
    `model-projection-observed 76 + not-assessed 196`으로 유지한다. 해당 family가 없는
    3.14 inventory는 `56 + 3 + 113`을 유지한다. 146개 structural adapter kernel
    compile을 포함한 guard-analysis 회귀 42개가 통과했다.

    current RQ2 implementation hash는 `18fbb6db1674…`다. pinned/3.14/RC1 report
    ID는 `2e4fd99802fc…`/`c7f841a5bdf5…`/`9316e68bd72d…`, replay receipt ID는
    `a50266f6875a…`/`377935e65f85…`/`7028a52f74ce…`다. 세 report의 deterministic
    `--check`와 세 receipt의 `--check-result`가 모두 통과했다.

84. [x] `RESUME_CHECK`와 `RESUME_CHECK_JIT`의 eval-breaker/instrumentation-version
    guard 삭제 두 건을 공통 Rocq negative witness로 닫았다. witness는 Emscripten
    clock과 TLBC index가 일치하지만 eval-breaker와 code instrumentation version이
    다른 상태를 구성한다. 완화된 fast projection은 다음 instruction으로 정상
    진행하지만 generic RESUME은 maintenance slow path를 선택하므로 contextual
    refinement 부정을 kernel이 확인한다. JIT variant는 현재 `tier2-jit` 제외
    observation에서 `_JIT`을 silent projection으로 취급하며 같은 witness를 사용한다.

    adapter 선택은 opcode/concrete template ID가 아니라 `RESUME` family,
    bytecode-control-state value domain, `resume-maintenance-check` generic operation,
    `ResumeCheck`/`ResumeCheckJit` control kind, `_RESUME_CHECK` uop과 version guard
    순서를 사용한다. opcode와 template ID를 바꾼 회귀에서도 같은 adapter가
    선택됐고 pinned/3.15rc1에 rule별 수정 없이 재사용됐다. 반면
    `_Py_emscripten_signal_clock` 두 건은 `signal-handling`, `tlbc_index` 두 건은
    CPython 원문의 `#ifdef Py_GIL_DISABLED` 때문에 `free-threaded-mode` 제외로
    재분류했다. 이 네 건은 열린 상태이며 guard 필요성으로 세지 않는다.

    pinned/3.15rc1은 `142 guard-necessary + 6 safe-relaxation + 124 open-obligation`,
    open 원인은 `trusted 29 + mutation 54 + model 29 + profile 12`다. runtime 축은
    `model-projection-observed 76 + not-assessed 196`으로 유지한다. RESUME_CHECK가 없는
    3.14 inventory는 `56 + 3 + 113`을 유지한다. 148개 structural adapter kernel
    compile을 포함한 guard-analysis 회귀 43개가 통과했다.

    current RQ2 implementation hash는 `b2f46274048c…`다. pinned/3.14/RC1 report
    ID는 `a1517b94c1c0…`/`944d0ccb9256…`/`49b44060a754…`, replay receipt ID는
    `00b9b7b53c03…`/`dde9ea5e1463…`/`afabd504318b…`다. 세 report의 deterministic
    `--check`와 세 receipt의 `--check-result`가 모두 통과했다.

85. [x] `STORE_SUBSCR_{DICT,LIST_INT}`의 열린 guard 여덟 건을 의미별로 분리했다.
    dict mapping-table presence와 `mp_ass_subscript == _PyDict_StoreSubscript` 두 조건을
    삭제하면 generic user mapping dispatch와 unchecked direct dict mutation이
    달라진다. list index compactness 삭제와 exactness+compactness 동시 삭제는
    `_PyLong_CompactValue`의 physical precondition을 깨뜨리고, exact-list 삭제는
    list subclass의 사용자 `__setitem__`을 우회하며, bounds 삭제는 generic
    `IndexError` 대신 unchecked slot 접근에 도달한다. 이 여섯 완화는 원래 guard가
    실패하고 완화 guard가 통과하는 Rocq negative witness로 닫았다.

    반대로 index의 exactness만 삭제하고 compact payload 조건을 유지하는 완화는
    `PyObject_SetItem`의 list index 변환과 direct list mutation이 모든 guard 통과
    상태에서 같은 alias-visible update를 만든다는 보편 refinement theorem으로
    증명했다. 단일 subclass 예제를 일반화한
    `CPythonStoreSubscr.weakened_list_refinement`를 공통 model에 추가했고, 이 결과는
    일곱 번째 maximal `safe_generalization_recommendation`이다. list 자체의 subclass
    효과는 `VListSubclass`/custom mapping behavior로 명시해 index와 container의
    exactness를 혼동하지 않는다. `LOCK_OBJECT` guard는 `Py_GIL_DISABLED` 전용이므로
    free-threaded 제외 profile에서 결론 없이 남겼다.

    adapter는 opcode/concrete template ID가 아니라 `STORE_SUBSCR` family,
    alias-visible mutation domain, generic item-assignment operation,
    `StoreDict`/`StoreListInt` kind와 guard uop/역할로 선택된다. rename 회귀와 수정된
    `StoreSubscrCRISProof.store_subscr_ctx_refines` 재컴파일도 통과했다.
    pinned/3.15rc1은 `148 guard-necessary + 7 safe-relaxation + 117 open-obligation`,
    open 원인은 `trusted 25 + mutation 52 + model 27 + profile 13`이다. runtime 축은
    `model-projection-observed 76 + not-assessed 196`이며, 해당 family가 없는 3.14는
    `56 + 3 + 113`을 유지한다. 155개 structural adapter kernel compile을 포함한
    guard-analysis 회귀 44개가 통과했다.

    current RQ2 implementation hash는 `10be157194d5…`다. pinned/3.14/RC1 report
    ID는 `bbf486c12df7…`/`dd6f9145bf0b…`/`bc4591ce37d8…`, replay receipt ID는
    `5f80f8dc4b92…`/`1f50bf22bc7b…`/`1495efe07000…`다. 세 report의 deterministic
    `--check`와 세 receipt의 `--check-result`가 모두 통과했다.

86. [x] `BINARY_OP_SUBSCR_GETITEM`의 Python-frame entry guard 다섯 건을 공통
    negative witness로 닫았다. PEP 523 guard 삭제는 generic hook event와 unchecked
    fast call의 event trace를 갈라놓고, heap-type 및 cached-pointer non-null 삭제는
    heap-layout/NULL dereference physical precondition 밖으로 나간다. function-version
    삭제는 stale cached `__getitem__`과 generic current lookup의 결과·call event를
    다르게 만들고, stack-space 삭제는 checked generic invocation과 unchecked frame
    push를 구분한다. 모든 witness는 완화 guard 통과, 원래 guard 실패, contextual
    refinement 부정을 Rocq kernel에서 확인한다.

    `SubscriptGetitem.v`의 generic semantics에 PEP 523 hook event와 function arity
    error를 추가한 뒤 기존 cache construction/soundness와
    `SubscriptCRISProof.subscript_ctx_refines`를 다시 증명했다. adapter는 opcode나
    concrete template ID가 아니라 `BINARY_OP` family, heap-type/subscript domain,
    generic subscript operation, getitem/frame protocol과 guard uop/순서로 선택된다.
    3.15의 `python-getitem-frame`과 3.14의
    `python-getitem-frame-all-deopt`/two-positional-all-deopt dialect를 같은 의미
    구조로 허용해, 3.14에서도 다섯 건이 별도 rule backend 없이 재사용됐다.

    pinned/3.15rc1은 `153 guard-necessary + 7 safe-relaxation + 112 open-obligation`,
    open 원인은 `trusted 25 + mutation 49 + model 25 + profile 13`이다. 3.14도
    `61 guard-necessary + 3 safe-relaxation + 108 open-obligation`으로 개선됐고 open
    원인은 `trusted 20 + mutation 38 + model 47 + profile 3`이다. pinned runtime 축은
    `model-projection-observed 76 + not-assessed 196`으로 유지한다. 160개 structural
    adapter kernel compile을 포함한 guard-analysis 회귀 45개가 통과했다.

    current RQ2 implementation hash는 `7c4167992b7a…`다. pinned/3.14/RC1 report
    ID는 `c2f937ee2328…`/`b0f51e9764ce…`/`72cfeecea18f…`, replay receipt ID는
    `bcccb74443ac…`/`0dba36abf877…`/`7a72a578ac26…`다. 세 report의 deterministic
    `--check`와 세 receipt의 `--check-result`가 모두 통과했다.

87. [x] `LOAD_GLOBAL_MODULE`과 `LOAD_GLOBAL_BUILTIN`의 세
    `PyDict_CheckExact` 완화를 `trusted-contract-gap`에서 결론적
    `guard-necessary`로 이전했다. CPython generic
    `_PyEval_LoadGlobalStackRef`는 globals 또는 builtins 중 하나라도 exact dict가
    아니면 `PyMapping_GetOptionalItem`으로 lookup하여 dict subclass의
    `__getitem__`을 관찰할 수 있다. 반면 완화된 specialized 경로는
    `ma_keys`/unicode entry를 직접 읽으므로 같은 mapping effect를 건너뛴다.

    `LoadGlobal.v`에 raw entry와 mapping-visible entry를 분리한 namespace 모델을
    추가했다. module globals, builtin-path globals, builtin-path builtins 각각에서
    완화 guard는 통과하고 원래 guard는 실패하며 generic 결과와 raw cache projection이
    달라지는 negative witness를 Rocq kernel로 증명했다. 세 Python projection도 같은
    차이를 관찰했다. adapter는 opcode나 concrete template ID가 아니라
    `LOAD_GLOBAL` family, ordered-global-lookup operation, `LoadModule`/`LoadBuiltin`
    kind, `PyDict_CheckExact` helper와 guard uop 위치로 선택된다. 기존 positive
    `LoadGlobalCRISProof.load_global_ctx_refines`도 mapping effect가 추가된 모델에서
    다시 컴파일됐다.

    pinned/3.15rc1은 `156 guard-necessary + 7 safe-relaxation + 109 open-obligation`,
    open 원인은 `trusted 22 + mutation 49 + model 25 + profile 13`이다. pinned runtime
    축은 `model-projection-observed 79 + not-assessed 193`이다. 3.14에는 해당
    exactness mutation이 없어 `61 + 3 + 108`과 원인 분포를 유지한다. 163개
    structural adapter kernel compile을 통과했고, guard-analysis 회귀의 기존 고정
    기대값도 새 결론 분포에 맞춰 갱신했다.

    current RQ2 implementation hash는 `043e80a30c63…`다. pinned/3.14/RC1 report
    ID는 `ae5b72db87cc…`/`ee406a8e571c…`/`7f88b6cf2e73…`, replay receipt ID는
    `5c7d54e70671…`/`5ea306af1bc3…`/`5c6d790b3a42…`다. 세 report의 deterministic
    `--check`와 세 receipt의 `--check-result`가 모두 통과했다.

88. [x] `call.python-function-frame-entry.v1`의 direct/bound × exact/general
    네 variant에 남아 있던 guard 의무 23건과, 잘못 `safe-relaxation`으로 분류됐던
    direct-exact recursion 삭제 한 건을 함께 재검증했다. `CallPyExactArgs.v`의 generic
    semantics에 recursion budget 0의 `ERecursionError`와 PEP 523 hook event를 추가하고,
    exact bound method가 담은 callable이 실제 Python function인지 나타내는
    `function_exact` physical condition을 분리했다. 네 기존 guard-sufficiency/
    refinement/deopt theorem은 이 효과를 포함한 모델에서 다시 kernel-checked됐다.

    guard 분석기는 opcode나 concrete template ID 대신 `CALL` family,
    `python-call-with-frame-and-exception-effects` domain/generic operation,
    `call_frame_variant`와 guard uop/helper 역할로 24개 공통 negative witness를
    생성한다. 각 witness는 완화 guard 통과, 원래 guard 실패, fast/generic 관찰 차이를
    Rocq에서 증명한다. PEP 523, callable/method/inner-function shape, self-null,
    function-version, arity, stack-space, recursion 역할의 24개 생성물을 개별 컴파일했고,
    opcode와 template ID를 함께 rename한 structural routing 회귀도 통과했다.
    `PyMethod_Type`은 subclass 가능한 type이 아니므로 exact-type→subclass 변형 대신
    실제 strict relaxation인 conjunct deletion을 생성하도록 mutation grammar도
    바로잡았다.

    그 결과 pinned/3.15rc1은 `180 guard-necessary + 6 safe-relaxation + 86
    open-obligation`이며, open 원인은 `trusted 19 + mutation 40 + model 14 + profile
    13`이다. pinned runtime 축은 `model-projection-observed 79 + not-assessed 193`이다.
    3.14에는 이 네 CALL frame variant가 없어 기존 `61 + 3 + 108`을 유지한다. 전체
    186개 structural adapter kernel compile과 guard-analysis 회귀 46개가 통과했고,
    `CallCRISProof.vo`도 다시 빌드했다.

    current RQ2 implementation hash는 `38d89267bfb3…`다. pinned/3.14/RC1 report
    ID는 `33492ab9e344…`/`fca91fe565df…`/`23f35846bab0…`, replay receipt ID는
    `bcdb6add86bd…`/`eeed2567b244…`/`b4eab25e62be…`다. 세 report validator와 세
    strict replay가 모두 통과했다. 다음 가장 큰 열린 family는
    `call.exact-method-descriptor.v1`의 18건이다.

89. [x] `call.exact-method-descriptor.v1`의 네
    `CALL_METHOD_DESCRIPTOR_{FAST,FAST_WITH_KEYWORDS,NOARGS,O}` variant에 남아 있던
    18개 guard obligation을 결론 냈다. method descriptor shape, C calling
    convention, arity 및 `NOARGS`/`O` recursion 조건을 삭제한 14개 영역은 generic과
    fast 관찰이 달라지는 Rocq negative witness로 `guard-necessary`가 됐다. receiver
    guard 네 건은 exact type에서 subtype으로 넓힌 모든 상태에 대해 positive
    contextual refinement를 증명해 `safe-relaxation`이 됐다. 즉 현재 hybrid contract
    아래 추천 조건은 `Py_IS_TYPE(self, method->d_type)`가 아니라 더 일반적인
    `PyObject_TypeCheck(self, method->d_type)`이다.

    `CallMethodDescriptor.v`에 receiver compatibility 상태, subtype guard/fast-path
    precondition, specialized semantics와 guard-sufficiency/refinement theorem을
    추가했다. mutation grammar는 subclass가 불가능한 `PyMethodDescr_Type` exactness는
    conjunct deletion으로, 실제 receiver exactness만 exact-type-to-subclass로
    분리한다. adapter routing은 opcode/template 이름이 아니라 `CALL` family,
    exact-method-descriptor value domain, generic direct-call operation, 호출 convention과
    guard 역할을 사용한다. 그 결과 3.15 split-guard variant뿐 아니라 3.14의
    `*-consuming` action-inline dialect에서도 같은 네 positive/14 negative adapter가
    rule별 수정 없이 선택됐다.

    pinned/3.15rc1은 `194 guard-necessary + 10 safe-relaxation + 68
    open-obligation`이며 open 원인은 `trusted 11 + mutation 38 + model 6 + profile
    13`이다. 3.14는 `75 + 7 + 90`이며 open 원인은 `trusted 9 + mutation 41 + model
    37 + profile 3`이다. 전체 204개 structural adapter를 kernel-check했고
    `CallCRISProof.vo`와 guard-analysis 회귀 47개가 통과했다.

    current RQ2 implementation hash는 `eeac2fd88b1e…`다. pinned/3.14/RC1 report
    ID는 `45a9b2040d63…`/`4a251bea659d…`/`bf2f4350dad1…`, strict replay receipt ID는
    `b2b9fb80168f…`/`b88c8a94ecd9…`/`4c5284d2f099…`이며 세 replay가 모두 통과했다.
    다음 최대 open family는 각각 8건인
    `call.fixed-purpose-observable-completion.v1`과
    `call.frame-entry-missing-recursion-guard.v1`이다.

90. [x] `call.fixed-purpose-observable-completion.v1`의
    `CALL_BUILTIN_CLASS`, `CALL_ISINSTANCE`, `CALL_LIST_APPEND`에 남은 8개 guard
    obligation을 재검증했다. callable type과 `tp_vectorcall`, fixed call layout,
    interpreter callable identity, non-null self를 제거한 여섯 영역은 raw fast helper의
    physical precondition 또는 generic external-call observation이 달라지는 Rocq
    negative witness로 `guard-necessary`가 됐다. 3.15 `CALL_LIST_APPEND`의 exact-list
    guard는 별도의 exact/compatible 상태를 둔 universal positive theorem으로
    `PyList_Check`까지 안전하게 완화돼 열한 번째 `safe-relaxation`이 됐다. lock 삭제
    한 건은 free-threaded mode 제외와 직접 관련되므로 결론을 만들지 않고
    `profile-exclusion-gap`으로 남겼다.

    adapter는 opcode와 concrete template ID가 아니라 `CALL` family,
    `result+heap+external-call+periodic-exception` domain, fixed-purpose generic operation,
    purpose variant와 guard 역할로 선택된다. opcode/template rename 및 `-consuming`
    dialect 변형 회귀가 통과했다. 그 결과 3.14의 inline guards에도 같은 adapter가
    자동 재사용됐다. 특히 3.14는 이미 `PyList_Check`를 사용하므로 새 safe relaxation은
    없고, 그 일반 조건 자체를 삭제한 mutation은 `guard-necessary`로 증명됐다. 이는
    한 버전에서 찾은 더 일반적인 조건이 다른 버전의 실제 guard와 일치하는
    cross-version RQ2 사례다.

    pinned/3.15rc1은 `200 guard-necessary + 11 safe-relaxation + 61
    open-obligation`이며 open 원인은 `trusted 10 + mutation 31 + model 6 + profile
    14`다. 3.14는 `82 + 7 + 83`이며 open 원인은 `trusted 9 + mutation 33 + model
    37 + profile 4`다. 전체 211개 structural adapter kernel compile과 guard-analysis
    회귀 48개가 통과했다.

    current RQ2 implementation hash는 `336873a0ee5a…`다. pinned/3.14/RC1 report
    ID는 `cb92269ae7ea…`/`6b1d93d85147…`/`cc74645ef814…`, strict replay receipt ID는
    `99daae9464f9…`/`8b321a3df799…`/`57f0ea3ab8e7…`이며 세 replay가 모두 통과했다.
    다음 최대 open family는 8건인
    `call.frame-entry-missing-recursion-guard.v1`이다.

91. [x] `call.frame-entry-missing-recursion-guard.v1`의 8개 open mutation을
    감사한 결과, 이들은 새로운 proof adapter가 필요한 독립 최소성 의무가 아니었다.
    pinned/3.15rc1의 `CALL_EX_PY` 세 건과 `CALL_KW_BOUND_METHOD` 다섯 건은 original
    guard 자체가 이미 kernel-checked `insufficient-guard`이고 runtime specialized
    divergence도 별도 축에서 관찰됐다. original guard가 깨지는 상태는 모든 약한
    guard에도 포함되므로, 그 아래에서 `safe-relaxation`을 추천하거나 새로 추가된
    영역만 보고 `guard-necessary`라고 요약하면 충분성 실패를 가리는 잘못된
    최소성 판정이 된다.

    guard analysis schema v5에 original-sufficiency precedence gate를 추가했다.
    `_build_mutation`은 original status가 `insufficient-guard`이면 adapter 선택과 runtime
    projection을 실행하지 않고 `open-obligation + original-guard-insufficient`로
    fail-closed한다. validator는 input ProofPlan에서 original status를 다시 계산해,
    이 영역에 결론이나 kernel evidence를 임의로 붙인 report를 거부한다. 3.14에서는
    `CALL_KW_BOUND_METHOD`의 다섯 mutation에 같은 정책이 자동 적용된다.

    결론 합계는 pinned/3.15rc1 `200 necessary + 11 safe + 61 open`, 3.14
    `82 + 7 + 83`으로 유지되지만 원인 taxonomy가 정확해졌다. pinned/rc1 open 원인은
    `trusted 9 + mutation 25 + model 5 + profile 14 + insufficient-original 8`, 3.14는
    `trusted 9 + mutation 29 + model 36 + profile 4 + insufficient-original 5`다.
    전체 211개 adapter와 guard-analysis 회귀 50개가 통과했다.

    current implementation hash는 `589deda4fd57…`다. pinned/3.14/RC1 schema v5
    report ID는 `11dcb1db76fc…`/`740195bdb40e…`/`72f2c51a0803…`, strict replay receipt
    ID는 `14b89832edad…`/`b8e5aa48c8d5…`/`d8a396f9ea21…`이며 모두 통과했다. 지배된
    8건을 제외한 다음 최대 actionable open family는 7건인
    `iterator.for-iter-tagged-dispatch.v1`이다.

92. [x] `iterator.for-iter-tagged-dispatch.v1`의 7개 actionable open을 source
    protocol별로 감사해 세 건을 kernel 결론으로 이전했다. generic generator
    semantics에 PEP 523 frame-hook 관찰을 명시하고, guard를 삭제한 direct frame
    진입이 hook을 우회하는 negative witness를 추가했다. list/tuple subtype에는
    ordinary self-iterator의 NULL marker와 사용자 `__next__` 결과를 모델링해,
    exact-type→subclass 완화가 tagged-index fast-path precondition과 generic 결과를
    모두 깨뜨리는 negative witness를 공통 generator로 증명했다. 두 subtype witness는
    Python projection에서도 generic 값과 builtin physical payload의 차이를 관찰했다.

    pinned과 3.15rc1에서는 rule 이름이나 concrete template 등록 없이 같은 세
    structural adapter가 자동 선택돼 각각 `203 guard-necessary + 11 safe-relaxation +
    58 open-obligation`이 됐다. pinned/rc1 open 원인은 `trusted 7 + mutation 24 +
    model 5 + profile 14 + insufficient-original 8`이다. 3.14에는 이 FOR_ITER
    dialect가 없어 합계 `82 + 7 + 83`과 원인 분포가 유지됐다. 남은 FOR_ITER 네
    건은 free-threaded 전용 두 건과 non-subclassable generator/range type의 finality를
    source-bound trusted contract로 만들어야 하는 두 건이다. 후자는 syntactic
    완화를 곧바로 “더 일반적인 guard”로 추천하지 않고 추가 상태가 실제 존재하는지
    먼저 증명해야 한다.

    변경된 `ForIter.v`, 다섯 extracted module, `ForIterCRISProof.vo`가 다시 빌드됐고
    전체 214개 structural adapter compile을 포함한 guard-analysis 회귀 50개가
    통과했다. current implementation hash는 `27f436bc96c9…`다.
    pinned/3.14/RC1 report ID는 `ca26596cedfa…`/`6a4eead512b5…`/
    `57cc44c3cd9b…`, strict replay receipt ID는 `be598b03cb83…`/
    `e92833585c04…`/`3a363a5e29f1…`이며 세 replay가 모두 통과했다. 다음 활성
    작업은 final-type/source-contract 두 건을 vacuous relaxation과 actionable
    generalization으로 구분하는 contract/evidence 표현을 설계하거나, 다음 큰
    actionable open family의 structural coverage를 확장하는 것이다.

93. [x] final runtime type의 exact-type→subclass mutation을 `safe-relaxation`으로
    잘못 추천하지 않도록 guard analysis schema v6에 `guard-equivalent` 결론을
    추가했다. `PyGen_Type`과 `PyRangeIter_Type` 선언은 각각
    `Objects/genobject.c`/`Objects/rangeobject.c`의 전체 파일 SHA-256, 선언/flags line,
    source commit에 묶인 finality trusted contract로 catalog화했다. 두 타입 모두
    `Py_TPFLAGS_BASETYPE`이 없으므로 proper subtype domain이 비어 있다는 계약이다.
    새 commit에는 이 계약이 자동 적용되지 않으며 structural matcher는 adapter를
    선택하지 않고 다시 `trusted-contract-gap`으로 fail-closed한다.

    공통 Rocq adapter는 exact와 subtype candidate를 명시하고 source-admissible
    runtime type에 대해 original/relaxed guard가 동치임을 증명한다. evidence는
    `mutated-guard-equivalence`, `source_domain_extension=empty`, contract payload를
    mutation/theorem/source/kernel artifact와 함께 hash로 묶는다. validator는 contract
    flags나 commit을 변조한 report를 거부하며, `guard-equivalent`를
    `optimization_candidate` 또는 `safe_generalization_recommendations`에 넣는 것도
    거부한다.

    pinned/3.15rc1 결과는 각각 `203 necessary + 11 safe + 2 equivalent + 56 open`이
    됐고, open 원인은 `trusted 5 + mutation 24 + model 5 + profile 14 +
    insufficient-original 8`이다. 3.14에는 해당 FOR_ITER dialect가 없어
    `82 necessary + 7 safe + 83 open`을 유지한다. 전체 216개 structural adapter
    kernel compile과 guard-analysis 회귀 53개가 통과했다. current schema v6
    implementation hash는 `fc3dde3579d4…`다. pinned/3.14/RC1 report ID는
    `b5b1615b5135…`/`d987f2d8c996…`/`1ed1dd08d8e3…`, strict replay receipt ID는
    `31453139ec97…`/`18d0a54cfd51…`/`476ca4be77ea…`이며 모두 통과했다.

94. [x] `call.exact-builtin-class-one-arg.v1`의 여섯 open mutation을
    `CALL_STR_1`, `CALL_TUPLE_1`, `CALL_TYPE_1`의 kind와 `self-null`/
    `callable-identity` guard 역할만으로 선택되는 공통 structural adapter로
    닫았다. self-null guard가 없으면 generic 경로는 두 인자를 받은 builtin class
    call로 `TypeError`를 내지만 fixed helper는 한 인자 결과를 반환한다. callable
    identity guard가 없으면 generic 경로는 교체된 callable 결과를 반환하지만 fast
    path는 고정 builtin helper를 호출한다. 두 차이를 `CallOneArg.v` 상태와 관찰로
    구성한 Rocq `guard_necessary` witness가 kernel에서 통과했고, 여섯 Python model
    projection도 모두 `diverges=true`를 관찰했다.

    pinned/3.15rc1 결과는 각각 `209 necessary + 11 safe + 2 equivalent + 50 open`이
    됐고, open 원인은 `trusted 5 + mutation 18 + model 5 + profile 14 +
    insufficient-original 8`이다. 해당 dialect가 없는 3.14는
    `82 necessary + 7 safe + 83 open`을 유지한다. 전체 222개 structural adapter
    kernel compile을 포함한 guard-analysis 회귀 55개와 세 report validator가
    통과했다. current schema v6 implementation hash는 `c34078dc67b9…`다.
    pinned/3.14/RC1 report ID는 `0af5bec32ab4…`/`0828c449e701…`/
    `2776f63e216b…`, strict replay receipt ID는 `a693a44d7313…`/
    `c75e034a60d1…`/`6bab29d380ac…`이며 모두 통과했다.

95. [x] `call.fixed-purpose-native-one-arg.v1`의 여섯 open mutation을
    `CALL_BUILTIN_O`/`CALL_LEN` kind와 guard 역할만으로 라우팅하는 공통 adapter로
    닫았다. `METH_O` calling convention, one-argument arity, C-call recursion,
    len의 null-self와 callable identity 삭제 다섯 건은 `CallFixedPurpose.v` 상태에서
    mutated guard가 통과하고 original guard가 실패하며 generic/fast 관찰이 달라지는
    Rocq `guard_necessary` witness로 kernel check됐다. 안전하게 표현할 수 있는 arity,
    recursion, len 두 건은 Python model projection에서도 차이를 관찰했고, 잘못된 C
    function signature 호출이 될 convention 삭제는 runtime을 강제하지 않았다.

    `PyCFunction_CheckExact`에서 `PyCFunction_Check`로의 완화는 별도 반례가 아니라
    `guard-equivalent`로 결론 났다. `PyCFunction_Type`은 runtime subclass를 허용하지
    않고 유일한 built-in static subtype `PyCMethod_Type`은 constructor상
    `METH_METHOD | METH_FASTCALL | METH_KEYWORDS`만 사용하므로, retained `METH_O`
    조건과 함께라면 완화 영역이 비어 있다. 이 계약은 pinned/RC1 source commit과
    `Include/methodobject.h`/`Objects/methodobject.c` 전체 SHA-256에 묶였으며 unknown
    commit과 tampered contract는 fail-closed한다.

    pinned/3.15rc1 결과는 각각 `214 necessary + 11 safe + 3 equivalent + 44 open`이
    됐고, open 원인은 `trusted 4 + mutation 13 + model 5 + profile 14 +
    insufficient-original 8`이다. 3.14는 `82 necessary + 7 safe + 83 open`을
    유지한다. 전체 228개 structural adapter compile을 포함한 guard-analysis 회귀
    58개, 세 report validator와 strict replay가 통과했다. implementation hash는
    `97b02ce6965a…`다. pinned/3.14/RC1 report ID는 `a3ec0359f038…`/
    `1be6cf2b0c9c…`/`e9affeda1a25…`, replay receipt ID는
    `3b0aaf6a62f4…`/`339afa20ff64…`/`5d7011c7505f…`다.

96. [x] `call.cached-init-frame-entry.v1`의 pinned/RC1 여섯 guard와 3.14
    consuming dialect의 다섯 guard를 공통 `CallAllocInit.v` mutation model로
    닫았다. `GuardComponent`는 PEP 523, self-null, callable-type, type-version,
    recursion, combined init+cleanup frame stack-space를 구분하고, 해당 component만
    제거한 guard와 explicit counterexample state를 생성한다. 원래 guard는 false,
    mutated guard는 true이고 cached init/cleanup completion과 generic class-call
    completion이 달라짐을 각 `guard_necessary` theorem이 증명한다. 3.14 consuming
    protocol에는 존재하지 않는 recursion guard를 자동 생성하지 않는다.

    `CallAllocInit.v`와 positive CRIS proof closure를 다시 빌드했고, direct 여섯 및
    consuming 다섯 adapter가 모두 kernel compile됐다. self-null, callable-type,
    type-version, recursion은 Python model projection에서도 generic/fast 차이를
    관찰했다. pinned/3.15rc1 결과는 `220 necessary + 11 safe + 3 equivalent +
    38 open`, open 원인은 `trusted 4 + mutation 9 + model 3 + profile 14 +
    insufficient-original 8`이다. 3.14는 `87 necessary + 7 safe + 78 open`으로
    개선됐다. guard-analysis 회귀 60개, 세 validator와 strict replay가 통과했다.
    implementation hash는 `f820440018c0…`다. pinned/3.14/RC1 report ID는
    `853826e5d7e5…`/`a5d32fba0113…`/`638324a2a83e…`, replay receipt ID는
    `01602e918b14…`/`afd6e71ea01d…`/`181ac2490a20…`다.

97. [x] `call.exact-cfunction-fastcall.v1`의 두 direct variant에서 exactness와
    calling-convention mutation 네 건을 닫았다. `METH_FASTCALL` 및
    `METH_FASTCALL | METH_KEYWORDS` guard 삭제는 exact C function이라도 helper가
    기대한 C signature와 실제 vectorcall convention이 다를 수 있으므로
    `CallBuiltinFast.v` 기반 Rocq negative witness로 `guard-necessary`다. unsafe C
    signature 실행은 runtime projection으로 강제하지 않았다.

    exactness→subtype 완화 두 건은 `guard-equivalent`다. source-reachable proper
    static subtype `PyCMethod_Type`은 `METH_METHOD | METH_FASTCALL | METH_KEYWORDS`를
    사용하므로, equality로 검사하는 두 retained convention 어느 쪽에도 들어오지
    않는다. 기존 PyCFunction guard-domain contract를 세 calling convention으로
    parameterize하고 pinned/RC1뿐 아니라 source file SHA가 같은 3.14 commit도
    명시적으로 catalog화했다. unknown commit에서는 adapter가 선택되지 않는다.

    pinned/3.15rc1은 `222 necessary + 11 safe + 5 equivalent + 34 open`, open 원인은
    `trusted 2 + mutation 7 + model 3 + profile 14 + insufficient-original 8`이다.
    3.14도 convention 두 건과 equivalence 두 건이 닫혀 `89 necessary + 7 safe +
    2 equivalent + 74 open`이 됐다. 전체 238개 adapter compile을 포함한
    guard-analysis 회귀 61개와 세 validator/strict replay가 통과했다.
    implementation hash는 `eb1f1ae17d7b…`다. pinned/3.14/RC1 report ID는
    `73fab2cafebf…`/`733495c756f2…`/`d9c933e0a4de…`, replay receipt ID는
    `68f5482aa3c6…`/`772cb47aff7e…`/`d7ddd89b735a…`다.

98. [x] `call.non-python-general-vectorcall.v1`과
    `call.keyword-non-python-vectorcall.v1`의 Python function/bound-method 제외
    guard 네 건을 안전한 완화로 닫았다. 처음 모델은 raw vectorcall을 항상 opaque
    external event로 기록했지만, 이는 Python callable에 대한 실제 C dispatch를
    반영하지 못했다. 모델을 `normalize_call_view` 뒤 Python callable이면 generic
    Python evaluation observation으로, 그 밖이면 external completion으로 분기하도록
    고쳤다. positional CALL은 양쪽 periodic effect를 유지하고, keyword CALL의 추가
    poll 차이는 signal-handling 제외 profile에서 관찰하지 않는다.

    각 conjunct를 삭제한 모든 상태에 대한 positive refinement theorem을
    `CallNonPyGeneral.v`와 `CallKw.v`에 추가했다. structural matcher는 CALL/CALL_KW
    family, value domain, generic operation, callable-exclusion stability protocol,
    direct 또는 consuming vectorcall execution protocol과 guard predicate 역할만을
    사용한다. 따라서 opcode와 template ID를 바꾼 회귀, pinned/RC1 direct-uop,
    3.14 consuming dialect에서 같은 네 adapter가 선택됐다. source-bound contract는
    다섯 C/header 파일의 commit별 SHA-256과 dispatch chain을 기록하며, unknown
    commit 및 contract digest 변조는 validator가 거부한다.

    pinned/3.15rc1은 `222 necessary + 15 safe + 5 equivalent + 30 open`이며 open
    원인은 `trusted 2 + mutation 3 + model 3 + profile 14 +
    insufficient-original 8`이다. 3.14는 `89 necessary + 11 safe + 2 equivalent +
    70 open`으로 줄었다. 전체 242개 structural adapter compile을 포함한
    guard-analysis 회귀 63개, 관련 CRIS positive proof 재빌드, 세 validator와 strict
    replay가 통과했다. implementation hash는 `5850393d34be…`다.
    pinned/3.14/RC1 report ID는 `4d21ffc94582…`/`f2d101924f49…`/
    `f8f0da11c21c…`, replay receipt ID는 `7f91d3ea9abd…`/
    `c5f2bc5d6358…`/`813a69eceb1e…`다.

99. [x] `call.keyword-python-frame-entry.v1`의 direct Python keyword-call
    guard 네 건을 공통 `CallKw.v` mutation model로 닫았다. PEP 523 hook,
    callable의 Python-function shape, cached function version, recursion budget를
    `KwPyGuardComponent`로 매개변수화하고, 해당 component만 삭제한 guard와 각
    counterexample state를 생성한다. mutated guard는 통과하고 원래 guard는
    실패하며, generic의 hook/external/stale-function/recursion-error 관찰과 fast
    frame completion이 달라짐을 하나의 `call_kw_py_guard_necessary` 정리로
    증명했다. 새 PEP 523 event를 포함한 뒤에도 정상 `CALL_KW_PY` CRIS refinement를
    다시 빌드했다.

    matcher는 opcode와 concrete template ID 대신 `CALL_KW` family, Python keyword
    frame value domain과 generic operation, function-version stability protocol,
    direct 또는 implicit-stack execution protocol, uop/predicate 역할을 사용한다.
    opcode/template rename 회귀와 CPython 3.14 implicit-stack dialect에서도 네
    adapter가 별도 등록 없이 선택됐다. 실행 protocol이 알려진 집합 밖이면
    fail-closed로 adapter를 선택하지 않는다.

    pinned/3.15rc1은 `226 necessary + 15 safe + 5 equivalent + 26 open`이며 open
    원인은 `trusted 2 + mutation 1 + model 1 + profile 14 +
    insufficient-original 8`이다. 3.14는 `93 necessary + 11 safe + 2 equivalent +
    66 open`이다. 전체 246개 structural adapter kernel compile을 포함한
    guard-analysis 회귀 64개, 세 validator와 strict replay가 통과했다.
    implementation hash는 `26752be3dd4e…`다. pinned/3.14/RC1 report ID는
    `8d92791d55e7…`/`48a61b31ad45…`/`d8baab1b58cc…`, replay receipt ID는
    `9c67b00f0d4b…`/`8e400f4d709e…`/`a659d64f1ded…`다.

100. [x] pinned의 마지막 model/template/contract gap 네 건을 닫았다.
    `SEND_GEN` generic semantics에 PEP 523 evaluator 관찰을 추가하고, 해당 guard만
    삭제하면 fast generator resume과 generic hook 결과가 달라지는
    `send_gen_pep523_guard_necessary` 정리를 증명했다. 정상 SEND CRIS refinement도
    새 관찰 모델 아래 다시 빌드했다.

    `CALL_EX_NON_PY_GENERAL`은 반대로 exact-default-Python-function 제외 guard를
    삭제해도 안전하다. fast `PyObject_Call`이 `_PyObject_Call`,
    `_PyVectorcall_Call`, `_PyFunction_Vectorcall`, `_PyEval_Vector`를 거쳐 generic과
    같은 Python-call 관찰로 돌아오는 경로를 `CallEx.v`에 모델링하고, 모든 상태에
    대한 positive refinement를 증명했다. 이 결론은 다섯 C/header 파일의
    commit별 SHA-256을 가진 extended-call vectorcall contract가 있을 때만 선택되며
    unknown commit에서는 fail-closed한다.

    `SEND_GEN`의 generator/coroutine union exactness와 `SEND_ASYNC_GEN`의 asend
    exactness 완화 두 건은 `guard-equivalent`다. `PyGen_Type`, `PyCoro_Type`,
    `_PyAsyncGenASend_Type` 모두 `Py_TPFLAGS_BASETYPE`이 없어 proper runtime subtype이
    source universe에 없다. 이 과정에서 기존 finality catalog가 3.14 commit에도
    3.15 `genobject.c`/`rangeobject.c` hash를 사용하던 source-binding 오류를 발견해,
    3.14의 실제 `9f130a9c…`/`01462a44…` digest와 declaration/flags line으로
    수정하고 회귀를 추가했다.

    pinned/3.15rc1은 `227 necessary + 16 safe + 7 equivalent + 22 open`이며,
    열린 항목은 `profile 14 + insufficient-original 8`뿐이다. 즉 pinned에는
    model/template/contract gap이 남아 있지 않다. 3.14는 이번 새 SEND/CALL_EX
    dialect가 같은 binding으로 노출되지 않아 `93 necessary + 11 safe + 2 equivalent
    + 66 open`을 유지하며, source hash만 바로잡아 재검증했다. 전체 250개 adapter
    kernel compile과 guard-analysis 회귀 66개, 세 validator/strict replay가
    통과했다. implementation hash는 `c10e74b6406c…`다. pinned/3.14/RC1 report ID는
    `d571494b64cc…`/`abff62cf6c4f…`/`6c26abe3c15d…`, replay receipt ID는
    `0b8d6e26c57e…`/`1feb0b5765d9…`/`e51a7e5983ae…`다.

101. [x] 기존 증명과 contract를 수정된 CPython 3.14 guard dialect에 구조적으로
    재사용해, 그 revision의 마지막 model/template/contract gap 57건을 닫았다.
    direct/bound × exact/general `CALL`의 implicit-stack protocol 24건은 family,
    call-frame variant와 transfer protocol, guard 역할로 선택한다. 3.14
    `LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN`의 monolithic frame guard 4건은 기존 callable
    model에 재사용하고, `LOAD_ATTR_PROPERTY`의 live-code-shape 6건은 type version,
    PEP 523, code flags, keyword-only arity, positional arity, stack space를 별도 상태와
    Rocq witness로 모델링했다. 따라서 세 code-shape 조건 중 어느 조건이 필요한지
    서로 독립적으로 kernel refutation한다.

    `LOAD_ATTR_{INSTANCE_VALUE,MODULE,SLOT,WITH_HINT}`의 tier-1 owner-close protocol
    14건은 cache/stability/execution/part protocol tuple로 기존 direct-cache 정리를
    재사용한다. consuming exact-int binary 6건은 operation과 `_PyLong_*` helper
    protocol로, consuming compact-int compare 2건은 comparison kind와 live compactness
    predicate로, consuming exact-dict subscript 1건은 `KExactDict` container relaxation
    witness로 닫았다. opcode와 template ID를 바꾼 회귀는 같은 adapter를 선택하고,
    helper/execution/part protocol을 알 수 없는 값으로 바꾸면 모두 fail-closed한다.

    3.14 결과는 `150 necessary + 11 safe + 2 equivalent + 9 open`으로,
    이전 snapshot의 66 open에서 57건 감소했다. 남은 9건은 `profile 4 +
    insufficient-original 5`뿐이며 model/template/contract gap은 0이다.
    pinned/3.15rc1은 `227 necessary + 16 safe + 7 equivalent + 22 open`을 그대로
    유지한다. `LoadAttrCallable.v` positive CRIS proof, 10개 3.14 callable negative
    artifact와 exact-dict artifact, 전체 guard-analysis 회귀 68개, 세 revision의
    kernel report와 strict replay가 통과했다. implementation hash는
    `7dc4036b5def…`다. pinned/3.14/RC1 report ID는
    `b663d527e474…`/`2275daecab0c…`/`c3933c99ea9a…`, replay receipt ID는
    `7f271927011a…`/`4e3fe10d96da…`/`54e2c5e0e872…`다.

102. [x] `original-guard-insufficient`를 단순한 열린 결과로 끝내지 않고, 알려진
    구조적 failure protocol에서 빠진 guard를 자동 합성하고 Rocq kernel로 검증하는
    schema v7 경로를 추가했다. pinned/3.15rc1의 `CALL_EX_PY`와
    `CALL_KW_BOUND_METHOD`, 3.14 implicit-stack dialect의
    `CALL_KW_BOUND_METHOD`는 모두 unchecked Python-frame recursion transfer라는
    semantic protocol로 선택된다. opcode와 template ID를 바꿔도 같은 repair
    adapter를 선택하고, execution protocol을 알 수 없는 값으로 바꾸면 fail-closed로
    후보를 만들지 않는다.

    합성 결과는 source-level `_CHECK_RECURSION_REMAINING`을 frame transfer 전에
    추가하고 성공 조건을 `1 < py_recursion_remaining`으로 둔다. `CallEx.v`와
    `CallKw.v`의 guarded refinement theorem은 정상 guarded 영역에서 generic CALL과
    fast path가 관찰상 일치함을 증명하며, 별도 정리는 기존 recursion
    counterexample가 repaired guard에서 제외됨을 확인한다. 보고서는 repair identity,
    입력 rule/source/NSIR/template-binding digest, generated `.v`, `.vo`, theorem과
    kernel checker를 content-addressed evidence로 묶는다. validator는 후보 누락·추가,
    identity/조건/theorem/source/artifact 변조와 알려지지 않은 adapter를 거부하고,
    strict replay는 임시 artifact root에서 같은 repair를 다시 컴파일한다.

    pinned과 3.15rc1은 repair 후보 `2/2 proved`, 3.14는 `1/1 proved`다. 기존 완화
    lattice 수치는 pinned/RC1 `227 necessary + 16 safe + 7 equivalent + 22 open`,
    3.14 `150 necessary + 11 safe + 2 equivalent + 9 open`으로 유지된다. repair는
    원래 source guard의 문제를 고치는 별도 recommendation이므로 불충분한 원래
    guard 아래의 8/5개 dominated mutation을 거짓 최소성 결론으로 바꾸지 않는다.
    전체 guard-analysis 회귀 71개, 관련 CALL Rocq/CRIS targets, 세 validator와 strict
    replay가 통과했다. schema v7 implementation hash는 `e4887f39f796…`다.
    pinned/3.14/RC1 report ID는
    `f769fcb7c200…`/`699a8ed0a015…`/`d44919ab1600…`, replay receipt ID는
    `a77f7ad3275a…`/`be8d924fe1af…`/`92a706b4e1b8…`다. 다음 단계는 proved repair를
    기준 guard로 다시 mutation해 recursion 조건 자체의 필요성·최소성을 자동
    분류하는 것이다.

103. [x] proved guard-strengthening을 다시 mutation해 “보강 조건이 너무 빡빡한가”와
    “더 일반적인 안전 조건은 무엇인가”를 자동 판정하는 schema v8 repair-minimality
    lattice를 추가했다. 각 recursion repair에서 (a) 보강 guard 전체 삭제와
    (b) 임계값 `1 < remaining`을 `0 < remaining`으로 완화한 후보를 생성한다.
    삭제 후보는 remaining=0의 기존 refinement refutation으로
    `guard-necessary`, threshold 후보는 모든 `remaining > 0` 상태의 positive
    refinement로 `safe-relaxation`이다. remaining=1이 원래 repaired guard는
    실패하지만 relaxed guard는 통과함을 별도 Rocq strict-extension theorem으로
    증명해 `guard-equivalent`와 구분한다.

    pinned/3.15rc1은 repair mutation `2 necessary + 2 safe`, 3.14는
    `1 necessary + 1 safe`다. 각 safe 후보는
    `guard_repair_safe_generalization_recommendations`에
    `0 < py_recursion_remaining`을 maximal proven condition으로 기록한다.
    기존 272/172개 guard mutation lattice는 원래 불충분 guard 아래의 dominated
    후보를 계속 open으로 보존하므로 수치는 pinned/RC1
    `227 necessary + 16 safe + 7 equivalent + 22 open`, 3.14
    `150 necessary + 11 safe + 2 equivalent + 9 open`으로 유지된다.

    CPython C 의미도 함께 감사했다. `_Py_EnterRecursivePy`는 진입 전 counter가
    1일 때 호출을 허용하고 post-decrement로 0을 만들며, `_PUSH_FRAME`도 counter를
    정확히 한 번 감소시킨다. 반면 현재 `_CHECK_RECURSION_REMAINING`은 `<= 1`에서
    deopt하므로 remaining=1은 안전하지만 놓치는 영역이다. 다만 이 uop은
    pinned/RC1의 기존 6개, 3.14의 5개 specialization이 공유한다. report는 입력
    ProofPlan에서 이 소비자 집합을 자동 계산하고, 현재 증명은 missing-recursion
    rule만 다루므로 `_CHECK_RECURSION_REMAINING_RELAXED`라는 imaginary rule-local
    variant, `global_shared_helper_change_proved=false`,
    `upstream_ready=false`로만 추천한다. 전역 helper 변경을 proved로 위조하는
    report는 validator가 거부한다.

    repair identity, source realization, shared-consumer set, generated `.v/.vo`,
    refinement/refutation/domain-extension theorem을 content-addressed evidence로
    묶었다. opcode/template rename 재사용, unknown protocol 거부, predicate/theorem/
    witness/source-scope 변조 거부를 포함한 guard-analysis 회귀 74개와 관련 CALL
    Rocq/CRIS target, 세 validator/strict replay가 통과했다. implementation hash는
    `9cbea5e5caaf…`다. pinned/3.14/RC1 report ID는
    `cb16436290a8…`/`31cb913d6b53…`/`2b7547d7a233…`, replay receipt ID는
    `5171d872d59e…`/`74c7e42b75c7…`/`8e44040a2c9a…`다. 이 결과는 버그 수
    집계가 아니라 guard 품질 개선 후보이며, 다음 단계는 공유 helper의 모든
    소비 rule에 numeric-threshold mutation을 확장해 전역 변경 가능성을 증명하거나
    rule-local variant 필요성을 확정하는 것이다.

104. [x] 공유 `_CHECK_RECURSION_REMAINING`의 기존 소비 rule 전체에
    numeric-threshold mutation을 확장한 schema v9을 구현했다. extractor가 보존한
    raw exit predicate `py_recursion_remaining <= 1`을 정확히 인식해
    `<= 0` 완화와 guard 전체 삭제를 서로 다른 후보로 생성한다. opcode/template
    이름이 아니라 CALL family, frame variant, execution protocol,
    `call_alloc_init_kind`에 따라 adapter를 선택하며 unknown protocol은 계속
    fail-closed한다.

    `CallRecursionThreshold.v`는 generic transfer가 필요한 recursion unit을 모두
    확인하고 specialized transfer가 guard 뒤에서 unchecked decrement한다는
    completion-level imaginary specification을 제공한다. `remaining=1`은 원래
    `remaining>1` guard에는 막히지만 relaxed `remaining>0` guard에는 들어오는
    strict-extension witness다. required transfer가 1이면 모든 relaxed state에서
    contextual refinement를 증명하고, required transfer가 2이면 remaining=1에서
    generic recursion error와 specialized two-frame transfer가 달라짐을 refutation한다.
    생성 adapter는 source rule hash와 structural binding, required transfer depth를
    `source-bound-recursion-transfer-depth` trusted contract로 묶는다.

    pinned/RC1의 소비자 6개 중 `CALL_{PY,BOUND_METHOD}_{EXACT_ARGS,GENERAL}` 네 개와
    `CALL_KW_PY`는 1-frame이라 5개 safe-relaxation이다.
    `CALL_ALLOC_AND_ENTER_INIT`은 `_CREATE_INIT_FRAME`의 cleanup shim decrement와
    `_PUSH_FRAME`의 init-frame decrement가 모두 필요해 2-frame이며 threshold 완화가
    guard-necessary다. aggregate 판정은 pinned/RC1의 global helper change를
    `refuted`, patch scope를 `rule-local-new-guard-variant`로 고정한다. 3.14에는
    alloc/init 소비자가 없고 다섯 소비자가 모두 1-frame이므로 해당 revision의
    global helper change는 `proved`다. 어떤 경우에도 patched interpreter A/B와
    성능 검토 전이므로 `upstream_ready=false`다.

    pinned/RC1 main lattice는 278개 후보,
    `228 necessary + 21 safe + 7 equivalent + 22 open`이고, 3.14는 177개 후보,
    `150 necessary + 16 safe + 2 equivalent + 9 open`이다. 기존 repair-minimality
    lattice는 별도 축으로 유지된다. validator는 input ProofPlan에서 소비자 집합과
    mutation set을 다시 계산하고, transfer-depth source contract, nonempty-domain
    theorem, per-rule source scope, aggregate global verdict를 독립적으로 검증한다.
    forged global verdict, local proof의 global 승격, transfer depth 및 domain theorem
    변조 회귀가 모두 거부된다. strict replay stable key에도 domain theorem을 추가했다.

    전체 guard-analysis 회귀 79개가 200.313초에 통과했고, 256개 등록 adapter 전수
    Rocq compile, 세 validator와 isolated strict replay가 통과했다. implementation
    hash는 `8fd1d3f3abf7…`다. pinned/3.14/RC1 report ID는
    `d0ff9e44c0b7…`/`6f1dc0950be7…`/`c6fc36083eac…`, replay receipt ID는
    `df752bc9a3b7…`/`c6ed4a2ef265…`/`d8ef12ce05b5…`다. 이 판정은 버그 수 집계가
    아니라 guard 품질과 patch scope를 찾는 결과다. 다음 단계는 trusted
    transfer-depth mapping을 C macro decrement 자동 추출로 대체하고, rule-local 및
    3.14 global 후보를 실제 patched CPython A/B·성능 실험으로 검증하는 것이다.

105. [x] recursion transfer depth를 extracted macro composition에서 자동 산출하는
    schema v10을 구현했다. 각 ProofPlan의 `positive_proof_binding.macro_parts`에서
    `_CHECK_RECURSION_REMAINING` 소비자와 `_PUSH_FRAME`/
    `_CREATE_INIT_FRAME` 전송 uop을 찾아 순서·개수를 보존하고, 작은 명시적
    `cpython.recursion-transfer-uop-effects.v1` catalog의 단위 효과를 합산한다.
    정상 Python CALL 다섯 개는 depth 1, `CALL_ALLOC_AND_ENTER_INIT`은 depth 2로
    template 이름의 고정 숫자 없이 source-bound contract를 생성한다.

    known protocol에서 guard나 transfer uop이 누락·중복되거나 alloc/init shape가
    맞지 않으면 recursion-threshold theorem adapter 자체를 선택하지 않는다. 이
    변조 회귀는 threshold contract 실패 뒤 guard-deletion refutation adapter로
    fall-through하던 routing 결함을 실제로 찾아냈고, 즉시 `None`을 반환해
    `open-obligation`으로 끝나도록 수정했다. validator는 source ProofPlan에서 같은
    contract를 다시 계산하므로 report의 depth, macro sequence, effect provenance를
    임의로 바꿀 수 없다.

    분류 결과는 schema v9과 동일하다. pinned/RC1은
    `228 necessary + 21 safe + 7 equivalent + 22 open`, 3.14는
    `150 necessary + 16 safe + 2 equivalent + 9 open`이며, 공유 helper 전역 완화는
    pinned/RC1 `refuted`, 3.14 `proved`다. 전체 guard-analysis 회귀 80개가
    200.510초에 통과했고, 256개 adapter 전수 Rocq compile, 세 validator와 isolated
    strict replay가 통과했다. implementation hash는 `29e073983ef7…`다.
    pinned/3.14/RC1 report ID는 `06e4de7d1e4d…`/`b1f28bd4f8cb…`/
    `e40a71ba0718…`, replay receipt ID는 `33eac09991be…`/`39683b1c26c1…`/
    `72184fe07a92…`다. 남은 trust는 두 uop의 decrement effect fact이며, 다음 단계는
    이를 C uop 본문에서 자동 추출하고 proved 후보를 patched CPython A/B·성능
    실험으로 검증하는 것이다.

106. [x] recursion transfer effect를 CPython C uop 본문에서 자동 추출하고,
    revision별 증명 side-dependency closure를 격리했다. extractor schema v8은 각
    uop의 `body_sha256`와 `state_counter_accesses`를 보존하고,
    `py_recursion_remaining--` 같은 직접 access를 statement/body hash와 함께
    정규화한다. guard adapter는 extracted `macro_parts`와 이 access fact의 exact
    set만 결합하며, 누락·변경·조건부·예상 밖 counter access가 있으면 theorem을
    선택하지 않는다.

    ProofPlan schema v11, positive binding schema v3, inventory report schema v12,
    guard report schema v11은 derivation을
    `extracted-macro-parts+extracted-uop-counter-accesses`로 기록한다. trusted
    boundary는 CPython cases-generator tokenization과 fail-closed
    direct-counter-access recognizer이며, per-uop semantic effect catalog는 제거됐다.
    변조 회귀는 `_PUSH_FRAME`/`_CREATE_INIT_FRAME` access의 누락·값 변경·조건부화와
    예상 밖 access를 모두 거부한다.

    held-out 실행은 canonical construction/Header auxiliary를 덮어쓰지 않고,
    source-derived auxiliary부터 generated theorem까지의 transitive Rocq dependency
    closure를 revision/content hash가 붙은 모듈로 복제한다. routed proof가 canonical
    auxiliary module stem을 계속 참조하면 `--preserve-canonical-auxiliaries`가
    fail-closed한다. internal module 이름과 파일 stem이 다른 off-main Header도
    dependency closure 안에서만 허용하며, primary proof path의 own-module invariant는
    유지한다.

    최종 inventory는 pinned/RC1에서 각각 91 extraction-ok + 91 unique,
    `89 proved + 2 verification-failure-region`이고, 3.14는 84개 중
    `60 extraction-ok + 59 proved + 1 verification-failure-region`, 24개
    extraction-failure/not-run이다. run ID는 pinned/3.14/RC1 순서로
    `28440c07ea25…`/`b38f5ff88c41…`/`5826064bfb72…`다. 세 inventory의
    generate/check가 모두 통과했다.

    guard implementation hash는 `8dad9d89a868…`이고 pinned/3.14/RC1 report ID는
    `7a3bcb6cfe66…`/`dcefefa26274…`/`c11c852cfa8f…`, replay receipt ID는
    `f6697e1394c6…`/`3caef11dc8e7…`/`72b77144c73f…`다. 세 report와 세 replay의
    generate/check가 모두 통과했고, artifact isolation·report validation·guard
    analysis·extractor를 합친 회귀 259개가 416.716초에 통과했다. 이 마일스톤은
    guard 품질 분류와 안전한 일반화 후보의 재현성을 강화한 것이며, CPython 버그
    수를 세는 결과가 아니다. 다음 실험은 proved 후보의 patched CPython A/B·성능
    측정, profile 제외 효과 확대, 새 unseen revision의 freeze-first 평가다.

107. [x] kernel-proved safe relaxation을 실제 CPython patch와 runtime domain
     extension으로 연결하는 fail-closed A/B 계층의 첫 사례를 완료했다. 입력은 pinned
     guard report ID `7a3bcb6cfe66…`의 `TO_BOOL_INT` compactness-deletion mutation
     `627e36071a21…`이다. source adapter는 mutation이 maximal proved recommendation이고
     evidence kernel status가 `passed`인지 먼저 확인한 뒤, commit `0a6fa6274a6c…`,
     `Python/bytecodes.c` hash `ea2c40ef2292…`, extracted rule hash
     `f676b7bea33c…`를 모두 대조한다.

     원래 `_GUARD_TOS_INT`는 binary/subscript/compare 등 여러 rule이 공유하므로 전역
     predicate 교체를 거부했다. 대신 `TO_BOOL_INT` macro만 새
     `_GUARD_TOS_EXACT_INT`를 사용하게 하는 rule-local patch를 생성한다. patched
     extractor가 guard predicate `! PyLong_CheckExact ( value_o )`, 기존 fast action과
     정확한 macro sequence를 다시 산출해야 materialization이 성공한다. manifest ID는
     `97a80df1b3cc…`, patch hash는 `e84149be3111…`이며, 아직 runtime 전에는
     `materialized-not-runtime-validated`와 `upstream_ready=false`를 유지한다.

     같은 commit에서 baseline/patched worktree를 각각 `--enable-pystats`로 빌드했다.
     최초 patched build가 baseline과 같은 miss를 보이자 성공으로 세지 않았고,
     `make regen-cases`가 누락돼 generated tier-1 case가 갱신되지 않았음을 확인했다.
     명시적 cases-generator 재생성 뒤 evaluator는 `generated_cases.c.h` hash와
     `TARGET(TO_BOOL_INT)` 내부 guard uop/predicate, executable hash, configure args,
     `Py_STATS=1`, `Py_GIL_DISABLED=0`을 함께 기록한다. machine-specific absolute
     path는 committed artifact에서 제거했다.

     실제 4,096개 noncompact exact-int 호출에서 baseline은 adaptive periodic count를
     포함해 `miss=4174, hit=0`, patched는 `miss=0, hit=4096`이었다. zero, one,
     huge positive/negative exact int와 custom `__bool__`을 가진 int subclass의 관찰은
     모두 동일했다. subclass는 새 exact guard에도 계속 거부되므로 이 실험은
     compactness만 제거한다. schema v2 evaluation ID는 `cfcf115338d3…`, 상태는
     `behavior-preserved-fast-path-extended`, `bug_classification=false`,
     `upstream_ready=false`다. 9-sample timing은 artifact에 보존하지만
     `measurement-only-no-upstream-claim`이며, 단일 noisy run으로 성능 결론을 내리지
     않는다.

     `guard_ab_cli materialize/evaluate`, Make의 generate/check targets, source-shape·
     report/patch identity·generated-case·pystats path·build-profile tampering 회귀를
     추가했다. 이 단일 사례 시점의 actual patched-runtime coverage는 21개 safe
     relaxation 중 1개였다.

108. [x] 전용 `TO_BOOL_INT` 변환을 parameterized
     `rule-local-int-guard-variant.v2` source/runtime adapter로 일반화하고, 두 번째
     maximal safe relaxation인 `BINARY_OP_SUBSCR_LIST_INT` mutation
     `8a8c49601a65…`를 실제 CPython에 end-to-end 적용했다. proof report의 추상
     predicate `! PyLong_Check && compact-payload ( value_o )`는 reviewed lowering을
     통해 C exit condition `!PyLong_Check(value_o) ||
     !_PyLong_IsCompact((PyLongObject *)value_o)`로만 변환된다. source commit/hash와
     원래 extracted rule hash가 하나라도 다르거나 이 lowering adapter가 유일하지
     않으면 materialization을 거부한다.

     int subclass를 새로 허용하면 guard만 교체해서는 안 된다. fast uop의
     `PyLong_CheckExact` assertion은 `PyLong_Check`로 맞추고, exact-int 전용
     `_POP_TOP_INT` deallocator는 rule-local macro에서 generic `POP_TOP`으로
     바꿔야 한다. adapter는 이 둘을 `consumer_adaptations`로 명시하고, extractor가
     target guard 이외의 semantic guards와 fast action을 그대로 보존했는지 확인한다.
     cases generator 재생성 뒤에도 target 내부에 subclass assertion과 generic pop
     두 개가 정확히 존재하고 exact assertion/`_POP_TOP_INT`가 사라졌는지 검사한다.
     따라서 논리 guard proof와 실제 C consumer safety의 경계를 숨기지 않는다.

     같은 `0a6fa6274a6c…` commit의 별도 `--enable-pystats` worktree를 빌드했다.
     compact int subclass index 4,096회에 baseline은 `hit=0, miss=53` 후 generic
     `BINARY_OP`로 deopt됐고, patched runtime은 `hit=4096, miss=0`이며
     `BINARY_OP_SUBSCR_LIST_INT`를 유지했다. positive index는 20, negative index는
     30, out-of-bounds는 `IndexError`였고, int subclass가 정의한 사용자
     `__index__` 호출 횟수는 양쪽 모두 0이었다. 최초 workload의 결과 누적용 XOR가
     같은 `BINARY_OP` family counter를 오염시키자 evaluator가 성공을 거부했고,
     대상 opcode 이외의 binary operation을 stats 구간에서 제거한 뒤에만 결과를
     채택했다.

     patch materialization ID는 `ab796018cfbf…`, patch hash는 `c9885c494c00…`,
     evaluation ID는 `f4f875387573…`이며 상태는
     `behavior-preserved-fast-path-extended`, `bug_classification=false`,
     `upstream_ready=false`다. 두 A/B generate/check와 7개 focused regression이
     통과했다. 현재 actual patched-runtime coverage는 21개 safe relaxation 중
     **2개**다. 다음 단계는 같은 adapter family를 tuple/string/store-subscript의
     네 후보로 확대하고, 별도 family인 proved recursion-threshold variant를 같은
     protocol로 평가하는 것이다.

109. [x] compact-int-subclass source adapter를 config-driven family로 확장하고,
     세 번째 실제 A/B 사례인 `BINARY_OP_SUBSCR_TUPLE_INT`를 완료했다. family config는
     LIST/STR/USTR/TUPLE load와 LIST store 다섯 mutation ID, 기대 opcode, manifest와
     diff 출력 경로를 선언한다. `materialize-family`는 proof report에서 각 mutation을
     다시 찾고 opcode identity, adapter uniqueness, project-relative output path,
     duplicate output을 검증한다. unknown adapter, source drift, path escape 또는
     중복 출력은 일부 결과를 성공으로 남기지 않고 실패한다.

     다섯 source patch 모두 rule-local `_GUARD_TOS_COMPACT_INT`와 필요한 consumer
     adaptation을 자동 materialize하고 extractor postcondition을 통과했다. LIST/TUPLE은
     exact-int assertion을 `PyLong_Check`로 완화하고 `_POP_TOP_INT`를 generic `POP_TOP`으로
     바꾼다. STR/USTR도 해당 fast-action assertion과 stack close를 함께 바꾸며,
     STORE는 source patch까지 생성하지만 workload가 아직 reviewed되지 않아 runtime
     evaluator가 `unreviewed-runtime-profile`로 fail-closed한다. 즉 proof 성공을 곧바로
     실제 실행 성공으로 승격하지 않는다.

     tuple patch는 commit `0a6fa6274a6c…`의 별도 `--enable-pystats` worktree에 적용하고
     `make regen-cases` 뒤 빌드했다. compact int subclass index 4,096회에서 baseline은
     warm opcode가 `BINARY_OP_SUBSCR_TUPLE_INT`였으나 새 domain 입력 뒤 generic
     `BINARY_OP`로 내려가며 `hit=0, miss=53`이었다. patched runtime은 specialized
     opcode를 유지하며 `hit=4096, miss=0`이었다. positive/negative index 결과 20/30,
     out-of-bounds `IndexError`, 사용자 `__index__` 호출 0회가 양쪽에서 일치했다.

     tuple materialization ID는 `e96c11721962…`, patch hash는 `ad139bb8cba5…`,
     evaluation ID는 `17c3f0d83586…`다. 상태는
     `behavior-preserved-fast-path-extended`, `bug_classification=false`,
     `upstream_ready=false`이며 timing은 계속 `measurement-only-no-upstream-claim`이다.
     family patch check, tuple A/B Make check와 focused regression 10개가 통과했다.
     actual patched-runtime coverage는 21개 safe relaxation 중 **3개**다. 다음 단계는
     준비된 STR/USTR runtime profile로 같은 A/B를 수행한 뒤 STORE profile과 별도
     recursion-threshold family를 검토하는 것이다.

110. [x] compact-int-subclass family의 `BINARY_OP_SUBSCR_STR_INT`와
     `BINARY_OP_SUBSCR_USTR_INT`를 실제 patched CPython A/B로 확대했다. 두 patch를
     같은 `0a6fa6274a6c…` commit의 독립 worktree에 적용하고 `--enable-pystats`,
     `make regen-cases`, full interpreter build를 수행했다. evaluator는 각 generated
     case에서 `_GUARD_TOS_COMPACT_INT`, `PyLong_Check(sub)`, generic `_POP_TOP`을
     확인하고 exact assertion과 `_POP_TOP_INT`가 사라졌는지 재검사했다.

     STR은 `"abc"`, USTR은 non-ASCII `"αbc"` container를 사용했다. 두 사례 모두
     compact int subclass 4,096회에서 baseline `hit=0, miss=53` 후 generic
     `BINARY_OP`로 내려갔고, patched는 `hit=4096, miss=0`으로 각각
     `BINARY_OP_SUBSCR_STR_INT`와 `BINARY_OP_SUBSCR_USTR_INT`를 유지했다. positive index
     결과 `"b"`, negative index 결과 `"c"`, out-of-bounds `IndexError`, 사용자
     `__index__` 호출 0회가 양쪽에서 일치했다.

     최초 USTR workload는 `"αb"`를 사용해 positive/negative witness가 둘 다 `"b"`인
     평가 설계의 약점을 드러냈다. 이를 CPython 문제로 분류하지 않고 workload
     adequacy 문제로 처리했다. 모든 `BINARY_OP_SUBSCR_*` runtime profile은 signed-index
     관찰이 존재하고 서로 달라야 한다는 fail-closed invariant를 추가했으며, 약한
     profile 변조가 거부되는 회귀도 추가했다. evaluator 구현 hash 변경 뒤 manifest와
     다섯 기존 A/B 보고서를 모두 재생성했다.

     STR materialization/patch/evaluation ID는 `49a615adf782…`/
     `63bdef635e0e…`/`565775ed6dd0…`, USTR은 `f7ca8d040ce2…`/
     `42e01b69b486…`/`dc8678f50629…`이며 공통 evaluator hash는
     `895661ffc633…`다. focused regression 11개, TO_BOOL check와 네 load rule의
     aggregate family A/B check, `git diff --check`가 통과했다. actual patched-runtime
     coverage는 21개 safe relaxation 중 **5개**다. 다음 단계는 STORE workload의
     mutation-domain/관찰 계약을 reviewed profile로 승격하거나, 별도
     recursion-threshold adapter family를 실제 A/B로 연결하는 것이다.

111. [x] source-only로 남겨 두었던 `STORE_SUBSCR_LIST_INT` compact-int-subclass
     mutation을 reviewed runtime profile로 승격하고 실제 patched CPython A/B를
     완료했다. workload는 exact index로 `STORE_SUBSCR_LIST_INT`를 먼저 설치한 뒤,
     int subclass index 4,096회로 새 domain을 실행한다. stats 구간에는 대상 store만
     두어 다른 specialization family의 counter를 오염시키지 않는다.

     관찰 계약은 새 list를 각 호출마다 만들어 positive subclass가
     `[10, 99, 30]`, negative subclass가 `[10, 20, 99]`로 서로 다른 위치를 수정하는지,
     out-of-bounds가 `IndexError`인지, int subclass의 사용자 `__index__`가 호출되지
     않는지를 검사한다. 모든 subscript profile에 signed-index 관찰의 존재와
     distinctness를 요구하는 fail-closed invariant를 STORE에도 적용했다. unknown
     runtime profile 거부 회귀는 synthetic adapter로 유지해 source adapter가
     추가되었다는 이유만으로 workload 검토를 우회할 수 없게 했다.

     commit `0a6fa6274a6c…`의 독립 `--enable-pystats` worktree에 patch를 적용하고
     cases를 재생성해 빌드했다. generated case는 `_GUARD_TOS_COMPACT_INT`,
     `PyLong_Check(sub)`, generic pop 두 개를 포함하며 exact assertion과
     `_POP_TOP_INT`는 없다. baseline은 새 domain에서 `hit=0, miss=53` 후 generic
     `STORE_SUBSCR`로 내려갔고, patched는 `hit=4096, miss=0`으로
     `STORE_SUBSCR_LIST_INT`를 유지했다. mutation·예외·사용자 호출 관찰은 모두
     동일했다.

     STORE materialization/patch/evaluation ID는 `c8ee20ec2a33…`/
     `be60f05be64f…`/`a4a46e9ce3c7…`이며 공통 evaluator hash는
     `895661ffc633…`다. TO_BOOL과 compact-int-subclass 다섯 member의 전체
     generate/check, focused regression 11개와 `git diff --check`가 통과했다. actual
     patched-runtime coverage는 21개 safe relaxation 중 **6개**다. 같은 source
     adapter family의 다섯 member는 모두 실제 A/B가 끝났으며, 다음 단계는 별도
     proof/source shape인 recursion-threshold safe relaxation을 patch materialization과
     runtime recursion boundary workload로 연결하는 것이다.

112. [x] proved recursion-threshold relaxation을 별도 source adapter family로
     materialize하고, 최소 end-to-end 사례 `CALL_PY_EXACT_ARGS`의 실제 CPython
     A/B를 완료했다. `CALL_PY_EXACT_ARGS`, `CALL_PY_GENERAL`,
     `CALL_BOUND_METHOD_EXACT_ARGS`, `CALL_BOUND_METHOD_GENERAL`, `CALL_KW_PY`의
     다섯 kernel-checked mutation은 원래 shared
     `_CHECK_RECURSION_REMAINING`을 수정하지 않는다. 대신 rule-local
     `_CHECK_RECURSION_REMAINING_ONE_FRAME`을 추가해 exit predicate만
     `py_recursion_remaining <= 1`에서 `<= 0`으로 바꾸고, 증명된 macro 하나만
     새 uop을 참조하게 한다.

     materializer는 proof evidence의
     `source-bound-recursion-transfer-depth` contract를 다시 검사한다. macro parts,
     direct C counter-access hash, `_PUSH_FRAME` postfix decrement와
     `required_frame_transfers=1`이 모두 일치해야 한다. proof report가 명시한
     `global_shared_helper_change_proved=false`와
     `recommended_patch_scope=rule-local-new-guard-variant`도 manifest에 묶는다.
     두 recursion unit을 소비하는 `CALL_ALLOC_AND_ENTER_INIT` mutation은
     `guard-necessary`라 materialization 전에 거부되고, 모든 safe patch의
     extraction postcondition 및 generated-case provenance는 이 protected rule이
     기존 shared guard와 `<= 1` predicate를 계속 사용하는지 확인한다.

     reviewed `CALL_PY_EXACT_ARGS` workload는 caller 내부 CALL을 먼저
     `CALL_PY_EXACT_ARGS`로 warm-up한 뒤 `sys.setrecursionlimit(3)`으로 정확히
     `py_recursion_remaining=1` 경계를 만든다. baseline은 specialized opcode를
     유지하면서 `hit=0, miss=1`로 generic fallback을 실행했고, patched build는
     `hit=1, miss=0`으로 새 fast-path domain을 통과했다. 양쪽 모두 42를 반환했고
     예외 차이는 없었다. generated patched case에는 `<= 0` guard가, protected
     two-frame case에는 계속 `<= 1` guard가 존재한다.

     recursion family 다섯 source patch의 generate/check, 새 actual A/B replay,
     기존 TO_BOOL 및 compact-int-subclass 여섯 actual A/B replay와 focused regression
     15개가 통과했다. evaluator implementation hash는 `e8307d4c9704…`, recursion
     patch materialization ID는 `f52f3ce8f7bb…`, evaluation ID는
     `0af6589e166a…`다. actual patched-runtime coverage는 21개 safe relaxation 중
     **7개**이며 recursion family는 source 5/5, runtime 1/5다. 다음 단계는 같은
     boundary protocol을 나머지 네 CALL opcode에 맞게 profile화하고, bound-method
     exact path처럼 guard 앞의 정상 hit counter가 존재하는 경우를 명시적 profile
     contract로 모델링하는 것이다.

113. [x] recursion-threshold one-frame family의 나머지 네 CALL specialization도
     reviewed boundary workload와 실제 patched CPython A/B로 확장해 source/runtime
     **5/5**를 완료했다. `CALL_PY_GENERAL`은 varargs Python function,
     `CALL_BOUND_METHOD_EXACT_ARGS`는 저장된 exact bound method,
     `CALL_BOUND_METHOD_GENERAL`은 varargs bound method, `CALL_KW_PY`는 keyword-only
     Python function을 사용한다. 각 caller를 목표 specialized opcode로 먼저 warm-up한
     뒤 독립 process에서 recursion limit 3 경계를 한 번 실행한다. 다섯 baseline 모두
     목표 opcode를 유지하고 `miss=1`, patched는 모두 `miss=0`이며 42를 반환한다.

     이 확장 과정에서 evaluator가 모든 fast path에 `hit=iterations`를 요구하던 계측
     가정이 너무 강하다는 검증기 모델 영역을 발견했다. direct exact path는 guard 뒤
     `_INIT_CALL_PY_EXACT_ARGS`가 hit를 올려 `0 -> 1`, bound-method exact는 guard 앞
     `_INIT_CALL_BOUND_METHOD_EXACT_ARGS`와 guard 뒤 init이 각각 hit를 올려
     `1 -> 2`다. 반면 general/keyword frame path는 해당 `STAT_INC`가 없어
     `hit=0`을 유지하면서 `miss=1 -> 0`이 된다. 이를 opcode별
     `baseline_expected_hits`/`patched_expected_hits` reviewed contract로 모델링했다.
     path 증거는 exact generated-case guard provenance, protected two-frame consumer,
     목표 opcode 유지, expected counter transition과 관찰 동치를 함께 요구한다.

     family CLI도 config 전체의 mutation/opcode/output identity를 artifact I/O 전에
     preflight하도록 바꿨다. 따라서 duplicate/path-escape가 뒤늦게 발견되어 family
     prefix만 갱신되거나, stale artifact가 더 근본적인 config 오류를 가리는 일이 없다.
     다섯 runtime report evaluation ID는 exact/general/bound-exact/bound-general/KW
     순서로 `958bde224e6a…`/`efb494a7506c…`/`2be53ce0782f…`/
     `1c00da9a96c5…`/`95ab49e78183…`이며 최종 evaluator implementation hash는
     `079d6cba8b0f…`다. TO_BOOL, compact-int-subclass 5개, recursion 5개의 정식
     aggregate generate/check gate를 제공한다. actual patched-runtime coverage는
     21개 safe relaxation 중 **11개**다. 다음 단계는 남은 10개 safe relaxation을
     proof/source shape별 family로 분류하고 같은 fail-closed source/runtime adapter
     protocol을 적용하는 것이다.

114. [x] 남은 10개 safe relaxation을 세 source-shape family로 분리해 actual A/B
     coverage **21/21**을 완료한다:

     - [x] method descriptor exact-type-to-subclass 4개:
       `CALL_METHOD_DESCRIPTOR_FAST`, `FAST_WITH_KEYWORDS`, `NOARGS`, `O`.
       proof predicate의 `!Py_IS_TYPE(self, owner)`를
       `!PyObject_TypeCheck(self, owner)`로 lower하되, descriptor calling convention과
       self/argument ownership consumer audit를 완료했다. 각 전용 guard uop의 receiver
       predicate 한 줄만 바꾸며 descriptor shape, flags, arity, recursion guard,
       fast consumer와 cleanup은 보존한다. generic `method_check_args -> descr_check ->
       PyObject_TypeCheck`와 calling-convention별 receiver/argument forwarding은
       `explicit-reviewed-trusted-contract / not-kernel-proved`로 분리했다. pinned
       `Include/object.h` 또는 `Objects/descrobject.c` hash와 exact fact가 바뀌면
       materialization이 fail-closed한다.
     - [x] non-Python routing predicate deletion 5개:
       `CALL_EX_NON_PY_GENERAL` 1개, `CALL_KW_NON_PY` 2개,
       `CALL_NON_PY_GENERAL` 2개. 선택된 `EXIT_IF`만 `false`로 바꾸고 같은 uop의 다른
       conjunct, consumer와 cleanup은 보존한다. `Python/specialize.c`의 installer routing,
       `_Py_VectorCall_StackRefSteal` 또는 `PyObject_Call` consumer를 source hash와 함수
       단위 exact fact로 묶었다. `CALL_FUNCTION_EX` counter가 공개되지 않는 경우에는
       가짜 counter를 만들지 않고 warm/final opcode transition을 별도 evidence kind로
       사용한다.
     - [x] list exact-type-to-subclass 1개: `CALL_LIST_APPEND`.
       공유 `_GUARD_NOS_LIST`를 바꾸지 않고 전용 `_GUARD_NOS_LIST_SUBTYPE`을 추가했다.
       남아 있는 callable identity guard 때문에 새 domain은 `append`를 상속한 list
       subclass이며 override subclass 전체가 아니다. workload는 inherited subclass의
       fast-path 진입과 overridden `append`의 Python dispatch를 동시에 관찰한다.

     논리 safe-relaxation만으로 source patch를 생성하지 않는 경계는 그대로다. 이번
     10개에는 reviewed lowering, source-bound trusted contract와 nonempty runtime witness가
     모두 추가됐지만, 미래의 미등록 mutation은 계속
     `no unique reviewed source-realization adapter`로 fail-closed한다. 현재 maximal proved
     relaxation ID 집합과 reviewed adapter ID 집합이 정확히 같은지도 regression으로
     검사한다.

     method-descriptor family는 source/runtime **4/4**를 완료했다. reviewed workload는
     FAST=`dict.get`, FAST_WITH_KEYWORDS=`list.sort`, NOARGS=`dict.copy`,
     O=`set.add`의 descriptor를 직접 호출하고, exact owner receiver로 목표 opcode를
     warm-up한 뒤 owner subclass receiver를 함수 내부 while loop에서 4096회 실행한다.
     subclass가 같은 이름의 메서드를 override해도 direct descriptor generic/fast
     양쪽에서 override call count는 0이며 반환값과 list/set mutation도 동일하다.
     네 baseline 모두 `hit=0, miss=4174`, patched는 `hit=4096, miss=0`으로 목표
     opcode를 유지했다.

     routing baseline은 목표 NON_PY opcode에서 Python 전용 opcode로 재-specialize했고,
     patched는 목표 NON_PY opcode를 유지했다. 의미는 보존됐지만 domain-callable timing은
     약 `1.16x/1.21x/1.28x/1.50x/1.59x`로 느려졌다. 따라서 이 family는
     **semantically safe guard relaxation이 곧 좋은 optimization proposal은 아니다**라는
     평가 사례이며 자동 upstream recommendation으로 승격하지 않는다.

     `CALL_LIST_APPEND`는 baseline `hit=0, miss=4174`, patched
     `hit=4096, miss=0`이고 inherited subclass timing은 이번 측정에서 약 `0.64x`였다.
     override subclass는 양쪽에서 override를 정확히 한 번 호출하고 base list를 변경하지
     않았다. 이 결과는 callable identity guard와 receiver subtype guard의 결합 조건을
     보여준다.

     schema v3 patch manifest는 논리 proof와 reviewed C contract를 별도 필드로 결합한다.
     최종 evaluator hash는 `366e1670cf07…`이며 21개 report가 모두 같은 hash와 pinned
     commit `0a6fa6274a6c…`에 묶였다. `make
     {generate,check}-cpython-safe-relaxation-guard-ab-evaluations`가 21개 전체를 재생성하고
     strict replay하며 관련 focused regression 25개도 통과했다. actual patched-runtime
     coverage는 pinned 3.15.0b4의 maximal proved safe relaxation **21/21**이다. 이는
     278개 guard 전체 또는 22개 open obligation이 모두 해결됐다는 뜻은 아니다.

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
확장은 107번의 `TO_BOOL_INT` proof-to-runtime protocol을 나머지 pinned/RC1
rule-local relaxed guard와 3.14 global helper 후보에 적용하는 patched CPython
A/B·성능 실험, profile 제외 효과의 C/runtime 모델링, 남은 runtime 미평가
safe-relaxation 실험, hybrid trusted contract의 C-level 증명, 그리고 새 unseen
revision에서의 freeze-first 재평가다. recursion uop counter effect의 C-body 자동
추출과 revision별 artifact closure 격리는 106번 마일스톤에서 완료했다.
