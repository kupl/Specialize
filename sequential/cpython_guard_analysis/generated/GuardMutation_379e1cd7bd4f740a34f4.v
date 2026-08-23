From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallPyExactArgs CallNonPyGeneral.

Open Scope string_scope.

Module GuardMutation_379e1cd7bd4f740a34f4.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral.

  Definition mutation_identity : string := "379e1cd7bd4f740a34f4f22dcf8141e43cdee2872f916005716042dc418c802d".

  Theorem safe_relaxation :
    forall input : NonPyState,
      external_vectorcall_contract input ->
      guard_call_non_py_general_without ExcludePyFunction input = true ->
      contextual_refinement
        (specialized_call_non_py_general_without ExcludePyFunction input)
        (generic_non_py_call input).
  Proof. intros input. exact (call_non_py_general_without_refinement input ExcludePyFunction). Qed.
End GuardMutation_379e1cd7bd4f740a34f4.

Print Assumptions GuardMutation_379e1cd7bd4f740a34f4.safe_relaxation.
