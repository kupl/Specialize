From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallKw.

Open Scope string_scope.

Module GuardMutation_9767a7c1f73939f081a8.
  Import CPythonCallKw.

  Definition mutation_identity : string := "9767a7c1f73939f081a8293aa3b4fd5492ecf7c2fb63e1323eb654b882e51509".

  Theorem safe_relaxation :
    forall input : KwState,
      kw_external_vectorcall_contract input ->
      guard_call_kw_non_py_without ExcludeKwPyFunction input = true ->
      contextual_refinement
        (specialized_call_kw_non_py_without ExcludeKwPyFunction input)
        (generic_call_kw input).
  Proof. intros input. exact (call_kw_non_py_without_refinement input ExcludeKwPyFunction). Qed.
End GuardMutation_9767a7c1f73939f081a8.

Print Assumptions GuardMutation_9767a7c1f73939f081a8.safe_relaxation.
