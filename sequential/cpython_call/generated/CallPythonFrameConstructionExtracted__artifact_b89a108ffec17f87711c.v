(** Generated from one source-isolated CPython CALL capability.
    3.15.0rc1+dev (10c48a93598883bc8882909f9d5f56f99f9d2c38).  Do not edit. *)
From Stdlib Require Import List String Bool.
From CRIS.cpython_call Require Import CallPyExactArgs.

Import ListNotations.
Open Scope string_scope.

Module CallPythonFrameConstructionExtracted__artifact_b89a108ffec17f87711c.
  Import CPythonCallPyExactArgs.

  Definition source_version : string := "3.15.0rc1+dev".
  Definition source_commit : string := "10c48a93598883bc8882909f9d5f56f99f9d2c38".

  Inductive CallTarget : Type :=
  | PyExactArgs
  | BoundMethodExactArgs
  | PyGeneral
  | BoundMethodGeneral.

  Record SuccessfulSourcePath : Type := {
    source_target : CallTarget;
    source_function_id : nat;
    source_function_version : nat;
    source_function_arity : nat;
    source_function_result : nat;
    source_oparg : nat;
    source_has_self : bool;
    source_selector_matches :
      match source_target with
      | PyExactArgs =>
          source_function_arity =
            source_oparg + (if source_has_self then 1 else 0)
      | BoundMethodExactArgs =>
          source_has_self = false /\
          source_function_arity = source_oparg + 1
      | PyGeneral =>
          source_function_arity <>
            source_oparg + (if source_has_self then 1 else 0)
      | BoundMethodGeneral =>
          source_has_self = false /\
          source_function_arity <> source_oparg + 1
      end;
    source_function_version_nonzero : source_function_version <> 0;
    source_exact_python_function : bool;
    source_exact_python_function_valid : source_exact_python_function = true;
    source_simple_function : bool;
    source_simple_function_valid : source_simple_function = true;
    source_default_vectorcall : bool;
    source_default_vectorcall_valid : source_default_vectorcall = true;
    source_specialization_enabled : bool;
    source_specialization_enabled_valid :
      source_specialization_enabled = true;
  }.

  Definition certify_initial_construction
      (path : SuccessfulSourcePath) : PythonCallConstruction :=
    {| captured_function_id := source_function_id path;
       captured_function_version := source_function_version path;
       captured_function_arity := source_function_arity path;
       captured_function_result := source_function_result path;
       captured_version_nonzero := source_function_version_nonzero path;
       captured_exact_python_function := source_exact_python_function path;
       captured_exact_python_function_valid :=
         source_exact_python_function_valid path;
       captured_simple_function := source_simple_function path;
       captured_simple_function_valid := source_simple_function_valid path;
       captured_default_vectorcall := source_default_vectorcall path;
       captured_default_vectorcall_valid :=
         source_default_vectorcall_valid path;
       captured_specialization_enabled := source_specialization_enabled path;
       captured_specialization_enabled_valid :=
         source_specialization_enabled_valid path |}.

  Theorem source_initial_call_contract :
    forall path,
      function_call_contract
        (installed_function (certify_initial_construction path)).
  Proof. intros path; apply installed_function_call_contract. Qed.

  Definition remaining_runtime_contract
      (world : RuntimeWorld) (cached_version : nat) : Prop :=
    runtime_call_contract world cached_version.

  Record InstalledInput : Type := {
    installed_source_path : SuccessfulSourcePath;
    installed_world : RuntimeWorld;
    installed_state : State;
    installed_callable_reachable :
      forall view normalized_view function,
        decode_call installed_state = Some view ->
        normalize_call_view view = Some (normalized_view, function) ->
        reachable_function installed_world function;
    installed_runtime_contract :
      remaining_runtime_contract
        installed_world (cached_function_version installed_state);
  }.

  Definition certify_input (input : InstalledInput) : CertifiedInput :=
    {| input_world := installed_world input;
       input_state := installed_state input;
       input_callable_reachable := installed_callable_reachable input;
       input_runtime_contract := installed_runtime_contract input |}.

  Theorem certified_state_preserved :
    forall input, input_state (certify_input input) = installed_state input.
  Proof. reflexivity. Qed.

  Theorem source_runtime_call_sound :
    forall input, call_cache_sound (installed_state input).
  Proof.
    intros input; rewrite <- (certified_state_preserved input).
    apply input_call_cache_sound.
  Qed.
End CallPythonFrameConstructionExtracted__artifact_b89a108ffec17f87711c.

Print Assumptions
  CallPythonFrameConstructionExtracted__artifact_b89a108ffec17f87711c.source_initial_call_contract.
Print Assumptions
  CallPythonFrameConstructionExtracted__artifact_b89a108ffec17f87711c.source_runtime_call_sound.
