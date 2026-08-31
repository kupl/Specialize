From CRIS.common Require Import CRIS.
From CRIS.cpython_load_super_attr Require Import
  LoadSuperAttr LoadSuperAttrHeader__artifact_6a34f2fb1e3f6a05d5c5.
From CRIS.cpython_load_super_attr.generated Require Import
  LoadSuperAttrConstructionExtracted__artifact_6a34f2fb1e3f6a05d5c5 LoadSuperAttrAttrExtracted__artifact_6a34f2fb1e3f6a05d5c5
  LoadSuperAttrMethodExtracted__artifact_6a34f2fb1e3f6a05d5c5.

Module LoadSuperAttrGeneric__artifact_6a34f2fb1e3f6a05d5c5. Section LoadSuperAttrGeneric__artifact_6a34f2fb1e3f6a05d5c5.
  Import CPythonLoadSuperAttr LoadSuperAttrConstructionExtracted__artifact_6a34f2fb1e3f6a05d5c5.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_attr
      (input : InstalledInput SuperAttrPlain) : itree crisE Outcome :=
    Ret (LoadSuperAttrAttrExtracted__artifact_6a34f2fb1e3f6a05d5c5.extracted_generic input).

  (** METHOD is exposed at its compiler-certified CALL boundary. *)
  Definition run_method
      (input : InstalledInput SuperAttrMethod) : itree crisE Outcome :=
    Ret (observe_method
      (LoadSuperAttrMethodExtracted__artifact_6a34f2fb1e3f6a05d5c5.extracted_generic input)).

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
End LoadSuperAttrGeneric__artifact_6a34f2fb1e3f6a05d5c5. End LoadSuperAttrGeneric__artifact_6a34f2fb1e3f6a05d5c5.
