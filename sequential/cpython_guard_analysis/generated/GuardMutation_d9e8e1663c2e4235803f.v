From Stdlib Require Import String.
From CRIS.cpython_send Require Import Send.

Open Scope string_scope.

Module GuardMutation_d9e8e1663c2e4235803f.
  Import CPythonSend.

  Definition mutation_identity : string := "d9e8e1663c2e4235803f2346ce2f24175c4f15b24e70e838e06e92eaec4ed73a".

  Theorem guard_necessary :
    guard_send_gen_without_pep523 send_gen_pep523_witness = true /\
    guard_send SendGen send_gen_pep523_witness = false /\
    ~ contextual_refinement
        (specialized_send_gen_without_pep523 send_gen_pep523_witness)
        (generic_send send_gen_pep523_witness).
  Proof. exact send_gen_pep523_guard_necessary. Qed.
End GuardMutation_d9e8e1663c2e4235803f.

Print Assumptions GuardMutation_d9e8e1663c2e4235803f.guard_necessary.
