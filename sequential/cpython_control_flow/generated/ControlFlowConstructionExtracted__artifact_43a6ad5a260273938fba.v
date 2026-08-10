(** Generated from CPython's JUMP_BACKWARD/RESUME installers,
    generic macros, specialized macros, and shared [_JIT] uop in
    3.16.0a0 (8ed1479619a3487af72a7c44bf61c9711370d4da). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_control_flow Require Import ControlFlow.

Import ListNotations.
Open Scope string_scope.

Module ControlFlowConstructionExtracted__artifact_43a6ad5a260273938fba.
  Import CPythonControlFlow.

  Definition source_version : string :=
    "3.16.0a0".
  Definition source_commit : string := "8ed1479619a3487af72a7c44bf61c9711370d4da".
  Definition bytecode_source_file : string :=
    "Python/bytecodes.c".
  Definition specialization_source_file : string :=
    "Python/specialize.c".
  Definition target_names : list string :=
    ["JUMP_BACKWARD_NO_JIT"; "JUMP_BACKWARD_JIT"; "RESUME_CHECK"; "RESUME_CHECK_JIT"].
  Definition installation_lines : list nat := [3513; 3513; 2968; 2963].
  Definition execution_lines : list nat := [3556; 3561; 226; 245].
  Definition generic_instruction_lines : list nat :=
    [3550; 220].
  Definition jit_uop_line : nat := 3521.

  Inductive SuccessfulSourcePath : ControlKind -> Prop :=
  | source_jump_no_jit : SuccessfulSourcePath JumpBackwardNoJit
  | source_jump_jit : SuccessfulSourcePath JumpBackwardJit
  | source_resume_check : SuccessfulSourcePath ResumeCheck
  | source_resume_check_jit : SuccessfulSourcePath ResumeCheckJit.

  Record InstalledInput (kind : ControlKind) : Type := {
    installed_state : State;
    installed_jit_contract : JitOracle;
    installed_source_path : SuccessfulSourcePath kind;
    installed_precondition : installation_precondition kind installed_state;
  }.

  Theorem source_installation_sound :
    forall kind (input : InstalledInput kind),
      installation_precondition kind (installed_state kind input).
  Proof. intros kind input. exact (installed_precondition kind input). Qed.

  (** The source extractor emits this theorem only after checking the generic
      and specialized macro order, the periodic exception, every RESUME
      deoptimization guard, both selector paths, and the shared [_JIT] call.
      Tier-2 equivalence remains explicit in [installed_jit_contract]. *)
  Theorem source_control_refinement :
    forall kind (input : InstalledInput kind),
      guard_control kind (installed_state kind input) = true ->
      contextual_refinement
        (specialized_control kind
          (installed_jit_contract kind input)
          (installed_state kind input))
        (generic_control kind (installed_state kind input)).
  Proof.
    intros kind input Hguard.
    apply control_refinement.
    - apply source_installation_sound.
    - exact Hguard.
  Qed.
End ControlFlowConstructionExtracted__artifact_43a6ad5a260273938fba.

Print Assumptions
  ControlFlowConstructionExtracted__artifact_43a6ad5a260273938fba.source_installation_sound.
Print Assumptions
  ControlFlowConstructionExtracted__artifact_43a6ad5a260273938fba.source_control_refinement.
