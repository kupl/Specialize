From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_21fbed6ac0c6b40e5a19.
  Import CPythonCallKw.

  Definition mutation_identity : string := "21fbed6ac0c6b40e5a198971109fd8f7bf53927169ba833e487ebfaa1468f44c".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyPep523 (kw_py_guard_witness KwPyPep523) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyPep523) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyPep523
          (kw_py_guard_witness KwPyPep523))
        (generic_call_kw (kw_py_guard_witness KwPyPep523)).
  Proof. exact (call_kw_py_guard_necessary KwPyPep523). Qed.
End GuardMutation_21fbed6ac0c6b40e5a19.

Print Assumptions GuardMutation_21fbed6ac0c6b40e5a19.guard_necessary.
