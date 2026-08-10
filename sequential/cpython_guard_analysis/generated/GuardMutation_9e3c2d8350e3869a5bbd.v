From Stdlib Require Import String.
From CRIS.cpython_call Require Import CallPyExactArgs CallNonPyGeneral.

Open Scope string_scope.

Module GuardMutation_9e3c2d8350e3869a5bbd.
  Import CPythonCallPyExactArgs CPythonCallNonPyGeneral.

  Definition mutation_identity : string := "9e3c2d8350e3869a5bbd6f0c597d22e9982fa18b6484a9c27aa54e690c8425a7".

  Theorem safe_relaxation :
    forall input : NonPyState,
      external_vectorcall_contract input ->
      guard_call_non_py_general_without ExcludePyFunction input = true ->
      contextual_refinement
        (specialized_call_non_py_general_without ExcludePyFunction input)
        (generic_non_py_call input).
  Proof. intros input. exact (call_non_py_general_without_refinement input ExcludePyFunction). Qed.
End GuardMutation_9e3c2d8350e3869a5bbd.

Print Assumptions GuardMutation_9e3c2d8350e3869a5bbd.safe_relaxation.
