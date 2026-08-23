From Stdlib Require Import String.
From CRIS.cpython_send Require Import Send.

Open Scope string_scope.

Module GuardMutation_9ca247c447424074657a.
  Import CPythonSend.

  Definition mutation_identity : string := "9ca247c447424074657af58624cf6e3c7c7dac149c8775ea208847835e7baf19".

  Theorem guard_necessary :
    guard_send_gen_without_pep523 send_gen_pep523_witness = true /\
    guard_send SendGen send_gen_pep523_witness = false /\
    ~ contextual_refinement
        (specialized_send_gen_without_pep523 send_gen_pep523_witness)
        (generic_send send_gen_pep523_witness).
  Proof. exact send_gen_pep523_guard_necessary. Qed.
End GuardMutation_9ca247c447424074657a.

Print Assumptions GuardMutation_9ca247c447424074657a.guard_necessary.
