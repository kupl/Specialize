From CRIS.common Require Import CRIS.
From CRIS.cpython_call Require Import CallAllocInit CallAllocInitHeader__artifact_be8c81ca12b655b7be9f.
From CRIS.cpython_call.generated Require Import CallAllocInitConstructionExtracted__artifact_be8c81ca12b655b7be9f CallAllocAndEnterInitExtracted__artifact_be8c81ca12b655b7be9f.
Module CallAllocInitSpecialized__artifact_be8c81ca12b655b7be9f. Section S.
  Import CPythonCallAllocInit CallAllocInitConstructionExtracted__artifact_be8c81ca12b655b7be9f.
  Context `{!crisG Γ Σ α β τ _S _I}.
  Definition scopes : list string := [].
  Definition run (input : InstalledInput) : itree crisE Outcome := Ret (CallAllocAndEnterInitExtracted__artifact_be8c81ca12b655b7be9f.extracted_dispatch input).
  Lemma run_matches input : CallAllocAndEnterInitExtracted__artifact_be8c81ca12b655b7be9f.extracted_dispatch input = generic_call (installed_state input).
  Proof.
    rewrite CallAllocAndEnterInitExtracted__artifact_be8c81ca12b655b7be9f.extracted_dispatch_matches_generic.
    unfold CallAllocAndEnterInitExtracted__artifact_be8c81ca12b655b7be9f.extracted_generic.
    destruct (CallAllocAndEnterInitExtracted__artifact_be8c81ca12b655b7be9f.extracted_guard input)
      eqn:Hguard.
    - apply source_refinement. exact Hguard.
    - reflexivity.
  Qed.
  Definition fnsems : fnsemmap := {[fid CallAllocInitHdr.run # (msk_scp scopes msk_true, (None, cfunU CallAllocInitHdr.run run))]}.
  Program Definition smod : SMod.t := {| SMod.scopes := scopes; SMod.fnsems := fnsems; SMod.initial_st := ∅ |}.
  Solve All Obligations with mod_tac.
  Definition t : Mod.t := SMod.to_mod ∅ smod.
End S. End CallAllocInitSpecialized__artifact_be8c81ca12b655b7be9f.
