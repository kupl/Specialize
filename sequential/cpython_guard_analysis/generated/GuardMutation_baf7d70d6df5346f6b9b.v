From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_baf7d70d6df5346f6b9b.
  Import CPythonCallKw.

  Definition mutation_identity : string := "baf7d70d6df5346f6b9b89bd093cd82902560d880e92d15d5cd7f4eafecd10b3".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyRecursion (kw_py_guard_witness KwPyRecursion) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyRecursion) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyRecursion
          (kw_py_guard_witness KwPyRecursion))
        (generic_call_kw (kw_py_guard_witness KwPyRecursion)).
  Proof. exact (call_kw_py_guard_necessary KwPyRecursion). Qed.
End GuardMutation_baf7d70d6df5346f6b9b.

Print Assumptions GuardMutation_baf7d70d6df5346f6b9b.guard_necessary.
