From CRIS.common Require Import CRIS.
From CRIS.cpython_load_attr_callable Require Import
  LoadAttrCallable LoadAttrCallableHeader.

Module LoadAttrCallableGeneric. Section LoadAttrCallableGeneric.
  Import CPythonLoadAttrCallable.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_property (arg : CertifiedInput KProperty)
      : itree crisE Outcome :=
    Ret (generic_load_attr (input_state KProperty arg)).

  Definition run_getattribute (arg : CertifiedInput KGetAttribute)
      : itree crisE Outcome :=
    Ret (generic_load_attr (input_state KGetAttribute arg)).

  Definition fnsems : fnsemmap :=
    {[fid LoadAttrCallableHdr.property #
        (msk_scp scopes msk_true,
          (None, cfunU LoadAttrCallableHdr.property run_property));
      fid LoadAttrCallableHdr.getattribute #
        (msk_scp scopes msk_true,
          (None, cfunU LoadAttrCallableHdr.getattribute run_getattribute))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End LoadAttrCallableGeneric. End LoadAttrCallableGeneric.
