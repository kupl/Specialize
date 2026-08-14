From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_fe0cd408904cee6b12d3.
  Import CPythonCallKw.

  Definition mutation_identity : string := "fe0cd408904cee6b12d37e79d644b1131f3793b13f7861cc7ae8d2a1a21884ed".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyPep523 (kw_py_guard_witness KwPyPep523) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyPep523) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyPep523
          (kw_py_guard_witness KwPyPep523))
        (generic_call_kw (kw_py_guard_witness KwPyPep523)).
  Proof. exact (call_kw_py_guard_necessary KwPyPep523). Qed.
End GuardMutation_fe0cd408904cee6b12d3.

Print Assumptions GuardMutation_fe0cd408904cee6b12d3.guard_necessary.
