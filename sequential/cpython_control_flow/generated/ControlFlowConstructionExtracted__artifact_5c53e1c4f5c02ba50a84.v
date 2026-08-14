(** Generated from name-independent typed SourceEffectIR evidence.
    Concrete provider names below are diagnostic provenance only.
    CPython 3.14.6 (c63aec69bd59c55314c06c23f4c22c03de76fe45). Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_control_flow Require Import ControlFlow.

Import ListNotations.
Open Scope string_scope.

Module ControlFlowConstructionExtracted__artifact_5c53e1c4f5c02ba50a84.
  Import CPythonControlFlow.

  Definition source_version : string :=
    "3.14.6".
  Definition source_commit : string := "c63aec69bd59c55314c06c23f4c22c03de76fe45".
  Definition bytecode_source_file : string :=
    "Python/bytecodes.c".
  Definition specialization_source_file : string :=
    "Python/bytecodes.c".
  Definition target_names : list string :=
    ["JUMP_BACKWARD_JIT"; "JUMP_BACKWARD_NO_JIT"; "RESUME_CHECK"].
  Definition installation_lines : list nat := [2891; 2891; 178].
  Definition execution_lines : list nat := [2938; 2933; 230].
  Definition generic_instruction_lines : list nat :=
    [2927; 224].
  Definition jit_component_line : nat := 2899.

  Inductive SuccessfulSourcePath : ControlKind -> Prop :=
  | source_jump_jit : SuccessfulSourcePath JumpBackwardJit
  | source_jump_no_jit : SuccessfulSourcePath JumpBackwardNoJit
  | source_resume_check : SuccessfulSourcePath ResumeCheck.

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
End ControlFlowConstructionExtracted__artifact_5c53e1c4f5c02ba50a84.

Print Assumptions
  ControlFlowConstructionExtracted__artifact_5c53e1c4f5c02ba50a84.source_installation_sound.
Print Assumptions
  ControlFlowConstructionExtracted__artifact_5c53e1c4f5c02ba50a84.source_control_refinement.
