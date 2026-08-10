From CRIS.common Require Import CRIS.
From CRIS.cpython_unicode_add Require Import UnicodeAdd UnicodeAddHeader__artifact_b75f23ab1a9d08234878.
From CRIS.cpython_unicode_add.generated Require Import
  UnicodeAddConstructionExtracted__artifact_b75f23ab1a9d08234878.

Module UnicodeAddGeneric__artifact_b75f23ab1a9d08234878. Section UnicodeAddGeneric__artifact_b75f23ab1a9d08234878.
  Import CPythonUnicodeAdd UnicodeAddConstructionExtracted__artifact_b75f23ab1a9d08234878.
  Context `{!crisG Γ Σ α β τ _S _I}.

  Definition scopes : list string := [].

  Definition run_plain
      (input : InstalledInput UnicodeAddPlain) : itree crisE Outcome :=
    Ret (generic_binary_add UnicodeAddPlain
      (installed_state UnicodeAddPlain input)).
  Definition run_inplace
      (input : InstalledInput UnicodeAddInplace) : itree crisE Outcome :=
    Ret (generic_binary_add UnicodeAddInplace
      (installed_state UnicodeAddInplace input)).

  Definition fnsems : fnsemmap :=
    {[fid UnicodeAddHdr.plain #
        (msk_scp scopes msk_true,
          (None, cfunU UnicodeAddHdr.plain run_plain));
      fid UnicodeAddHdr.inplace #
        (msk_scp scopes msk_true,
          (None, cfunU UnicodeAddHdr.inplace run_inplace))]}.

  Program Definition smod : SMod.t := {|
    SMod.scopes := scopes;
    SMod.fnsems := fnsems;
    SMod.initial_st := ∅;
  |}.
  Solve All Obligations with mod_tac.

  Definition t : Mod.t := SMod.to_mod ∅ smod.
End UnicodeAddGeneric__artifact_b75f23ab1a9d08234878. End UnicodeAddGeneric__artifact_b75f23ab1a9d08234878.
