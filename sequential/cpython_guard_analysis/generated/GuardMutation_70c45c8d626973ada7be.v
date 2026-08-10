From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_70c45c8d626973ada7be.
  Import CPythonCallKw.

  Definition mutation_identity : string := "70c45c8d626973ada7be582a6a5d7274023cdabbcaba6bcda04015cccec3ed9a".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyFunctionVersion (kw_py_guard_witness KwPyFunctionVersion) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyFunctionVersion) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyFunctionVersion
          (kw_py_guard_witness KwPyFunctionVersion))
        (generic_call_kw (kw_py_guard_witness KwPyFunctionVersion)).
  Proof. exact (call_kw_py_guard_necessary KwPyFunctionVersion). Qed.
End GuardMutation_70c45c8d626973ada7be.

Print Assumptions GuardMutation_70c45c8d626973ada7be.guard_necessary.
