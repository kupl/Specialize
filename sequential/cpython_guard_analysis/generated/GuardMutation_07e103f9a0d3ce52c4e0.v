From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_07e103f9a0d3ce52c4e0.
  Import CPythonCallKw.

  Definition mutation_identity : string := "07e103f9a0d3ce52c4e0bb2dde915b93f8790292ab589c53cafbebfa729a82f7".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyRecursion (kw_py_guard_witness KwPyRecursion) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyRecursion) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyRecursion
          (kw_py_guard_witness KwPyRecursion))
        (generic_call_kw (kw_py_guard_witness KwPyRecursion)).
  Proof. exact (call_kw_py_guard_necessary KwPyRecursion). Qed.
End GuardMutation_07e103f9a0d3ce52c4e0.

Print Assumptions GuardMutation_07e103f9a0d3ce52c4e0.guard_necessary.
