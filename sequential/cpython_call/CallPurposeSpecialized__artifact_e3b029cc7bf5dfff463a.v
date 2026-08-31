From CRIS.common Require Import CRIS.
From CRIS.cpython_call Require Import CallPurpose CallPurposeHeader__artifact_e3b029cc7bf5dfff463a.
From CRIS.cpython_call.generated Require Import
  CallPurposeConstructionExtracted__artifact_e3b029cc7bf5dfff463a CallBuiltinClassExtracted__artifact_e3b029cc7bf5dfff463a
  CallIsInstanceExtracted__artifact_e3b029cc7bf5dfff463a CallListAppendExtracted__artifact_e3b029cc7bf5dfff463a.
From CRIS.cpython_common Require Import Specialization.

Module CallPurposeSpecialized__artifact_e3b029cc7bf5dfff463a. Section CallPurposeSpecialized__artifact_e3b029cc7bf5dfff463a.
  Import CPythonCallPurpose CallPurposeConstructionExtracted__artifact_e3b029cc7bf5dfff463a.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_builtin_class
      (input : InstalledInput CallBuiltinClass)
      : itree crisE PurposeOutcome :=
    Ret (CPythonSpecialization.dispatch
      CallBuiltinClassExtracted__artifact_e3b029cc7bf5dfff463a.extracted_semantics input).
  Definition run_isinstance
      (input : InstalledInput CallIsInstance)
      : itree crisE PurposeOutcome :=
    Ret (CPythonSpecialization.dispatch
      CallIsInstanceExtracted__artifact_e3b029cc7bf5dfff463a.extracted_semantics input).
  Definition run_list_append
      (input : InstalledInput CallListAppend)
      : itree crisE PurposeOutcome :=
    Ret (CPythonSpecialization.dispatch
      CallListAppendExtracted__artifact_e3b029cc7bf5dfff463a.extracted_semantics input).

  Lemma run_builtin_class_result_matches_generic input :
    CPythonSpecialization.dispatch
        CallBuiltinClassExtracted__artifact_e3b029cc7bf5dfff463a.extracted_semantics input =
      generic_purpose_call CallBuiltinClass
        (installed_state CallBuiltinClass input).
  Proof.
    unfold contextual_refinement.
    transitivity (CallBuiltinClassExtracted__artifact_e3b029cc7bf5dfff463a.extracted_generic input).
    - exact (CPythonSpecialization.conditional_contextual_refinement
        CallBuiltinClassExtracted__artifact_e3b029cc7bf5dfff463a.extracted_semantics
        CallBuiltinClassExtracted__artifact_e3b029cc7bf5dfff463a.extracted_proof_obligations input).
    - unfold CallBuiltinClassExtracted__artifact_e3b029cc7bf5dfff463a.extracted_generic,
        CallBuiltinClassExtracted__artifact_e3b029cc7bf5dfff463a.extracted_state.
      first
        [ reflexivity
        | destruct (CallBuiltinClassExtracted__artifact_e3b029cc7bf5dfff463a.extracted_guard input) eqn:Hguard;
          [ apply source_purpose_refinement; exact Hguard | reflexivity ] ].
  Qed.

  Lemma run_isinstance_result_matches_generic input :
    CPythonSpecialization.dispatch
        CallIsInstanceExtracted__artifact_e3b029cc7bf5dfff463a.extracted_semantics input =
      generic_purpose_call CallIsInstance
        (installed_state CallIsInstance input).
  Proof.
    unfold contextual_refinement.
    transitivity (CallIsInstanceExtracted__artifact_e3b029cc7bf5dfff463a.extracted_generic input).
    - exact (CPythonSpecialization.conditional_contextual_refinement
        CallIsInstanceExtracted__artifact_e3b029cc7bf5dfff463a.extracted_semantics
        CallIsInstanceExtracted__artifact_e3b029cc7bf5dfff463a.extracted_proof_obligations input).
    - unfold CallIsInstanceExtracted__artifact_e3b029cc7bf5dfff463a.extracted_generic,
        CallIsInstanceExtracted__artifact_e3b029cc7bf5dfff463a.extracted_state.
      first
        [ reflexivity
        | destruct (CallIsInstanceExtracted__artifact_e3b029cc7bf5dfff463a.extracted_guard input) eqn:Hguard;
          [ apply source_purpose_refinement; exact Hguard | reflexivity ] ].
  Qed.

  Lemma run_list_append_result_matches_generic input :
    CPythonSpecialization.dispatch
        CallListAppendExtracted__artifact_e3b029cc7bf5dfff463a.extracted_semantics input =
      generic_purpose_call CallListAppend
        (installed_state CallListAppend input).
  Proof.
    unfold contextual_refinement.
    transitivity (CallListAppendExtracted__artifact_e3b029cc7bf5dfff463a.extracted_generic input).
    - exact (CPythonSpecialization.conditional_contextual_refinement
        CallListAppendExtracted__artifact_e3b029cc7bf5dfff463a.extracted_semantics
        CallListAppendExtracted__artifact_e3b029cc7bf5dfff463a.extracted_proof_obligations input).
    - unfold CallListAppendExtracted__artifact_e3b029cc7bf5dfff463a.extracted_generic,
        CallListAppendExtracted__artifact_e3b029cc7bf5dfff463a.extracted_state.
      first
        [ reflexivity
        | destruct (CallListAppendExtracted__artifact_e3b029cc7bf5dfff463a.extracted_guard input) eqn:Hguard;
          [ apply source_purpose_refinement; exact Hguard | reflexivity ] ].
  Qed.

  Definition fnsems : fnsemmap :=
    {[fid CallPurposeHdr.builtin_class #
        (msk_scp scopes msk_true,
          (None, cfunU CallPurposeHdr.builtin_class run_builtin_class));
      fid CallPurposeHdr.isinstance #
        (msk_scp scopes msk_true,
          (None, cfunU CallPurposeHdr.isinstance run_isinstance));
      fid CallPurposeHdr.list_append #
        (msk_scp scopes msk_true,
          (None, cfunU CallPurposeHdr.list_append run_list_append))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End CallPurposeSpecialized__artifact_e3b029cc7bf5dfff463a. End CallPurposeSpecialized__artifact_e3b029cc7bf5dfff463a.
