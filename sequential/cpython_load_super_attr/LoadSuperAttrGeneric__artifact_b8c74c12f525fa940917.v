From CRIS.common Require Import CRIS.
From CRIS.cpython_load_super_attr Require Import
  LoadSuperAttr LoadSuperAttrHeader__artifact_b8c74c12f525fa940917.
From CRIS.cpython_load_super_attr.generated Require Import
  LoadSuperAttrConstructionExtracted__artifact_b8c74c12f525fa940917 LoadSuperAttrAttrExtracted__artifact_b8c74c12f525fa940917
  LoadSuperAttrMethodExtracted__artifact_b8c74c12f525fa940917.

Module LoadSuperAttrGeneric__artifact_b8c74c12f525fa940917. Section LoadSuperAttrGeneric__artifact_b8c74c12f525fa940917.
  Import CPythonLoadSuperAttr LoadSuperAttrConstructionExtracted__artifact_b8c74c12f525fa940917.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_attr
      (input : InstalledInput SuperAttrPlain) : itree crisE Outcome :=
    Ret (LoadSuperAttrAttrExtracted__artifact_b8c74c12f525fa940917.extracted_generic input).

  (** METHOD is exposed at its compiler-certified CALL boundary. *)
  Definition run_method
      (input : InstalledInput SuperAttrMethod) : itree crisE Outcome :=
    Ret (observe_method
      (LoadSuperAttrMethodExtracted__artifact_b8c74c12f525fa940917.extracted_generic input)).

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
End LoadSuperAttrGeneric__artifact_b8c74c12f525fa940917. End LoadSuperAttrGeneric__artifact_b8c74c12f525fa940917.
