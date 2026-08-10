From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_bce2191455eed1e9da0f.
  Import CPythonCallKw.

  Definition mutation_identity : string := "bce2191455eed1e9da0ff551f4233ea32f513352ebb01d148e3453093a70de50".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyFunctionVersion (kw_py_guard_witness KwPyFunctionVersion) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyFunctionVersion) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyFunctionVersion
          (kw_py_guard_witness KwPyFunctionVersion))
        (generic_call_kw (kw_py_guard_witness KwPyFunctionVersion)).
  Proof. exact (call_kw_py_guard_necessary KwPyFunctionVersion). Qed.
End GuardMutation_bce2191455eed1e9da0f.

Print Assumptions GuardMutation_bce2191455eed1e9da0f.guard_necessary.
