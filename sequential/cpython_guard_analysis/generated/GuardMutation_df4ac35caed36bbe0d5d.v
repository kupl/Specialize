From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_df4ac35caed36bbe0d5d.
  Import CPythonCallKw.

  Definition mutation_identity : string := "df4ac35caed36bbe0d5d5062dc027c7f290273cd346f3f4f53603fd6deace0cc".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyPep523 (kw_py_guard_witness KwPyPep523) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyPep523) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyPep523
          (kw_py_guard_witness KwPyPep523))
        (generic_call_kw (kw_py_guard_witness KwPyPep523)).
  Proof. exact (call_kw_py_guard_necessary KwPyPep523). Qed.
End GuardMutation_df4ac35caed36bbe0d5d.

Print Assumptions GuardMutation_df4ac35caed36bbe0d5d.guard_necessary.
