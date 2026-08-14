From Stdlib Require Import String.
From CRIS.cpython_send Require Import Send.

Open Scope string_scope.

Module GuardMutation_1ba96f4a5814a88563d0.
  Import CPythonSend.

  Definition mutation_identity : string := "1ba96f4a5814a88563d0b8d3895fccab6e8b1168f474902505b538d96cb8c888".

  Theorem guard_necessary :
    guard_send_gen_without_pep523 send_gen_pep523_witness = true /\
    guard_send SendGen send_gen_pep523_witness = false /\
    ~ contextual_refinement
        (specialized_send_gen_without_pep523 send_gen_pep523_witness)
        (generic_send send_gen_pep523_witness).
  Proof. exact send_gen_pep523_guard_necessary. Qed.
End GuardMutation_1ba96f4a5814a88563d0.

Print Assumptions GuardMutation_1ba96f4a5814a88563d0.guard_necessary.
