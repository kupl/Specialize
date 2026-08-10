From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_69f55456f755975a9aeb.
  Import CPythonCallKw.

  Definition mutation_identity : string := "69f55456f755975a9aeb3304e37b5ed75c3eb93dbe7071432d1b7ee25098a1d3".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyPep523 (kw_py_guard_witness KwPyPep523) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyPep523) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyPep523
          (kw_py_guard_witness KwPyPep523))
        (generic_call_kw (kw_py_guard_witness KwPyPep523)).
  Proof. exact (call_kw_py_guard_necessary KwPyPep523). Qed.
End GuardMutation_69f55456f755975a9aeb.

Print Assumptions GuardMutation_69f55456f755975a9aeb.guard_necessary.
