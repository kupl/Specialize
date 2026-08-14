From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_ffdbd110a51c54329420.
  Import CPythonCallKw.

  Definition mutation_identity : string := "ffdbd110a51c5432942003fb51fcf697a70ef17caa83931b96880bb94311a08b".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyRecursion (kw_py_guard_witness KwPyRecursion) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyRecursion) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyRecursion
          (kw_py_guard_witness KwPyRecursion))
        (generic_call_kw (kw_py_guard_witness KwPyRecursion)).
  Proof. exact (call_kw_py_guard_necessary KwPyRecursion). Qed.
End GuardMutation_ffdbd110a51c54329420.

Print Assumptions GuardMutation_ffdbd110a51c54329420.guard_necessary.
