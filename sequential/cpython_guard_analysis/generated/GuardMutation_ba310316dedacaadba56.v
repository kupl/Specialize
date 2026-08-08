From Stdlib Require Import String.
From CRIS.cpython_send Require Import Send.

Open Scope string_scope.

Module GuardMutation_ba310316dedacaadba56.
  Import CPythonSend.

  Definition mutation_identity : string := "ba310316dedacaadba5639412b1f6ad67f4760a4d90a51d3f0e6dbccc5c0ca82".

  Theorem guard_necessary :
    guard_send_gen_without_pep523 send_gen_pep523_witness = true /\
    guard_send SendGen send_gen_pep523_witness = false /\
    ~ contextual_refinement
        (specialized_send_gen_without_pep523 send_gen_pep523_witness)
        (generic_send send_gen_pep523_witness).
  Proof. exact send_gen_pep523_guard_necessary. Qed.
End GuardMutation_ba310316dedacaadba56.

Print Assumptions GuardMutation_ba310316dedacaadba56.guard_necessary.
