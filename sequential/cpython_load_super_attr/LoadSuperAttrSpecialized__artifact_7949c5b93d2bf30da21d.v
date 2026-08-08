From CRIS.common Require Import CRIS.
From CRIS.cpython_common Require Import Specialization.
From CRIS.cpython_load_super_attr Require Import
  LoadSuperAttr LoadSuperAttrHeader.
From CRIS.cpython_load_super_attr.generated Require Import
  LoadSuperAttrConstructionExtracted LoadSuperAttrAttrExtracted__artifact_7949c5b93d2bf30da21d
  LoadSuperAttrMethodExtracted.

Module LoadSuperAttrSpecialized__artifact_7949c5b93d2bf30da21d. Section LoadSuperAttrSpecialized__artifact_7949c5b93d2bf30da21d.
  Import CPythonLoadSuperAttr LoadSuperAttrConstructionExtracted.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_attr
      (input : InstalledInput SuperAttrPlain) : itree crisE Outcome :=
    Ret (LoadSuperAttrAttrExtracted__artifact_7949c5b93d2bf30da21d.extracted_dispatch input).

  Definition run_method
      (input : InstalledInput SuperAttrMethod) : itree crisE Outcome :=
    Ret (observe_method
      (LoadSuperAttrMethodExtracted.extracted_dispatch input)).

  Lemma run_attr_result_matches_generic
      (input : InstalledInput SuperAttrPlain) :
    LoadSuperAttrAttrExtracted__artifact_7949c5b93d2bf30da21d.extracted_dispatch input =
      LoadSuperAttrAttrExtracted__artifact_7949c5b93d2bf30da21d.extracted_generic input.
  Proof.
    exact
      (LoadSuperAttrAttrExtracted__artifact_7949c5b93d2bf30da21d.extracted_dispatch_observation_matches_generic
        input).
  Qed.

  Lemma run_method_result_matches_generic
      (input : InstalledInput SuperAttrMethod) :
    observe_method (LoadSuperAttrMethodExtracted.extracted_dispatch input) =
      observe_method (LoadSuperAttrMethodExtracted.extracted_generic input).
  Proof.
    exact
      (LoadSuperAttrMethodExtracted.extracted_dispatch_observation_matches_generic
        input).
  Qed.

  Definition fnsems : fnsemmap :=
    {[fid LoadSuperAttrHdr.attr #
        (msk_scp scopes msk_true,
          (None, cfunU LoadSuperAttrHdr.attr run_attr));
      fid LoadSuperAttrHdr.method #
        (msk_scp scopes msk_true,
          (None, cfunU LoadSuperAttrHdr.method run_method))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End LoadSuperAttrSpecialized__artifact_7949c5b93d2bf30da21d. End LoadSuperAttrSpecialized__artifact_7949c5b93d2bf30da21d.
