From CRIS.common Require Import CRIS.
From CRIS.cpython_load_super_attr Require Import
  LoadSuperAttr LoadSuperAttrHeader__artifact_61b63eef04b6fb628aaf.
From CRIS.cpython_load_super_attr.generated Require Import
  LoadSuperAttrConstructionExtracted__artifact_61b63eef04b6fb628aaf LoadSuperAttrAttrExtracted__artifact_61b63eef04b6fb628aaf
  LoadSuperAttrMethodExtracted__artifact_61b63eef04b6fb628aaf.

Module LoadSuperAttrGeneric__artifact_61b63eef04b6fb628aaf. Section LoadSuperAttrGeneric__artifact_61b63eef04b6fb628aaf.
  Import CPythonLoadSuperAttr LoadSuperAttrConstructionExtracted__artifact_61b63eef04b6fb628aaf.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_attr
      (input : InstalledInput SuperAttrPlain) : itree crisE Outcome :=
    Ret (LoadSuperAttrAttrExtracted__artifact_61b63eef04b6fb628aaf.extracted_generic input).

  (** METHOD is exposed at its compiler-certified CALL boundary. *)
  Definition run_method
      (input : InstalledInput SuperAttrMethod) : itree crisE Outcome :=
    Ret (observe_method
      (LoadSuperAttrMethodExtracted__artifact_61b63eef04b6fb628aaf.extracted_generic input)).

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
End LoadSuperAttrGeneric__artifact_61b63eef04b6fb628aaf. End LoadSuperAttrGeneric__artifact_61b63eef04b6fb628aaf.
