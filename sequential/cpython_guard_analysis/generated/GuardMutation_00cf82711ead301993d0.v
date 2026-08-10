From Stdlib Require Import List String Bool Arith.
From CRIS.cpython_control_flow Require Import ControlFlow.

Import ListNotations.
Open Scope string_scope.

Module GuardMutation_00cf82711ead301993d0.
  Import CPythonControlFlow.

  Definition mutation_identity : string := "00cf82711ead301993d0513b637b5e7ff1635e3bd55f6f4a22b9a23722d52e0b".
  Definition witness_state : State :=
    {| stack := [VToken 7];
       ip := 4;
       oparg := 0;
       exc := None;
       periodic_error := false;
       emscripten_clock_ready := true;
       eval_breaker := 1;
       instrumentation_version := 0;
       frame_tlbc_index := 3;
       thread_tlbc_index := 3 |}.

  Definition mutated_guard (s : State) : bool :=
    emscripten_clock_ready s &&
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
End GuardMutation_00cf82711ead301993d0.

Print Assumptions GuardMutation_00cf82711ead301993d0.guard_necessary.
