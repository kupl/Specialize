From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_d572eab3ef788cf7cc8d.
  Import CPythonCallKw.

  Definition mutation_identity : string := "d572eab3ef788cf7cc8d69e179741ecb5a848f807b1f73c3411824d4db43eadb".

  Theorem guard_necessary :
    guard_call_kw_py_without KwPyFunctionVersion (kw_py_guard_witness KwPyFunctionVersion) = true /\
    guard_call_kw_py (kw_py_guard_witness KwPyFunctionVersion) = false /\
    ~ contextual_refinement
        (specialized_call_kw_py_without KwPyFunctionVersion
          (kw_py_guard_witness KwPyFunctionVersion))
        (generic_call_kw (kw_py_guard_witness KwPyFunctionVersion)).
  Proof. exact (call_kw_py_guard_necessary KwPyFunctionVersion). Qed.
End GuardMutation_d572eab3ef788cf7cc8d.

Print Assumptions GuardMutation_d572eab3ef788cf7cc8d.guard_necessary.
