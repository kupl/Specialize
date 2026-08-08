From Stdlib Require Import String.
From CRIS.cpython_send Require Import Send.

Open Scope string_scope.

Module GuardMutation_044d436770eced2bb9e7.
  Import CPythonSend.

  Definition mutation_identity : string := "044d436770eced2bb9e775c1584aa18bbc495733d5e7ab2afcfe3b02df642b94".

  Theorem guard_necessary :
    guard_send_gen_without_pep523 send_gen_pep523_witness = true /\
    guard_send SendGen send_gen_pep523_witness = false /\
    ~ contextual_refinement
        (specialized_send_gen_without_pep523 send_gen_pep523_witness)
        (generic_send send_gen_pep523_witness).
  Proof. exact send_gen_pep523_guard_necessary. Qed.
End GuardMutation_044d436770eced2bb9e7.

Print Assumptions GuardMutation_044d436770eced2bb9e7.guard_necessary.
