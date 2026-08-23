From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_a21a8c8ccc3184d71ca9.
  Import CPythonCallKw.

  Definition mutation_identity : string := "a21a8c8ccc3184d71ca97549248c9e5a29367e9c4b76d2ba5074abbe80d9ca27".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyRecursion (kw_py_guard_witness KwPyRecursion) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyRecursion) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyRecursion
          (kw_py_guard_witness KwPyRecursion))
        (generic_call_kw (kw_py_guard_witness KwPyRecursion)).
  Proof. exact (call_kw_py_guard_necessary KwPyRecursion). Qed.
End GuardMutation_a21a8c8ccc3184d71ca9.

Print Assumptions GuardMutation_a21a8c8ccc3184d71ca9.guard_necessary.
