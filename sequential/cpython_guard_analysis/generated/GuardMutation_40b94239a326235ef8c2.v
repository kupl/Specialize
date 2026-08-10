From Stdlib Require Import String.
From CRIS.cpython_send Require Import Send.

Open Scope string_scope.

Module GuardMutation_40b94239a326235ef8c2.
  Import CPythonSend.

  Definition mutation_identity : string := "40b94239a326235ef8c2b21224c0bedb0d032b9dc83912bc60807c9a4653f68c".

  Theorem guard_necessary :
    guard_send_gen_without_pep523 send_gen_pep523_witness = true /\
    guard_send SendGen send_gen_pep523_witness = false /\
    ~ contextual_refinement
        (specialized_send_gen_without_pep523 send_gen_pep523_witness)
        (generic_send send_gen_pep523_witness).
  Proof. exact send_gen_pep523_guard_necessary. Qed.
End GuardMutation_40b94239a326235ef8c2.

Print Assumptions GuardMutation_40b94239a326235ef8c2.guard_necessary.
