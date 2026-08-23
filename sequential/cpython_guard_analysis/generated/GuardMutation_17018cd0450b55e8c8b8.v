From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallPyExactArgs CallNonPyGeneral.

Open Scope string_scope.

Module GuardMutation_17018cd0450b55e8c8b8.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral.

  Definition mutation_identity : string := "17018cd0450b55e8c8b833492cdaf19b4ee7ce7e3ed71991b5caaf4dbe07eaf3".

  Theorem safe_relaxation :
    forall input : NonPyState,
      external_vectorcall_contract input ->
      guard_call_non_py_general_without ExcludeBoundMethod input = true ->
      contextual_refinement
        (specialized_call_non_py_general_without ExcludeBoundMethod input)
        (generic_non_py_call input).
  Proof. intros input. exact (call_non_py_general_without_refinement input ExcludeBoundMethod). Qed.
End GuardMutation_17018cd0450b55e8c8b8.

Print Assumptions GuardMutation_17018cd0450b55e8c8b8.safe_relaxation.
