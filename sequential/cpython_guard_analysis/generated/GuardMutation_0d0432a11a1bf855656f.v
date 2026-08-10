From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_0d0432a11a1bf855656f.
  Import CPythonCallKw.

  Definition mutation_identity : string := "0d0432a11a1bf855656fa0809e48964ff3eda8ed3bd3f64beaa92a41563b5bd0".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyPep523 (kw_py_guard_witness KwPyPep523) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyPep523) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyPep523
          (kw_py_guard_witness KwPyPep523))
        (generic_call_kw (kw_py_guard_witness KwPyPep523)).
  Proof. exact (call_kw_py_guard_necessary KwPyPep523). Qed.
End GuardMutation_0d0432a11a1bf855656f.

Print Assumptions GuardMutation_0d0432a11a1bf855656f.guard_necessary.
