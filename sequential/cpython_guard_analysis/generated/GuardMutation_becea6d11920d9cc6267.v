From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_becea6d11920d9cc6267.
  Import CPythonCallKw.

  Definition mutation_identity : string := "becea6d11920d9cc626756ae1b0d636ca2e247a0de68238f30d554f7095a2206".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyFunctionVersion (kw_py_guard_witness KwPyFunctionVersion) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyFunctionVersion) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyFunctionVersion
          (kw_py_guard_witness KwPyFunctionVersion))
        (generic_call_kw (kw_py_guard_witness KwPyFunctionVersion)).
  Proof. exact (call_kw_py_guard_necessary KwPyFunctionVersion). Qed.
End GuardMutation_becea6d11920d9cc6267.

Print Assumptions GuardMutation_becea6d11920d9cc6267.guard_necessary.
