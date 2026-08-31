From CRIS.common Require Import CRIS.
From CRIS.cpython_call Require Import CallEx CallExHeader__artifact_9f7c54e33236072ad293.
From CRIS.cpython_call.generated Require Import
  CallExConstructionExtracted__artifact_9f7c54e33236072ad293 CallExNonPyGeneralExtracted__artifact_9f7c54e33236072ad293.
From CRIS.cpython_common Require Import Specialization.

Module CallExSpecialized__artifact_9f7c54e33236072ad293. Section CallExSpecialized__artifact_9f7c54e33236072ad293.
  Import CPythonCallEx CallExConstructionExtracted__artifact_9f7c54e33236072ad293.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_non_py_general
      (input : NonPyInstalledInput) : itree crisE ExOutcome :=
    Ret (CPythonSpecialization.dispatch
      CallExNonPyGeneralExtracted__artifact_9f7c54e33236072ad293.extracted_semantics input).

  Lemma run_non_py_general_result_matches_generic input :
    CPythonSpecialization.dispatch
        CallExNonPyGeneralExtracted__artifact_9f7c54e33236072ad293.extracted_semantics input =
      generic_call_ex (non_py_installed_state input).
  Proof.
    apply CallExNonPyGeneralExtracted__artifact_9f7c54e33236072ad293.extracted_dispatch_matches_generic.
  Qed.

  Definition fnsems : fnsemmap :=
    {[fid CallExHdr.non_py_general #
        (msk_scp scopes msk_true,
          (None, cfunU CallExHdr.non_py_general run_non_py_general))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End CallExSpecialized__artifact_9f7c54e33236072ad293. End CallExSpecialized__artifact_9f7c54e33236072ad293.
