From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_c8f724e353a45f757639.
  Import CPythonCallKw.

  Definition mutation_identity : string := "c8f724e353a45f757639e77d8597a059c3cf723f8f36334596005523d4a5a264".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyRecursion (kw_py_guard_witness KwPyRecursion) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyRecursion) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyRecursion
          (kw_py_guard_witness KwPyRecursion))
        (generic_call_kw (kw_py_guard_witness KwPyRecursion)).
  Proof. exact (call_kw_py_guard_necessary KwPyRecursion). Qed.
End GuardMutation_c8f724e353a45f757639.

Print Assumptions GuardMutation_c8f724e353a45f757639.guard_necessary.
