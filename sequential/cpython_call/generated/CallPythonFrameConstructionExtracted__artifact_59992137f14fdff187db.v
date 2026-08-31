(** Generated from one source-isolated CPython CALL capability.
    3.16.0a0 (87b120fdb58afd8f7cb79daa87122334e295b70c).  Do not edit. *)
From Stdlib Require Import List String Bool Arith Lia.
From CRIS.cpython_call Require Import CallPyExactArgs.

Import ListNotations.
Open Scope string_scope.

Module CallPythonFrameConstructionExtracted__artifact_59992137f14fdff187db.
  Import CPythonCallPyExactArgs.

  Definition source_version : string := "3.16.0a0".
  Definition source_commit : string := "87b120fdb58afd8f7cb79daa87122334e295b70c".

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
    source_function_version_first_valid : 2 <= source_function_version;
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

  Record InstalledInput : Type := {
    installed_source_path : SuccessfulSourcePath;
    installed_state : State;
    installed_cache_matches_source :
      cached_function_version installed_state =
        source_function_version installed_source_path;
    installed_cache_history :
      forall view normalized_view function,
        decode_call installed_state = Some view ->
        normalize_call_view view = Some (normalized_view, function) ->
        function_version_cache_history
          (cached_function_version installed_state)
          (source_default_vectorcall installed_source_path)
          function;
    installed_frame_contract : call_frame_sound installed_state;
  }.

  Theorem source_cached_version_first_valid :
    forall input, 2 <= cached_function_version (installed_state input).
  Proof.
    intros input.
    rewrite (installed_cache_matches_source input).
    exact (source_function_version_first_valid
      (installed_source_path input)).
  Qed.

  Theorem source_runtime_version_cache_sound :
    forall input, call_version_cache_sound (installed_state input).
  Proof.
    intros input view normalized_view function
      Hdecode Hnormalized Hversion.
    pose proof (installed_cache_history input
      view normalized_view function Hdecode Hnormalized) as Hhistory.
    inversion Hhistory as
      [current Hlive Hdefault | current Hcleared]; subst.
    - unfold function_cache_contract.
      rewrite Hdefault.
      exact (source_default_vectorcall_valid
        (installed_source_path input)).
    - apply Nat.eqb_eq in Hversion.
      pose proof (source_cached_version_first_valid input) as Hvalid.
      lia.
  Qed.

  Theorem source_runtime_frame_sound :
    forall input, call_frame_sound (installed_state input).
  Proof. intros input; exact (installed_frame_contract input). Qed.

  Theorem source_runtime_call_sound :
    forall input, call_cache_sound (installed_state input).
  Proof.
    intros input.
    apply call_cache_sound_from_components.
    - apply source_runtime_version_cache_sound.
    - apply source_runtime_frame_sound.
  Qed.
End CallPythonFrameConstructionExtracted__artifact_59992137f14fdff187db.

Print Assumptions
  CallPythonFrameConstructionExtracted__artifact_59992137f14fdff187db.source_initial_call_contract.
Print Assumptions
  CallPythonFrameConstructionExtracted__artifact_59992137f14fdff187db.source_runtime_version_cache_sound.
Print Assumptions
  CallPythonFrameConstructionExtracted__artifact_59992137f14fdff187db.source_runtime_frame_sound.
Print Assumptions
  CallPythonFrameConstructionExtracted__artifact_59992137f14fdff187db.source_runtime_call_sound.
