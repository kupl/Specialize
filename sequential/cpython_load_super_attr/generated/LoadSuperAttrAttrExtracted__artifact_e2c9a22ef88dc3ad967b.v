(** The specialization installation path was checked against Python/specialize.c:484 (_Py_Specialize_LoadSuperAttr). *)
From CRIS.cpython_common Require Import Specialization.
(** Generated from [LOAD_SUPER_ATTR_ATTR] in CPython
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_load_super_attr Require Import LoadSuperAttr.
From CRIS.cpython_load_super_attr.generated Require Import
  LoadSuperAttrConstructionExtracted__artifact_e2c9a22ef88dc3ad967b.

Import ListNotations.
Open Scope string_scope.

(** Kernel-visible lower obligations selected from EffectIR. *)
Definition proof_binding_required_guard_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.GuardStage) :=
  CPythonEffectBridges.ContractEstablishesActionDomain :: nil.
Definition proof_binding_required_fast_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.FastStage) :=
  CPythonEffectBridges.ExceptionObservationPreservation :: CPythonEffectBridges.SelectorOrderAgreement :: nil.
Definition proof_binding_required_deopt_obligations :
    list (CPythonEffectBridges.LowerObligationKind
      CPythonEffectBridges.DeoptStage) :=
  nil.
Module LoadSuperAttrAttrExtracted__artifact_e2c9a22ef88dc3ad967b.
  Import CPythonLoadSuperAttr LoadSuperAttrConstructionExtracted__artifact_e2c9a22ef88dc3ad967b.


  Definition proof_binding_source_rule_sha256 : string :=
    "3721cb9c63aaf66b0e31ce9494df1a46988fa0695f30d31a8f90c232292b5bd8".
  Definition proof_binding_fast_action_kind : string :=
    "uop".
  Definition proof_binding_fast_action_uop : string :=
    "_LOAD_SUPER_ATTR_ATTR".
  Definition proof_binding_fast_action_helper : string :=
    "".
  Definition proof_binding_fast_action_operation : string :=
    "".
  Definition proof_binding_fast_action_body_sha256 : string :=
    "4431222bda4c05cd31dca54ce1925462ce3db66322b331348765294d0c30dec5".
  Definition proof_binding_action_precondition_facts_sha256 : string :=
    "1fb96731a74abc60d5095a4dc0fbbbfcc3f3b45370549785670e40eb9d5e3c50".
  Definition proof_binding_guard_facts_sha256 : string :=
    "fbe092996ccaed239f5a741696e2a02c8f0e8535eee4e0df4f90e76c805df8e8".
  Definition proof_binding_macro_parts_sha256 : string :=
    "63b8278e88eb63ff8d213a42e1fb12d9b4da44aeb81f5aeed56c69d3c6b41582".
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
    "bef2c5e73302bf20766809539d990fd73a088d431d673730de9bbe1b2f3b0874".

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".
  Definition source_file : string := "Python/bytecodes.c".
  Definition source_line : nat := 2751.
  Definition opcode_name : string := "LOAD_SUPER_ATTR_ATTR".
  Definition opcode_number : nat := 198.
  Definition family_name : string := "LOAD_SUPER_ATTR".
  Definition deopt_target : string := "LOAD_SUPER_ATTR".
  Definition macro_parts : list string :=
    ["unused/1"; "_LOAD_SUPER_ATTR_ATTR"].
  Definition guard_uops : list string :=
    ["_LOAD_SUPER_ATTR_ATTR"; "_LOAD_SUPER_ATTR_ATTR"].
  Definition guard_conditions : list string :=
    ["global_super != ( PyObject * ) & PySuper_Type"; "! PyType_Check ( class )"].
  Definition runtime_effects : list string :=
    ["_LOAD_SUPER_ATTR_ATTR:ERROR_IF:python_exception"].
  Definition required_contract : string :=
    "trusted:uop:_LOAD_SUPER_ATTR_ATTR".

  Definition extracted_kind : SuperAttrKind := SuperAttrPlain.
  Definition extracted_state
      (input : InstalledInput extracted_kind) : State :=
    installed_state extracted_kind input.
  Definition extracted_guard
      (input : InstalledInput extracted_kind) : bool :=
    guard_super_attr extracted_kind (extracted_state input).
  Definition extracted_specialized
      (input : InstalledInput extracted_kind) : Outcome :=
    specialized_super_attr extracted_kind (extracted_state input).
  (** Compiler context, generic lookup,
      installer selection, and the direct super action are bound by this
      SourceEffectIR path. *)
  Definition generic_path_semantic_sha256 : string :=
    "4d78fedc0a398ca9be40727fbcfcb21db2b64f7253ec2e8626de34304e9c9a7f".
  Definition generic_path_binding_sha256 : string :=
    "4a4b4b9683c5e28bb9db656794dabc48ead1c97caa8240e9e16c21a8ce8b3688".
  Definition generic_path_source_content_sha256 : string :=
    "f3a9f87714f35d41bfdfa426dbc5dbb3bbc64935e3f4bf3af8a7920fbb6b2f94".

  Definition extracted_generic
      (input : InstalledInput extracted_kind) : Outcome :=
    if extracted_guard input
    then extracted_specialized input
    else generic_load_super_attr extracted_kind (extracted_state input).
  Definition extracted_deopt
      (input : InstalledInput extracted_kind) : InstalledInput extracted_kind :=
    input.
  Definition extracted_fast_path_precondition
      (input : InstalledInput extracted_kind) : Prop :=
    fast_path_precondition extracted_kind (extracted_state input).
  Definition extracted_contextual_refinement : Outcome -> Outcome -> Prop :=
    contextual_refinement extracted_kind.

  Theorem extracted_guard_sufficient :
    forall input,
      extracted_guard input = true ->
      extracted_fast_path_precondition input.
  Proof.
    intros input Hguard.
    apply super_attr_guard_sufficient. exact Hguard.
  Qed.

  Theorem extracted_refinement :
    forall input,
      extracted_guard input = true ->
      extracted_contextual_refinement
        (extracted_specialized input) (extracted_generic input).
  Proof.
    intros input Hguard.
    unfold extracted_generic. rewrite Hguard. reflexivity.
  Qed.

  Theorem extracted_deopt_preservation :
    forall input,
      extracted_guard input = false ->
      extracted_contextual_refinement
        (extracted_generic (extracted_deopt input))
        (extracted_generic input).
  Proof. reflexivity. Qed.

  Definition extracted_semantics : CPythonSpecialization.Semantics :=
    {| CPythonSpecialization.State := InstalledInput extracted_kind;
       CPythonSpecialization.Outcome := Outcome;
       CPythonSpecialization.guard := extracted_guard;
       CPythonSpecialization.fast_path_precondition :=
         extracted_fast_path_precondition;
       CPythonSpecialization.specialized := extracted_specialized;
       CPythonSpecialization.generic := extracted_generic;
       CPythonSpecialization.deopt := extracted_deopt;
       CPythonSpecialization.contextual_refinement :=
         extracted_contextual_refinement |}.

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

  Definition extracted_dispatch
      (input : InstalledInput extracted_kind) : Outcome :=
    dispatch extracted_kind (extracted_state input).

  Theorem extracted_conditional_contextual_refinement :
    forall input,
      extracted_contextual_refinement
        (extracted_dispatch input) (extracted_generic input).
  Proof.
    intros input.
    unfold extracted_dispatch, CPythonLoadSuperAttr.dispatch,
      extracted_generic, extracted_guard, extracted_specialized.
    destruct (guard_super_attr extracted_kind (extracted_state input));
      reflexivity.
  Qed.

  Theorem extracted_dispatch_observation_matches_generic :
    forall input,
      extracted_dispatch input =
      extracted_generic input.
  Proof.
    intros input.
    pose proof
      (extracted_conditional_contextual_refinement input) as Hrefinement.
    exact Hrefinement.
  Qed.
