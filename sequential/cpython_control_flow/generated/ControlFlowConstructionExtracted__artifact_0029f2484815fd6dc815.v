(** Generated from name-independent typed SourceEffectIR evidence.
    Concrete provider names below are diagnostic provenance only.
    CPython 3.15.0b4 (0a6fa6274a6c0ab38758302e85e1625920dbd2ad). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_control_flow Require Import ControlFlow.

Import ListNotations.
Open Scope string_scope.

Module ControlFlowConstructionExtracted__artifact_0029f2484815fd6dc815.
  Import CPythonControlFlow.

  Definition source_version : string :=
    "3.15.0b4".
  Definition source_commit : string := "0a6fa6274a6c0ab38758302e85e1625920dbd2ad".
  Definition bytecode_source_file : string :=
    "Python/bytecodes.c".
  Definition specialization_source_file : string :=
    "<multiple>".
  Definition target_names : list string :=
    ["JUMP_BACKWARD_JIT"; "JUMP_BACKWARD_NO_JIT"; "RESUME_CHECK"; "RESUME_CHECK_JIT"].
  Definition installation_lines : list nat := [3540; 3540; 2990; 2985].
  Definition execution_lines : list nat := [3588; 3583; 226; 245].
  Definition generic_instruction_lines : list nat :=
    [3577; 220].
  Definition jit_component_line : nat := 3548.

  Inductive SuccessfulSourcePath : ControlKind -> Prop :=
  | source_jump_jit : SuccessfulSourcePath JumpBackwardJit
  | source_jump_no_jit : SuccessfulSourcePath JumpBackwardNoJit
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

  (** Emitted only after checking the typed generic/action components,
      installer dataflow, observable boundaries, and complete tier-2 bundle. *)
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
End ControlFlowConstructionExtracted__artifact_0029f2484815fd6dc815.

Print Assumptions
  ControlFlowConstructionExtracted__artifact_0029f2484815fd6dc815.source_installation_sound.
Print Assumptions
  ControlFlowConstructionExtracted__artifact_0029f2484815fd6dc815.source_control_refinement.
