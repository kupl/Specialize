From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_d2dc02c22d4ac678a378.
  Import CPythonCallKw.

  Definition mutation_identity : string := "d2dc02c22d4ac678a378f46bfdd9abcdbc5a54f24025e1258f95282cc8f52bd6".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyPep523 (kw_py_guard_witness KwPyPep523) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyPep523) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyPep523
          (kw_py_guard_witness KwPyPep523))
        (generic_call_kw (kw_py_guard_witness KwPyPep523)).
  Proof. exact (call_kw_py_guard_necessary KwPyPep523). Qed.
End GuardMutation_d2dc02c22d4ac678a378.

Print Assumptions GuardMutation_d2dc02c22d4ac678a378.guard_necessary.