End LoadSuperAttrAttrExtracted__artifact_e2c9a22ef88dc3ad967b.

Print Assumptions LoadSuperAttrAttrExtracted__artifact_e2c9a22ef88dc3ad967b.extracted_guard_sufficient.
Print Assumptions LoadSuperAttrAttrExtracted__artifact_e2c9a22ef88dc3ad967b.extracted_refinement.
Print Assumptions LoadSuperAttrAttrExtracted__artifact_e2c9a22ef88dc3ad967b.extracted_deopt_preservation.
Print Assumptions
  LoadSuperAttrAttrExtracted__artifact_e2c9a22ef88dc3ad967b.extracted_conditional_contextual_refinement.
Print Assumptions
  LoadSuperAttrAttrExtracted__artifact_e2c9a22ef88dc3ad967b.extracted_dispatch_observation_matches_generic.

(** Capability-parameterized intermediate proof bridges. *)
(** capability-bridge-plan-sha256: 5fcd54e914a91a8ccdfe78c021ab30060d5275123c3c99db632493376977e6ab *)
Definition proof_binding_capability_bridge_plan_sha256 : string :=
  "5fcd54e914a91a8ccdfe78c021ab30060d5275123c3c99db632493376977e6ab".
Definition proof_binding_capability_bridge_sha256s : list string :=
  ["3c0b6414f54933545ed5541eece2ec1330f27f370050be75b40f6edb454045db"; "f7ce7092d51b0eb699e26529b04009f917b15148d8049305d3b0ce266c05d144"; "6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a"; "c2bf822b83f8d6312e7a9de02f710a1ca70466b7f7a52dd65cead4320972c5b2"].
