From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_control_flow Require Import ControlFlow.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_c8b0785485c133c46382.
  Import CPythonControlFlow.

  Definition mutation_identity : string := "c8b0785485c133c46382d931ca4f6c893e45f1bd42feb206c41a9601563b5cab".
  Definition witness_state : State :=
    {| stack := [VToken 7];
       ip := 4;
       oparg := 0;
       exc := None;
       periodic_error := false;
       emscripten_clock_ready := false;
       eval_breaker := 0;
       instrumentation_version := 0;
       frame_tlbc_index := 3;
       thread_tlbc_index := 3 |}.

  Definition mutated_guard (s : State) : bool :=
    Nat.eqb
      (eval_breaker s) (instrumentation_version s) &&
    Nat.eqb (frame_tlbc_index s) (thread_tlbc_index s).

  Definition mutated_specialized (s : State) : Outcome :=
    if mutated_guard s
    then Normal (with_ip s (S (ip s)))
    else Deoptimized (deopt s).

  Theorem guard_necessary :
    mutated_guard witness_state = true /\
    resume_guard witness_state = false /\
    ~ contextual_refinement
        (mutated_specialized witness_state)
        (generic_resume witness_state).
  Proof. split; [reflexivity|]. split; [reflexivity|]. discriminate. Qed.
End GuardMutation_c8b0785485c133c46382.

Print Assumptions GuardMutation_c8b0785485c133c46382.guard_necessary.
