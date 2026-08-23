From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_control_flow Require Import ControlFlow.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_8d860df9236e2b7dfc25.
  Import CPythonControlFlow.

  Definition mutation_identity : string := "8d860df9236e2b7dfc25cf629fe0a9a50aba42a2877b285183d276f84ad82cca".
  Definition witness_state : State :=
    {| stack := [VToken 7];
       ip := 4;
       oparg := 0;
       exc := None;
       periodic_error := false;
       emscripten_clock_ready := true;
       eval_breaker := 0;
       instrumentation_version := 0;
       frame_tlbc_index := 3;
       thread_tlbc_index := 4 |}.

  Definition mutated_guard (s : State) : bool :=
    emscripten_clock_ready s &&
    Nat.eqb (eval_breaker s) (instrumentation_version s).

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
End GuardMutation_8d860df9236e2b7dfc25.

Print Assumptions GuardMutation_8d860df9236e2b7dfc25.guard_necessary.
