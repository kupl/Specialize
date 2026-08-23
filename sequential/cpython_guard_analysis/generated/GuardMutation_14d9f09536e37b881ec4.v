From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_control_flow Require Import ControlFlow.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_14d9f09536e37b881ec4.
  Import CPythonControlFlow.

  Definition mutation_identity : string := "14d9f09536e37b881ec45f7018667504016c8c8acff6f31ce4a6e41044d9ca91".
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
End GuardMutation_14d9f09536e37b881ec4.

Print Assumptions GuardMutation_14d9f09536e37b881ec4.guard_necessary.
