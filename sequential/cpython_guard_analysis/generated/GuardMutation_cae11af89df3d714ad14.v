From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_cae11af89df3d714ad14.
  Import CPythonCallKw.

  Definition mutation_identity : string := "cae11af89df3d714ad14d91a29aa924cddcd3686793b609098e57c68aea394d8".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyPep523 (kw_py_guard_witness KwPyPep523) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyPep523) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyPep523
          (kw_py_guard_witness KwPyPep523))
        (generic_call_kw (kw_py_guard_witness KwPyPep523)).
  Proof. exact (call_kw_py_guard_necessary KwPyPep523). Qed.
End GuardMutation_cae11af89df3d714ad14.

Print Assumptions GuardMutation_cae11af89df3d714ad14.guard_necessary.
