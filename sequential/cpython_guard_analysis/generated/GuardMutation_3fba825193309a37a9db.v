From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_3fba825193309a37a9db.
  Import CPythonCallKw.

  Definition mutation_identity : string := "3fba825193309a37a9dbddafe1725c709165418c8663022f8c25c950b4bf2cf6".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyPep523 (kw_py_guard_witness KwPyPep523) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyPep523) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyPep523
          (kw_py_guard_witness KwPyPep523))
        (generic_call_kw (kw_py_guard_witness KwPyPep523)).
  Proof. exact (call_kw_py_guard_necessary KwPyPep523). Qed.
End GuardMutation_3fba825193309a37a9db.

Print Assumptions GuardMutation_3fba825193309a37a9db.guard_necessary.
