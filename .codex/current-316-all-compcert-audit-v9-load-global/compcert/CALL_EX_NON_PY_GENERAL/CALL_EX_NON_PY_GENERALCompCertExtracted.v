(** The specialization installation path was checked against Python/specialize.c:2788 (_Py_Specialize_CallFunctionEx). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [CALL_EX_NON_PY_GENERAL] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  Only the
    non-Python CALL_FUNCTION_EX route selected by its callable guard; instrumentation and Python-frame inline dispatch are residualized false is compiled.  Python-inline, bound-method and
    instrumented routes remain opaque outside that guard.  The selected
    shared selected leaf remains opaque.  The observation retains result/error
    writes, trace, temporary environment, final memory and statement
    outcome. *)
From Stdlib Require Import Bool List String.
From compcert Require Import Clight ClightBigstep Events Memory Maps.
From CRIS.cpython_common Require Import Specialization.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import GuardSelectedNonPythonCallClightCertificate.

Import ListNotations.
Open Scope string_scope.

(** Kernel-visible lower obligations selected from EffectIR. *)
Definition proof_binding_required_guard_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.GuardStage) :=
  nil.
Definition proof_binding_required_fast_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.FastStage) :=
  CPythonEffectBridges.ExceptionObservationPreservation :: CPythonEffectBridges.SelectorOrderAgreement :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module CallExNonPyGeneralExtracted.

  Definition proof_binding_source_rule_sha256 : string :=
    "f95e889bfa33725cc00b18edc30d8549cc3bd439f43954ce1e0ca1ab0826c8c0".
  Definition proof_binding_fast_action_kind : string :=
    "macro".
  Definition proof_binding_fast_action_uop : string :=
    "macro:CALL_EX_NON_PY_GENERAL".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "ac05a950751fae708d3ffb48903ae23269d94cbf05836f68f2114cd3dc75aff7".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_guard_facts_sha256 : string :=
    "4c8abe4263e57e486a9888945820b3cf17629b99aa7757310a0e7de8846a8ad7".
  Definition proof_binding_macro_parts_sha256 : string :=
    "40c6ca07284245ed3313922a6a418bf993eef22d4c58adcdefb0b064ae1f368e".
  Definition proof_binding_state_counter_access_facts_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_predicate_semantic_ids : list string :=
    [].
  Definition proof_binding_predicate_semantic_sha256s : list string :=
    [].
  Definition proof_binding_predicate_semantic_contexts : list string :=
    [].
  Definition proof_binding_predicate_semantics_sha256 : string :=
    "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945".
  Definition proof_binding_fact_provenance_sha256 : string :=
    "deb0649de346b1af69fae41ded79a49684d9c2a2d77b35d0caee167473892efa".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 5787.
  Definition opcode_name : string := "CALL_EX_NON_PY_GENERAL".
  Definition opcode_number : nat := 151.
  Definition family_name : string := "CALL_FUNCTION_EX".
  Definition deopt_target : string := "CALL_FUNCTION_EX".
  Definition generic_path_semantic_sha256 : string :=
    "c4bbc4756f0d5f55938ad3f7bdd06f11066d2c4f5bdc9067132359b3073424e1".
  Definition generic_path_binding_sha256 : string :=
    "cf64602a35a6a77196ad9189df183fe9b4071a9f488b46b369cba118a11ce607".
  Definition compcert_evidence_id : string :=
    "3e460376c447bea48a7ecaaaf81b575927232c412bff75bb09f0f09dfd3ca871".
  Definition observation_model_id : string :=
    "cpython.call-function-ex.guard-selected-non-python-object-call-observation.v1".
  Definition source_normalization_profile : string :=
    "cpython.call-function-ex.instrumentation-false+python-inline-false+shared-tuple-normalization+selected-PyObject_Call+shared-cleanup+common-periodic-suffix.v1".
  Definition source_projection_kind : string :=
    "source-normalized-identical-call-ex-object-call+same-callargs+kwargs+cleanup+direct-provider-error-check+result+exception+trace+memory+temporary-environment+statement-outcome".
  Definition macro_effect_semantic_sha256 : string :=
    "f0085f8e95abb3bebd56cae3b017640e601f75e8617497d5ee27ea190c941cfc".
  Definition required_vectorcall_contract : string :=
    "compcert-guard-selected-non-python-call:3e460376c447bea48a7ecaaaf81b575927232c412bff75bb09f0f09dfd3ca871".

  Definition non_python_call_clight_ge : genv :=
    GuardSelectedNonPythonCallClightCertificate.extracted_guard_selected_non_python_call_globalenv.
  Definition extracted_fast_function : Clight.function :=
    GuardSelectedNonPythonCallClightCertificate.extracted_fast_guard_selected_non_python_call_function.
  Definition extracted_selected_generic_function : Clight.function :=
    GuardSelectedNonPythonCallClightCertificate.extracted_generic_guard_selected_non_python_call_function.
  Definition extracted_distinct_source_bodies :=
    GuardSelectedNonPythonCallClightCertificate.extracted_guard_selected_non_python_call_bodies_distinct.
  Definition extracted_guard_selected_projection :=
    GuardSelectedNonPythonCallClightCertificate.extracted_guard_selected_non_python_call_projection.
  Definition extracted_guard_selected_relational_receipt :=
    GuardSelectedNonPythonCallClightCertificate.extracted_guard_selected_non_python_call_execution_agreement.
  Definition extracted_fast_globalenv_binding :=
    GuardSelectedNonPythonCallClightCertificate.extracted_fast_guard_selected_non_python_call_globalenv_binding.
  Definition extracted_generic_globalenv_binding :=
    GuardSelectedNonPythonCallClightCertificate.extracted_generic_guard_selected_non_python_call_globalenv_binding.

  Record CObservation : Type := {
    observed_trace : Events.trace;
    observed_temps : temp_env;
    observed_memory : Memory.Mem.mem;
    observed_outcome : ClightBigstep.outcome;
  }.

  Definition Outcome : Type := CObservation -> Prop.

  Record State : Type := {
    runtime_guard : bool;
    initial_env : env;
    initial_temps : temp_env;
    initial_memory : Memory.Mem.mem;
    (** Generic behavior outside the selected route is not parsed. *)
    opaque_generic_outside_guard : Outcome;
  }.

  Definition execute_function
      (function : Clight.function) (s : State) : Outcome :=
    fun observation =>
      ClightBigstep.exec_stmt Clight.function_entry2 non_python_call_clight_ge
        (initial_env s) (initial_temps s) (initial_memory s)
        (Clight.fn_body function)
        (observed_trace observation)
        (observed_temps observation)
        (observed_memory observation)
        (observed_outcome observation).

  Definition extracted_guard (s : State) : bool := runtime_guard s.
  Definition extracted_fast_path_precondition (_ : State) : Prop := True.
  Definition extracted_specialized (s : State) : Outcome :=
    execute_function extracted_fast_function s.
  Definition extracted_selected_generic (s : State) : Outcome :=
    execute_function extracted_selected_generic_function s.
  Definition extracted_generic (s : State) : Outcome :=
    if runtime_guard s
    then extracted_selected_generic s
    else opaque_generic_outside_guard s.
  Definition extracted_deopt (s : State) : State := s.
  Definition contextual_refinement (left right : Outcome) : Prop :=
    forall observation, left observation <-> right observation.

  Theorem extracted_guard_sufficient :
    forall s,
      extracted_guard s = true ->
      extracted_fast_path_precondition s.
  Proof. intros s _. exact I. Qed.

  Theorem extracted_guard_selected_generic_route :
    forall s,
      extracted_guard s = true ->
      contextual_refinement
        (extracted_selected_generic s) (extracted_generic s).
  Proof.
    intros s Hguard observation.
    unfold extracted_guard in Hguard.
    unfold extracted_generic. rewrite Hguard. reflexivity.
  Qed.

  Theorem extracted_refinement :
    forall s,
      extracted_guard s = true ->
      contextual_refinement
        (extracted_specialized s) (extracted_generic s).
  Proof.
    intros s Hguard observation.
    eapply iff_trans.
    - unfold extracted_specialized, extracted_selected_generic,
        execute_function.
      exact (GuardSelectedNonPythonCallClightCertificate.extracted_guard_selected_non_python_call_projection
        Clight.function_entry2 non_python_call_clight_ge
        (initial_env s) (initial_temps s) (initial_memory s)
        (observed_trace observation)
        (observed_temps observation)
        (observed_memory observation)
        (observed_outcome observation)).
    - exact (extracted_guard_selected_generic_route
        s Hguard observation).
  Qed.

  Theorem extracted_deopt_preservation :
    forall s,
      extracted_guard s = false ->
      contextual_refinement
        (extracted_generic (extracted_deopt s))
        (extracted_generic s).
  Proof. intros s _ observation; reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {| CPythonSpecialization.State := State;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         extracted_fast_path_precondition;
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement := contextual_refinement |}.

  Definition extracted_proof_obligations :
      CPythonSpecialization.ProofObligations extracted_semantics.
  Proof.
    apply (CPythonEffectBridges.assemble_selected_stage_obligations
      proof_binding_required_guard_obligations
      proof_binding_required_fast_obligations
      proof_binding_required_deopt_obligations).
    - exact extracted_guard_sufficient.
    - exact extracted_refinement.
    - exact extracted_deopt_preservation.
  Defined.

  Theorem extracted_conditional_contextual_refinement :
    forall s,
      contextual_refinement
        (CPythonSpecialization.dispatch extracted_semantics s)
        (extracted_generic s).
  Proof.
    apply CPythonSpecialization.conditional_contextual_refinement.
    exact extracted_proof_obligations.
  Qed.

  Theorem extracted_dispatch_matches_generic :
    forall s,
      contextual_refinement
        (CPythonSpecialization.dispatch extracted_semantics s)
        (extracted_generic s).
  Proof. exact extracted_conditional_contextual_refinement. Qed.
