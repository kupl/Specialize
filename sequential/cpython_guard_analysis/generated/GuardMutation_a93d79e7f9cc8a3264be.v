From Stdlib Require Import String.
From CRIS.cpython_send Require Import Send.

Open Scope string_scope.

Module GuardMutation_a93d79e7f9cc8a3264be.
  Import CPythonSend.

  Definition mutation_identity : string := "a93d79e7f9cc8a3264bef1b07a7528e016ed9c5ac0de6e6d17c0c593ef494a38".

  Theorem guard_necessary :
    guard_send_gen_without_pep523 send_gen_pep523_witness = true /\
    guard_send SendGen send_gen_pep523_witness = false /\
    ~ contextual_refinement
        (specialized_send_gen_without_pep523 send_gen_pep523_witness)
        (generic_send send_gen_pep523_witness).
  Proof. exact send_gen_pep523_guard_necessary. Qed.
End GuardMutation_a93d79e7f9cc8a3264be.

Print Assumptions GuardMutation_a93d79e7f9cc8a3264be.guard_necessary.
