From Stdlib Require Import String.
From CRIS.cpython_send Require Import Send.

Open Scope string_scope.

Module GuardMutation_5a5441edb7dbfb050adc.
  Import CPythonSend.

  Definition mutation_identity : string := "5a5441edb7dbfb050adc113e1550c26703da6191b3ea6748aef308c7cd47b2ba".

  Theorem guard_necessary :
    guard_send_gen_without_pep523 send_gen_pep523_witness = true /\
    guard_send SendGen send_gen_pep523_witness = false /\
    ~ contextual_refinement
        (specialized_send_gen_without_pep523 send_gen_pep523_witness)
        (generic_send send_gen_pep523_witness).
  Proof. exact send_gen_pep523_guard_necessary. Qed.
End GuardMutation_5a5441edb7dbfb050adc.

Print Assumptions GuardMutation_5a5441edb7dbfb050adc.guard_necessary.