End CallExNonPyGeneralExtracted.

Print Assumptions CallExNonPyGeneralExtracted.extracted_guard_sufficient.
Print Assumptions CallExNonPyGeneralExtracted.extracted_refinement.
Print Assumptions CallExNonPyGeneralExtracted.extracted_deopt_preservation.
Print Assumptions
  CallExNonPyGeneralExtracted.extracted_conditional_contextual_refinement.
Print Assumptions CallExNonPyGeneralExtracted.extracted_dispatch_matches_generic.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: a894df66541f81422b8fa1ee943cb5330374fda25808fc57725b83502ac8a3fb *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "a894df66541f81422b8fa1ee943cb5330374fda25808fc57725b83502ac8a3fb".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d"; "be3adc9e713b6cbfee15a46e1756a8dc56a0d17650eb10907e0cbb18b86ef1bd"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "5e5d4165995007bda88dc64e818074ac8162605a2211418bcccc33d20c23fd88"].
(** capability-bridge: guard-sufficiency <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=e35e405e9797411ee8a2a3f161f0089e64cba32d5494661d76e6c6be1827a35d *)
(** capability-bridge: fast-generic-agreement <- exception-observation-preservation,selector-order-agreement; schema=proof-bridge.capability-conjunction.v1; sha256=be3adc9e713b6cbfee15a46e1756a8dc56a0d17650eb10907e0cbb18b86ef1bd *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=5e5d4165995007bda88dc64e818074ac8162605a2211418bcccc33d20c23fd88 *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: 72dc748704d6f9bcafe5b4ffeaae5e62b434eb050f36fb6abb3652d2ea479e05 *)
(** adapter-effect-ir-sha256: 29e6640d3bc65964764741df3db885cda22d51fe40c905403766e212aa73bb2a *)
(** semantic-binding-ir-sha256: b13d540a4d6ebfbba9cffef2d61c2e3a740ee1fbdd9564e8aaf545c6ffb1abc3 *)
(** typed-layout-ir-sha256: ec3ecb76c94617c6f7efedb2fefe9d92588b8f23376f0c65bf5e87d32bdd4561 *)
(** semantic-contract-id: structural-blueprint.f5cdc23e4b986bd38833.v1 *)
(** semantic-contract-sha256: f5cdc23e4b986bd388331b1c750e44c6723e326d2d2bd419ad997387d604f296 *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: 1c611850f3d6417723798708b6f45653abd30c0087588a8c64fa7a9ffc2b2846 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