(** capability-bridge: guard-sufficiency <- contract-establishes-action-domain; schema=proof-bridge.capability-conjunction.v1; sha256=3c0b6414f54933545ed5541eece2ec1330f27f370050be75b40f6edb454045db *)
(** capability-bridge: fast-generic-agreement <- exception-observation-preservation,selector-order-agreement; schema=proof-bridge.capability-conjunction.v1; sha256=f7ce7092d51b0eb699e26529b04009f917b15148d8049305d3b0ce266c05d144 *)
(** capability-bridge: effect-free-deopt <- direct; schema=proof-bridge.capability-conjunction.v1; sha256=6777d16afcfcc4cc7911cf7cb8007d07e53348de83052e746aea4803f302c79a *)
(** capability-bridge: conditional-dispatch-refinement <- effect-free-deopt,fast-generic-agreement,guard-sufficiency; schema=proof-bridge.conditional-dispatch.v1; sha256=c2bf822b83f8d6312e7a9de02f710a1ca70466b7f7a52dd65cead4320972c5b2 *)
Definition extracted_capability_bridge_composition :=
  @CPythonEffectBridges.typed_conditional_contextual_refinement.

(** Goal-directed proof binding.  The hash is computed after erasing opcode, family, uop, helper, and provenance names. *)
(** Automatically synthesized stateful extraction adapter. *)
(** automatic-adapter-schema: effect-ir.semantic-atoms.v1 *)
(** automatic-adapter-sha256: d73e52c39f90f22d63f02fbeec5dc557b43a24f6f4ea8fb69af99b2d6220bc5f *)
(** adapter-effect-ir-sha256: 724175a440fa978d5ab57a7caa864105b65dadca50695c3ac36b8627a23bca5e *)
(** semantic-binding-ir-sha256: c4715b17b84a5cdc773ebaeb58713e27229ce0ade03d3d0db91e167104421755 *)
(** typed-layout-ir-sha256: f34a479fd126aac25409de5a26792e99efa80242fba791f494bffe614356755e *)
(** semantic-contract-id: structural-blueprint.6a01a5ba6467ce18b8db.v1 *)
(** semantic-contract-sha256: 6a01a5ba6467ce18b8db5ca60e7577bf6d68e25ba6b97db18f5fd4d23ace804c *)
(** proof-schema: proof-schema.conditional-dispatch.v1 *)
(** proof-goal-sha256: e9cc712f0f8f2fdfdefba0218b23535c3270c234e198e8e4e1556d82d354dbc3 *)
Definition extracted_goal_directed_composition :=
  CPythonSpecialization.conditional_contextual_refinement.
