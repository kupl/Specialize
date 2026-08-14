From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_cc2fc2d4349fa8b9d815.
  Import CPythonCallKw.

  Definition mutation_identity : string := "cc2fc2d4349fa8b9d81594eacf3dc332a0d5cc6cd09c55863b9e3896aa8ab6af".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyPep523 (kw_py_guard_witness KwPyPep523) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyPep523) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyPep523
          (kw_py_guard_witness KwPyPep523))
        (generic_call_kw (kw_py_guard_witness KwPyPep523)).
  Proof. exact (call_kw_py_guard_necessary KwPyPep523). Qed.
End GuardMutation_cc2fc2d4349fa8b9d815.

Print Assumptions GuardMutation_cc2fc2d4349fa8b9d815.guard_necessary.
