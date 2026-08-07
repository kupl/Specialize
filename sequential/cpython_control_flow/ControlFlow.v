From Stdlib Require Import List String Bool Arith.PeanoNat Lia.

Import ListNotations.

(** A common logical model for CPython 3.15.0b4's specialized backward
    jumps and resume checks.  The model observes Python exceptions and the
    bytecode program counter, but treats tier-2 executor entry as an internal
    implementation transition subject to the explicit [JitOracle] contract
    below. *)
Module CPythonControlFlow.
  Inductive value : Type :=
  | VToken (tag : nat).

  Inductive exception : Type :=
  | EPeriodic
  | EInstrumentation
  | ESignal.

  Record State : Type := {
    stack : list value;
    ip : nat;
    oparg : nat;
    exc : option exception;
    periodic_error : bool;
    emscripten_clock_ready : bool;
    eval_breaker : nat;
    instrumentation_version : nat;
    frame_tlbc_index : nat;
    thread_tlbc_index : nat;
  }.

  Inductive Outcome : Type :=
  | Normal (state : State)
  | Raised (state : State)
  | GenericSlowPath (state : State)
  | Deoptimized (state : State).

  Definition with_ip (s : State) (next_ip : nat) : State :=
    {| stack := stack s;
       ip := next_ip;
       oparg := oparg s;
       exc := None;
       periodic_error := periodic_error s;
       emscripten_clock_ready := emscripten_clock_ready s;
       eval_breaker := eval_breaker s;
       instrumentation_version := instrumentation_version s;
       frame_tlbc_index := frame_tlbc_index s;
       thread_tlbc_index := thread_tlbc_index s |}.

  Definition raise_periodic (s : State) : Outcome :=
    Raised
      {| stack := stack s;
         ip := ip s;
         oparg := oparg s;
         exc := Some EPeriodic;
         periodic_error := periodic_error s;
         emscripten_clock_ready := emscripten_clock_ready s;
         eval_breaker := eval_breaker s;
         instrumentation_version := instrumentation_version s;
         frame_tlbc_index := frame_tlbc_index s;
         thread_tlbc_index := thread_tlbc_index s |}.

  Definition generic_jump_backward (s : State) : Outcome :=
    if periodic_error s
    then raise_periodic s
    else Normal (with_ip s (ip s - oparg s)).

  Definition resume_guard (s : State) : bool :=
    emscripten_clock_ready s &&
    Nat.eqb (eval_breaker s) (instrumentation_version s) &&
    Nat.eqb (frame_tlbc_index s) (thread_tlbc_index s).

  (** When all three source checks match, generic [RESUME] has no observable
      instrumentation, bytecode-reload, or periodic work.  On a mismatch the
      specialized opcode deoptimizes and this abstract slow outcome is
      produced only by generic execution. *)
  Definition generic_resume (s : State) : Outcome :=
    if resume_guard s
    then Normal (with_ip s (S (ip s)))
    else GenericSlowPath s.

  (** Imaginary specification for [_JIT].  It deliberately does not attempt
      to verify [_PyJit_TryInitializeTracing].  Instead it states precisely
      the Python-level behavior that a future tier-2 proof must establish. *)
  Record JitOracle : Type := {
    jit_jump_transition : State -> Outcome;
    jit_resume_transition : State -> Outcome;
    jit_jump_equivalent :
      forall s, jit_jump_transition s = generic_jump_backward s;
    jit_resume_equivalent :
      forall s, jit_resume_transition s = generic_resume s;
  }.

  Inductive ControlKind : Type :=
  | JumpBackwardNoJit
  | JumpBackwardJit
  | ResumeCheck
  | ResumeCheckJit.

  Definition is_jump (kind : ControlKind) : bool :=
    match kind with
    | JumpBackwardNoJit | JumpBackwardJit => true
    | ResumeCheck | ResumeCheckJit => false
    end.

  Definition guard_control (kind : ControlKind) (s : State) : bool :=
    match kind with
    | JumpBackwardNoJit | JumpBackwardJit => true
    | ResumeCheck | ResumeCheckJit => resume_guard s
    end.

  Definition installation_precondition
      (kind : ControlKind) (s : State) : Prop :=
    match kind with
    | JumpBackwardNoJit | JumpBackwardJit => oparg s <= ip s
    | ResumeCheck | ResumeCheckJit => True
    end.

  Definition fast_path_precondition
      (kind : ControlKind) (s : State) : Prop :=
    match kind with
    | JumpBackwardNoJit | JumpBackwardJit => oparg s <= ip s
    | ResumeCheck | ResumeCheckJit =>
        emscripten_clock_ready s = true /\
        eval_breaker s = instrumentation_version s /\
        frame_tlbc_index s = thread_tlbc_index s
    end.

  Definition generic_control (kind : ControlKind) (s : State) : Outcome :=
    match kind with
    | JumpBackwardNoJit | JumpBackwardJit => generic_jump_backward s
    | ResumeCheck | ResumeCheckJit => generic_resume s
    end.

  Definition deopt (s : State) : State := s.

  Definition specialized_control
      (kind : ControlKind) (jit : JitOracle) (s : State) : Outcome :=
    if guard_control kind s then
      match kind with
      | JumpBackwardNoJit => generic_jump_backward s
      | JumpBackwardJit => jit_jump_transition jit s
      | ResumeCheck => generic_resume s
      | ResumeCheckJit => jit_resume_transition jit s
      end
    else Deoptimized (deopt s).

  Definition contextual_refinement
      (implementation specification : Outcome) : Prop :=
    implementation = specification.

  Theorem control_guard_sufficient :
    forall kind s,
      installation_precondition kind s ->
      guard_control kind s = true ->
      fast_path_precondition kind s.
  Proof.
    intros kind s Hinstall Hguard.
    destruct kind; simpl in *; try exact Hinstall.
    all: unfold resume_guard in Hguard.
    all: apply Bool.andb_true_iff in Hguard as [Hprefix Htlbc].
    all: apply Bool.andb_true_iff in Hprefix as [Hclock Hversion].
    all: apply Nat.eqb_eq in Hversion; apply Nat.eqb_eq in Htlbc.
    all: repeat split; assumption.
  Qed.

  Theorem control_refinement :
    forall kind jit s,
      installation_precondition kind s ->
      guard_control kind s = true ->
      contextual_refinement
        (specialized_control kind jit s)
        (generic_control kind s).
  Proof.
    intros kind jit s Hinstall Hguard.
    unfold contextual_refinement, specialized_control.
    rewrite Hguard.
    destruct kind; simpl.
    - reflexivity.
    - apply jit_jump_equivalent.
    - reflexivity.
    - apply jit_resume_equivalent.
  Qed.

  Theorem control_deopt_preservation :
    forall kind s,
      guard_control kind s = false ->
      contextual_refinement
        (generic_control kind (deopt s))
        (generic_control kind s).
  Proof. reflexivity. Qed.

  Definition dispatch_control
      (kind : ControlKind) (jit : JitOracle) (s : State) : Outcome :=
    if guard_control kind s
    then specialized_control kind jit s
    else generic_control kind (deopt s).

  Theorem dispatch_control_matches_generic :
    forall kind jit s,
      installation_precondition kind s ->
      contextual_refinement
        (dispatch_control kind jit s)
        (generic_control kind s).
  Proof.
    intros kind jit s Hinstall.
    unfold dispatch_control.
    destruct (guard_control kind s) eqn:Hguard.
    - apply control_refinement; assumption.
    - apply control_deopt_preservation. exact Hguard.
  Qed.

  (** The unconditional runtime guard alone cannot establish the assertion in
      [JUMP_BACKWARD_NO_INTERRUPT].  Bytecode validity/installation evidence
      must supply [oparg <= ip]. *)
  Definition malformed_jump_counterexample : State :=
    {| stack := [];
       ip := 0;
       oparg := 1;
       exc := None;
       periodic_error := false;
       emscripten_clock_ready := true;
       eval_breaker := 0;
       instrumentation_version := 0;
       frame_tlbc_index := 0;
       thread_tlbc_index := 0 |}.

  Theorem jump_runtime_guard_needs_bytecode_well_formedness :
    guard_control JumpBackwardNoJit malformed_jump_counterexample = true /\
    ~ fast_path_precondition
        JumpBackwardNoJit malformed_jump_counterexample.
  Proof. split; simpl; lia. Qed.
End CPythonControlFlow.

Print Assumptions CPythonControlFlow.control_guard_sufficient.
Print Assumptions CPythonControlFlow.control_refinement.
Print Assumptions CPythonControlFlow.control_deopt_preservation.
Print Assumptions CPythonControlFlow.dispatch_control_matches_generic.
Print Assumptions
  CPythonControlFlow.jump_runtime_guard_needs_bytecode_well_formedness.
