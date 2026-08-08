From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_8b4b90d65817c07626f2.
  Import CPythonCallKw.

  Definition mutation_identity : string := "8b4b90d65817c07626f2ea914087df2a0c4bcb80cedf649b7e0ad8021073436d".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyPep523 (kw_py_guard_witness KwPyPep523) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyPep523) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyPep523
          (kw_py_guard_witness KwPyPep523))
        (generic_call_kw (kw_py_guard_witness KwPyPep523)).
  Proof. exact (call_kw_py_guard_necessary KwPyPep523). Qed.
End GuardMutation_8b4b90d65817c07626f2.

Print Assumptions GuardMutation_8b4b90d65817c07626f2.guard_necessary.
