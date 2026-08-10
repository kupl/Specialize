From CRIS.common Require Import CRIS.
From CRIS.cpython_load_super_attr Require Import
  LoadSuperAttr LoadSuperAttrHeader__artifact_f6ee070184cfd8a4728d.
From CRIS.cpython_load_super_attr.generated Require Import
  LoadSuperAttrConstructionExtracted__artifact_f6ee070184cfd8a4728d LoadSuperAttrAttrExtracted__artifact_f6ee070184cfd8a4728d
  LoadSuperAttrMethodExtracted__artifact_f6ee070184cfd8a4728d.

Module LoadSuperAttrGeneric__artifact_f6ee070184cfd8a4728d. Section LoadSuperAttrGeneric__artifact_f6ee070184cfd8a4728d.
  Import CPythonLoadSuperAttr LoadSuperAttrConstructionExtracted__artifact_f6ee070184cfd8a4728d.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_attr
      (input : InstalledInput SuperAttrPlain) : itree crisE Outcome :=
    Ret (LoadSuperAttrAttrExtracted__artifact_f6ee070184cfd8a4728d.extracted_generic input).

  (** METHOD is exposed at its compiler-certified CALL boundary. *)
  Definition run_method
      (input : InstalledInput SuperAttrMethod) : itree crisE Outcome :=
    Ret (observe_method
      (LoadSuperAttrMethodExtracted__artifact_f6ee070184cfd8a4728d.extracted_generic input)).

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
End LoadSuperAttrGeneric__artifact_f6ee070184cfd8a4728d. End LoadSuperAttrGeneric__artifact_f6ee070184cfd8a4728d.
