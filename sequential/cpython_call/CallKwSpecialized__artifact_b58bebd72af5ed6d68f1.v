From CRIS.common Require Import CRIS.
From CRIS.cpython_call Require Import CallKw CallKwHeader.
From CRIS.cpython_call.generated Require Import
  CallKwConstructionExtracted CallKwPyExtracted__artifact_b58bebd72af5ed6d68f1 CallKwNonPyExtracted.

Module CallKwSpecialized__artifact_b58bebd72af5ed6d68f1. Section CallKwSpecialized__artifact_b58bebd72af5ed6d68f1.
  Import CPythonCallKw CallKwConstructionExtracted.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_py (input : PyInstalledInput) : itree crisE KwOutcome :=
    Ret (CallKwPyExtracted__artifact_b58bebd72af5ed6d68f1.extracted_dispatch input).

  Definition run_non_py
      (input : NonPyInstalledInput) : itree crisE KwOutcome :=
    Ret (CallKwNonPyExtracted.extracted_dispatch input).

  Lemma run_py_result_matches_generic (input : PyInstalledInput) :
    CallKwPyExtracted__artifact_b58bebd72af5ed6d68f1.extracted_dispatch input =
      CallKwPyExtracted__artifact_b58bebd72af5ed6d68f1.extracted_generic input.
  Proof. apply CallKwPyExtracted__artifact_b58bebd72af5ed6d68f1.extracted_dispatch_matches_generic. Qed.

  Lemma run_non_py_result_matches_generic (input : NonPyInstalledInput) :
    CallKwNonPyExtracted.extracted_dispatch input =
      CallKwNonPyExtracted.extracted_generic input.
  Proof. apply CallKwNonPyExtracted.extracted_dispatch_matches_generic. Qed.

  Definition fnsems : fnsemmap :=
    {[fid CallKwHdr.py #
        (msk_scp scopes msk_true,
          (None, cfunU CallKwHdr.py run_py));
      fid CallKwHdr.non_py #
        (msk_scp scopes msk_true,
          (None, cfunU CallKwHdr.non_py run_non_py))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End CallKwSpecialized__artifact_b58bebd72af5ed6d68f1. End CallKwSpecialized__artifact_b58bebd72af5ed6d68f1.
